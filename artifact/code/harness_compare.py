"""Compare actual MMLU-Redux grading policies of lighteval, lm-eval, and EvalScope
on the 69 archived Open LLM Leaderboard v1 MMLU predictions (CPU-only).

Addresses review item P0 / R1-W2:
  - lighteval (`mmlu_redux_2`): all 5,700 items of edinburgh-dawg/mmlu-redux-2.0,
    graded on original `answer`.
  - lm-eval (`mmlu_redux_generative`): 5,330 ok-only items of fxmarty/mmlu-redux-2.0-ok
    (verified identical to error_type == 'ok'), graded on original `answer`.
    (lm-eval Spanish loads all 5,700 items and grades on `answer`, same policy as lighteval.)
  - EvalScope (`mmlu_redux`): verbatim replay of MMLUReduxAdapter.record_to_sample
    (HEAD fb61a8dd) on edinburgh-dawg/mmlu-redux-2.0:
      * 95 wrong_groundtruth relabels applied (5 numeric-0 skipped due to Python falsiness)
      * 26 multiple_correct_answers accepted via allow_inclusion=True
      * 4 multiple_correct_answers parse to [] -> fallback ['A','B','C','D'] (all 4 accepted)
      * 1 multiple_correct_answers item raises AttributeError (int has no .strip)
      * 22 no_correct_answer items rewrite choices[answer] = correct_answer (prompt text
        changes, so archived predictions cannot directly observe model behavior on rewritten
        choices; we report archived-key replay, excluding-rewritten common denominator N=5,677,
        and exact [0, 1] sensitivity bounds over the 22 rewritten items).

Also reports the counterfactual 68-agreed-key policy from upheld.py side by side
(on both the exact 5,700 Redux 2.0 universe and the 5,703 Redux+Platinum universe used
in upheld.py) so every denominator is explicit.

Outputs:
    results/harness_policy_comparison.json
    results/harness_policy_scores.csv

Usage (from artifact/):
    python code/harness_compare.py [--data-root PATH] [--out-dir PATH]
"""
import argparse
import glob
import itertools
import json
import os
import re
import unicodedata
import numpy as np
import pandas as pd
import pyarrow.ipc as ipc
from scipy.stats import kendalltau, spearmanr

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_hf_arrow_dir(base_dir):
    rows = []
    for f in sorted(glob.glob(os.path.join(base_dir, "*", "data-*.arrow"))):
        subj = os.path.basename(os.path.dirname(f))
        with open(f, "rb") as fh:
            tbl = ipc.open_stream(fh).read_all()
        for i, r in enumerate(tbl.to_pylist()):
            r["subject"] = subj
            r["redux_idx"] = i
            rows.append(r)
    return pd.DataFrame(rows)


def evalscope_record_to_sample(record):
    """Verbatim replay of EvalScope MMLUReduxAdapter.record_to_sample (lines 129-164)."""
    error_type = record["error_type"]
    choices = list(record["choices"])
    target_index_list = [int(record["answer"])]
    correct_answer = record["correct_answer"]
    rewritten = False
    if error_type == "no_correct_answer" and correct_answer:
        choices[target_index_list[0]] = correct_answer
        rewritten = True
    elif error_type == "wrong_groundtruth" and correct_answer:
        try:
            target_index_list = [int(correct_answer)]
        except ValueError:
            choice_index = ord(correct_answer) - ord("A")
            target_index_list = [choice_index]
    elif error_type == "multiple_correct_answers" and correct_answer:
        correct_answer = correct_answer.strip("()")
        try:
            correct_answer = correct_answer.replace(" and ", ",").replace(" or ", ",")
            target_index_list = list(map(int, correct_answer.replace(",", " ").split()))
        except ValueError:
            try:
                target_index_list = [ord(c) - ord("A") for c in correct_answer.split(",")]
            except TypeError:
                target_index_list = [choices.index(c) for c in correct_answer.split(",") if c in choices]
    fallback_all4 = len(target_index_list) == 0
    targets = list(target_index_list) if target_index_list else [0, 1, 2, 3]
    _ = ["ABCD"[i] for i in targets]
    return targets, rewritten, fallback_all4


def pairwise_stats(scores_a, scores_b, models):
    """Compute signed/unsigned score differences (in percentage points, B - A) and rank swaps."""
    diff = 100.0 * (scores_b - scores_a)
    abs_diff = np.abs(diff)
    n_models = len(models)
    n_pairs = n_models * (n_models - 1) // 2
    swaps = []
    for i, j in itertools.combinations(range(n_models), 2):
        s0 = np.sign(scores_a[i] - scores_a[j])
        s1 = np.sign(scores_b[i] - scores_b[j])
        if s0 * s1 < 0:
            swaps.append((models[i], models[j]))
    r_a = pd.Series(scores_a).rank(ascending=False, method="min").values
    r_b = pd.Series(scores_b).rank(ascending=False, method="min").values
    tau = float(kendalltau(scores_a, scores_b)[0])
    rho_gain = float(spearmanr(scores_a, diff)[0]) if np.std(diff) > 0 else None
    return dict(
        n_models=n_models,
        n_pairs=n_pairs,
        mean_signed_pts=float(diff.mean()),
        median_signed_pts=float(np.median(diff)),
        min_signed_pts=float(diff.min()),
        max_signed_pts=float(diff.max()),
        mean_abs_pts=float(abs_diff.mean()),
        max_abs_pts=float(abs_diff.max()),
        n_swaps=len(swaps),
        swap_rate_pct=100.0 * len(swaps) / n_pairs,
        max_rank_shift=int(np.abs(r_a - r_b).max()),
        n_models_moved=int((np.abs(r_a - r_b) > 0).sum()),
        kendall_tau=tau,
        spearman_a_vs_diff=rho_gain,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=DEFAULT_ROOT, help="Path to artifact/ containing data/ and results/")
    ap.add_argument("--out-dir", default=None, help="Directory to write output JSON/CSV (default: <data-root>/results)")
    args = ap.parse_args()

    D = args.data_root
    OUT = args.out_dir or os.path.join(D, "results")
    os.makedirs(OUT, exist_ok=True)

    # 1. Load canonical MMLU, Redux 2.0 raw records, fxmarty ok-only snapshot, and errata
    can = pd.read_parquet(os.path.join(D, "data", "items", "canonical.parquet"))
    r2 = pd.read_parquet(os.path.join(D, "data", "errata", "redux2_all.parquet"))
    er = pd.read_parquet(os.path.join(D, "data", "errata", "errata.parquet")).set_index("uid")
    adj = pd.read_csv(os.path.join(D, "results", "adjudication.csv")).set_index("uid")

    rx_raw = load_hf_arrow_dir(os.path.join(D, "data", "raw", "edinburgh-dawg__mmlu-redux-2.0"))
    fx_raw = load_hf_arrow_dir(os.path.join(D, "data", "raw", "fxmarty__mmlu-redux-2.0-ok"))

    # Verify fxmarty/mmlu-redux-2.0-ok matches error_type == 'ok' identically
    rx_ok_check = rx_raw[rx_raw.error_type == "ok"].reset_index(drop=True)
    fx_exact_match = (
        len(rx_ok_check) == len(fx_raw)
        and bool((rx_ok_check.subject.values == fx_raw.subject.values).all())
        and bool((rx_ok_check.question.values == fx_raw.question.values).all())
        and bool((rx_ok_check.answer.values == fx_raw.answer.values).all())
    )
    assert fx_exact_match, "fxmarty/mmlu-redux-2.0-ok does not match error_type == 'ok'!"

    # Merge raw Redux 2.0 records with canonical uid mapping from redux2_all.parquet
    rx = rx_raw.merge(r2[["subject", "redux_idx", "uid"]], on=["subject", "redux_idx"], how="left")
    assert rx.uid.notna().all() and rx.uid.nunique() == 5700, "Failed to map all 5,700 Redux 2.0 items to canonical uid"

    can_idx = can.set_index("uid")
    rx["can_answer"] = can_idx.loc[rx.uid.values, "answer"].astype(int).values
    assert (rx.answer.astype(int).values == rx.can_answer.values).all(), "Redux 2.0 answer differs from canonical MMLU answer!"

    # Audit text differences between canonical MMLU (on which OLB predictions were scored) and Redux 2.0
    def _norm_txt(s):
        return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s))).strip()

    q_raw_diffs, c_raw_diffs, norm_diff_uids = 0, 0, []
    for row in rx.itertuples():
        crow = can_idx.loc[row.uid]
        cq, cc = str(crow["question"]), list(crow["choices"])
        rq, rc = str(row.question), list(row.choices)
        if cq != rq:
            q_raw_diffs += 1
        if cc != rc:
            c_raw_diffs += 1
        if _norm_txt(cq) != _norm_txt(rq) or [_norm_txt(x) for x in cc] != [_norm_txt(x) for x in rc]:
            norm_diff_uids.append(row.uid)

    # Replay EvalScope verbatim on every Redux 2.0 record
    es_targets, es_rewritten, es_fallback, es_raises = [], [], [], []
    for row in rx.itertuples():
        rec = dict(
            error_type=row.error_type,
            choices=row.choices,
            answer=row.answer,
            correct_answer=row.correct_answer,
        )
        try:
            t, rew, fb = evalscope_record_to_sample(rec)
            es_targets.append(t)
            es_rewritten.append(rew)
            es_fallback.append(fb)
            es_raises.append(False)
        except Exception:
            es_targets.append(None)
            es_rewritten.append(False)
            es_fallback.append(False)
            es_raises.append(True)

    rx["es_targets"] = es_targets
    rx["es_rewritten"] = es_rewritten
    rx["es_fallback_all4"] = es_fallback
    rx["es_raises"] = es_raises

    # Item-level policy counts
    n_total = len(rx)
    is_ok = (rx.error_type == "ok").values
    is_rew = rx.es_rewritten.values
    is_fb = rx.es_fallback_all4.values
    is_raise = rx.es_raises.values
    is_multi = np.array([t is not None and len(t) > 1 for t in es_targets]) & ~is_fb
    is_wg = (rx.error_type == "wrong_groundtruth").values
    is_es_rel = is_wg & np.array([t is not None and t != [int(a)] for t, a in zip(es_targets, rx.answer.values)])

    # Check consensus 68 keys from adjudication
    cons_uids = set(adj.index[(adj.haiku == "corrected") & (adj.codex == "corrected")])
    assert len(cons_uids) == 68

    # 2. Load 69 archived Open LLM Leaderboard v1 MMLU predictions (exact same filter as upheld.py)
    man = json.load(open(os.path.join(D, "data", "olb", "manifest.json")))
    uid_all = can.uid.values
    pos_all = {u: i for i, u in enumerate(uid_all)}
    rx_pos = np.array([pos_all[u] for u in rx.uid.values])
    models, PR_all = [], []
    for m, info in man.items():
        if "error" in info:
            continue
        p = os.path.join(D, "data", "olb", m.replace("/", "__") + ".parquet")
        d = pd.read_parquet(p).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000:
            continue
        d = d.reindex(uid_all)
        PR_all.append(d[["llA", "llB", "llC", "llD"]].values.argmax(1))
        models.append(m)
    PR_all = np.stack(PR_all)  # (69, 14042)
    PR = PR_all[:, rx_pos]     # (69, 5700)
    n_models = len(models)
    assert n_models == 69, f"Expected 69 models, got {n_models}"

    key_orig = rx.answer.astype(int).values  # (5700,)
    C_orig = (PR == key_orig[None, :])       # (69, 5700)

    # EvalScope correctness matrices (69, 5700)
    C_es_arch = np.zeros_like(C_orig, dtype=bool)
    for j, (t, rais) in enumerate(zip(es_targets, es_raises)):
        if rais:
            C_es_arch[:, j] = C_orig[:, j]
        else:
            C_es_arch[:, j] = np.isin(PR[:, j], t)

    C_es_lo = C_es_arch.copy()
    C_es_lo[:, is_rew] = False
    C_es_hi = C_es_arch.copy()
    C_es_hi[:, is_rew] = True

    # Counterfactual Agreed-68 reference on 5,700 and 5,703 (as in upheld.py)
    key_cons68 = key_orig.copy()
    for j, u in enumerate(rx.uid.values):
        if u in cons_uids and er.at[u, "fix_action"] == "relabel":
            key_cons68[j] = int(er.at[u, "fixed_answer"])
    C_cons68 = (PR == key_cons68[None, :])

    inredux_5703 = np.isin(uid_all, list(set(r2.uid) | set(er.index)))
    key_all = can.answer.astype(int).values
    key_cons68_all = key_all.copy()
    for u in cons_uids:
        if er.at[u, "fix_action"] == "relabel":
            key_cons68_all[pos_all[u]] = int(er.at[u, "fixed_answer"])
    S_orig_5703 = (PR_all[:, inredux_5703] == key_all[inredux_5703][None, :]).mean(1)
    S_cons68_5703 = (PR_all[:, inredux_5703] == key_cons68_all[inredux_5703][None, :]).mean(1)

    # 3. Compute per-model accuracies under each actual harness policy & common denominators
    valid_es = ~is_raise                # 5,699 items (drop 1 crash)
    common_le_es = ~is_raise & ~is_rew  # 5,677 items (drop 1 crash + 22 rewritten-text items)

    scores = {
        "lighteval": C_orig.mean(1),                             # N = 5,700
        "lm_eval": C_orig[:, is_ok].mean(1),                     # N = 5,330 (ok-only)
        "evalscope_5699": C_es_arch[:, valid_es].mean(1),        # N = 5,699 (drop 1 raise, archived key on 22 rew)
        "evalscope_5677": C_es_arch[:, common_le_es].mean(1),    # N = 5,677 (drop 1 raise + 22 rewritten)
        "evalscope_5699_lo": C_es_lo[:, valid_es].mean(1),       # N = 5,699 (0% on 22 rewritten)
        "evalscope_5699_hi": C_es_hi[:, valid_es].mean(1),       # N = 5,699 (100% on 22 rewritten)
        "evalscope_5700_fb": C_es_arch.mean(1),                  # N = 5,700 (if 1 raise fell back to orig key)
        "lighteval_on_5677": C_orig[:, common_le_es].mean(1),    # N = 5,677
        "lighteval_on_5699": C_orig[:, valid_es].mean(1),        # N = 5,699
        "lighteval_on_5330": C_orig[:, is_ok].mean(1),           # N = 5,330 (= lm_eval)
        "evalscope_on_5330": C_es_arch[:, is_ok].mean(1),        # N = 5,330 (= lm_eval)
        "counterfactual_agreed68_5700": C_cons68.mean(1),        # N = 5,700
        "counterfactual_agreed68_5703": S_cons68_5703,           # N = 5,703
        "lighteval_5703": S_orig_5703,                           # N = 5,703
    }

    assert np.allclose(scores["evalscope_on_5330"], scores["lm_eval"]), "EvalScope differs on ok-only items!"

    subj_arr = rx.subject.values
    subs = sorted(rx.subject.unique())
    scores["lm_eval_macro"] = np.mean([C_orig[:, is_ok & (subj_arr == s)].mean(1) for s in subs], axis=0)

    # 4. Pairwise comparisons
    comparisons = {
        "lighteval_vs_lm_eval_native": pairwise_stats(scores["lighteval"], scores["lm_eval"], models),
        "lighteval_vs_evalscope_5699": pairwise_stats(scores["lighteval"], scores["evalscope_5699"], models),
        "lighteval_vs_evalscope_5677": pairwise_stats(scores["lighteval"], scores["evalscope_5677"], models),
        "evalscope_5699_vs_lm_eval_native": pairwise_stats(scores["evalscope_5699"], scores["lm_eval"], models),
        "evalscope_5677_vs_lm_eval_native": pairwise_stats(scores["evalscope_5677"], scores["lm_eval"], models),
        "lighteval_vs_evalscope_5699_lo": pairwise_stats(scores["lighteval"], scores["evalscope_5699_lo"], models),
        "lighteval_vs_evalscope_5699_hi": pairwise_stats(scores["lighteval"], scores["evalscope_5699_hi"], models),
        "evalscope_5699_lo_vs_lm_eval": pairwise_stats(scores["evalscope_5699_lo"], scores["lm_eval"], models),
        "evalscope_5699_hi_vs_lm_eval": pairwise_stats(scores["evalscope_5699_hi"], scores["lm_eval"], models),
        "common_5677_lighteval_vs_evalscope": pairwise_stats(scores["lighteval_on_5677"], scores["evalscope_5677"], models),
        "common_5699_lighteval_vs_evalscope": pairwise_stats(scores["lighteval_on_5699"], scores["evalscope_5699"], models),
        "common_5330_all_three": pairwise_stats(scores["lighteval_on_5330"], scores["evalscope_on_5330"], models),
        "lighteval_vs_lm_eval_macro": pairwise_stats(scores["lighteval"], scores["lm_eval_macro"], models),
        "lm_eval_micro_vs_macro": pairwise_stats(scores["lm_eval"], scores["lm_eval_macro"], models),
        "ref_lighteval_vs_agreed68_5700": pairwise_stats(scores["lighteval"], scores["counterfactual_agreed68_5700"], models),
        "ref_lighteval_vs_agreed68_5703": pairwise_stats(scores["lighteval_5703"], scores["counterfactual_agreed68_5703"], models),
    }

    # Decompose EvalScope - lighteval (on 5,677 common items) by mechanism
    es_delta_components = {}
    for label, mask in [
        ("wrong_groundtruth_relabeled_95", is_es_rel & common_le_es),
        ("multiple_correct_parsed_26", is_multi & common_le_es),
        ("multiple_correct_fallback_all4_4", is_fb & common_le_es),
    ]:
        d_pts = 100.0 * (C_es_arch[:, mask].sum(1) - C_orig[:, mask].sum(1)) / common_le_es.sum()
        es_delta_components[label] = dict(
            n_items=int(mask.sum()),
            mean_pts=float(d_pts.mean()),
            min_pts=float(d_pts.min()),
            max_pts=float(d_pts.max()),
        )

    stack3 = np.vstack([scores["lighteval"], scores["evalscope_5699"], scores["lm_eval"]])
    spread3 = 100.0 * (stack3.max(0) - stack3.min(0))

    summary = dict(
        n_models=n_models,
        n_pairs=n_models * (n_models - 1) // 2,
        fxmarty_matches_redux_ok_identically=fx_exact_match,
        denominators=dict(
            lighteval=int(n_total),
            lm_eval_ok_only=int(is_ok.sum()),
            evalscope_non_raising=int(valid_es.sum()),
            common_lighteval_evalscope_no_es_rewrite_or_raise=int(common_le_es.sum()),
            common_lighteval_evalscope_unchanged_options=int(common_le_es.sum()),
            common_all_three_ok_only=int(is_ok.sum()),
        ),
        canonical_vs_redux2_text_diffs=dict(
            question_raw_diffs=q_raw_diffs,
            choices_raw_diffs=c_raw_diffs,
            post_nfkc_ws_diffs=len(norm_diff_uids),
            post_nfkc_ws_uids=norm_diff_uids,
        ),
        item_breakdown=dict(
            total_redux2=int(n_total),
            ok=int(is_ok.sum()),
            non_ok=int((~is_ok).sum()),
            evalscope_wrong_gt_relabeled=int(is_es_rel.sum()),
            evalscope_wrong_gt_skipped_zero=int((is_wg & ~is_es_rel & rx.correct_answer.map(lambda v: isinstance(v, (int, float)) and v == 0).values).sum()),
            evalscope_multi_parsed=int(is_multi.sum()),
            evalscope_multi_fallback_all4=int(is_fb.sum()),
            evalscope_no_correct_rewritten=int(is_rew.sum()),
            evalscope_raises=int(is_raise.sum()),
        ),
        per_harness_mean_acc_pct={k: float(100.0 * v.mean()) for k, v in scores.items()},
        three_harness_spread_pts=dict(
            mean=float(spread3.mean()),
            min=float(spread3.min()),
            max=float(spread3.max()),
            max_model=models[int(np.argmax(spread3))],
        ),
        evalscope_delta_components_on_5677=es_delta_components,
        comparisons=comparisons,
    )

    out_json = os.path.join(OUT, "harness_policy_comparison.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write("\n")

    df_scores = pd.DataFrame({"model": models, **{k: 100.0 * v for k, v in scores.items()}})
    out_csv = os.path.join(OUT, "harness_policy_scores.csv")
    df_scores.to_csv(out_csv, index=False, lineterminator="\n")
    print(f"Wrote {out_json} and {out_csv}")


if __name__ == "__main__":
    main()
