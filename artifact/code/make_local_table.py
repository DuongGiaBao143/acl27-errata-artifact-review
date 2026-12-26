"""Rebuild the primary-policy local-model table from archived item-level predictions."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from consequences import boot_delta_cluster, holm, letter_prior_test, score_sets

SETTINGS = ("en_t1", "en_t2", "mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1")


def primary_scores(root):
    votes = pd.read_csv(root / "results/adjudication.csv").set_index("uid", verify_integrity=True)
    agreed = votes.index[(votes.haiku == "corrected") & (votes.codex == "corrected")]
    extra_drops = votes.index[votes.final.isin(["neither", "unresolved"])]
    records = pd.read_parquet(root / "data/errata/errata.parquet").set_index("uid", verify_integrity=True)
    if set(votes.index) != set(records.index[records.fix_action == "relabel"]):
        raise ValueError("Adjudication and proposed relabel IDs differ")
    records.loc[extra_drops, "fix_action"] = "drop"
    policy = records.loc[(records.fix_action == "drop") | records.index.isin(agreed)]
    fixed = policy.loc[agreed, "fixed_answer"].astype(int)
    redux = pd.read_parquet(root / "data/errata/redux2_all.parquet", columns=["uid"])
    universe = list(dict.fromkeys([*redux.uid, *records.index]))
    rows = []
    for path in sorted((root / "results/preds").glob("*/*.parquet")):
        setting = path.stem
        if setting not in SETTINGS:
            continue
        dataset = setting.rsplit("_", 1)[0]
        key_frame = pd.read_parquet(root / f"data/items/key_{dataset}.parquet")
        key = key_frame.set_index("uid", verify_integrity=True).answer_idx
        pred = pd.read_parquet(path).set_index("uid", verify_integrity=True).pred
        if set(key.index) != set(pred.index) or not key.index.isin(universe).all():
            raise ValueError(f"Incomplete key or prediction coverage in {path}")
        u, orig, relabel, keep = score_sets(pred, key, policy, universe)
        subjects = np.array([uid.split("/")[0] for uid in u])
        rng = np.random.RandomState(1)
        rel_ci = boot_delta_cluster(orig, relabel, np.ones_like(keep), subjects, rng)
        clean_ci = boot_delta_cluster(orig, relabel, keep, subjects, rng)
        picks = pred.loc[agreed]
        original_keys = key.loc[agreed]
        p = letter_prior_test(pred.loc[u], picks.to_numpy(), fixed.to_numpy(),
                              original_keys.to_numpy(), np.random.RandomState(2))
        rows.append(dict(model=path.parent.name, set=setting, n_items=len(u), acc_orig=orig.mean(),
                         d_relabel=relabel.mean() - orig.mean(), d_clean=relabel[keep].mean() - orig.mean(),
                         d_relabel_cl_lo=rel_ci[0], d_relabel_cl_hi=rel_ci[1],
                         d_clean_cl_lo=clean_ci[0], d_clean_cl_hi=clean_ci[1],
                         relabel_picks_fixed=int((picks == fixed).sum()),
                         relabel_picks_orig=int((picks == original_keys).sum()), p_letter_prior=p))
    scores = pd.DataFrame(rows)
    scores["p_letter_prior_holm"] = scores.groupby("set").p_letter_prior.transform(holm)
    return scores


def write_table(root, output):
    C = primary_scores(root)
    E = C[C.set == "en_t1"].sort_values("acc_orig")
    mn = lambda x: x.replace("-", "$-$")
    ci = lambda d, lo, hi: mn(f"{d} {{\\scriptsize[{lo}, {hi}]}}")
    L = [r"\begin{table*}[t]", r"\centering\small", r"\setlength{\tabcolsep}{5pt}", r"\begin{tabular}{@{}lrllrr@{}}", r"\toprule",
         r" & & \multicolumn{4}{c}{English, subject heading} \\", r"\cmidrule(l){3-6}",
         r"Model & Orig & $\Delta$Relabel [95\% CI] & $\Delta$Clean [95\% CI] & fixed:orig & $p_{\text{Holm}}$ \\", r"\midrule"]
    for r in E.itertuples():
        pv = "$<$0.001" if r.p_letter_prior_holm < 0.001 else f"{r.p_letter_prior_holm:.3f}"
        L.append(f"{r.model} & {100*r.acc_orig:.1f} & {ci(f'+{100*r.d_relabel:.2f}', f'{100*r.d_relabel_cl_lo:.2f}', f'{100*r.d_relabel_cl_hi:.2f}')} & "
                 f"{ci(f'+{100*r.d_clean:.2f}', f'{100*r.d_clean_cl_lo:.2f}', f'{100*r.d_clean_cl_hi:.2f}')} & {r.relabel_picks_fixed}:{r.relabel_picks_orig} & {pv} \\\\")
    O = C[C.set.isin(["en_t2", "mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"])]
    if len(O):  # round 4: other settings, Clean delta with subject-cluster CI
        L += [r"\midrule", r" & & \multicolumn{4}{c}{$\Delta$Clean [95\% CI] in other settings} \\", r"\cmidrule(l){3-6}",
              r"Model & & English & MMMLU zh & \multicolumn{2}{l}{MMMLU fr} \\", r"\midrule"]
        for m in E.model:
            cells = []
            for st in ["en_t2", "mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"]:
                q = O[(O.model == m) & (O.set == st)]
                cells.append("--" if q.empty else ci(f"{100*q.d_clean.iloc[0]:+.2f}", f"{100*q.d_clean_cl_lo.iloc[0]:.2f}", f"{100*q.d_clean_cl_hi.iloc[0]:.2f}"))
            if any(c != "--" for c in cells): L.append(f"{m} & & {cells[0]} & {cells[1]} & \\multicolumn{{2}}{{l}}{{{cells[2]}}} \\\\")
    n_english = E.n_items.unique().item()
    n_french = O.loc[O.set == "mmmlu_FR-FR_t1", "n_items"].unique().item()
    n_chinese = O.loc[O.set == "mmmlu_ZH-CN_t1", "n_items"].unique().item()
    coverage = f"English covers {n_english:,} items, French {n_french:,} and Chinese {n_chinese:,}."
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Primary policy (\AdjCons{} agreed relabels). " + coverage + r" Orig: published-key accuracy (\%); $\Delta$: paired change (points), with 95\% subject-cluster CIs. fixed:orig: corrected/published-key choices on the \AdjCons{} relabel items; $p$: Holm-adjusted Monte Carlo test conditional on letter rates. The lower block uses the letter instruction in English and the subject heading for both MMMLU languages. GPU assignments: Appendix~\ref{app:details}.}",
          r"\label{tab:local}", r"\end{table*}"]
    output.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, default=root)
    parser.add_argument("--output", type=Path, default=root.parent / "manuscript/sections/tab_local.tex")
    args = parser.parse_args()
    write_table(args.artifact_root, args.output)
