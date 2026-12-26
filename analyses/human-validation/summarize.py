"""Aggregate the coordinator's checked intake CSV without exporting item IDs."""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path


SAMPLE = {"W2": 110, "W5": 28}


def summarize(rows):
    counts = Counter()
    seen = set()
    for number, row in enumerate(rows, 2):
        task, uid, status = row["task"], row["ID"], row["pair_status"]
        if task not in SAMPLE or not uid or uid in seen:
            raise ValueError(f"Unexpected task, missing or duplicate ID on row {number}")
        if row["reviewers"] != "2" or status not in {"agree", "disagree"}:
            raise ValueError(f"Expected one complete pair on row {number}")
        seen.add(uid)
        counts[task, status] += 1

    result = []
    for task, size in SAMPLE.items():
        same, different = counts[task, "agree"], counts[task, "disagree"]
        if same + different != size:
            raise ValueError(f"Expected {size} pairs for {task}")
        result.append((task, size, same, different, f"{100 * same / size:.2f}"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intake", type=Path)
    args = parser.parse_args()
    with args.intake.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["task", "ID", "reviewers", "pair_status"]:
            parser.error("Use the intake CSV produced by check_returns.py")
        result = summarize(reader)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["task", "paired_items", "agree", "disagree", "agreement_pct"])
    writer.writerows(result)
