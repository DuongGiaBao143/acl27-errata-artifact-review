"""Run the MMLU linter and score its on-disk edits at two thresholds."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
from unittest.mock import patch

import numpy as np
import pandas as pd

from build_errata_counts import DEFAULT_RESULTS, PROJECT_ROOT, RESULTS_DIR, read_csv, write_csv
from build_reference_mapping import LETTERS, Snapshot, global_file, vectors
from lint_vectors import complete_english, REVISION
from review_provenance import text_digest


THRESHOLDS = (0.62, 0.65)
ROW = "_original_record_index"


def observed_diff(original, patched_path, key_field):
    # Compare with the same JSON representation the shipped CLI uses on output.
    before = [json.loads(line) for line in original.to_json(orient="records", lines=True).splitlines()]
    differences = {}
    seen = set()
    last_row = -1
    with patched_path.open(encoding="utf-8") as f:
        for line in f:
            after = json.loads(line)
            i = after[ROW]
            if not last_row < i < len(before):
                raise ValueError("Invalid, duplicated or reordered original row in the patched file")
            last_row = i
            seen.add(i)
            old = before[i]
            if old == after:
                continue
            if after != {**old, key_field: after[key_field]} or after[key_field] not in LETTERS:
                raise ValueError(f"Unexpected non-key change at original row {i}")
            differences[i] = after[key_field]
    differences.update({i: None for i in range(len(before)) if i not in seen})
    return differences


def run_cli(lint, src, tgt, links, tau, policy, raw, input_path, tmp):
    report_path, patched_path = tmp / "report.json", tmp / "patched.jsonl"
    args = [lint.__file__, "--file", str(input_path), "--embed", "--fix-mode", "clean",
            "--json", str(report_path), "--fix", str(patched_path)]
    if policy == "primary":
        args.append("--joint-only")

    def checked_link(source, target, cfg):
        # Both thresholds were computed by the shipped sweep on these exact inputs.
        if cfg != {"use_embed": True, "mh_question_only": True}:
            raise ValueError("Unexpected CLI matcher settings")
        for received, expected in [(source, src), (target, tgt)]:
            cols = list(expected.columns)
            pd.testing.assert_frame_equal(received[cols], expected, check_dtype=False)
        return links

    with patch.object(sys, "argv", args), patch.object(lint.LN, "link", checked_link):
        try:
            with redirect_stdout(io.StringIO()):
                lint.main()
        except SystemExit as exit_status:
            if exit_status.code not in (0, 1):
                raise
    report = json.loads(report_path.read_text(encoding="utf-8"))
    key_field = "answer" if "answer" in raw else "Answer"
    changes = observed_diff(raw, patched_path, key_field)
    patched_path.unlink()
    return report, changes, key_field


def score_run(raw, report, changes, key_field, links, baseline, refs, dataset, config, tau, policy):
    ids = {r["uid"] for r in report}
    if ids != set(baseline) or len(report) != len(ids):
        raise ValueError("Linter and ID-only eligibility differ")
    link_map = links.set_index("sid")
    rows = []
    claimed = set()
    for r in report:
        uid = r["uid"]
        ref, old = refs[uid], baseline[uid]
        target = int(r["row"]) if r["row"] is not None else None
        known = ref["mapping_status"] == "resolved"
        if old["reference_row_0based"] != ref["translation_row_0based"] or old["reference_option"] != ref["translated_corrected_option"] or r["fix"] != ref["fix"]:
            raise ValueError(f"Baseline reference mismatch for {uid}")
        wrong_join = int(target != int(ref["translation_row_0based"])) if known and target is not None else ""
        status = r["status"]
        link = link_map.loc[uid] if target is not None else None
        before = raw.iloc[target][key_field] if target is not None else ""
        edit, new_key = "none", before
        if target in changes:
            if status != "UNFORWARDED" or target in claimed:
                raise ValueError(f"Unattributed or duplicate edit at {target}")
            claimed.add(target)
            new_key = changes[target] or ""
            edit = "relabel" if new_key else "drop"
            if edit != r["fix"]:
                raise ValueError("Unexpected type of edit")
            if not known:
                outcome = "unresolved_reference"
            elif wrong_join:
                outcome = "wrong_question_edit"
            elif edit == "relabel" and ref["option_status"] != "resolved":
                outcome = "unresolved_option"
            elif edit == "relabel" and new_key != ref["translated_corrected_option"]:
                outcome = "wrong_option_edit"
            else:
                outcome = "correct_edit"
        elif status == "UNFORWARDED":
            if r["fix"] != "relabel" or link["perm"][int(r["fixed_label"])] >= 0:
                raise ValueError(f"Expected edit missing for {uid}")
            outcome = "unpatchable"
        else:
            outcome = {"absent": "absent", "forwarded": "already_corrected", "changed": "changed_key_skipped"}[status]
        rows.append(dict(dataset=dataset, config=config, threshold=tau, policy=policy, source_id=uid,
                         fix=r["fix"], translation_file=ref["translation_file"],
                         reference_row_0based=ref["translation_row_0based"], reference_option=ref["translated_corrected_option"],
                         lint_row_0based=target, stage=r["link"], score=link["score"] if link is not None else "",
                         permutation=json.dumps(list(map(int, link["perm"]))) if link is not None else "",
                         lint_status=status, old_key=before, new_key=new_key, observed_edit=edit,
                         wrong_question_join=wrong_join, outcome=outcome, id_only_row_0based=old["id_row_0based"],
                         id_only_observed_edit=old["observed_edit"], id_only_outcome=old["outcome"]))
    if claimed != changes.keys():
        raise ValueError("Patched output contains edits outside the reported targets")
    return rows


def summarize(rows, fix):
    first = rows[0]
    result = {k: first[k] for k in ("dataset", "config", "threshold", "policy")}
    result.update(fix=fix, eligible=len(rows))
    for prefix, field in [("lint", "outcome"), ("id_only", "id_only_outcome")]:
        counts = Counter(r[field] for r in rows)
        wrong = counts["wrong_question_edit"] + counts["wrong_option_edit"]
        skipped = sum(counts[k] for k in ("absent", "changed_key_skipped", "already_corrected", "unpatchable", "missing_id", "duplicate_id"))
        unresolved = counts["unresolved_reference"] + counts["unresolved_option"]
        if counts["correct_edit"] + wrong + skipped + unresolved != len(rows):
            raise ValueError("Outcomes fail to reconcile")
        result.update({prefix + "_correct": counts["correct_edit"], prefix + "_wrong": wrong,
                       prefix + "_skipped": skipped, prefix + "_unresolved_edits": unresolved})
        if prefix == "lint":
            for name in ("wrong_question_edit", "wrong_option_edit", "absent", "changed_key_skipped", "already_corrected", "unpatchable"):
                result["lint_" + name] = counts[name]
            result["lint_wrong_question_joins"] = sum(r["wrong_question_join"] == 1 for r in rows)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()
    started = time.perf_counter()
    snap = Snapshot(args.artifact_dir.resolve())
    sys.path.insert(0, str(PROJECT_ROOT / "artifact" / "code"))
    import errata_lint as lint
    import lineage as ln
    lint.ROOT = str(snap.artifact)
    for filename in ("results/errata_records.jsonl", "results/adjudication.csv"):
        snap.file(filename)
    can = pd.read_parquet(snap.file("data/items/canonical.parquet"))
    src = can.rename(columns={"uid": "sid"})[["sid", "subject", "question", "choices"]]
    refs = read_csv(RESULTS_DIR / "reference_mapping.csv")
    id_only = read_csv(RESULTS_DIR / "id_only_ledger.csv")
    english = complete_english(snap, args.cache_dir, args.model_dir, args.batch_size)
    ledger, summary = [], []
    timings = {}
    with tempfile.TemporaryDirectory(prefix="acl-lint-") as work:
        tmp = Path(work)
        for lang, region in [("zh", "ZH-CN"), ("ko", "KO-KR")]:
            ln._mem.clear()
            for collection in (english, vectors(snap, f"CohereForAI__Global-MMLU_{lang}")):
                for text, v in collection.items():
                    ln._mem.setdefault(("bge-m3", text), v.astype(np.float32, copy=False))
            previous = None
            for dataset, config in [("CohereForAI/Global-MMLU", lang), ("openai/MMMLU", region)]:
                if config == lang:
                    raw = pd.read_parquet(snap.file(global_file(lang)))
                else:
                    raw = pd.read_csv(snap.file(f"data/raw/openai__MMMLU/test/mmlu_{region}.csv"), keep_default_na=False)
                raw[ROW] = np.arange(len(raw))
                tgt = lint.detect(raw).assign(tid=raw.index)[["tid", "subject", "question", "choices"]]
                if len(raw) != 14042 or tgt.subject.isna().any() or set(tgt.subject) != set(src.subject) or len(set(tgt.subject)) != 57:
                    raise ValueError(f"Subject-blocking check failed for {config}")
                if previous is None or not previous.equals(tgt):
                    t = time.perf_counter()
                    print(f"Running full matcher for {dataset} {config}.", flush=True)
                    with patch.object(ln, "encoder", side_effect=ValueError("Missing archived or precomputed vector")):
                        links = ln.link(src, tgt, dict(use_embed=True, mh_question_only=True, taus=THRESHOLDS))
                    timings[config] = round(time.perf_counter() - t, 2)
                    previous = tgt
                input_path = tmp / "input.parquet"
                raw.to_parquet(input_path, index=False)
                local_ref = {r["source_id"]: r for r in refs if (r["dataset"], r["config"]) == (dataset, config)}
                for policy in ("primary", "full"):
                    baseline = {r["source_id"]: r for r in id_only if (r["policy"], r["dataset"], r["config"]) == (policy, dataset, config)}
                    for tau in THRESHOLDS:
                        report, changes, key_field = run_cli(lint, src, tgt, links[tau], tau, policy, raw, input_path, tmp)
                        rows = score_run(raw, report, changes, key_field, links[tau], baseline, local_ref, dataset, config, tau, policy)
                        ledger.extend(rows)
                        for fix in ("all", "relabel", "drop"):
                            summary.append(summarize([r for r in rows if fix == "all" or r["fix"] == fix], fix))
    if len(ledger) != 5712 or len(summary) != 48:
        raise ValueError("Missing configuration, threshold or policy")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "lint_comparison_ledger.csv", ledger)
    write_csv(args.output_dir / "lint_comparison_summary.csv", summary)
    meta = dict(revision_for_new_vectors=REVISION, python=platform.python_version(), platform=platform.platform(),
                hash_seed=os.getenv("PYTHONHASHSEED"), package_versions={k: importlib.metadata.version(k) for k in
                ("numpy", "scipy", "pandas", "pyarrow", "rapidfuzz", "datasketch", "torch", "sentence-transformers", "transformers")},
                matcher_seconds=timings, seconds_including_available_cache=round(time.perf_counter()-started, 2),
                input_text_eol="lf", input_sha256={str(p.name): text_digest(p, "lf") for p in [RESULTS_DIR / "reference_mapping.csv", RESULTS_DIR / "id_only_ledger.csv",
                Path(lint.__file__), Path(ln.__file__)]})
    (args.output_dir / "lint_run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("Verified 16 patch outputs and 5,712 record outcomes.", flush=True)


if __name__ == "__main__":
    main()
