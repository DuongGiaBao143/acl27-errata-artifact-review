"""Compare the 100 proposed Redux keys with random replacement letters on fixed choices.

Post hoc. All baselines keep every recorded choice and move only the
letter accepted on the single-replacement items:

uniform   any of the three letters other than the published key, drawn per item;
permuted  the proposed letters reassigned among items that share a published key,
          which keeps the letter distribution of the proposals;
stratified  the proposed letters reassigned only among items that share both a subject
          and a published key. Items alone in their group, or whose group proposes a
          single letter, cannot move.

No baseline says whether a proposed key is correct.
"""
import argparse
from itertools import product
from math import prod
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_predictions import require
from panel import manifest
from rebuild_scores import STUDY, likelihoods, load_alignment, unpack

LEDGER = "null_choice_counts.csv"
LETTERS = ["nA", "nB", "nC", "nD"]
ITEMS, DRAWS, SEED = 5679, 100_000, 20261221
# The two subjects with the most replacement keys, omitted as a sensitivity check.
HEAVY = ("virology", "college_chemistry")


def mean_gain(counts, old, keys, models, items):
    """Mean accuracy change over models, in points, for each row of replacement letters."""
    row = np.arange(len(old))
    return 100 * (counts[row, keys] - counts[row, old]).sum(axis=1) / (models * items)


def expected_uniform(counts, old, models, items):
    """Exact mean of the uniform baseline."""
    published = counts[np.arange(len(old)), old]
    return 100 * ((counts.sum(axis=1) - published) / 3 - published).sum() / (models * items)


def draw_uniform(old, rng, draws):
    return (old + rng.integers(1, 4, size=(draws, len(old)))) % 4


def draw_permuted(old, new, rng, draws):
    return draw_within([np.flatnonzero(old == letter) for letter in range(4)], new, rng, draws)


def draw_within(groups, new, rng, draws):
    """Reassign the proposed letters independently inside each group of item positions."""
    keys = np.tile(new, (draws, 1))
    for group in groups:
        keys[:, group] = rng.permuted(np.tile(new[group], (draws, 1)), axis=1)
    return keys


def strata(subjects, old):
    """Item positions sharing a subject and a published key, in order of first appearance."""
    groups = {}
    for i, key in enumerate(zip(subjects, old)):
        groups.setdefault(key, []).append(i)
    return [np.array(group) for group in groups.values()]


def arrangements(letters):
    """Distinct orderings of a short sequence of letters."""
    if len(letters) == 0:
        return [()]
    return [(first, *rest) for first in sorted(set(letters))
            for rest in arrangements([x for i, x in enumerate(letters) if i != letters.index(first)])]


def subject_excess(counts, old, new, subjects, models, items):
    """Exact mean under within-subject/key permutations, on one common denominator."""
    groups = strata(subjects, old)
    row = np.arange(len(old))
    observed = counts[row, new] - counts[row, old]
    expected = np.empty(len(row), dtype=float)
    movable = np.zeros(len(row), dtype=bool)
    for g in groups:
        # Every original proposal in this group can land on i with probability 1/len(g).
        expected[g] = counts[np.ix_(g, new[g])].mean(axis=1) - counts[g, old[g]]
        movable[g] = len(set(new[g])) > 1
    require(np.array_equal(expected[~movable], observed[~movable]), "fixed-key expectation")

    def contribution(mask):
        scale = 100 / (models * items)
        obs = int(observed[mask].sum())
        exp = float(expected[mask].sum())
        return dict(keys=int(mask.sum()), movable=int(movable[mask].sum()),
                    net=obs, expected_net=exp, observed_pp=obs * scale,
                    expected_pp=exp * scale, excess_pp=(obs - exp) * scale)

    heavy = np.isin(subjects, HEAVY)
    return dict(items=items, all=contribution(np.ones(len(row), dtype=bool)),
                fixed=contribution(~movable), movable=contribution(movable),
                two_subjects=contribution(heavy), others=contribution(~heavy),
                by_subject={s: contribution(subjects == s) for s in sorted(set(subjects))})


def stratified(counts, old, new, subjects, models, items, rng):
    """Shuffle within subject and published key. Enumerate every assignment when few exist."""
    groups = strata(subjects, old)
    movable = [group for group in groups if len(set(new[group])) > 1]
    ways = [arrangements(list(new[group])) if len(group) <= 5 else None for group in movable]
    exact = None not in ways and prod(map(len, ways)) <= DRAWS
    if exact:
        keys = np.tile(new, (prod(map(len, ways)), 1))
        for row, choice in enumerate(product(*ways)):
            for group, letters in zip(movable, choice):
                keys[row, group] = letters
    else:
        keys = draw_within(movable, new, rng, DRAWS)
    values = mean_gain(counts, old, keys, models, items)
    observed = mean_gain(counts, old, new[None], models, items)[0]
    return dict(summarize(values), min_pp=float(values.min()), exact=exact, assignments=len(keys),
                groups=len(groups), alone=sum(len(group) == 1 for group in groups),
                movable_groups=len(movable), movable_items=sum(map(len, movable)),
                at_least_observed=int((values >= observed - 1e-9).sum()))


def single_replacements(frame):
    single = frame[frame.policy_group.eq("single_replacement")].reset_index(drop=True)
    before, after = unpack(single.lighteval_mask), unpack(single.evalscope_mask)
    require(len(single) == 100 and (before.sum(1) == 1).all() and (after.sum(1) == 1).all(),
            "single replacement masks")
    old, new = before.argmax(1), after.argmax(1)
    require((old != new).all(), "replacement equals published key")
    return single, old, new


def rebuild(frame, panels, folders):
    single, _, _ = single_replacements(frame)
    out = []
    for panel, entries in panels.items():
        choices = np.stack([likelihoods(folders[panel]/(e["model"].replace("/", "__")+".parquet"),
                                        e, single.uid).argmax(1) for e in entries])
        counts = {name: (choices == i).sum(0) for i, name in enumerate(LETTERS)}
        out.append(pd.DataFrame(dict(panel=panel, uid=single.uid, models=len(entries), **counts)))
    return pd.concat(out, ignore_index=True)


def summarize(values):
    low, high = np.quantile(values, [0.025, 0.975])
    return dict(mean_pp=float(values.mean()), low_pp=float(low), high_pp=float(high),
                max_pp=float(values.max()))


def baseline(panel, counts, old, new, subjects, models, items):
    """Observed key contrast and the random baselines over the given replaced items."""
    rng = np.random.default_rng(SEED)
    keys = draw_uniform(old, rng, DRAWS)
    observed = float(mean_gain(counts, old, new[None], models, items)[0])
    uniform = summarize(mean_gain(counts, old, keys, models, items))
    uniform["expected_pp"] = float(expected_uniform(counts, old, models, items))
    permuted = summarize(mean_gain(counts, old, draw_permuted(old, new, rng, DRAWS), models, items))
    return dict(panel=panel, models=models, items=items, replaced=len(old), draws=DRAWS,
                observed_pp=observed, uniform=uniform, permuted=permuted,
                stratified=stratified(counts, old, new, subjects, models, items, rng),
                decomposition=subject_excess(counts, old, new, subjects, models, items))


def verify_null(study=STUDY, folders=None):
    frame = load_alignment(study/"redux_alignment.csv")
    single, old, new = single_replacements(frame)
    panels = manifest(study)
    ledger = pd.read_csv(study/LEDGER)
    if folders:
        pd.testing.assert_frame_equal(ledger, rebuild(frame, panels, folders))
    require(frame.policy_group.ne("rewrite").sum() == ITEMS, "common item set")
    grades = pd.read_csv(study/"mechanisms.csv")
    subjects = single.uid.str.split("/").str[0].to_numpy()
    kept = ~np.isin(subjects, HEAVY)
    common = frame.uid[frame.policy_group.ne("rewrite")]
    remaining = int((~common.str.split("/").str[0].isin(HEAVY)).sum())
    out, omitted = [], []
    for panel, entries in panels.items():
        group = ledger[ledger.panel == panel]
        models = len(entries)
        counts = group[LETTERS].to_numpy()
        require(list(group.uid) == list(single.uid) and group.models.eq(models).all()
                and (counts.sum(1) == models).all(), "choice count coverage")
        base = grades[(grades.panel == panel) & (grades.scope == "full")]
        row = np.arange(len(old))
        require(counts[row, new].sum() == base.key_gain.sum()
                and counts[row, old].sum() == base.key_loss.sum(), "counts disagree with mechanisms")
        out.append(baseline(panel, counts, old, new, subjects, models, ITEMS))
        omitted.append(baseline(panel, counts[kept], old[kept], new[kept], subjects[kept],
                                models, remaining))
    return dict(seed=SEED, panels=out, without_two_subjects=omitted)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--original", type=Path)
    cli.add_argument("--extension", type=Path)
    cli.add_argument("--export", action="store_true", help="write the count ledger from the sources")
    args = cli.parse_args()
    if bool(args.original) != bool(args.extension):
        cli.error("supply both source folders or neither")
    folders = dict(original=args.original, extension=args.extension) if args.original else None
    if args.export:
        if not folders:
            cli.error("--export needs both source folders")
        table = rebuild(load_alignment(STUDY/"redux_alignment.csv"), manifest(STUDY), folders)
        table.to_csv(STUDY/LEDGER, index=False, lineterminator="\n")
    report = verify_null(folders=folders)
    for result in report["panels"] + report["without_two_subjects"]:
        print(result)
