"""Recompute the six additional MBPP+ archives and diagnostics without executing programs."""
import argparse
from collections import Counter
import csv
import io
from itertools import combinations
import json
from pathlib import Path

from verify_mbpp import (ARMS, CONTROLS, STUDY, checked_text, distinct_programs,
                         index_verdicts, require, summarize)

LEDGER = "6ec9f98a6876fdb5293dd9b7d92aa4448108cc3959705737b2b96733491101de"
PINS = "a5c6107dd1fbd1e60ad2f1312b5cf5a49302bb877afeffb258655f26e19946ac"
GREEDY = ("claude-haiku-4.5", "gemini-2.5-flash-lite", "gpt-4o-mini")
LLAMA = "llama3b-sft-step13"
MAIN = GREEDY + ("kimi-k2", "deepseek-v3.1", LLAMA)
BASE = "deepseek-coder-1.3b-base"
DIAGNOSTICS = ("deepseek-v3.1-thinking", BASE)
PPE = {"ppe-llama-3-8b": 158, "ppe-claude-3-haiku": 248,
       "ppe-gemma-2-9b": 38, "ppe-gpt-4o-mini": 63}
# Question text differs from the companion EvalPlus file only by URLs on these IDs.
URL_IDS = {734, 735, 736, 739, 740, 743, 745, 749, 751, 752, 753, 757, 763, 771, 780, 781, 782, 803}


def index(rows):
    panels = index_verdicts(rows)
    expected = set(MAIN + DIAGNOSTICS) | set(PPE) | set(CONTROLS) | {"reference"}
    require(set(panels) == expected, "Missing or extra archive")
    tasks = set(panels["reference"])
    require(len(tasks) == 378 and URL_IDS < tasks, "Wrong reference tasks")
    for name in MAIN + DIAGNOSTICS:
        require(panels[name].keys() == tasks, f"Unpaired archive {name}")
    for name, n in PPE.items():
        require(len(panels[name]) == n and panels[name].keys() < tasks, f"Wrong subset {name}")
    require(len(set().union(*(panels[name] for name in PPE))) == 298, "Wrong PPE coverage")
    return panels


def archive_order(panels, tasks):
    """Use the same IDs for all six archives. A tie is never a strict reversal."""
    counts = {tag: {k: sum(int(panels[tag][i][k]) for i in tasks) for k in ARMS} for tag in MAIN}
    flips = []
    for a, b in combinations(MAIN, 2):
        diff = [counts[a][k] - counts[b][k] for k in ARMS]
        if diff[0] * diff[-1] < 0:
            flips.append([a, b, diff])
    return dict(n_per_archive=len(tasks), counts=counts, strict_reversals=flips)


def execution_issue(row):
    return any(row[k + "_reason"] in ("timed out", "ModuleNotFoundError", "missing_dependency")
               for k in ARMS)


def verify_mbpp_extra(study_dir=STUDY, *, check_sources=False):
    study_dir = Path(study_dir)
    pins = json.loads(checked_text(study_dir / "mbpp_extra_sources.json", PINS))
    ledger = checked_text(study_dir / "mbpp_extra.csv", LEDGER)
    panels = index(csv.DictReader(io.StringIO(ledger)))
    tasks = set(panels["reference"])
    good = {i for i, r in panels["reference"].items() if r["trace"] == "1111"}
    rows = [r for name in MAIN for r in panels[name].values()]
    issues = {int(r["task"]) for r in rows if execution_issue(r)}
    changed = Counter(r["task"] for r in rows if r["changed"] != "0")
    report = {
        "panels": {tag: summarize(p.values()) for tag, p in panels.items() if tag not in CONTROLS},
        "full": summarize(rows),
        "distinct_programs": distinct_programs(rows),
        "greedy": summarize(r for r in rows if r["panel"] in GREEDY),
        "changed_in_k_of_six": dict(Counter(changed.values())),
        "control_differences": [
            [r["panel"], int(r["task"]), r["trace"], [r[k + "_reason"] for k in ARMS]]
            for r in rows if len(set(r["trace"][:3])) > 1
        ],
        "sensitivity": {
            "literal_tasks": summarize(r for r in rows if int(r["task"]) not in URL_IDS),
            "reference_passes_all": summarize(r for r in rows if int(r["task"]) in good),
            "without_timeouts_or_dependencies": summarize(r for r in rows if not execution_issue(r)),
        },
        "function_block": {},
        "order": {
            "steps": list(ARMS),
            "timeout_or_dependency": sorted(issues),
            "inconsistent_reference": sorted(tasks - good),
            "full": archive_order(panels, tasks),
            "common_clean": archive_order(panels, tasks - issues),
            "reference_pass": archive_order(panels, good),
            "both": archive_order(panels, good - issues),
        },
    }
    for name in (LLAMA, *PPE):
        selected = [r for r in panels[name].values() if r["extraction"] == "first_function_block"]
        report["function_block"][name] = summarize(selected) if selected else None
    if check_sources:
        from mbpp_sources import match_extra_sources
        report["source_check"] = match_extra_sources(panels, pins, URL_IDS)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-sources", action="store_true",
                        help="Download pinned public inputs in memory and verify all program digests")
    args = parser.parse_args()
    print(json.dumps(verify_mbpp_extra(check_sources=args.check_sources), indent=2, sort_keys=True))
