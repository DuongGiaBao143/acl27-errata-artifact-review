"""Split the seven-family demonstration edits and the 9,618 patch records by family and action.

Offline and standard library only. Reads
  ../patch-precision/results/demo_ledger.csv   every V1 edit with its verdict (frozen)
  coverage.json                                record counts per family and action, from the record coverage audit
  replay.json                                  the same demonstrations with the current tool (written by replay_tool.py)
and writes cross_family_by_action.csv. --check compares instead of writing. --markdown prints the README table."""
import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / "patch-precision" / "results" / "demo_ledger.csv"
OUT = HERE / "cross_family_by_action.csv"
# One demonstration per family. MMLU-Pro was also run with the tie-break policy (36 edits); like the paper's total of 9,112,
# this table uses the primary --joint-only run only.
FAMILIES = {
    "mmlu": ("MMLU", "MMLU-Pro --joint-only", "mmlu_pro --joint-only"),
    "gsm8k": ("GSM8K", "GSM8K gsm8kx DE", "gsm8k"),
    "humaneval": ("HumanEval", "HumanEval", "humaneval"),
    "mbpp": ("MBPP", "MBPP", "mbpp"),
    "hellaswag": ("HellaSwag", "HellaSwag", "hellaswag"),
    "truthfulqa": ("TruthfulQA", "TruthfulQA HF generation", "truthfulqa"),
    "bbh": ("BBH", "BBH object_counting", "bbh"),
}
ACTIONS = ("drop", "relabel", "tests", "answers", "question")  # record types; "answers" is the text replacement inside answer lists
COUNTS = ("records", "v1_edits", "v1_agree", "v1_disagree", "v1_skipped", "gated_edits", "gated_agree", "gated_disagree", "gated_auto",
          "gated_review_written", "gated_blocked")
COLUMNS = ("scope", "family", "action", "demo", *COUNTS, "share_of_v1_edits_pct")


def tally(verdicts):
    n = Counter(verdicts)
    return dict(edits=n["correct"] + n["incorrect"] + n["unresolved"], agree=n["correct"], disagree=n["incorrect"], skipped=n["skipped"])


def build(ledger, coverage, replay):
    """One row per family and action that has records, then totals per action, overall and without HellaSwag."""
    rows = []
    runs = {r["demo"]: r for r in replay["runs"]}
    for key, (family, demo, run) in FAMILIES.items():
        for action in ACTIONS:
            records = coverage[key].get(action, 0)
            v1 = tally(r["verdict"] for r in ledger if r["demo"] == demo and r["action"] == action)
            gated = Counter()
            for v in replay["verdicts"]:
                if v["demo"] == demo and v["action"] == action:
                    gated[v["verdict"]] += v["n"]
            gated = tally(gated.elements())
            if not records:
                assert not v1["edits"] and not gated["edits"], (key, action)
                continue
            review = [x for x in runs[run]["review"] if x["action"] == action]
            rows.append(dict(scope="family", family=family, action=action, demo=demo, records=records,
                             **{f"v1_{k}": v for k, v in v1.items()}, gated_edits=gated["edits"], gated_agree=gated["agree"], gated_disagree=gated["disagree"],
                             gated_auto=gated["edits"] - sum(x["written"] for x in review), gated_review_written=sum(x["written"] for x in review),
                             gated_blocked=sum(not x["written"] for x in review)))

    def total(name, action, chosen):
        return dict(scope="total", family=name, action=action, demo="", **{c: sum(r[c] for r in chosen) for c in COUNTS})
    totals = [total("all", a, [r for r in rows if r["action"] == a]) for a in ACTIONS]
    totals += [total("all", "all", rows), total("all except HellaSwag", "all", [r for r in rows if r["family"] != "HellaSwag"])]
    edits = sum(r["v1_edits"] for r in rows)
    for r in rows + totals:
        r["share_of_v1_edits_pct"] = f"{100 * r['v1_edits'] / edits:.2f}"
    return rows + totals


def load():
    with open(LEDGER, encoding="utf-8", newline="") as stream:
        ledger = list(csv.DictReader(stream))
    return ledger, *(json.loads((HERE / name).read_text(encoding="utf-8")) for name in ("coverage.json", "replay.json"))


def as_csv(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def as_markdown(rows):
    lines = ["| Family | Action | Records | V1 edits | Share | V1 agree | Gated: written | agree | AUTO | REVIEW, written | blocked |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        n = [f"{r[c]:,}" for c in ("records", "v1_edits", "v1_agree", "gated_edits", "gated_agree", "gated_auto", "gated_review_written", "gated_blocked")]
        cells = [r["family"], r["action"], n[0], n[1], r["share_of_v1_edits_pct"] + "%", *n[2:]]
        if r["scope"] == "total":
            cells = [f"**{c}**" for c in cells]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if the checked-in CSV differs from the recomputed one")
    ap.add_argument("--markdown", action="store_true", help="print the table used in README.md")
    a = ap.parse_args()
    rows = build(*load())
    if a.markdown:
        print(as_markdown(rows))
    if a.check:
        same = OUT.read_text(encoding="utf-8") == as_csv(rows)
        print("cross_family_by_action.csv is", "up to date" if same else "out of date")
        sys.exit(0 if same else 1)
    OUT.write_text(as_csv(rows), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
