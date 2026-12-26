"""Count the task pairs that could reveal two graders choosing different keys on one snapshot.

study/task_screen.csv has one row per harness-task entry of the census. competing_items counts the
retained questions whose input still offers the published key and a different proposed single key.
The pairs are derived here. A pair without such questions on both sides is not evidence of agreement.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
from verify_mbpp import verify_mbpp
from verify_plus import GRADERS as PLUS_GRADERS, verify_plus

STUDY = Path(__file__).resolve().parents[1] / "study"
LEDGER_SHA256 = "de14a80aa176978a906413a544aa78564b6b639bf059bcef89a3234ae98ef8b9"
GRADERS = {"EvalScope": "evalscope_mask", "lighteval": "lighteval_mask"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def funnel(tasks):
    """Successively restrict same-family pairs of task entries."""
    pairs = [(a, b) for a, b in combinations(tasks, 2) if a["family"] == b["family"]]
    cross = [(a, b) for a, b in pairs if a["framework"] != b["framework"]]
    both = [(a, b) for a, b in cross if int(a["competing_items"]) and int(b["competing_items"])]
    same = [(a, b) for a, b in both if a["snapshot"] == b["snapshot"]]
    return dict(within_family=pairs, cross_framework=cross, both_competing=both, same_snapshot=same)


# Post hoc. Keep each published task variant separate. A translation, subset,
# successor or separately named correction is not an alternative run of its parent.
VARIANTS = {
    "bbh": "007 008 009", "gsm8k": "038 039 040 041 043", "platinum": "042", "mgsm": "044",
    "hellaswag": "058 059 060 061", "humaneval": "073 075 076 078 080",
    "humaneval_plus": "074 077 079", "mbpp": "092 094 096", "mbpp_plus": "093 095 097",
    "sanitized": "098", "mmlu": "165 167 168 170 173 174",
    "redux_en": "166 169 171", "redux_es": "172", "truthfulqa": "186 187 188 189 190 191",
}
VARIANT = {"T" + k: name for name, ids in VARIANTS.items() for k in ids.split()}
REDUX = {"T166": "evalscope", "T169": "lighteval", "T171": "lm_eval"}


def mechanism_screen(study, tasks, cross, alignment, letters, details):
    """Classify overlapping questions about inputs separately from executed grades."""
    require(len(VARIANT) == len(tasks) == sum(len(v.split()) for v in VARIANTS.values())
            and set(VARIANT) == {r["entry"] for r in tasks}, "Variant coverage")
    census = {r["copy"].removesuffix(" (task)"): r for r in read(study / "census_copies.csv")
              if r["edge"].startswith("harness task")}
    flags = [r for r in alignment if r["error_type"] != "ok"]
    require(len(flags) == 370, "Redux flag count")
    inputs = {}
    for t in tasks:
        key = t["entry"]
        if key in REDUX:
            inputs[key] = tuple(r[REDUX[key] + "_included"] for r in flags)
            require(set(inputs[key]) <= {"0", "1"}, "Missing Redux inclusion")
        elif t["evidence"] != "code and proxy data" and VARIANT[key] in {
                "mmlu", "bbh", "gsm8k", "hellaswag", "truthfulqa", "mbpp", "mbpp_plus"}:
            # Compare only all-or-none membership of the same audited records.
            # In Plus the 378 retained and 21 excluded IDs have their own check.
            c = census[t["task"]]
            scope = int(float(c["n_fix"]))
            if VARIANT[key] == "mbpp_plus":
                require(scope == 399 and float(c["n_items"]) == float(c["opportunity_n_fix"]) == 378,
                        "MBPP+ scope")
                inputs[key] = "plus_subset"
            else:
                require(scope > 0 and float(c["live_fix"]) == scope == float(c["opportunity_n_fix"]),
                        "Partial scope needs item-level evidence")
                inputs[key] = "all"

    plus = verify_plus(study)
    graders = {"lm-eval": "lm", "EvalScope": "scope", "OpenCompass": "oc"}
    mbpp = verify_mbpp(study)["full"]
    require(mbpp["n"] == 3 * 378 and mbpp["first_three_disagreements"] == 0
            and mbpp["augmented_losses"] > 0, "MBPP+ assembly contrast")
    results = []
    for a, b in cross:
        i, j = a["entry"], b["entry"]
        v = VARIANT[i] if VARIANT[i] == VARIANT[j] else None
        row = dict(left=i, right=j, family=a["family"], variant=v, inclusion=None,
                   in_place=None, fields=None, tests=None)
        if v and a["family"] != "humaneval":
            if i not in inputs or j not in inputs:
                row["inclusion"] = "unresolved"
            else:
                row["inclusion"] = "same" if inputs[i] == inputs[j] else "different"
        if v == "truthfulqa":
            # Membership alone cannot show which revision supplied the answers.
            # All 31 changes (including edits) remain unapplied in inspected inputs.
            row["in_place"] = "unresolved" if i not in inputs or j not in inputs else "same"
        if int(a["competing_items"]) and int(b["competing_items"]):
            if a["snapshot"] != b["snapshot"]:
                row["fields"] = "different_language"
            else:
                row["fields"] = "different" if letters["0", "1"] + letters["1", "0"] else "same"
        if v in {"humaneval_plus", "mbpp_plus"}:
            # Count differing grades, even if the scripts are identical.
            ds = "mb" if v == "mbpp_plus" else "he"
            pair = sorted((graders[a["framework"]], graders[b["framework"]]), key=PLUS_GRADERS.index)
            comparison = plus[ds]["pairs"]["-".join(pair)]
            row["tests"] = "different" if comparison["disagree"] else "same"
        results.append(row)
    report = {}
    for name in ("inclusion", "in_place", "fields", "tests"):
        states = Counter(r[name] for r in results if r[name] is not None)
        report[name] = dict(screened=sum(states.values()), **states)
    report["same_variant"] = sum(bool(r["variant"]) for r in results)
    if details:
        report["pairs"] = results
    return report


def spanish_scope(study, alignment):
    """Separate Redux source flags, local flags and competing keys on the requested split."""
    path = study / "spanish_task.csv"
    digest = hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
    require(digest == "4f32fd4c3b1e6d46834d63dc00feaaade4b0bc444d2e79579d2f492f8ec902e3", "Unexpected Spanish task trace")
    local = read(path)
    source = sorted((r for r in alignment if r["subject"] == "abstract_algebra"),
                    key=lambda r: int(r["redux_idx"]))
    require(len(source) == len(local) == 100, "Spanish task coverage")
    source_flags, local_flags, replacements = set(), set(), set()
    for i, (s, t) in enumerate(zip(source, local, strict=True)):
        require(t["redux_idx"] == s["redux_idx"] == str(i), "Spanish split position")
        require(t["observed_mask"] == s["lighteval_mask"] and
                t["observed_mask"].count("1") == 1 and t["observed_mask"][int(s["published_index"])] == "1",
                "Spanish task must credit the published choice")
        if s["error_type"] != "ok":
            source_flags.add(i)
        if t["spanish_flag"] == "1":
            local_flags.add(i)
        if s["policy_group"] == "single_replacement":
            require(t["proposed_index"] == str(s["evalscope_mask"].index("1")) and
                    t["proposed_index"] != s["published_index"], "Spanish proposed choice")
            replacements.add(i)
        else:
            require(t["proposed_index"] == "", "Unexpected Spanish replacement")
    require(len(source_flags) == 11 and source_flags - local_flags == {21} and
            local_flags <= source_flags and replacements <= local_flags, "Spanish flag scope")
    return dict(items=len(source), source_flags=len(source_flags), local_flags=len(local_flags),
                competing_items=len(replacements), published_on_flags=len(source_flags))


def verify_tasks(study=STUDY, details=False):
    data = (study / "task_screen.csv").read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(data).hexdigest() == LEDGER_SHA256, "Unexpected task screen hash")
    tasks = read(study / "task_screen.csv")
    census = {(r["entry"], r["family"], r["name"].removesuffix(" (task)")) for r in read(study / "census_terms.csv")
              if r["class"] == "harness task"}
    require(len(tasks) == len(census) and {(r["entry"], r["family"], r["task"]) for r in tasks} == census,
            "The screen does not cover the census tasks")
    require(all((int(r["competing_items"]) > 0) == (r["outcome"] == "competing") == bool(r["snapshot"])
                for r in tasks), "Inconsistent screen")
    steps = funnel(tasks)
    ((left, right),) = steps["same_snapshot"]

    # The shared items and both graders' accepted letters come from the item alignment.
    alignment = read(study / "redux_alignment.csv")
    items = [r for r in alignment if r["policy_group"] == "single_replacement"]
    spanish = spanish_scope(study, alignment)
    entry, = (t for t in tasks if t["task"] == "lm-eval mmlu_redux_spanish")
    require(spanish["competing_items"] == int(entry["competing_items"]), "Spanish opportunity count")
    require(len(items) == int(left["competing_items"]) == int(right["competing_items"]), "Unexpected shared items")
    a, b = GRADERS[left["framework"]], GRADERS[right["framework"]]
    letters = Counter((x, y) for r in items for x, y in zip(r[a], r[b], strict=True))
    return dict(
        mechanisms=mechanism_screen(study, tasks, steps["cross_framework"], alignment, letters, details),
        spanish_task=spanish, tasks=len(tasks), modes=dict(Counter(r["mode"] for r in tasks)),
        outcomes=dict(Counter(r["outcome"] for r in tasks)), evidence=dict(Counter(r["evidence"] for r in tasks)),
        pairs={name: len(pairs) for name, pairs in steps.items()},
        by_family={family: [sum(r["family"] == family for r in tasks),
                            *(sum(x["family"] == family for x, _ in pairs) for pairs in steps.values())]
                   for family in dict.fromkeys(r["family"] for r in tasks)},
        opportunity=dict(tasks=[left["task"], right["task"]], shared_items=len(items),
                         items_with_different_keys=sum(r[a] != r[b] for r in items),
                         letters=dict(only_left=letters["1", "0"], only_right=letters["0", "1"],
                                      both=letters["1", "1"], neither=letters["0", "0"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true", help="include the 124 pair classifications")
    print(json.dumps(verify_tasks(details=parser.parse_args().pairs), indent=2))
