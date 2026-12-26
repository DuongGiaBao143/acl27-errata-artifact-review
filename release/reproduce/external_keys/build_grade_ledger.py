"""Build the text-free key replay ledger from the pinned replay outputs."""
import argparse
import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from source_paths import CACHE, OUTPUT

COLUMNS = ("benchmark", "model", "item", "trial", "old", "revised", "key_changed")

def build():
    svamp = json.loads((OUTPUT / "svamp-decisions.json").read_text(encoding="utf8"))
    for row in svamp:
        if row["status_paper"] == "rejected":
            continue
        yield ("svamp", row["model"], row["id"], 0, int(row["old"]), int(row["new"]),
               int(row["status_paper"] == "revised"))
    cmimc = json.loads((OUTPUT / "cmimc/replay-decisions.json").read_text(encoding="utf8"))
    focus = {(r["problem_idx"], r["model_config"], r["idx_answer"]): r for r in cmimc}
    assert len(focus) == 140
    old_path = CACHE / "cmimc/old_outputs/data/train-00000-of-00001.parquet"
    initial = pq.read_table(old_path, columns=["problem_idx", "model_config", "idx_answer", "correct"])
    for row in initial.to_pylist():
        item, model, trial = row["problem_idx"], row["model_config"], row["idx_answer"]
        if item == "23":
            continue
        old = new = row["correct"]
        if item == "7":
            pair = focus[(item, model, trial)]
            assert pair["old"]["correct"] == old
            new = pair["new"]["correct"]
        yield ("cmimc", model, item, trial, int(old), int(new), int(item == "7"))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    rows = sorted(build())
    assert len(rows) == 12285
    with args.out.open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)

if __name__ == "__main__":
    main()
