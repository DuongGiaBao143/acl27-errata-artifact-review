"""Verify the HLE ledgers, filter and key effects, and two-grader counts."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean, median

FIELDS = ("system", "model", "all_n", "all_yes", "gold_n", "gold_yes",
          "key_n", "key_original_yes", "key_revised_yes", "key_unparsed")
VERDICT_FIELDS = ("system", "slot", "saved_yes", "token")
VERDICT_SHA256 = "ce56375da937c55903e941ec2eb8e742a20b9d6ec00e786e022c9e08b5c342f1"
LEDGER_SHA256 = "52de1fcc90f92b7be2eb08fff1a548c11ab72022a9bb1c33d6ebbd0039ccf103"
LOADER_SHA256 = "8a844acf413425fdbce9391547384aba6b1157111be34a533cbf30b5651230d9"
GRADERS_SHA256 = "8e5e8ef59cd7709ab2cb15651c0d3f01807d39d49386c9a3655142d7e4084a13"
LOADER_COUNTS = dict(base=2500, inspect_default=668, inspect_excluded=1832,
                     inspect_filter_off=2500, gbench_no_limit_no_shard=2500)
PRESERVED_COUNTS = dict(question_including_option_order=2500,
                        answer_exact_with_whitespace=2500)


def checked_bytes(path, expected, label):
    # Match the release builder even when Git checks out CRLF on Windows.
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected HLE {label} hash")
    return data


def rank_changes(totals, verdicts, credits):
    """Swap keys on the replaced items with one extraction, keeping verdicts on all other items."""
    before = [total - verdict + old for total, verdict, (old, _) in zip(totals, verdicts, credits)]
    after = [total - verdict + new for total, verdict, (_, new) in zip(totals, verdicts, credits)]
    pairs = list(combinations(range(len(totals)), 2))
    flipped = {(i, j) for i, j in pairs if (before[i] - before[j]) * (after[i] - after[j]) < 0}
    top = [sorted(range(len(totals)), key=values.__getitem__, reverse=True)[:10]
           for values in (before, after)]
    return flipped, dict(
        reversals=[len(flipped), len(pairs)],
        reversal_max_margin=max((abs(before[i] - before[j]) for i, j in flipped), default=0),
        top_ten_order_kept=top[0] == top[1], top_ten_members_kept=set(top[0]) == set(top[1]))


def compare_extractions(totals, verdicts, credits):
    """Repeat the key swap with each extraction and intersect the reversed pairs."""
    flipped, result = {}, {}
    for name, values in credits.items():
        flipped[name], result[name] = rank_changes(totals, verdicts, values)
        result[name]["mean_pp"] = mean(100 * (new - old) / 2158 for old, new in values)
    return dict(result, verdict_hits=sum(verdicts),
                reversed_under_all=len(set.intersection(*flipped.values())),
                reversed_under_any=len(set.union(*flipped.values())))


def compare_rankings(record, systems, totals, letter_credits):
    """Vary which questions each extraction grades. ZenMux verdicts stay on all the others.

    The top level grades only the 89 replaced keys. consistent adds the 394 unchanged keys, so one
    extraction covers every question the two graders share. both_valid keeps those of the 483 where
    Evalchemy and AlphaDiana each extracted an option letter, a set that varies by configuration.
    """
    by_configuration = record["by_configuration"]
    if list(by_configuration) != systems:
        raise ValueError("Unexpected HLE grader configurations")
    rows = list(by_configuration.values())
    methods = ("letters", "evalchemy", "alphadiana")
    replaced = [dict(row, letters=letters) for row, letters in zip(rows, letter_credits)]
    valid = [row["both_valid"] for row in rows]
    if any(row["unchanged"]["n"] != record["unchanged_items"] or old != new
           for row in rows for old, new in (row["unchanged"][name] for name in methods)):
        raise ValueError("Unexpected HLE credit on unchanged keys")

    def swap(*groups):
        """Add up the credits of several question groups for each configuration."""
        verdicts = [sum(part["verdicts"] for part in parts) for parts in zip(*groups)]
        credits = {name: [tuple(map(sum, zip(*(part[name] for part in parts)))) for parts in zip(*groups)]
                   for name in methods}
        return compare_extractions(totals, verdicts, credits)

    shares = [sum(part["n"] for part in row.values())
              / (record["replaced_items"] + record["unchanged_items"]) for row in valid]
    return dict(swap(replaced), consistent=swap(replaced, [row["unchanged"] for row in rows]),
                both_valid=dict(swap(*([row[name] for row in valid] for name in ("replaced", "unchanged"))),
                                responses={name: sum(row[name]["n"] for row in valid)
                                           for name in ("replaced", "unchanged")},
                                share_range=[min(shares), max(shares)]))


def extraction_coverage(record):
    """Separate the net gains on jointly readable responses from the exclusive sets."""
    n = record["replaced_items"]
    methods = ("evalchemy", "alphadiana")
    by_system = record["by_configuration"]

    def summarize(rows):
        rows = list(rows)
        common = [r["both_valid"]["replaced"] for r in rows]
        both = sum(r["n"] for r in common)
        total = len(rows) * n
        counts = {"n": total, "both": both}
        for method in methods:
            valid = sum(r["valid_replaced"][method] for r in rows)
            old, new = map(sum, zip(*(r[method] for r in rows)))
            old_both, new_both = map(sum, zip(*(r[method] for r in common)))
            if not (0 <= both <= valid <= total and 0 <= old_both <= old and 0 <= new_both <= new
                    and old_both + new_both <= both and old + new - old_both - new_both <= valid - both):
                raise ValueError("Inconsistent HLE extraction counts")
            counts[method] = dict(valid=valid, coverage_pct=100 * valid / total,
                                  net_hits=new - old, shared_net=new_both - old_both,
                                  exclusive_net=(new - old) - (new_both - old_both),
                                  conditional_net_pct=100 * (new - old) / valid if valid else None)
        counts["neither"] = total + both - sum(counts[k]["valid"] for k in methods)
        if counts["neither"] < 0:
            raise ValueError("Inconsistent HLE extraction overlap")
        return counts

    return dict(pooled=summarize(by_system.values()),
                by_configuration={s: summarize([row]) for s, row in by_system.items()})


def verify_graders(study_dir, original_hits, revised_hits):
    record = json.loads(checked_bytes(study_dir / "hle_graders.json", GRADERS_SHA256, "graders"))
    replaced = record["replaced_items"] * record["configs"]
    outcomes = ("evalchemy_only", "alphadiana_only", "both", "neither")
    letters = record["shared_letters"]
    if (any(sum(record[mode][k] for k in outcomes) != replaced
            for mode in ("shared_letters", "raw_responses"))
            or record["replaced_items"] + record["unchanged_items"]
            + record["other_key_changes"] != record["shared_questions"]
            or (letters["evalchemy_only"], letters["alphadiana_only"])
            != (original_hits, revised_hits)):
        raise ValueError("Unexpected HLE grader counts")
    return dict(record, replaced_grades=replaced,
                unchanged_grades=record["unchanged_items"] * record["configs"],
                shared_letter_disagreements=letters["evalchemy_only"] + letters["alphadiana_only"])


def compare_verdicts(records, panels, saved_counts):
    """Pair each historical verdict with both replays, retaining unparsed responses."""
    cells = Counter()
    seen = set()
    for row in records:
        system, slot = row["system"], int(row["slot"])
        category, saved = row["token"], row["saved_yes"]
        if (system not in panels or not 0 <= slot < panels[system][0]
                or (system, slot) in seen or saved not in ("0", "1")
                or category not in ("original", "revised", "other", "unparsed")):
            raise ValueError("Unexpected HLE verdict record")
        seen.add((system, slot))
        cells[system, category, int(saved)] += 1

    total = Counter()
    for system, (n, original, revised, unparsed) in panels.items():
        counts = {k: [cells[system, k, b] for b in (0, 1)]
                  for k in ("original", "revised", "other", "unparsed")}
        if (sum(map(sum, counts.values())) != n
                or sum(x[1] for x in counts.values()) != saved_counts[system]["verdicts"]
                or [sum(counts[k]) for k in ("original", "revised", "unparsed")]
                != [original, revised, unparsed]):
            raise ValueError("HLE paired counts differ from archived margins")
        for k, pair in counts.items():
            for b, count in enumerate(pair):
                total[k, b] += count
    # Changes are relative to the archived binary verdict, never a new judge call.
    saved_yes = sum(v for (_, bit), v in total.items() if bit)
    def contrast(k):
        gains, losses = total[k, 0], saved_yes - total[k, 1]
        return dict(gains=gains, losses=losses, same=len(seen) - gains - losses,
                    mean_pp=100 * (gains - losses) / (len(panels) * 2158))
    return dict(pairs=len(seen), saved_yes=saved_yes, original=contrast("original"),
                revised=contrast("revised"), saved_yes_unparsed=total["unparsed", 1],
                saved_yes_other=total["other", 1])


def verify_hle(study_dir):
    try:
        text = checked_bytes(study_dir / "hle.csv", LEDGER_SHA256, "ledger")
        loader = json.loads(checked_bytes(study_dir / "hle_loader.json", LOADER_SHA256, "loader"))
        counts = {name: loader[name] for name in LOADER_COUNTS}
        preserved = {name: loader["preserved_counts"][name] for name in PRESERVED_COUNTS}
        if loader["status"] != "PASS" or counts != LOADER_COUNTS or preserved != PRESERVED_COUNTS:
            raise ValueError("Unexpected HLE loader counts")
    except (OSError, ValueError, KeyError, TypeError) as error:
        if str(error).startswith("Unexpected HLE "):
            raise
        raise ValueError("Unexpected HLE input") from error

    systems, scores, by_model, key_scores = [], [], defaultdict(list), []
    records = csv.DictReader(text.decode("utf-8").splitlines())
    if tuple(records.fieldnames or ()) != FIELDS:
        raise ValueError("Unexpected HLE ledger columns")
    for row in records:
        n, all_yes, gold_n, gold_yes, key_n, original, revised, unparsed = (
            int(row[k]) for k in FIELDS[2:]
        )
        if (row["system"] in systems or (n, gold_n) != (2158, 575)
                or not (0 <= gold_yes <= min(all_yes, gold_n)
                        and all_yes - gold_yes <= n - gold_n)
                or key_n != 89 or min(original, revised, unparsed) < 0
                or original + revised + unparsed > key_n):
            raise ValueError("Unexpected HLE configuration counts")
        systems.append(row["system"])
        scores.append((n, all_yes, gold_n, gold_yes))
        key_scores.append((key_n, original, revised, unparsed))
        by_model[row["model"]].append(100 * (gold_yes / gold_n - all_yes / n))
    if len(systems) != 42 or len(by_model) != 24:
        raise ValueError("Unexpected HLE panel size")

    shifts = [shift for group in by_model.values() for shift in group]
    pairs = list(combinations(scores, 2))
    reversals = sum(
        (a[1] * b[0] - b[1] * a[0]) * (a[3] * b[2] - b[3] * a[2]) < 0
        for a, b in pairs
    )
    key_shifts = [100 * (revised - original) / n
                  for (n, _, _, _), (_, original, revised, _) in zip(scores, key_scores)]
    key_pairs, original_hits, revised_hits, unparsed = map(sum, zip(*key_scores))
    graders = verify_graders(study_dir, original_hits, revised_hits)
    paired = checked_bytes(study_dir / "hle_verdicts.csv", VERDICT_SHA256, "verdicts")
    records = csv.DictReader(paired.decode("utf-8").splitlines())
    if tuple(records.fieldnames or ()) != VERDICT_FIELDS:
        raise ValueError("Unexpected HLE verdict columns")
    history = compare_verdicts(records, dict(zip(systems, key_scores)), graders["by_configuration"])
    rankings = compare_rankings(graders, systems, [hits for _, hits, _, _ in scores],
                                [(original, revised) for _, original, revised, _ in key_scores])
    return dict(loader={**counts, "preserved_counts": preserved},
                configs=len(systems), models=len(by_model),
                all_pct=mean(100 * hits / n for n, hits, _, _ in scores),
                gold_pct=mean(100 * hits / n for _, _, n, hits in scores),
                mean_pp=mean(shifts), median_pp=median(shifts),
                range_pp=[min(shifts), max(shifts)],
                up=sum(s > 0 for s in shifts), down=sum(s < 0 for s in shifts),
                equal_model_pp=mean(map(mean, by_model.values())),
                reversals=[reversals, len(pairs)],
                keys=dict(items=key_scores[0][0], pairs=key_pairs, unparsed=unparsed,
                          original_hits=original_hits, revised_hits=revised_hits,
                          net_hits=revised_hits - original_hits,
                          mean_pp=mean(key_shifts),
                          range_pp=[min(key_shifts), max(key_shifts)],
                          rankings=rankings, against_saved=history,
                          extraction_coverage=extraction_coverage(graders)),
                graders=graders)
