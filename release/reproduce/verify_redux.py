"""Checks on released evidence, without access to source text or individual predictions."""
from collections import Counter
import csv
import hashlib
import json
from math import isclose
import re

import pandas as pd

from rebuild_redux import compare_native


# Sorted UID, published index and replacement index from the public alignment ledger.
REPLACEMENT_KEYS_SHA256 = "b6887ebfd7a92a66f6689da8af3578813a124da227be7dd18fd395385a26e87b"


def replacement_key_digest(rows):
    payload = "".join(f"{uid}\t{published}\t{corrected}\n" for uid, published, corrected in sorted(rows))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_model_sources(study):
    """Bind the historical panel to the released run references and cache identities."""
    manifest = json.loads((study / "model_sources.json").read_text(encoding="utf-8"))
    models = manifest["models"]
    included = [row for row in models if row["included"]]
    excluded = Counter(row["exclusion_reason"] for row in models if not row["included"])
    counts = pd.read_csv(study / "native_model_counts.csv").set_index("model")
    if (len(models) != 76 or len({row["model"] for row in models}) != 76
            or {row["model"] for row in included} != set(counts.index)
            or excluded != {"no_complete_run": 4, "repository_not_found_at_collection": 3}):
        raise ValueError("Model panel or exclusions changed")
    subjects = set(pd.read_csv(study / "redux_alignment.csv", usecols=["subject"]).subject)
    for row in included:
        if (row["cached_parquet_sha256"] != counts.at[row["model"], "prediction_sha256"]
                or not re.fullmatch("[0-9a-f]{40}", row["revision"])
                or not re.fullmatch("[0-9a-f]{64}", row["likelihood_sha256"])):
            raise ValueError(f"Invalid source identity for {row['model']}")
        covered = set()
        for file in row["files"]:
            subject = re.search(r"hendrycksTest-([a-z_]+)\|5_", file["path"])
            if (not subject or not file["path"].startswith(row["run"] + "/")
                    or not re.fullmatch("[0-9a-f]{64}", file["sha256"])):
                raise ValueError(f"Invalid five-shot file for {row['model']}")
            covered.add(subject.group(1))
        if covered != subjects or len(row["files"]) != 57:
            raise ValueError(f"Incomplete subject roster for {row['model']}")
    return {"candidates": len(models), "included": len(included), "exclusions": dict(excluded)}


def verify_replay_inputs(study):
    """Check the join, the sensitivity set and the scoring digest printed in the paper."""
    with (study / "redux_alignment.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    matched = compare_native(rows, study / "native_acceptance_masks.csv")
    if len(rows) != 5700 or len({r["uid"] for r in rows}) != len(rows):
        raise ValueError("Expected 5,700 distinct canonical items")
    mismatches = []
    scoring = hashlib.sha256()
    published = hashlib.sha256()
    for row in sorted(rows, key=lambda r: (r["subject"], int(r["redux_idx"]))):
        different = row["canonical_normalized_input_sha256"] != row["redux_normalized_input_sha256"]
        if row["normalized_input_mismatch"] != str(int(different)):
            raise ValueError(f"Inconsistent normalized inputs for {row['uid']}")
        if different:
            mismatches.append(row)
        if row["rewritten_options"] == "0":
            original = (row["uid"], row["question_sha256"], row["ordered_options_sha256"], row["lighteval_mask"])
            published.update(("\t".join(original) + "\n").encode("utf-8"))
            fields = (row["uid"], row["question_sha256"], row["evalscope_options_sha256"], row["evalscope_mask"])
            scoring.update(("\t".join(fields) + "\n").encode("utf-8"))
    if Counter(r["policy_group"] for r in mismatches) != {"ok": 9, "published_flagged": 1}:
        raise ValueError("Unexpected mismatch cohort")
    if published.hexdigest() != "b9866ffac9fecb6111b6d85f7fa5e5aa0b38a80faa37b5fd7e587d4142d6af28":
        raise ValueError("Lighteval scoring inputs disagree with the paper")
    if scoring.hexdigest() != "8d6bd0485f81b4b046e75f07b7bd08917201a530ffc322a0b3d5ba88cd5c70d7":
        raise ValueError("EvalScope scoring inputs disagree with the paper")
    return {"aligned_native_rows": matched, "mismatch_uids": [r["uid"] for r in mismatches],
            "lighteval_common_sha256": published.hexdigest(),
            "evalscope_common_sha256": scoring.hexdigest()}


def verify_consumers(copies):
    """An inherited absence must never turn into an action by a Redux derivative."""
    frame = copies[(copies.family == "mmlu") & copies.edge.isin(
        ["built on correction", "harness task (correction)"])]
    # Expected rows, key credit, all-flag credit. The two task rows inherit their input filter.
    expected = {
        "personal copy 14": (5700, 0, 0),
        "HuggingFaceFW/MMLU-Redux-2.0-Generative": (5431, 0, 269),
        "amias-mx/mmlu-redux-2.0-spanish": (5700, 0, 0),
        "fxmarty/mmlu-redux-2.0-ok": (5330, 100, 370),
        "lighteval mmlu_redux_2 (task)": (5700, 0, 0),
        "EvalScope mmlu_redux (task)": (5700, 100, 100),
        "lm-eval mmlu_redux (task)": (5330, 100, 370),
        "lm-eval mmlu_redux_spanish (task)": (5700, 0, 0),
    }
    if len(frame) != len(expected) or set(frame["copy"]) != set(expected):
        raise ValueError("Unexpected Redux consumer roster")
    for r in frame.itertuples():
        n, keys, flags = expected[r.copy]
        if not (r.n_items == n and r.n_fix_rel == 100 and r.n_fix == 370
                and r.carried_rel == keys and r.carried == flags and r.live_fix == 370 - flags
                and isclose(r.carry_rate, keys / 100, abs_tol=1e-12)
                and isclose(r.carry_rate_all, flags / 370, abs_tol=1e-12)
                and r.carries == (keys > 50) and r.carries_all == (flags > 185)):
            raise ValueError(f"Redux parent or grading policy mismatch for {r.copy}")
    return {"consumers": len(frame), "flags_in_parent": 370, "outside_parent": 3}

def verify_native(study, scores):
    """Check every ordered A-D response and reconcile independently released model totals."""
    summary = json.loads((study / "native_grading_summary.json").read_text(encoding="utf8"))
    df = pd.read_csv(study / "native_acceptance_masks.csv", keep_default_na=False,
                     dtype={"actual_mask": str, "expected_mask": str})
    harnesses = set(summary["grading"])
    if (set(df.harness) != harnesses or summary["response_order"] != "ABCD"
            or harnesses != {"lighteval", "evalscope", "lm_eval"}):
        raise ValueError("Native harness roster or response order changed")
    base = df[df.harness == "lighteval"].set_index("uid").sort_index()
    if (len(base) != 5700 or not base.index.is_unique or base.subject.nunique() != 57
            or base.duplicated(["subject", "redux_idx"]).any()
            or not base.redux_idx.isin(range(100)).all() or not base.published_index.isin(range(4)).all()
            or not (base.index.str.split("/").str[0] == base.subject).all()):
        raise ValueError("Native item manifest incomplete")
    ok = base.error_type.eq("ok")
    published = base.published_index.map(dict(enumerate(["1000", "0100", "0010", "0001"])))
    for name in sorted(harnesses):
        rows = df[df.harness == name].set_index("uid").sort_index()
        columns = ["subject", "redux_idx", "question_sha256", "ordered_options_sha256",
                   "published_index", "error_type"]
        if not rows[columns].equals(base[columns]):
            raise ValueError(f"Native alignment mismatch in {name}")
        included = ok if name == "lm_eval" else pd.Series(True, index=base.index)
        grades = rows[["grade_" + letter for letter in "ABCD"]]
        actual = rows.actual_mask
        if not (rows.included.eq(included.astype(int)).all()
                and actual[included].str.fullmatch("[01]{4}").all()
                and actual[included].ne("0000").all() and actual[~included].eq("").all()
                and actual.equals(rows.expected_mask) and grades[~included].eq("").all().all()
                and grades[included].astype(float).isin([0, 1]).all().all()
                and grades[included].astype(int).astype(str).agg("".join, axis=1).equals(actual[included])):
            raise ValueError(f"Native mask mismatch in {name}")
        rewritten = rows.native_options_sha256.ne(rows.ordered_options_sha256)
        if not rows.rewritten_options.eq(rewritten.astype(int)).all():
            raise ValueError(f"Unaccounted native option rewrite in {name}")
        if name != "evalscope" and (rewritten.any() or not actual[included].equals(published[included])):
            raise ValueError(f"Native published-key mismatch in {name}")
        n = int(included.sum())
        if summary["grading"][name] != dict(included=n, excluded=len(rows)-n, graded_responses=4*n):
            raise ValueError(f"Native response count mismatch in {name}")

    es = df[df.harness == "evalscope"].set_index("uid").sort_index()
    rewrites = es.rewritten_options.eq(1)
    multi = es.actual_mask.str.count("1").gt(1)
    relabel = ~rewrites & ~multi & es.actual_mask.ne(published)
    # The alignment ledger reconstructs these keys from the pinned public datasets.
    alignment = pd.read_csv(study / "redux_alignment.csv", dtype={"evalscope_mask": str},
                            usecols=["uid", "policy_group", "published_index", "evalscope_mask"])
    keys = alignment.loc[alignment.policy_group.eq("single_replacement")].set_index("uid").sort_index()
    if (not es.loc[relabel, "actual_mask"].equals(keys.evalscope_mask)
            or not base.loc[relabel, "published_index"].equals(keys.published_index)
            or (ok & (multi | relabel | rewrites)).any() or (multi & rewrites).any()
            or [int(m.sum()) for m in (ok, relabel, multi, rewrites)] != [5330, 100, 30, 21]
            or base.actual_mask.str.startswith("1").sum() != 1298
            or es.actual_mask.str.startswith("1").sum() != 1311):
        raise ValueError("Native action partition or replacement keys disagree")
    # Pin both keys and the UID, including the old key omitted from the scoring digest.
    key_rows = ((uid, row.published_index, row.evalscope_mask.index("1")) for uid, row in keys.iterrows())
    if replacement_key_digest(key_rows) != REPLACEMENT_KEYS_SHA256:
        raise ValueError("Native replacement keys disagree with the pinned alignment digest")
    counts = pd.read_csv(study / "native_model_counts.csv").set_index("model").sort_index()
    changes = pd.read_csv(study / "grading_changes.csv").set_index("model").sort_index()
    scores = scores.set_index("model").sort_index()
    fields = ["key_gains", "key_losses", "multi_gains", "multi_losses"]
    if not (counts.index.is_unique and counts.index.equals(scores.index)
            and counts[fields].equals(changes[fields]) and counts.common_n.eq(5679).all()
            and counts.ok_n.eq(5330).all() and counts.decision_flips.equals(changes[fields].sum(axis=1))
            and counts.old_ok_hits.equals(counts.native_ok_hits)):
        raise ValueError("Native model counts disagree with archived decomposition")
    for target, source, size in [("old_common_hits", "old_common", 5679),
                                 ("native_common_hits", "es_common", 5679), ("old_ok_hits", "lm", 5330)]:
        if not counts[target].equals((scores[source] * size).round().astype(int)):
            raise ValueError(f"Native score mismatch for {target}")
    totals = counts[fields + ["decision_flips", "all_four_gains", "fallback_gains"]].sum().to_dict()
    if not (es.actual_mask.eq("1111").sum() == 5 and totals["all_four_gains"] == 189
            and totals["fallback_gains"] == 149 and counts.fallback_gains.between(0, 4).all()
            and (counts.all_four_gains - counts.fallback_gains).between(0, 1).all()
            and counts.all_four_gains.le(counts.multi_gains).all()):
        raise ValueError("Native four-option gains disagree")
    if any(summary["saved_predictions"].get(k) != v for k, v in totals.items()):
        raise ValueError("Native summary disagrees with model counts")
    return {"grading": summary["grading"], **totals}

def verify_edges(copies):
    """Check the frozen parent roster separately from outcome arithmetic."""
    table = copies.set_index(["family", "copy"])
    if not table.index.is_unique:
        raise ValueError("Duplicate copy within a benchmark family")
    redux = "edinburgh-dawg/mmlu-redux-2.0"
    inputs = {
        "lighteval mmlu_redux_2 (task)": redux,
        "EvalScope mmlu_redux (task)": redux,
        "lm-eval mmlu_redux (task)": "fxmarty/mmlu-redux-2.0-ok",
        "lm-eval mmlu_redux_spanish (task)": "amias-mx/mmlu-redux-2.0-spanish",
    }
    for task, parent in inputs.items():
        source = table.loc[("mmlu", parent)]
        row = table.loc[("mmlu", task)]
        removed = 5700 - source.n_items
        if (row.parent != parent or row.n_items != source.n_items or row.inventory_items != 5700
                or row.opportunity_items != source.n_items or row.inherited_absent_flags != removed
                or row.retained_ok != 5330 or row.opportunity_n_fix != 370 - removed
                or row.opportunity_n_fix_rel != (0 if removed else 100)
                or row.opportunity_carried != row.carried - removed
                or row.opportunity_carried_rel != (0 if removed else row.carried_rel)
                or not row[["inherited_absent_ok", "missing_parent_flags", "missing_link_flags",
                            "missing_link_relabels", "missing_link_ok", "supported_removed_flags",
                            "supported_removed_ok", "recovered_links"]].eq(0).all()):
            raise ValueError(f"Invalid immediate parent for {task}")
    # Independent snapshot anchors for the verified drop manifests.
    platinum = "madrylab/gsm8k-platinum"
    plus = "evalplus/mbppplus"
    file = "OpenCompass mbpp_plus (file)"
    edges = [
        ("gsm8k", "ellamind/gsm8k-platinum-multilingual", platinum, 110),
        ("gsm8k", "lm-eval gsm8k_platinum (task)", platinum, 110),
        ("hellaswag", "LumiOpen/opengpt-x_goldenswagx", "PleIAs/GoldenSwag", 8517),
        ("mbpp", file, plus, 21),
        ("mbpp", "OpenCompass mbpp_plus (task)", file, 21),
        ("mbpp", "EvalScope mbppplus (task)", plus, 21),
        ("mbpp", "lm-eval mbpp_plus (task)", plus, 21),
    ]
    for family, name, parent, excluded in edges:
        row = table.loc[(family, name)]
        source = table.loc[(family, parent)]
        if (row.parent != parent or row.inherited_absent_flags != excluded
                or row.opportunity_items != source.n_items or row.supported_removed_flags != 0
                or row.n_fix != source.n_fix or source.carried < excluded):
            raise ValueError(f"Invalid inherited filter for {name}")
        for suffix in ("", "_rel"):
            if (row["opportunity_n_fix" + suffix] != source["n_fix" + suffix] - excluded
                    or not isclose(row["opportunity_carried" + suffix], row["carried" + suffix] - excluded)):
                raise ValueError(f"Invalid inherited credit for {name}")
    for suffix in ("", "_rel"):
        n = copies["opportunity_n_fix" + suffix]
        hits = copies["opportunity_carried" + suffix]
        rate = copies["opportunity_rate" + suffix]
        if (not n.ge(0).all() or not hits.between(0, n + 1e-9).all()
                or not rate.isna().equals(n.eq(0))
                or not (hits[n.gt(0)] / n[n.gt(0)] - rate[n.gt(0)]).abs().lt(1e-10).all()):
            raise ValueError("Invalid parent coverage or undefined rate")
    majority = copies.opportunity_carries
    known = copies.opportunity_rate_rel.notna()
    if not majority.notna().equals(known) or not majority[known].eq(copies.opportunity_rate_rel[known].gt(.5)).all():
        raise ValueError("Invalid parent majority classification")


def linkage_sensitivity(post):
    """Extreme assignment of unresolved keys at fixed weights and denominators."""
    unknown = post.missing_link_relabels.fillna(0)
    if (post.unresolved_flags.gt(0) & (post.family.ne("mmlu") | post.missing_link_relabels.isna())).any():
        raise ValueError("Missing unresolved-key evidence")
    if not unknown.between(0, post.unresolved_flags).all():
        raise ValueError("Invalid unresolved-key count")
    base = post.carried_rel / post.n_fix_rel
    optimistic = (post.carried_rel + unknown) / post.n_fix_rel
    crossed = post.loc[base.le(.5) & optimistic.gt(.5), "copy"].tolist()
    if (crossed != ["personal copy 20"] or unknown[post["copy"].eq(crossed[0])].item() != 54
            or not optimistic.between(0, 1).all()):
        raise ValueError("Unexpected unresolved-key sensitivity")
    return dict(confirmed=int(base.gt(.5).sum()), optimistic=int(optimistic.gt(.5).sum()),
                copies=len(post), unresolved_copies=int(unknown.gt(0).sum()), crossing=crossed)


def verify_parent_scope(study, copies, post):
    """Recalculate the two post-release rates and audit the four Redux links."""
    verify_edges(copies)
    link = pd.read_csv(study / "census_opportunity.csv")
    if len(link) != 305 or link.duplicated(["family", "copy", "config"]).any():
        raise ValueError("Invalid MMLU configuration roster")
    aggregated = link.groupby(["family", "copy"]).mean(numeric_only=True).drop(columns="inventory_flags")
    ledger = copies.set_index(["family", "copy"]).reindex(aggregated.index)
    if not (ledger[aggregated.columns] - aggregated).abs().lt(1e-9).all().all():
        raise ValueError("Lineage opportunity counts disagree with configuration evidence")
    rx = link[link.parent.eq("edinburgh-dawg/mmlu-redux-2.0")].set_index("copy")
    columns = ["inventory_flags", "opportunity_items", "opportunity_n_fix", "opportunity_n_fix_rel",
               "inherited_absent_flags", "missing_link_flags", "missing_link_ok", "supported_removed_ok",
               "retained_ok"]
    if (len(rx) != 4 or not rx[columns].eq([373, 5700, 370, 100, 3, 0, 0, 0, 5330]).all().all()
            or rx.recovered_links.sum() != 84):
        raise ValueError("Unverified Redux removals or incomplete linkage")
    built = copies[copies.family.eq("mmlu") & copies.edge.eq("built on correction")].set_index("copy")
    if (set(rx.index) != set(built.index)
            or not rx.supported_removed_flags.eq(built.carried).all()
            or not rx.recovered_links.eq(built.recovered_links).all()):
        raise ValueError("Redux removal credits disagree with the linkage audit")
    if not post.opportunity_n_fix_rel.gt(0).all():
        raise ValueError("Missing parent opportunity in post-release copies")
    rates = post.opportunity_carried_rel / post.opportunity_n_fix_rel
    eligible = rates.gt(.5)
    changed = post.loc[eligible.ne(post.carries), "copy"].tolist()
    if (not rates.between(0, 1).all() or not (rates - post.opportunity_rate_rel).abs().lt(1e-10).all()
            or changed != ["ellamind/gsm8k-platinum-multilingual"]):
        raise ValueError("Parent-specific rates or classifications changed")
    ell = post.loc[post["copy"].eq(changed[0])].iloc[0]
    if not (ell.inherited_absent_flags == 110 and ell.opportunity_n_fix_rel == 10
            and isclose(ell.carried_rel - 110, ell.opportunity_carried_rel)
            and isclose(ell.opportunity_rate_rel, 4 / 9)):
        raise ValueError("GSM8K-Platinum inherited filter mismatch")
    return {"post_including_built": [int(eligible.sum()), len(post)],
            "built": [int(eligible[post.edge.eq("built on correction")].sum()),
                      int(post.edge.eq("built on correction").sum())],
            "redux_recovered_links": int(rx.recovered_links.sum())}
