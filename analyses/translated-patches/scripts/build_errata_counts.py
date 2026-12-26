"""Rebuild the two handoff count tables from the saved MMLU snapshot."""

import argparse
import csv
import json
from pathlib import Path


HANDOFF_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = HANDOFF_DIR.parents[1]
RESULTS_DIR = HANDOFF_DIR / "results"
PRIVATE = HANDOFF_DIR / "private_review"
DEFAULT_RESULTS = PROJECT_ROOT / "artifact" / "results"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def build_tables(results):
    audit = read_csv(results / "key_audit.csv")
    subjects = sorted({r["subject"] for r in audit
                       if r["copy"] == "openai/MMMLU" and r["config"] == "ZH-CN"})
    summary = {
        s: dict(subject=s, total_records=0, relabel=0, drop=0, primary_relabels=0, primary_records=0)
        for s in subjects
    }
    votes = {}
    for row in read_csv(results / "adjudication.csv"):
        uid = row["uid"]
        if uid in votes:
            raise ValueError(f"Duplicate adjudication uid: {uid}")
        votes[uid] = row

    detail = []
    seen = set()
    with (results / "errata_records.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            uid, fix = record["source_id"], record["fix"]
            subject = uid.split("/", 1)[0]
            if uid in seen or subject not in summary or fix not in {"drop", "relabel"}:
                raise ValueError(f"Unexpected record: {uid}, {fix}")
            seen.add(uid)
            haiku = codex = ""
            primary = True
            if fix == "relabel":
                vote = votes[uid]
                haiku, codex = vote["haiku"], vote["codex"]
                primary = haiku == "corrected" and codex == "corrected"
            detail.append(dict(source_id=uid, subject=subject, fix=fix, haiku=haiku,
                               codex=codex, in_primary_scope=int(primary)))
            counts = summary[subject]
            counts["total_records"] += 1
            counts[fix] += 1
            counts["primary_records"] += int(primary)
            if fix == "relabel" and primary:
                counts["primary_relabels"] += 1
    return list(summary.values()), detail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()
    summary, detail = build_tables(args.results_dir)
    columns = ["total_records", "relabel", "drop", "primary_relabels", "primary_records"]
    totals = [sum(row[col] for row in summary) for col in columns]
    empty = sum(row["total_records"] == 0 for row in summary)
    if len(summary) != 57 or empty != 7 or totals != [373, 100, 273, 68, 341]:
        raise ValueError(f"Snapshot totals differ: {len(summary)} subjects, {empty} empty, {totals}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "errata_counts_by_subject.csv", summary)
    write_csv(args.output_dir / "errata_record_scope.csv", detail)
    print(f"{len(summary)} subjects, {len(detail)} records, {totals[-1]} primary, {empty} subjects with 0 records.")


if __name__ == "__main__":
    main()
