"""Verify the pinned inputs and record the exact files used for the ledger replay."""

import argparse
import hashlib
import json
from pathlib import Path

from build_errata_counts import DEFAULT_RESULTS, PROJECT_ROOT, RESULTS_DIR, read_csv


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def text_digest(path, mode):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if mode == "crlf":
        data = data.replace(b"\n", b"\r\n")
    elif mode != "lf":
        raise ValueError(f"Unknown Git text hash convention: {mode}")
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--output", type=Path, help="Write a verified manifest with LF text hashes")
    args = parser.parse_args()
    artifact = args.artifact_dir
    project = PROJECT_ROOT
    ledger_run = json.loads((RESULTS_DIR / "lint_run.json").read_text(encoding="utf-8"))
    for name, expected in ledger_run["input_sha256"].items():
        path = (project / "artifact/code" if name.endswith(".py") else RESULTS_DIR) / name
        if text_digest(path, ledger_run.get("input_text_eol", "crlf")) != expected:
            raise ValueError(f"Linter input checksum mismatch: {name}")
    published = {}
    for line in (artifact.parent / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        sha, filename = line.split(None, 1)
        published[filename.strip()] = sha
    queue = read_csv(RESULTS_DIR / "manual_review_queue.csv")
    raw = {r[k] for r in queue for k in ("english_file","translation_file")}
    raw.update(["data/items/canonical.parquet","results/adjudication.csv","results/errata_records.jsonl",
                "data/manifest.json","data/emb_cache/src_redux_bge-m3.npz",
                *[f"data/emb_cache/CohereForAI__Global-MMLU_{l}_bge-m3.npz" for l in ("zh","ko")]])
    hashes = {name:digest(artifact/name) for name in sorted(raw)}
    for name, sha in hashes.items():
        if sha != published["artifact/" + name]:
            raise ValueError(f"Snapshot checksum mismatch: {name}")
    manifest = json.loads((artifact / "data/manifest.json").read_text(encoding="utf-8"))
    files = ("manual_review_queue.csv","reference_mapping.csv","manual_review_results.csv","manual_review_results_pass2.csv",
             "id_only_ledger.csv","lint_comparison_ledger.csv","reference_reconciled.csv","paired_ledger.csv",
             "paired_results.csv","paired_results.json","review_changes.csv")
    old = json.loads((RESULTS_DIR / "review_provenance.json").read_text(encoding="utf-8"))
    for name in files:
        if text_digest(RESULTS_DIR/name, old.get("current_text_eol", "crlf")) != old["current_file_sha256"][name]:
            raise ValueError(f"Frozen review file checksum mismatch: {name}")
    checked = dict(
        units={"queue_entries": len(queue), "unique_english": len({r["source_id"] for r in queue}),
               "language_pairs": len({(r["source_id"], r["config"][:2].lower()) for r in queue})},
        snapshot_commits={name: manifest[name]["sha"] for name in ("cais/mmlu", "openai/MMMLU", "CohereForAI/Global-MMLU")},
        verified_snapshot_sha256=hashes, archived_linter_run=ledger_run)
    for key, value in checked.items():
        if value != old[key]:
            raise ValueError(f"Archived provenance differs: {key}")
    if args.output:
        doc = dict(old, current_text_eol="lf", current_file_sha256={name: text_digest(RESULTS_DIR/name, "lf") for name in files})
        args.output.write_text(json.dumps(doc, indent=2)+"\n", encoding="utf-8")
    print(f"Verified {len(files)} frozen review outputs, the linter inputs and {len(hashes)} snapshot files.")


if __name__ == "__main__":
    main()
