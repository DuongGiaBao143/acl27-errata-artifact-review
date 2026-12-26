"""Recompute the six Plus contrasts in Tables 19 and 30 without executing code."""
import csv
import io
import json
from itertools import combinations
from pathlib import Path

from verify_mbpp import STUDY, checked_text, require
from verify_mbpp_extra import GREEDY, LEDGER as EXTRA

LEDGER = "c1ca5f9ac08fbd51385675fbd46f543a723c49a15013249d0feef0e4af1d1444"
SOURCES = "d7c4148af5b6c61615d0fbfa7803a8638585e8ff6525e867d14fc656d5e54c3f"
REPEATS = "529f55e70b970b66aa419824f4934adbb85968a27f9050dc98e1c8e2f490a4dc"
GRADERS = ("lm", "scope", "oc")


def contrasts(rows):
    result = {}
    for a, b in combinations(GRADERS, 2):
        diff = [r for r in rows if r[a] != r[b]]
        lost = sum(r[a] for r in diff)
        gained = len(diff) - lost
        result[a + "-" + b] = dict(
            n=len(rows), first=sum(r[a] for r in rows), second=sum(r[b] for r in rows),
            lost=lost, gained=gained, disagree=len(diff), distinct=len({r["tid"] for r in diff}),
            delta_pp=round(100 * (gained - lost) / len(rows), 4))
    return result


def summarize(rows, n):
    panels = {p: [r for r in rows if r["panel"] == p] for p in GREEDY}
    ids = {r["tid"] for r in rows}
    require(len(ids) == n and len(rows) == n * len(GREEDY)
            and all(len(part) == n and {r["tid"] for r in part} == ids
                    for part in panels.values()), "Incomplete matched grid")
    extra_only = [r for r in rows if r["base"] == "fail" and r["plus"] == "pass"]
    outside = [r for r in rows if "timed out" not in (r["lm_reason"], r["scope_reason"])]
    return dict(pairs=contrasts(rows), by_archive={p: contrasts(v) for p, v in panels.items()},
                same_scripts=sum(r["lm_script"] == r["scope_script"] for r in rows),
                extract_changes=sum(int(r["extract_change"]) for r in rows),
                joint=sum(r["joint"] for r in rows),
                extra_only=len(extra_only), extra_only_ids=len({r["tid"] for r in extra_only}),
                scope_extra_only=sum(r["scope"] for r in extra_only),
                oc_vs_joint=sum(r["oc"] != r["joint"] for r in rows),
                lm_timeouts=sum(r["lm_reason"] == "timed out" for r in rows),
                outside_timeouts=contrasts(outside)["lm-scope"],
                scope_oc_ids=sorted({r["tid"] for r in rows if r["scope"] != r["oc"]}))


def verify_plus(study_dir=STUDY):
    study = Path(study_dir)
    checked_text(study / "plus_sources.json", SOURCES)
    checked_text(study / "mbpp_repeats.json", REPEATS)
    raw = csv.DictReader(io.StringIO(checked_text(study / "mbpp_extra.csv", EXTRA)))
    original = {(r["panel"], "Mbpp/" + r["task"]): r for r in raw if r["panel"] in GREEDY}
    rows = list(csv.DictReader(io.StringIO(checked_text(study / "plus_pairs.csv", LEDGER))))
    for r in rows:
        mb = r["ds"] == "mb"
        require(r["ds"] in ("mb", "he") and r["tid"].startswith("Mbpp/" if mb else "HumanEval/"),
                "Unexpected problem")
        for key in (*GRADERS, "joint"):
            require(r[key] in ("0", "1"), "Nonbinary verdict")
            r[key] = int(r[key])
        for key in ("lm", "scope"):
            require(r[key] == (r[key + "_reason"] == "passed"), "Inconsistent status")
        joint = r["base"] == r["plus"] == "pass"
        require(r["joint"] == joint and r["oc"] == ((r["plus"] == "pass") if mb else joint),
                "Unexpected OpenCompass rule")
        if mb:
            # OpenCompass normalizes these programs. Compare verdicts, not source hashes.
            ref = original.pop((r["panel"], r["tid"]))
            require(all(int(ref[k]) == r[k] for k in ("lm", "scope")), "Changed MBPP+ grade")
        else:
            require(r["lm_script"] == r["scope_script"], "Different HumanEval+ scripts")
    require(not original, "Unmatched MBPP+ rows")
    return {ds: summarize([r for r in rows if r["ds"] == ds], n)
            for ds, n in (("mb", 378), ("he", 164))}


if __name__ == "__main__":
    print(json.dumps(verify_plus(), indent=2, sort_keys=True))
