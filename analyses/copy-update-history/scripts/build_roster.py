"""Build the two starting groups from the archived Task 7 inputs (standard library)."""
import csv
import json
import os
from collections import Counter
from pathlib import Path

INPUTS = Path(__file__).resolve().parent.parent / "inputs"
HERE = Path(os.environ.get("TASK07_WORK_DIR", Path.cwd()))
ARCHIVE = Path(os.environ.get("TASK07_ARCHIVE", INPUTS / "artifact"))
# Same date convention and aliases as artifact/code/final_consolidation.py.
REL = {"mmlu": "2024-08-17", "gsm8k": "2025-03-06", "humaneval": "2023-05-02",
       "mbpp": "2023-11-24", "hellaswag": "2025-04-10", "truthfulqa": "2025-01-15",
       "bbh": "2025-02-05"}
ALIASES = {"hendrycks-tar (Stevross/mmlu)": "Stevross/mmlu",
           "sarvamai/mmlu-indic (en)": "sarvamai/mmlu-indic"}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def archived_modified_dates():
    dates = {r["repo"]: r["last_modified"][:10]
             for r in read_rows(ARCHIVE / "results/copy_dates.csv") if r["last_modified"]}
    xfam = ARCHIVE / "data/xfam"
    manifest = json.loads((xfam / "manifest.json").read_text(encoding="utf-8"))
    for item in manifest.values():
        if isinstance(item, dict) and item.get("repo") and item.get("modified"):
            dates.setdefault(item["repo"], item["modified"][:10])
    for name in ("discover.json", "discover_mmlu.json"):
        discovery = json.loads((xfam / name).read_text(encoding="utf-8"))
        for key, hits in discovery.items():
            if not key.startswith("_"):
                for hit in hits:
                    if hit.get("modified"):
                        dates.setdefault(hit["id"], hit["modified"][:10])
    return dates


def build_roster():
    dates = archived_modified_dates()
    roster = []
    excluded = {"original", "correction", "correction (annotation layer)", "built on correction"}
    for row in read_rows(ARCHIVE / "results/xfam_table_copies.csv"):
        if row["edge"] in excluded or row["edge"].startswith("harness task"):
            continue
        if row["rule_ok"] != "True" or row["applicable"] != "True":
            continue
        family = row["family"]
        repo_id = ALIASES.get(row["repo"], row["repo"])
        modified = dates.get(repo_id, "")
        if row["post_release"] == "True":
            group = "post"
        elif modified > REL[family]:
            group = "pre_mod"
        else:
            continue
        roster.append(dict(family=family, copy=row["copy"], repo=row["repo"], repo_id=repo_id,
                           group=group, reference_date=REL[family], created=row["created"],
                           last_modified=modified, carries=row["carries"]))
    return roster


def entry_key(row):
    return row["family"], row["copy"], row["repo"]


def main():
    roster = build_roster()
    breakdown = read_rows(INPUTS / "census_breakdown.csv")
    assert {entry_key(r) for r in roster if r["group"] == "post"} == {
        entry_key(r) for r in breakdown if r["group"] != "built_on_update"}
    assert len({entry_key(r) for r in roster}) == 67
    assert Counter(r["group"] for r in roster) == {"post": 47, "pre_mod": 20}
    output = HERE / "roster_67.csv"
    with output.open("w", newline="", encoding="utf-8-sig") as target:
        writer = csv.DictWriter(target, fieldnames=roster[0].keys())
        writer.writeheader()
        writer.writerows(roster)
    print(f"47 post + 20 pre_mod = 67 census entries: {output}")


if __name__ == "__main__":
    main()
