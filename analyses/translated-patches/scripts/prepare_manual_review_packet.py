"""Render private, side-by-side reading material for unresolved semantic decisions."""

import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path

import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS, PRIVATE, RESULTS_DIR, read_csv
from build_reference_mapping import Snapshot


def fields(row):
    if "Question" in row:
        return [row["Question"], *(row[c] for c in "ABCD")]
    options = row["choices"] if "choices" in row else [row["option_" + c] for c in "abcd"]
    return [row["question"], *options]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    args = parser.parse_args()
    snapshot = Snapshot(args.artifact_dir)
    glosses = json.loads((PRIVATE / "vietnamese_glosses.json").read_text(encoding="utf-8"))
    decisions = read_csv(RESULTS_DIR / "manual_review_results.csv")
    queue = read_csv(RESULTS_DIR / "manual_review_queue.csv")
    if {r["case_number"] for r in decisions} != {r["case_number"] for r in queue} or len(decisions) != len(queue):
        raise ValueError("Review decisions do not cover the queue")
    files = {}
    for name in {r[k] for r in decisions for k in ("english_file", "translation_file")}:
        path = snapshot.file(name)
        files[name] = read_csv(path) if path.suffix == ".csv" else pq.read_table(path).to_pylist()
    cases = defaultdict(list)
    for r in decisions:
        cases[r["source_id"] + "|" + r["config"][:2].lower()].append(r)
    sections, links = [], []
    for key, copies in cases.items():
        first = copies[0]
        if len(copies) != 2 or len({r["dataset"] for r in copies}) != 2:
            raise ValueError(f"Expected both raw datasets for {key}")
        for locator in ("translation_row_0based", "id_row_0based", "positional_row_0based",
                        "lint_0.62_row_0based", "lint_0.65_row_0based"):
            versions = []
            for r in copies:
                index = r[locator]
                versions.append(fields(files[r["translation_file"]][int(index)]) if index else None)
            if versions[0] != versions[1]:
                raise ValueError(f"Raw stems or ordered options differ for {key} at {locator}")
        if first["review_status"] != "unresolved":
            continue
        g = glosses[key]
        vi = g["vi"]
        if len(vi) != 5 or any(not s for s in vi):
            raise ValueError(f"Incomplete Vietnamese reading for {key}")
        source_vi = [g["english"].get(str(i), text) for i, text in enumerate(vi)]
        en = fields(files[first["english_file"]][int(first["english_row_0based"])])
        trans = fields(files[first["translation_file"]][int(first["translation_row_0based"])])
        anchor = "case-" + first["case_number"]
        title = escape(key.replace("|", " · "))
        links.append(f'<a href="#{anchor}">{title}</a>')
        lines = [f'<section id="{anchor}"><h2>{title}</h2><p><b>Decision to check.</b> {escape(g["why"])}</p>',
                 f'<p>English source: {escape(first["english_file"])} · row {first["english_row_0based"]}.</p>']
        for r in copies:
            lines.append(f'<p>Case {r["case_number"]}: {escape(r["translation_file"])} · row {r["translation_row_0based"]}.</p>')
        lines.append('<table><thead><tr><th>Field</th><th>English original</th><th>Vietnamese reading of English</th>'
                     '<th>Raw translation</th><th>Vietnamese reading of translation</th></tr></thead><tbody>')
        for i, label in enumerate(["Stem", *"ABCD"]):
            marked = (i == 0 and g["uncertain"] == "stem") or (i > 0 and label in g["uncertain"])
            cells = "".join(f"<td>{escape(text[i])}</td>" for text in (en, source_vi, trans, vi))
            css = ' class="issue"' if marked else ""
            lines.append(f"<tr{css}><th>{label}</th>{cells}</tr>")
        lines.append('</tbody></table><p><a href="#top">Back to index</a></p></section>')
        sections.append("\n".join(lines))
    if len(sections) != len(glosses):
        raise ValueError("Packet coverage differs from the private reading notes")
    front = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Unresolved translation comparisons</title>
<style>body{font:16px/1.45 system-ui,sans-serif;color:#18242b;max-width:1500px;margin:2rem auto;padding:0 1rem}
section{margin:3rem 0}p{margin:.45rem 0}table{width:100%;border-collapse:collapse;table-layout:fixed;margin:1rem 0}
th,td{border:1px solid #bec8ce;padding:.6rem;vertical-align:top;white-space:pre-wrap;overflow-wrap:anywhere}
thead{background:#e6eef3}th:first-child{width:3.5em}.issue{background:#fff1c9}nav a{display:inline-block;margin:.25rem .8rem .25rem 0}
@media print{nav{display:none}section{break-before:page}}</style>
<body id="top"><h1>Unresolved translation comparisons</h1>
<p>Private local review copy. Highlighted rows need a decision. The original wording is preserved in the English and raw translation columns.
Vietnamese glosses are the assistant's readings and may paraphrase for clarity. Evaluate meaning and negation before assigning a letter.
All row indices start at zero.</p>"""
    out = PRIVATE / "unresolved_comparisons.html"
    out.write_text(front + "<nav>" + " ".join(links) + "</nav>" + "\n".join(sections) + "</body></html>", encoding="utf-8")
    print(f"Verified {len(decisions)} decisions against both raw datasets. Rendered {len(sections)} comparisons.")


if __name__ == "__main__":
    main()
