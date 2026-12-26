"""Compare the shipping CLI's default matches and on-disk edits to the frozen ledger."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np
import pandas as pd

from build_errata_counts import DEFAULT_RESULTS, PROJECT_ROOT, RESULTS_DIR, read_csv, write_csv
from build_reference_mapping import Snapshot, global_file, vectors
from lint_vectors import complete_english
from run_lint_comparison import ROW, observed_diff


def verify(report, changes, frozen):
    expected = {r["source_id"]: r for r in frozen}
    if len(expected) != len(frozen) or len(report) != len(expected) or {r["uid"] for r in report} != expected.keys():
        raise ValueError("Unexpected CLI record roster")
    edits = {}
    report_mismatches = 0
    for item in report:
        old = expected[item["uid"]]
        target = old["lint_row_0based"]
        row = int(target) if target else None
        if (item["row"], item["link"], item["status"], item["fix"]) != (
                row, old["stage"] or None, old["lint_status"], old["fix"]):
            report_mismatches += 1
            print(f"Report mismatch: {item['uid']}", flush=True)
        if old["observed_edit"] != "none":
            if row is None or row in edits:
                raise ValueError(f"Invalid archived patch target for {item['uid']}")
            edits[row] = old["new_key"] if old["observed_edit"] == "relabel" else None
    edit_mismatches = sum(i not in edits or i not in changes or edits[i] != changes[i]
                          for i in edits.keys() | changes.keys())
    return report_mismatches, edit_mismatches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        parser.error("Set PYTHONHASHSEED=0 before starting Python (archived run convention)")
    sys.path.insert(0, str(PROJECT_ROOT / "artifact" / "code"))
    import errata_lint as lint
    snap = Snapshot(args.artifact_dir.resolve())
    lint.ROOT = str(snap.artifact)
    for name in ("results/errata_records.jsonl", "results/adjudication.csv"):
        snap.file(name)
    if lint.LN.DEFAULT["tau"] != 0.62:
        raise ValueError("Shipped threshold has changed since the archived run")
    ledger = read_csv(RESULTS_DIR / "lint_comparison_ledger.csv")
    english = complete_english(snap, args.cache_dir, args.model_dir, args.batch_size)
    summary = []
    with tempfile.TemporaryDirectory(prefix="translated-patches-") as temp:
        work = Path(temp)
        for lang, region in (("zh", "ZH-CN"), ("ko", "KO-KR")):
            lint.LN._mem.clear()
            for collection in (english, vectors(snap, f"CohereForAI__Global-MMLU_{lang}")):
                for text, v in collection.items():
                    lint.LN._mem.setdefault(("bge-m3", text), v.astype(np.float32, copy=False))
            for config, dataset in ((lang, "CohereForAI/Global-MMLU"), (region, "openai/MMMLU")):
                if config == lang:
                    raw = pd.read_parquet(snap.file(global_file(lang)))
                else:
                    raw = pd.read_csv(snap.file(f"data/raw/openai__MMMLU/test/mmlu_{region}.csv"), keep_default_na=False)
                raw[ROW] = np.arange(len(raw))
                source = work / "input.parquet"
                raw.to_parquet(source, index=False)
                for policy in ("primary", "full"):
                    report, patched = work / "report.json", work / "patched.jsonl"
                    command = [lint.__file__, "--embed", "--file", str(source), "--fix-mode", "clean",
                               "--fix", str(patched), "--json", str(report)]
                    if policy == "primary":
                        command.append("--joint-only")
                    print(f"Checking default CLI: {config} {policy}", flush=True)
                    with patch.object(sys, "argv", command):
                        try:
                            lint.main()
                        except SystemExit as status:
                            if status.code not in (0, 1):
                                raise
                    actual = json.loads(report.read_text(encoding="utf-8"))
                    changes = observed_diff(raw, patched, "answer" if config == lang else "Answer")
                    frozen = [r for r in ledger if (r["dataset"], r["config"], r["threshold"], r["policy"])
                              == (dataset, config, "0.62", policy)]
                    different_reports, different_edits = verify(actual, changes, frozen)
                    patched.unlink()
                    report.unlink()
                    summary.append(dict(dataset=dataset, config=config, policy=policy, threshold=0.62,
                                        report_records=len(actual), actual_file_edits=len(changes),
                                        differing_report_records=different_reports, differing_patch_rows=different_edits))
    write_csv(args.output, summary)
    if any(r["differing_report_records"] or r["differing_patch_rows"] for r in summary):
        raise SystemExit("Default CLI differs from the frozen ledger; inspect the summary.")


if __name__ == "__main__":
    main()
