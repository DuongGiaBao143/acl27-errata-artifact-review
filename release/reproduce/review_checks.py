"""Post hoc descriptive checks on released counts and grades, using Python 3.9+.

Run python reproduce/review_checks.py [path/to/study].
All changes are paired, in percentage points unless marked as counts.
We reaggregate saved decisions, without running any model, loader or grader.
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from math import factorial, prod
from pathlib import Path
from statistics import mean, median

STUDY = Path(__file__).resolve().parents[1] / "study"
HEAVY = ("virology", "college_chemistry")


def check(condition, label):
    if not condition:
        raise ValueError(label)


def read(study, name):
    with (study / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def group(rows, field):
    groups = defaultdict(list)
    for r in rows:
        groups[r[field]].append(r)
    return groups


def index(rows, field):
    result = {r[field]: r for r in rows}
    check(len(result) == len(rows), f"Duplicate {field}")
    return result


def total(rows, field):
    return sum(int(r[field]) for r in rows)


def spread(values):
    return dict(n=len(values), mean=mean(values), median=median(values),
                minimum=min(values), maximum=max(values))


def ranks(scores, reference=None, units=1):
    """Use integer hit differences, counting only strict sign changes."""
    gaps = {(a, b): (scores[a][0] - scores[b][0], scores[a][1] - scores[b][1])
            for a, b in combinations(sorted(scores), 2)}
    flips = {k for k, (x, y) in gaps.items() if x * y < 0}
    summary = dict(pairs=len(gaps), reversals=len(flips),
                   ties_broken=sum(x == 0 and y != 0 for x, y in gaps.values()),
                   ties_created=sum(x != 0 and y == 0 for x, y in gaps.values()),
                   ties_preserved=sum(x == y == 0 for x, y in gaps.values()))
    if reference is not None:
        summary["also_reversed_under_first"] = len(flips & reference)
    summary["initial_non_ties_within_hits"] = {
        limit: dict(pairs=sum(0 < abs(x) <= limit * units for x, _ in gaps.values()),
                    reversed=sum(abs(gaps[k][0]) <= limit * units for k in flips))
        for limit in (1, 5, 15)}
    return summary, flips


def sensitivity(study, first, flips, fallback):
    rules = group(read(study, "target_order"), "rule")
    check(set(rules) == {"first", "last", "uniform", "matched", "no_fallback"}, "Target rules")
    scores = {}
    for name, rows in rules.items():
        by_model = index(rows, "model")
        check(by_model.keys() == first.keys(), name)
        scores[name] = {m: (int(r["old"]), int(r["revised"])) for m, r in by_model.items()}
    check(scores["first"] == first, "First-maximum grades")
    result = {}
    # The alignment check below ensures that all four fallbacks survive matching.
    scores["matched_no_fallback"] = {}
    for m, (old, new) in scores["matched"].items():
        a, b = first[m]
        check(new - old == b - a and scores["no_fallback"][m] == (a, b - fallback[m]), m)
        scores["matched_no_fallback"][m] = old, new - fallback[m]
    for rule, pairs in scores.items():
        if rule == "first":
            continue
        n = 5669 if rule.startswith("matched") else 5679
        units = 12 if rule == "uniform" else 1
        check(all(int(r["n"]) == n and int(r["units"]) == units
                  for r in rules.get(rule, [])), rule)
        # Uniform divides one hit into 12 units to split tied maxima exactly.
        ranking, _ = ranks(pairs, flips, units)
        net = sum(y - x for x, y in pairs.values()) / units
        result[rule] = dict(items=n, net_hits=net, delta_pp=100 * net / (n * len(pairs)),
                            ranks=ranking)
    return result


def concentration(study, panel, models, items, counts):
    """Compute the exact conditional shuffle mean from marginal letter counts."""
    singles = {u: r for u, r in items.items() if r["policy_group"] == "single_replacement"}
    choices = index(group(read(study, "null_choice_counts"), "panel")[panel], "uid")
    check(singles.keys() == choices.keys() and len(choices) == 100, "Single keys")
    strata = defaultdict(list)
    for uid, item in singles.items():
        votes = [int(choices[uid]["n" + letter]) for letter in "ABCD"]
        old = item["lighteval_mask"].index("1")
        new = item["evalscope_mask"].index("1")
        check(sum(votes) == models and old != new, uid)
        strata[item["subject"], old].append((new, votes))

    def compute(omit):
        observed = expected = movable = keys = 0
        assignments = 1
        for (subject, old), rows in strata.items():
            if subject in omit:
                continue
            proposals = Counter(k for k, _ in rows)
            keys += len(rows)
            if len(proposals) > 1:
                movable += len(rows)
            assignments *= factorial(len(rows)) // prod(factorial(v) for v in proposals.values())
            for new, votes in rows:
                observed += votes[new] - votes[old]
                expected += sum(votes[k] * n for k, n in proposals.items()) / len(rows) - votes[old]
        n = sum(r["subject"] not in omit and r["policy_group"] != "rewrite"
                for r in items.values())
        scale = 100 / (n * models)
        return dict(items=n, keys=keys, movable=movable, assignments=assignments,
                    observed_pp=observed * scale, expected_pp=expected * scale,
                    excess_pp=(observed - expected) * scale)

    full, rest = compute(()), compute(HEAVY)
    net = total(counts, "gains") - total(counts, "losses")
    by_subject = group(counts, "subject")
    heavy = {s: total(by_subject[s], "gains") - total(by_subject[s], "losses") for s in HEAVY}
    # Recover counts before taking a share across two different item denominators.
    share = 1 - (rest["excess_pp"] * rest["items"]) / (full["excess_pp"] * full["items"])
    return dict(combined_net_hits=heavy, combined_net_share_pct=100 * sum(heavy.values()) / net,
                single_key_excess_share_pct=100 * share, all=full, without_both=rest)


def panel_checks(study, panel, size, items):
    counts = read(study, panel + "_subject_counts")
    models = group(counts, "model")
    by_subject = group(items.values(), "subject")
    check(len(models) == size and len(by_subject) == 57, panel)
    kept = {s: total(g, "lm_eval_included") for s, g in by_subject.items()}
    common = {s: 100 - total(g, "rewritten_options") for s, g in by_subject.items()}
    check(sum(kept.values()) == 5330 and sum(common.values()) == 5679, "Item counts")
    micro, macro, target, filtering = {}, [], {}, {}
    for m, rows in models.items():
        check(index(rows, "subject").keys() == by_subject.keys(), m)
        a, b, d = (total(rows, k) for k in ("old", "common", "ok"))
        c = b + total(rows, "gains") - total(rows, "losses")
        target[m], filtering[m] = (b, c), (a, d)
        micro[m] = (100 * a / 5700, 100 * b / 5679, 100 * c / 5679, 100 * d / 5330)
        macro.append((mean(100 * int(r["ok"]) / kept[r["subject"]] for r in rows),
                      mean(100 * int(r["common"]) / common[r["subject"]] for r in rows),
                      mean(100 * (int(r["gains"]) - int(r["losses"])) / common[r["subject"]]
                           for r in rows)))
    all_old, common_old, revised, ok = map(mean, zip(*micro.values()))
    ok_equal, common_equal, target_equal = map(mean, zip(*macro))
    shifts = {m: (d - a, c - b) for m, (a, b, c, d) in micro.items()}
    bands = {}
    for name, lo, hi in (("below_40", 0, 40), ("40_to_below_60", 40, 60), ("60_up", 60, 101)):
        subset = [shifts[m] for m, values in micro.items() if lo <= values[0] < hi]
        bands[name] = dict(n=len(subset), filter_pp=mean(x for x, _ in subset),
                           target_pp=mean(y for _, y in subset))
    mechanisms = index([r for r in read(study, "mechanisms")
                        if r["panel"] == panel and r["scope"] == "full"], "model")
    check(mechanisms.keys() == models.keys(), "Mechanism coverage")
    fallback = {m: int(r["fallback"]) for m, r in mechanisms.items()}
    gains, losses = total(counts, "gains"), total(counts, "losses")
    for m, (old, _) in target.items():
        r = mechanisms[m]
        check(int(r["old"]) == old and int(r["key_gain"]) + int(r["multi_gain"])
              == total(models[m], "gains") and int(r["key_loss"]) == total(models[m], "losses"), m)
    single = total(mechanisms.values(), "key_gain")
    lower = {m: b - fallback[m] - a for m, (a, b) in target.items() if b - fallback[m] < a}
    # Count adjacent positions including exact ties. Selection and acceptance start on different sets.
    def adjacent_gaps(pairs, n):
        hits = sorted(old for old, _ in pairs.values())
        gaps = [y - x for x, y in zip(hits, hits[1:])]
        return dict(adjacent_pairs=len(gaps), ties=gaps.count(0), median_hits=median(gaps),
                    median_pp=100 * median(gaps) / n)
    ranking, flips = ranks(target)
    bound = [100 * (target[m][1] - filtering[m][0]) / 5700 for m in models]
    width = 100 * 21 / 5700
    # An interval spanning zero permits an unchanged score in that model.
    smallest_max = max(max(0, lo, -(lo + width)) for lo in bound)
    largest_max = max(-min(bound), max(bound) + width)
    result = dict(
        models=size, means_pct=dict(all_old=all_old, common_old=common_old,
                                    common_revised=revised, unflagged=ok),
        filter_pp=spread([x for x, _ in shifts.values()]),
        target_pp=spread([y for _, y in shifts.values()]),
        filter_from_common_pp=ok - common_old, filtered_minus_revised_pp=ok - revised,
        filtered_higher=sum(d * 5679 > target[m][1] * 5330 for m, (_, d) in filtering.items()),
        weights_pp=dict(filter_equal_subjects=ok_equal - all_old, filter_weight_term=ok - ok_equal,
                        target_equal_subjects=target_equal, pooled_revised_minus_equal_old=revised - common_equal),
        full_rewrite_bounds_pp=dict(lowest=min(bound), mean=[mean(bound), mean(bound) + width],
                                    max_abs=[smallest_max, largest_max]),
        bands_by_full_published_accuracy_pct=bands, filter_ranks=ranks(filtering)[0],
        adjacent_published_score_gaps=dict(all_items=adjacent_gaps(filtering, 5700),
                                           common_items=adjacent_gaps(target, 5679)),
        target_ranks=ranking, concentration=concentration(study, panel, size, items, counts),
        turnover=dict(gains=gains, losses=losses, changed=gains + losses, decisions=size * 5679,
                      changed_pct=100 * (gains + losses) / (size * 5679), net=gains - losses,
                      single_gains=single, single_losses=losses, single_neither=100 * size - single - losses,
                      multiple_gains=gains - single, fallback_gains=sum(fallback.values()),
                      lower_without_fallback=len(lower), losses_without_fallback_hits=lower))
    if panel == "original":
        result["sensitivity"] = sensitivity(study, target, flips, fallback)
        for key in ("family", "broad"):
            families = group(read(study, "model_families"), key)
            check({r["model"] for g in families.values() for r in g} == models.keys(), key)
            weighted = [mean(mean(shifts[r["model"]][i] for r in g) for g in families.values())
                        for i in (0, 1)]
            result[key] = dict(groups=len(families), filter_pp=weighted[0], target_pp=weighted[1])
    return result


def qwen(study, items):
    grades = index(read(study, "qwen14_grades"), "uid")
    check(items.keys() == grades.keys(), "Qwen coverage")
    paired = [grades[u] for u, r in items.items()
              if r["normalized_input_mismatch"] == r["rewritten_options"] == "0"]
    fields = ("light_original", "light_revised", "scope_original", "scope_revised")
    check(len(paired) == 5669 and all(r[k] in ("0", "1") for r in paired for k in fields),
          "Matched Qwen binary grades")
    a, b, c, d = (total(paired, k) for k in fields)
    gains = sum(r["light_original"] < r["scope_revised"] for r in paired)
    losses = sum(r["light_original"] > r["scope_revised"] for r in paired)
    check(gains - losses == d - a, "Qwen diagonal")
    return dict(items=len(paired), inputs_then_targets=[c - a, d - c], targets_then_inputs=[b - a, d - b],
                interaction=(d - c) - (b - a), diagonal_gains=gains, diagonal_losses=losses,
                diagonal_changed=gains + losses, diagonal_net=d - a)


def external(study):
    hle = index(read(study, "hle"), "system")
    graders = json.loads((study / "hle_graders.json").read_bytes())["by_configuration"]
    check(hle.keys() == graders.keys() and len(hle) == 42, "HLE configurations")
    check(all((r["all_n"], r["gold_n"], r["key_n"]) == ("2158", "575", "89")
              for r in hle.values()), "HLE denominators")
    out = {"hle_gold": spread([100 * (int(r["gold_yes"]) / 575 - int(r["all_yes"]) / 2158)
                               for r in hle.values()])}
    out["hle_judge_letter"] = spread([100 * (int(r["key_revised_yes"]) - int(r["key_original_yes"]))
                                      / 2158 for r in hle.values()])
    for name in ("evalchemy", "alphadiana"):
        out["hle_" + name] = spread([100 * (r[name][1] - r[name][0]) / 2158 for r in graders.values()])
    configs = group(read(study, "locomo"), "config")
    del configs["caura0"]  # Alternative judge for the same Caura responses.
    check(len(configs) == 10 and "caura1" in configs, "LoCoMo panel")
    effects = []
    for name, rows in configs.items():
        n, hits, dropped, lost = (total(rows, k) for k in ("n", "correct", "drop_n", "drop_correct"))
        check(len(index(rows, "conversation")) == 10 and (n, dropped) == (1540, 99), name)
        effects.append(100 * ((hits - lost) / (n - dropped) - hits / n))
    out["locomo"] = spread(effects)
    return out


def report(study):
    items = index(read(study, "redux_alignment"), "uid")
    check(len(items) == 5700 and all(len(g) == 100 for g in group(items.values(), "subject").values()),
          "Redux subjects")
    multiple = [r for r in items.values() if r["policy_group"] == "multiple"]
    check(all((r["policy_group"] == "rewrite") == (r["rewritten_options"] == "1")
              and (r["policy_group"] == "ok") == (r["lm_eval_included"] == "1")
              for r in items.values()), "Redux eligibility")
    mismatch = [r for r in items.values() if r["normalized_input_mismatch"] == "1"]
    check(len(mismatch) == 10 and all(r["lighteval_mask"] == r["evalscope_mask"]
                                      for r in mismatch), "Mismatched item masks")
    fallback = [r for r in items.values() if r["empty_target_fallback"] == "1"]
    check(len(fallback) == 4 and all(r in multiple and r["evalscope_mask"] == "1111"
                                    and r["normalized_input_mismatch"] == "0" for r in fallback),
          "Fallback and mismatch sets must be disjoint")
    return dict(accepted_set_sizes=Counter(r["evalscope_mask"].count("1") for r in multiple),
                original=panel_checks(study, "original", 69, items),
                extension=panel_checks(study, "extension", 100, items),
                qwen_hits=qwen(study, items), configuration_effects_pp=external(study))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path, nargs="?", default=STUDY)
    print(json.dumps(report(parser.parse_args().study), indent=2, allow_nan=False))
