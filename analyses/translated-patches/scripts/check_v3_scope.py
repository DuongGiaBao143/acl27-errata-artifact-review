"""Cross-check withdrawn and disputed MMLU records against both handoff scopes."""

import argparse
import json
from collections import Counter
from pathlib import Path

from build_errata_counts import DEFAULT_RESULTS, RESULTS_DIR, build_tables, write_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()

    _, records = build_tables(args.results_dir)
    inventory = {row["source_id"]: row for row in records}
    if len(inventory) != 373 or sum(row["in_primary_scope"] for row in records) != 341:
        raise ValueError("The full or primary inventory differs from the handoff snapshot.")

    rows = []
    seen = set()
    with (args.results_dir / "errata_records_v3.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            if record["benchmark"]["family"] != "mmlu":
                continue
            status = record["status"]
            if status not in {"withdrawn", "disputed"}:
                continue
            uid = record["item"]["source_id"]
            if uid in seen:
                raise ValueError(f"Duplicate v3 case for {uid}")
            seen.add(uid)
            member = inventory.get(uid, {})
            rows.append(dict(source_id=uid, v3_record_id=record["id"], v3_status=status,
                             v3_fix=record["fix"]["type"], in_full_inventory=int(bool(member)),
                             in_primary_scope=member.get("in_primary_scope", 0),
                             haiku=member.get("haiku", ""), codex=member.get("codex", "")))

    if Counter(row["v3_status"] for row in rows) != {"withdrawn": 4, "disputed": 1}:
        raise ValueError("Expected four withdrawn and one disputed MMLU record.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "v3_scope_crosscheck.csv", rows)
    print(f"{len(rows)} v3 cases checked, {sum(r['in_full_inventory'] for r in rows)} "
          f"in the full inventory, {sum(r['in_primary_scope'] for r in rows)} in primary scope.")


if __name__ == "__main__":
    main()
