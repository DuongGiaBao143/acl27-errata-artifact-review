"""Is removal of flagged items targeted? Per copy: Fisher exact test of (flagged vs ok) x (removed vs kept), Holm-corrected,
plus Mantel-Haenszel odds ratios (RBG CI, CMH test, Holm) stratified by difficulty, by subject, and by subject x difficulty (difficulty = share of 69 leaderboard models answering the
item correctly under the published key, in quintiles). Copies with no removals are skipped.
Round 3: (a) one Holm family over all copies x the four analyses (p_holm_joint columns); the per-analysis Holm columns are kept for
reference only; (b) sensitivity: difficulty recomputed with the Redux-corrected key on the 100 wrong-key items (published key elsewhere),
because under the published key a wrong-key item looks hard partly because it is wrong (outside the Holm family).
Output: results/removal_tests.csv"""
import os, json, numpy as np, pandas as pd
from scipy.stats import fisher_exact
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for k, i in enumerate(o): run = max(run, (m - k) * ps[i]); adj[i] = min(1, run)
    return adj
from scipy.stats import chi2
def ci_fisher(t):
    """Woolf (logit) 95% CI with 0.5 continuity correction."""
    a, b = t[0]; c, d = t[1]; a, b, c, d = a + .5, b + .5, c + .5, d + .5
    lo = np.log(a * d / (b * c)); se = np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return float(np.exp(lo - 1.96 * se)), float(np.exp(lo + 1.96 * se))
def mh(g, by):
    """Mantel-Haenszel OR over strata, Robins-Breslow-Greenland 95% CI, CMH chi-square test (no continuity correction).
    Strata where removal or flag status is constant carry no information and drop out automatically."""
    R = S = PR = PS_QR = QS = 0.0; A = EA = VA = 0.0; n_inf = 0
    for _, s in g.groupby(by):
        a = float((s.flag & s.rm).sum()); b = float((s.flag & ~s.rm).sum()); c = float((~s.flag & s.rm).sum()); d = float((~s.flag & ~s.rm).sum())
        n = a + b + c + d
        if n < 2: continue
        r1, r2, c1, c2 = a + b, c + d, a + c, b + d
        if r1 == 0 or r2 == 0 or c1 == 0 or c2 == 0: continue
        n_inf += 1
        Rk = a * d / n; Sk = b * c / n; Pk = (a + d) / n; Qk = (b + c) / n
        R += Rk; S += Sk; PR += Pk * Rk; PS_QR += Pk * Sk + Qk * Rk; QS += Qk * Sk
        A += a; EA += r1 * c1 / n; VA += r1 * r2 * c1 * c2 / (n * n * (n - 1))
    if R == 0 or S == 0 or VA == 0: return dict(OR=np.nan, lo=np.nan, hi=np.nan, p=np.nan, n_inf=n_inf)
    OR = R / S; se = np.sqrt(PR / (2 * R * R) + PS_QR / (2 * R * S) + QS / (2 * S * S))
    stat = (A - EA) ** 2 / VA
    return dict(OR=OR, lo=float(np.exp(np.log(OR) - 1.96 * se)), hi=float(np.exp(np.log(OR) + 1.96 * se)), p=float(chi2.sf(stat, 1)), n_inf=n_inf)
def compute(it, root):
    """Recompute all four joint-family analyses and both corrected-key sensitivities.

    `it` must contain only resolved, in-opportunity outcomes. Raw archive is read-only.
    """
    source = lambda *a: str(__import__('pathlib').Path(root).joinpath(*a))
    can = pd.read_parquet(source("data/items/canonical.parquet")); key = dict(zip(can.uid, can.answer))
    man = json.load(open(source("data/olb/manifest.json"))); acc = []
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(source("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        acc.append((d[["llA", "llB", "llC", "llD"]].values.argmax(1) == np.array([key[u] for u in d.index])).astype(float))
        idx = d.index
    diff = pd.Series(np.mean(acc, 0), index=idx)
    er_ = pd.read_parquet(source("data/errata/errata.parquet")); fixk = dict(zip(er_[er_.fix_action == "relabel"].uid, er_[er_.fix_action == "relabel"].fixed_answer.astype(int)))
    acc_f = []
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(source("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        acc_f.append((d[["llA", "llB", "llC", "llD"]].values.argmax(1) == np.array([fixk.get(u, key[u]) for u in d.index])).astype(float))
    diff_fix = pd.Series(np.mean(acc_f, 0), index=idx)
    rows = []
    for cp, d in it.groupby("copy"):
        d = d.copy(); d["flag"] = d.error_type != "ok"; d["rm"] = d.status.isin(["removed", "absent-ok"])
        if d.rm.sum() == 0 or (~d.rm).sum() == 0: continue
        # pool configurations of a copy (one maintainer decision) by taking the per-item majority
        g = d.groupby("uid").agg(flag=("flag", "first"), rm=("rm", "mean")); g["rm"] = g.rm > 0.5
        if g.rm.sum() == 0: continue
        t = [[int((g.flag & g.rm).sum()), int((g.flag & ~g.rm).sum())], [int((~g.flag & g.rm).sum()), int((~g.flag & ~g.rm).sum())]]
        OR, p = fisher_exact(t)
        g["q"] = pd.qcut(diff.reindex(g.index), 5, labels=False, duplicates="drop")
        g["subj"] = g.index.str.split("/").str[0]
        mh_d = mh(g, ["q"]); mh_s = mh(g, ["subj"]); mh_sd = mh(g, ["subj", "q"])
        g["qf"] = pd.qcut(diff_fix.reindex(g.index), 5, labels=False, duplicates="drop"); mh_f = mh(g, ["qf"]); mh_sf = mh(g, ["subj", "qf"])
        rows.append(dict(copy=cp, flagged_removed=t[0][0], flagged_kept=t[0][1], ok_removed=t[1][0], ok_kept=t[1][1],
                         rate_flagged=t[0][0] / max(1, sum(t[0])), rate_ok=t[1][0] / max(1, sum(t[1])), OR=OR, p=p,
                         OR_lo=ci_fisher(t)[0], OR_hi=ci_fisher(t)[1],
                         OR_MH_difficulty=mh_d["OR"], OR_MH_difficulty_lo=mh_d["lo"], OR_MH_difficulty_hi=mh_d["hi"], p_MH_difficulty=mh_d["p"],
                         OR_MH_subject=mh_s["OR"], OR_MH_subject_lo=mh_s["lo"], OR_MH_subject_hi=mh_s["hi"], p_MH_subject=mh_s["p"],
                         n_informative_subjects=mh_s["n_inf"],
                         OR_MH_subjdiff=mh_sd["OR"], OR_MH_subjdiff_lo=mh_sd["lo"], OR_MH_subjdiff_hi=mh_sd["hi"], p_MH_subjdiff=mh_sd["p"],
                         OR_MH_diffcorr=mh_f["OR"], OR_MH_diffcorr_lo=mh_f["lo"], OR_MH_diffcorr_hi=mh_f["hi"], p_MH_diffcorr=mh_f["p"],
                         OR_MH_subjdiffcorr=mh_sf["OR"], OR_MH_subjdiffcorr_lo=mh_sf["lo"], OR_MH_subjdiffcorr_hi=mh_sf["hi"], p_MH_subjdiffcorr=mh_sf["p"]))
    R = pd.DataFrame(rows); R["p_holm"] = holm(R.p.values)
    for c in ["p_MH_difficulty", "p_MH_subject", "p_MH_subjdiff"]:
        ok_ = R[c].notna(); R[c + "_holm"] = np.nan; R.loc[ok_, c + "_holm"] = holm(R.loc[ok_, c].values)
    # one Holm family across copies x {Fisher, difficulty, subject, subject x difficulty}
    fam = ["p", "p_MH_difficulty", "p_MH_subject", "p_MH_subjdiff"]
    vals = [(i, c, R.at[i, c]) for c in fam for i in R.index if pd.notna(R.at[i, c])]
    adj = holm([v[2] for v in vals])
    for c in fam: R[c + "_holm_joint"] = np.nan
    for (i, c, _), a in zip(vals, adj): R.at[i, c + "_holm_joint"] = a
    R["n_tests_joint_family"] = len(vals)
    return R


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", default=ROOT)
    parser.add_argument("--items", help="Corrected item ledger; defaults to the historical archive")
    parser.add_argument("--output", help="Destination CSV; defaults to historical archive output")
    args = parser.parse_args()
    from pathlib import Path
    root = Path(args.artifact)
    it = pd.read_parquet(args.items or root / "results/propagation_items.parquet")
    R = compute(it, root)
    R.to_csv(args.output or root / "results/removal_tests.csv", index=False)
    print(R.round(4).to_string())
