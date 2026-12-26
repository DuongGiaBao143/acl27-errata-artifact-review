#!/usr/bin/env python
"""Verify the paper's headline audit tables and counts offline from the anonymized study/ ledgers.

Checks census denominators, native grading decisions, rank swaps, and patch counts from the study ledgers.
Use --include-model-votes to also report historical vote counts and the associated full-MMLU and virology analyses.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from rebuild_pro import verify_pro
from gsm8k import verify_gsm8k
from verify_hle import verify_hle
from verify_locomo import verify_locomo
from verify_external_keys import verify_external_keys
from verify_qwen14 import verify_qwen14
from verify_sampled import verify_sampled
from verify_full_evalscope import verify_full_evalscope
from verify_mmmu import verify_mmmu
from verify_mbpp import verify_mbpp
from verify_mbpp_extra import verify_mbpp_extra
from verify_plus import verify_plus
from public_redux import verify_public
from public_lighteval import verify_lighteval
from verify_fields import verify_fields
from check_versions import verify_weights
from verify_outcomes import redux_states, verify_outcomes
from verify_subjects import verify_subjects
from panel import verify_panel
from mechanisms import verify_mechanisms
from null_keys import verify_null
from verify_tasks import verify_tasks
from verify_baselines import verify_baselines
from verify_grading import verify_grading
from verify_redux import (
    REPLACEMENT_KEYS_SHA256,
    linkage_sensitivity,
    replacement_key_digest,
    verify_consumers,
    verify_model_sources,
    verify_native,
    verify_parent_scope,
    verify_replay_inputs,
)

HERE = Path(__file__).resolve().parent
DEFAULT_STUDY = HERE.parent / "study"
CODE = HERE.parent / "code"
sys.path.insert(0, str(CODE if CODE.is_dir() else HERE.parents[1] / "artifact" / "code"))
from evalscope_runtime import check_census


MMLU_RELEASE = "2024-08-17"  # first data upload of MMLU-Redux; releases.csv lists the other families
EDITS = ["correct", "wrong_question", "wrong_option", "unresolved"]


def count_swaps(a, b) -> int:
    swaps = 0
    n = len(a)
    for i in range(n):
        for j in range(i + 1, n):
            if (a[i] - a[j]) * (b[i] - b[j]) < 0:
                swaps += 1
    return swaps


def check_timing(study_dir, post):
    """Recompute the version-date sensitivity from the masked, copy-level ledger."""
    t = pd.read_csv(study_dir / "timing.csv")
    releases = pd.read_csv(study_dir / "releases.csv")
    keys = ["family", "copy", "carries"]
    group = post.loc[post.post_opportunity_group == "downloadable_release", keys]
    joined = t.merge(group, on=keys, how="inner", validate="one_to_one")
    refs = releases[["family", "version", "released_utc"]].rename(columns={"released_utc": "release"})
    joined = joined.merge(refs, validate="many_to_one")
    if not len(t) == len(joined) == len(group) == 14:
        raise ValueError("Timing ledger does not cover the released-dataset subgroup")
    unknown = joined.timing.eq("unknown")
    if not joined.loc[unknown, "note"].str.contains("Inherited history", na=False).all():
        raise ValueError("Missing reason for unknown publication date")
    ref = pd.to_datetime(joined.release)
    for col, lag in [("earliest_current_blob_utc", "days_min"), ("latest_current_blob_utc", "days_max")]:
        delta = (pd.to_datetime(joined[col]) - ref).dt.days.mask(unknown)
        if not (delta.eq(joined[lag]) | (delta.isna() & joined[lag].isna())).all():
            raise ValueError(f"Incorrect {lag}")
    after = joined.loc[joined.days_min > 0]
    if not (joined.days_min.gt(0).equals(joined.timing.eq("after"))
            and joined.days_max.lt(0).equals(joined.timing.eq("before"))):
        raise ValueError("Incorrect timing classification")
    return {"paths": int(joined.file_count.sum()), "before": int((joined.days_max < 0).sum()),
            "unknown": int(unknown.sum()), "after": [int(after.carries.sum()), len(after)],
            "days": [int(after.days_min.min()), int(after.days_max.max())]}


def check_opportunity(study_dir, post):
    """Recompute partial uptake and the opportunity rows that the shipped dates determine."""
    table = pd.read_csv(study_dir / "opportunity_ladder.csv").set_index("opportunity_definition")
    releases = pd.read_csv(study_dir / "releases.csv")
    timing = pd.read_csv(study_dir / "timing.csv")
    released = dict(zip(releases.family, releases.released_utc)) | {"mmlu": MMLU_RELEASE}
    later = timing.loc[timing.timing == "after", ["family", "copy"]]
    rows = {
        "Census Post: repository newer than the family reference date": post,
        "Repository newer than the specific correction release": post[post.created > post.family.map(released)],
        "Same, corrected dataset downloadable": post.merge(later, on=["family", "copy"], validate="one_to_one"),
        "Corrected dataset downloadable at the census, any file date":
            post[post.post_opportunity_group == "downloadable_release"],
    }
    for name, d in rows.items():
        rest = d[d.carries != True]
        want = [len(d), len(d) - len(rest), int((d.carry_rate == 0).sum()), round(100 * rest.carry_rate.max(), 4)]
        if table.loc[name, ["n", "carriers", "zero", "largest_noncarrier_pct"]].tolist() != want:
            raise ValueError(f"Opportunity row differs from the census: {name}")
    # These two rows need file dates of the 33 copies without a released dataset, so they are read back.
    stored = ["Every audited file demonstrably newer than the specific release", "Same, evaluation-format copies only"]
    if set(table.index) != {*rows, *stored}:
        raise ValueError("Unexpected opportunity rows")
    partial = post[(post.carry_rate > 0) & (post.carries != True)].carry_rate * 100
    carrying = post[post.carries == True].carry_rate * 100
    return {
        "zero": int((post.carry_rate == 0).sum()),
        "partial": len(partial),
        "partial_range_pct": [round(partial.min(), 2), round(partial.max(), 2)],
        "carrying_pct": [round(x, 2) for x in carrying],
        "repository_newer": table.loc["Repository newer than the specific correction release", ["carriers", "n"]].tolist(),
        "dataset_downloadable_files_newer": table.loc["Same, corrected dataset downloadable", ["carriers", "n"]].tolist(),
        "stored_files_newer": table.loc[stored[0], ["carriers", "n"]].tolist(),
        "stored_evaluation_format": table.loc[stored[1], ["carriers", "n"]].tolist(),
    }


def check_triage(study_dir, baselines):
    """Reconcile the triage table and tie its ID and V1 rows to the baseline ledger."""
    t = pd.read_csv(study_dir / "triage_summary.csv")
    key = ["cohort", "request_policy", "method"]
    counts = ["requests", "auto", "review", "skip", *EDITS]
    if len(t) != 168 or t.duplicated([*key, "copy"]).any():
        raise ValueError("Incomplete or duplicated triage rows")
    if not (t.requests.eq(t[["auto", "review", "skip"]].sum(axis=1)).all() and t.auto.eq(t[EDITS].sum(axis=1)).all()):
        raise ValueError("Triage counts do not reconcile")
    total = t[t["copy"] == "ALL"].set_index(key)[counts].sort_index()
    split = t[t["copy"] != "ALL"].groupby(key)[counts].sum()
    if not total.loc[split.index].equals(split):
        raise ValueError("Triage copy subtotals differ")
    cohorts = {"natural_7": "original", "shuffled_20pct_removed_ids_kept": "subset",
               "subset_options_permuted_ids_kept": "permuted"}
    for cohort, group in cohorts.items():
        for policy in ("primary", "full"):
            for method, baseline in [("id_position", "id/fixed"), ("v1_0.65", "v1/frozen")]:
                want = baselines[group][policy][baseline]
                if total.loc[(cohort, policy, method), EDITS].to_dict() != {k: want[k] for k in EDITS}:
                    raise ValueError(f"Triage row differs from the baseline ledger: {cohort}/{policy}/{method}")
    wrong = total.wrong_question + total.wrong_option
    changed = ~total.index.get_level_values("cohort").isin(["natural_7", "zh_ko_natural"])
    gate = total.index.get_level_values("method") == "consensus"
    seven = total.loc["natural_7"]
    return {
        "auto_review_skip": {p: seven.loc[(p, "consensus"), ["auto", "review", "skip"]].tolist()
                             for p in ("primary", "full")},
        "auto_wrong": int(wrong.loc[("natural_7", "primary", "consensus")]),
        "changed_copies_auto_wrong": int(wrong[changed & gate].sum()),
        "stale_rows_id_or_position_wrong": int(wrong.loc[("stale_row_numbers_shuffle", "primary", "id_position")]),
    }


def check_actions(study_dir, demos):
    """Reconcile the per-action table with its totals and with the demonstration ledger."""
    a = pd.read_csv(study_dir / "action_breakdown.csv")
    counts = [c for c in a.columns if c not in ("scope", "family", "action", "demo", "share_of_v1_edits_pct")]
    family, totals = a[a.scope == "family"], a[a.scope == "total"]
    if len(family) != 12 or len(totals) != 7:
        raise ValueError("Incomplete action rows")
    for r in totals.to_dict("records"):
        d = family if r["family"] == "all" else family[family.family != "HellaSwag"]
        d = d if r["action"] == "all" else d[d.action == r["action"]]
        if d[counts].sum().to_dict() != {c: r[c] for c in counts}:
            raise ValueError(f"Action total differs: {r['family']}/{r['action']}")
    if not (a.v1_edits.eq(a.v1_agree + a.v1_disagree).all()
            and a.gated_edits.eq(a.gated_auto + a.gated_review_written).all()
            and (a.v1_edits + a.v1_skipped).eq(a.gated_edits + a.gated_blocked).all()):
        raise ValueError("Action counts do not reconcile")
    by_demo = family.groupby("demo")[["v1_edits", "v1_agree"]].sum()
    ledger = demos.set_index("demo")[["edits", "correct"]]
    if set(by_demo.index) != set(ledger.index) or not (by_demo.to_numpy() == ledger.loc[by_demo.index].to_numpy()).all():
        raise ValueError("Action table differs from the demonstration ledger")
    total = totals.set_index(["family", "action"])
    return {
        "by_action": {x: total.loc[("all", x), ["v1_agree", "v1_edits"]].tolist()
                      for x in ("drop", "relabel", "tests", "answers", "question", "all")},
        "without_hellaswag": total.loc[("all except HellaSwag", "all"), ["v1_agree", "v1_edits"]].tolist(),
        "with_triage": {x: int(total.loc[("all", "all"), f"gated_{x}"]) for x in ("auto", "review_written", "blocked")},
    }


def verify_model_votes(study_dir: Path, rescore: dict) -> dict:
    """Report the archived model-vote analyses on explicit request."""
    votes = pd.read_csv(study_dir / "adjudication_votes.csv", keep_default_na=False)
    adjudication = {
        "n_proposed_relabels": len(votes),
        "joint_consensus": int((votes.haiku.eq("corrected") & votes.codex.eq("corrected")).sum()),
        "upheld_after_tiebreak": int(votes.final.eq("corrected").sum()),
        "both_rejected": int((votes.haiku.eq("original") & votes.codex.eq("original")).sum()),
    }
    keys = votes[["uid", "published", "corrected"]].itertuples(index=False, name=None)
    if (replacement_key_digest(keys) != REPLACEMENT_KEYS_SHA256 or adjudication != {
            "n_proposed_relabels": 100, "joint_consensus": 68,
            "upheld_after_tiebreak": 79, "both_rejected": 12}):
        raise ValueError("Historical model-vote roster or counts disagree")

    historical = json.loads((study_dir / "model_vote_summary.json").read_text(encoding="utf-8"))
    full_mmlu = {
        "arithmetic_ceiling_pp": 100.0 * adjudication["joint_consensus"] / float(rescore["mmlu_total_items"]),
        "relabel_max_pp": float(historical["full_mmlu_consensus"]["relabel_max_pp"]),
        "clean_max_pp": float(historical["full_mmlu_consensus"]["clean_max_pp"]),
    }
    v = historical["virology"]
    virology = {
        "n_items": int(v["n_items"]),
        "n_relabel": int(v["n_relabel"]),
        "n_drop": int(v["n_drop"]),
        "n_retained": int(v["n_retained"]),
        "relabel_gain_pp": round(float(v["mean_gain_points"]["relabel_minus_orig"]), 1),
        "drop_gain_pp": round(float(v["mean_gain_points"]["clean_minus_relabel"]), 1),
        "total_gain_pp": round(float(v["mean_gain_points"]["clean_minus_orig"]), 1),
    }
    return {"adjudication": adjudication, "full_mmlu": full_mmlu, "virology": virology}


def verify(study_dir: Path, *, include_model_votes: bool = False) -> dict:
    copies = pd.read_csv(study_dir / "census_copies.csv")
    scores = pd.read_csv(study_dir / "runtime_model_scores.csv")
    rescore = json.loads((study_dir / "rescoring_summary.json").read_text(encoding="utf-8"))
    held = pd.read_csv(study_dir / "heldout_summary.csv")
    demos = pd.read_csv(study_dir / "demo_summary.csv")
    paired = pd.read_csv(study_dir / "paired_results.csv")

    check_census(copies, rescore["evalscope_relabels_applied"])
    # Copy inventory and task counts
    is_ref = copies["edge"].isin(["original", "correction", "correction (annotation layer)"])
    is_task = copies["edge"].str.startswith("harness task", na=False)
    copy_rows = copies[~is_ref & ~is_task]
    elig = copy_rows[copy_rows["rule_ok"] == True]
    app = elig[elig["applicable"] == True]
    built = app[app["edge"] == "built on correction"]
    other = app[app["edge"] != "built on correction"]
    post = other[other["post_release"] == True]
    post_err = post[post["kind"] == "error fix"]
    post_succ = post[post["kind"] != "error fix"]

    def pair(df):
        return [int((df["carries"] == True).sum()), int(len(df))]

    post_split = {
        "annotation_only": pair(post[post["post_opportunity_group"] == "annotation_only"]),
        "training_format": pair(post[post["post_opportunity_group"] == "training_format"]),
        "released_dataset": pair(post[post["post_opportunity_group"] == "downloadable_release"]),
    }
    def_tasks = copies[copies["edge"] == "harness task (default)"]
    corr_tasks = copies[copies["edge"] == "harness task (correction)"]

    census = {
        "redux_states": redux_states(study_dir),
        "observed_outcomes": verify_outcomes(study_dir, app[app.post_release.eq(True)]),
        "post_including_built": pair(app[app["post_release"] == True]),
        "evalscope_relabels_applied": rescore["evalscope_relabels_applied"],
        "redux": verify_consumers(copies),
        "parent_scope": verify_parent_scope(study_dir, copies, app[app.post_release.eq(True)]),
        "linkage_sensitivity": linkage_sensitivity(app[app.post_release.eq(True)]),
        "total_inventory_rows": int(len(copies)),
        "eligible_copies": int(len(elig)),
        "applicable_copies": int(len(app)),
        "built_copies": pair(built),
        "other_copies": pair(other),
        "post_copies": pair(post),
        "post_error_fixes": pair(post_err),
        "post_successors": pair(post_succ),
        "post_opportunity_split": post_split,
        "payload_timing": check_timing(study_dir, post),
        "default_tasks": pair(def_tasks),
        "correction_tasks": pair(corr_tasks),
    }

    # Harness grading policies — recomputed from per-model scores
    row_max = scores[["old", "es", "lm"]].max(axis=1)
    row_min = scores[["old", "es", "lm"]].min(axis=1)
    max_spread_pp = float(((row_max - row_min) * 100.0).max())
    common_diff_pp = (scores["es_common"] - scores["old_common"]).abs() * 100.0
    common_swaps = count_swaps(scores["old_common"].tolist(), scores["es_common"].tolist())
    harness_policies = {
        "n_models": int(len(scores)),
        "runtime_constant_a_hits": {
            "lighteval": int(rescore["runtime_constant_a_hits"]["lighteval"]),
            "evalscope": int(rescore["runtime_constant_a_hits"]["evalscope"]),
            "n_items": int(rescore["redux_runtime_items"]),
        },
        "max_spread_pp": max_spread_pp,
        "common_items_n": int(rescore["redux_common_items"]),
        "common_mean_diff_pp": float(common_diff_pp.mean()),
        "common_max_diff_pp": float(common_diff_pp.max()),
        "common_swaps": int(common_swaps),
        # The old/es columns score archived letters by position on all 5,700 items,
        # including the 21 rewrites. lm is the 5,330-item English subset.
        "reused_letter_swaps": {
            "old_vs_es": count_swaps(scores["old"].tolist(), scores["es"].tolist()),
            "es_vs_lm": count_swaps(scores["es"].tolist(), scores["lm"].tolist()),
        },
    }

    # Held-out translated patches & 7-family demos
    # Six Global-MMLU held-out languages + distinct MMMLU HI-IN copy = 7 distinct copies
    h_sub = held[
        (held["threshold"] == 0.65)
        & (held["policy"] == "primary")
        & ((held["dataset"] == "CohereForAI/Global-MMLU") | ((held["dataset"] == "openai/MMMLU") & (held["config"] == "HI-IN")))
    ]
    h_correct = int(h_sub["correct"].sum())
    h_incorrect = int(h_sub["incorrect"].sum())
    h_resolved = h_correct + h_incorrect
    yo_skip = int(h_sub[h_sub["config"] == "yo"]["skipped"].iloc[0])
    heldout_patches = {
        "distinct_copies": int(len(h_sub)),
        "edits": int(h_sub["edits"].sum()),
        "correct": h_correct,
        "incorrect": h_incorrect,
        "unresolved": int(h_sub["unresolved"].sum()),
        "skipped": int(h_sub["skipped"].sum()),
        "yoruba_skipped": yo_skip,
        "resolved_precision_pct": round(100.0 * h_correct / h_resolved, 2),
    }

    primary_demos = demos[~demos["demo"].str.contains("--upheld-after-tiebreak", na=False)]
    tqa_row = primary_demos[primary_demos["demo"].str.startswith("TruthfulQA")].iloc[0]
    seven_family_demos = {
        "edits": int(primary_demos["edits"].sum()),
        "correct": int(primary_demos["correct"].sum()),
        "hellaswag_edits": int(primary_demos[primary_demos["demo"] == "HellaSwag"]["edits"].iloc[0]),
        "truthfulqa": [int(tqa_row["correct"]), int(tqa_row["edits"])],
    }

    zh_p = paired[(paired["dataset"] == "CohereForAI/Global-MMLU") & (paired["config"] == "zh")
                  & (paired["threshold"] == 0.62) & (paired["policy"] == "primary") & (paired["fix"] == "all")].iloc[0]
    paired_zh = {
        "id_only_wrong_question_edits": int(zh_p["id_only_wrong_question_edit"]),
        "lint_wrong_question_edits": int(zh_p["lint_wrong_question_edit"]),
        "lint_correct": int(zh_p["lint_correct"]),
        "eligible": int(zh_p["eligible"]),
    }

    baselines = verify_baselines(study_dir)
    out = {
        "census": census,
        "harness_policies": harness_policies,
        "paired_chinese_primary": paired_zh,
        "heldout_patches": heldout_patches,
        "translated_baselines": baselines,
        "seven_family_demos": seven_family_demos,
        "record_opportunity": check_opportunity(study_dir, post),
        "patch_triage": check_triage(study_dir, baselines),
        "patch_actions": check_actions(study_dir, primary_demos),
        "grading_changes": verify_grading(study_dir, scores),
        "native": verify_native(study_dir, scores),
        "mmlu_pro": verify_pro(study_dir),
        "public_redux": verify_public(study_dir),
        "full_evalscope": verify_full_evalscope(study_dir),
        "mmmu": verify_mmmu(study_dir),
        "mbpp": verify_mbpp(study_dir),
        "mbpp_extra": verify_mbpp_extra(study_dir),
        "plus_pairs": verify_plus(study_dir),
        "public_lighteval": verify_lighteval(study_dir),
        "field_interventions": verify_fields(study_dir),
        "hle": verify_hle(study_dir),
        "locomo": verify_locomo(study_dir),
        "gsm8k": verify_gsm8k(study_dir),
        "external_keys": verify_external_keys(study_dir),
        "qwen14": verify_qwen14(study_dir),
        "sampled": verify_sampled(study_dir),
        "version_weights": verify_weights(study_dir),
        "panel_sensitivity": verify_panel(study_dir),
        "subject_concentration": verify_subjects(study_dir),
        "target_mechanisms": verify_mechanisms(study_dir),
        "null_keys": verify_null(study_dir),
        "task_pairs": verify_tasks(study_dir),
        "redux_replay": verify_replay_inputs(study_dir),
        "model_sources": verify_model_sources(study_dir),
    }

    # Invariant assertions matching paper macros
    checks = [
        (census["post_including_built"] == [3, 52], "post including built"),
        (census["payload_timing"] == {"paths": 97, "before": 1, "unknown": 1,
                                     "after": [0, 12], "days": [10, 691]}, "payload timing"),
        (census["eligible_copies"] == 129, f"eligible_copies={census['eligible_copies']}"),
        (census["other_copies"] == [1, 120], f"other_copies={census['other_copies']}"),
        (census["post_copies"] == [1, 47], f"post_copies={census['post_copies']}"),
        (census["default_tasks"] == [0, 34], f"default_tasks={census['default_tasks']}"),
        (round(harness_policies["max_spread_pp"], 2) == 2.13, f"spread={harness_policies['max_spread_pp']}"),
        (round(harness_policies["common_max_diff_pp"], 2) == 1.09, f"common_max={harness_policies['common_max_diff_pp']}"),
        (heldout_patches["resolved_precision_pct"] == 99.86, f"heldout={heldout_patches['resolved_precision_pct']}"),
        (seven_family_demos["correct"] == 9111 and seven_family_demos["edits"] == 9112, f"demos={seven_family_demos}"),
        (out["record_opportunity"] == {
            "zero": 42, "partial": 4, "partial_range_pct": [1.0, 3.29], "carrying_pct": [93.03],
            "repository_newer": [1, 46], "dataset_downloadable_files_newer": [0, 12],
            "stored_files_newer": [1, 44], "stored_evaluation_format": [1, 38]},
         f"opportunity={out['record_opportunity']}"),
        (out["patch_triage"] == {
            "auto_review_skip": {"primary": [2151, 235, 1], "full": [2348, 262, 1]}, "auto_wrong": 3,
            "changed_copies_auto_wrong": 0, "stale_rows_id_or_position_wrong": 165},
         f"triage={out['patch_triage']}"),
        (out["patch_actions"]["without_hellaswag"] == [594, 595]
         and out["patch_actions"]["with_triage"] == {"auto": 8863, "review_written": 248, "blocked": 2},
         f"actions={out['patch_actions']}"),
    ]
    failed = [msg for ok, msg in checks if not ok]
    if failed:
        raise SystemExit("Verification failed: " + "; ".join(failed))
    if include_model_votes:
        out.update(verify_model_votes(study_dir, rescore))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study-dir", default=str(DEFAULT_STUDY), help="Path to anonymized study/ directory")
    ap.add_argument("--json", help="Optional output path for verified JSON report")
    ap.add_argument("--include-model-votes", action="store_true",
                    help="Include legacy analyses using study/adjudication_votes.csv")
    args = ap.parse_args(argv)
    study = Path(args.study_dir)
    if args.include_model_votes:
        for name in ("adjudication_votes.csv", "model_vote_summary.json"):
            if not (study / name).is_file():
                ap.error(f"--include-model-votes requires {study / name}")
    result = verify(study, include_model_votes=args.include_model_votes)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
