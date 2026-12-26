"""Separate grading mechanisms and audit strict target reversals on fixed Redux choices."""
import argparse
import hashlib
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_predictions import require
from panel import manifest
from rebuild_scores import STUDY, likelihoods, load_alignment, tie_grades
from verify_sampled import TABLE, verify_sampled

LEDGERS = {
    "mechanisms.csv": "e0bd58517e556ef62c39b720a74842e5d474b11d795bd4befe9191e90ff4b725",
    "target_order.csv": "8e1fef2602fbace26ef388bf6b449b146133a3fa94d44fe475f98e5192483e58",
}


def selections(frame):
    common = frame.policy_group.ne("rewrite").to_numpy()
    return {"full": common, "omit_virology": common & frame.subject.ne("virology").to_numpy()}


def decompose(frame, names, before, after, panel):
    """The multiple-answer group includes the four prose fallbacks."""
    key = frame.policy_group.eq("single_replacement").to_numpy()
    multi = frame.policy_group.eq("multiple").to_numpy()
    fallback = frame.empty_target_fallback.eq(1).to_numpy()
    require(multi[fallback].all() and frame.evalscope_mask[fallback].eq("1111").all(), "fallback")
    gain, loss = ~before & after, before & ~after
    out = []
    for scope, keep in selections(frame).items():
        if panel == "sampled" and scope != "full":
            continue
        require(not loss[:, keep & ~key].any() and not gain[:, keep & ~(key | multi)].any(),
                "unexpected direction of credit change")
        out.append(pd.DataFrame(dict(
            panel=panel, scope=scope, model=names, n=int(keep.sum()), old=before[:, keep].sum(1),
            key_gain=gain[:, key & keep].sum(1), key_loss=loss[:, key & keep].sum(1),
            multi_gain=gain[:, multi & keep].sum(1), fallback=gain[:, fallback & keep].sum(1))))
    return pd.concat(out, ignore_index=True)


def sampled(frame, study):
    verify_sampled(study)
    grades = pd.read_csv(study/"sampled_grades.csv", dtype=str)
    pairs = grades.pivot(index="model", columns="uid", values="final").loc[list(TABLE), frame.uid]
    old, new = [np.isin(pairs, codes) for codes in (["10", "11"], ["01", "11"])]
    return decompose(frame, list(TABLE), old, new, "sampled")


def rebuild(frame, panels, folders):
    counts, scores = [], []
    common = selections(frame)["full"]
    matched = common & frame.normalized_input_mismatch.eq(0).to_numpy()
    fallback = frame.empty_target_fallback.eq(1).to_numpy()
    for panel, entries in panels.items():
        names = [entry["model"] for entry in entries]
        ll = np.stack([likelihoods(folders[panel]/(e["model"].replace("/", "__")+".parquet"),
                                   e, frame.uid) for e in entries])
        for rule, old, new, units, _ in tie_grades(frame, ll):
            if rule == "first":
                counts.append(decompose(frame, names, old, new, panel))
            if panel != "original":
                break
            cases = [(rule, common, new)]
            if rule == "first":
                cases += [("matched", matched, new),
                          ("no_fallback", common, np.where(fallback, old, new))]
            for case, keep, revised in cases:
                scores.append(pd.DataFrame(dict(
                    rule=case, model=names, n=int(keep.sum()), units=units,
                    old=old[:, keep].sum(1), revised=revised[:, keep].sum(1))))
    return pd.concat(counts, ignore_index=True), pd.concat(scores, ignore_index=True)


def summarize(counts):
    rows = []
    for (panel, scope), group in counts.groupby(["panel", "scope"], sort=False):
        n = int(group.n.iloc[0])
        key, loss, multi = group.key_gain, group.key_loss, group.multi_gain
        for policy, gains, losses in [
            ("keys", key, loss), ("multiple", multi, loss * 0),
            ("combined", key + multi, loss), ("no_fallback", key + multi - group.fallback, loss)
        ]:
            delta = gains - losses
            rows.append(dict(panel=panel, scope=scope, policy=policy, n=n, models=len(group),
                             higher=int((delta > 0).sum()), tied=int((delta == 0).sum()),
                             lower=int((delta < 0).sum()), gains=int(gains.sum()),
                             losses=int(losses.sum()), changed=int((gains + losses).sum()),
                             net=int(delta.sum()), mean_pp=100 * delta.mean() / n,
                             max_abs_pp=100 * delta.abs().max() / n))
    return pd.DataFrame(rows)


def margins(scores):
    """Keep both signed margins for the union of pairs reversing in any condition."""
    rows = []
    for rule, group in scores.groupby("rule", sort=False):
        for a, b in combinations(group.itertuples(index=False), 2):
            x, y = a.old - b.old, a.revised - b.revised
            rows.append(dict(left=a.model, right=b.model, rule=rule, n=a.n, units=a.units,
                             before=x, after=y, reversal=int(x * y < 0)))
    table = pd.DataFrame(rows)
    return table[table.groupby(["left", "right"]).reversal.transform("max").eq(1)]


def verify_mechanisms(study=STUDY, folders=None, export=None):
    frame = load_alignment(study/"redux_alignment.csv")
    panels = manifest(study)
    for name, digest in LEDGERS.items():
        data = (study/name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == digest, f"{name} checksum")
    counts = pd.read_csv(study/"mechanisms.csv")
    scores = pd.read_csv(study/"target_order.csv")
    if folders:
        fresh, order = rebuild(frame, panels, folders)
        pd.testing.assert_frame_equal(counts, fresh)
        pd.testing.assert_frame_equal(scores, order)
    require(len(counts) == 338 and len(scores) == 345, "ledger size")
    for panel, entries in panels.items():
        names = [e["model"] for e in entries]
        subjects = pd.read_csv(study/(panel+"_subject_counts.csv"))
        for scope, keep in selections(frame).items():
            g = counts[(counts.panel == panel) & (counts.scope == scope)]
            require(list(g.model) == names and g.n.eq(keep.sum()).all(), "model or item coverage")
            valid = subjects.subject.isin(frame.subject[keep])
            ref = subjects[valid].groupby("model").sum(numeric_only=True).loc[names]
            require(np.array_equal(g.old, ref.common) and np.array_equal(g.key_loss, ref.losses)
                    and np.array_equal(g.key_gain + g.multi_gain, ref.gains), "subject ledger")
            require(g.fallback.between(0, g.multi_gain).all()
                    and g.fallback.le(frame.empty_target_fallback[keep].sum()).all()
                    and g.key_gain.ge(0).all() and g.key_loss.ge(0).all()
                    and (g.key_gain + g.key_loss).le(frame.policy_group[keep].eq("single_replacement").sum()).all()
                    and g.multi_gain.le(frame.policy_group[keep].eq("multiple").sum()).all(), "mechanism bounds")
    base = counts[(counts.panel == "original") & (counts.scope == "full")]
    native = pd.read_csv(study/"native_model_counts.csv").set_index("model").loc[base.model]
    require(np.array_equal(base[["key_gain", "key_loss", "multi_gain", "fallback"]],
                           native[["key_gains", "key_losses", "multi_gains", "fallback_gains"]]), "native ledger")
    excluded = pd.read_csv(study/"grading_changes.csv").set_index("model").loc[base.model]
    lost = excluded.excluded_ok_hits + excluded.excluded_flagged_hits
    for rule in ("first", "matched", "no_fallback", "last", "uniform"):
        g = scores[scores.rule == rule]
        require(list(g.model) == list(base.model) and g.units.eq(12 if rule == "uniform" else 1).all()
                and g.n.eq(5669 if rule == "matched" else 5679).all(), "order coverage")
        if rule in ("first", "matched", "no_fallback"):
            offset = lost if rule == "matched" else 0
            restored = native.fallback_gains if rule == "no_fallback" else 0
            require(np.array_equal(g.old, native.old_common_hits - offset)
                    and np.array_equal(g.revised, native.native_common_hits - offset - restored), "paired totals")
    pairs = margins(scores)
    ids = {rule: set(zip(g.left, g.right)) for rule, g in pairs[pairs.reversal == 1].groupby("rule")}
    require({k: len(v) for k, v in ids.items()} ==
            dict(first=8, matched=5, no_fallback=6, last=3, uniform=4), "strict reversals")
    overlap = {k: len(v & ids["first"]) for k, v in ids.items()}
    require(overlap == dict(first=8, matched=5, no_fallback=6, last=0, uniform=2), "pair identity")
    summary = summarize(pd.concat([counts, sampled(frame, study)], ignore_index=True))
    if export:
        export.mkdir(parents=True, exist_ok=True)
        if folders:
            fresh.to_csv(export/"mechanisms.csv", index=False, lineterminator="\n")
            order.to_csv(export/"target_order.csv", index=False, lineterminator="\n")
        summary.to_csv(export/"mechanism_summary.csv", index=False, float_format="%.8f", lineterminator="\n")
        pairs.to_csv(export/"pair_margins.csv", index=False, lineterminator="\n")
    return dict(contrasts=summary.to_dict("records"), overlap_with_first=overlap,
                union=len(set.union(*ids.values())), shared=len(set.intersection(*ids.values())))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--original", type=Path)
    cli.add_argument("--extension", type=Path)
    cli.add_argument("--export", type=Path)
    args = cli.parse_args()
    if bool(args.original) != bool(args.extension):
        cli.error("supply both source folders or neither")
    folders = dict(original=args.original, extension=args.extension) if args.original else None
    result = verify_mechanisms(folders=folders, export=args.export)
    print(pd.DataFrame(result.pop("contrasts")).to_string(index=False))
    print(result)
