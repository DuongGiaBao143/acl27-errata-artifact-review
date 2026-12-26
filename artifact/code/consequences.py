"""Score every model under original vs errata-forwarded labels on each evaluated copy.
Label sets: ORIG = the copy's own key; RELABEL = ORIG with the 100 Redux wrong-ground-truth items relabeled;
CLEAN = RELABEL with all no-single-key errata (273) removed.
Outputs results/consequences_scores.csv, results/consequences_rank.csv, results/consequences_subject.csv"""
import os, sys, json, glob, itertools
import numpy as np, pandas as pd
from scipy.stats import kendalltau, binomtest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
B = 2000

def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for k, i in enumerate(o):
        run = max(run, (m - k) * ps[i]); adj[i] = min(1, run)
    return adj

def labels_for(tag):
    """The evaluated copy's own key, per canonical uid (written by build_eval_items.py)."""
    base = tag.rsplit("_", 1)[0]  # strip template suffix
    k = pd.read_parquet(P(f"data/items/key_{base}.parquet"))
    return pd.Series(k.answer_idx.values.astype(int), index=k.uid.values)

def errata():
    e = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    return e

def score_sets(pred, key, er, universe):
    """pred: Series uid->pred; key: Series uid->label; returns dict of per-item correctness vectors (aligned to universe)."""
    u = [x for x in universe if x in pred.index]
    p = pred.loc[u].values; k = key.loc[u].values.astype(int)
    rel = er[er.fix_action == "relabel"]; drp = set(er[er.fix_action == "drop"].index)
    k2 = k.copy()
    idx = {x: i for i, x in enumerate(u)}
    for uid, r in rel.iterrows():
        if uid in idx: k2[idx[uid]] = int(r.fixed_answer)
    keep = np.array([x not in drp for x in u])
    return u, (p == k).astype(float), (p == k2).astype(float), keep

def boot_delta(c0, c1, keep, rng):
    n = len(c0); D = []
    for _ in range(B):
        i = rng.randint(0, n, n)
        D.append(((c1[i] * keep[i]).sum() / max(1, keep[i].sum())) - c0[i].mean())
    return np.percentile(D, [2.5, 97.5])

def boot_delta_cluster(c0, c1, keep, subj, rng, B=2000):
    """Subject-cluster bootstrap: resample subjects with replacement (items within a subject move together)."""
    subs = np.unique(subj); by = {x: np.where(subj == x)[0] for x in subs}; D = []
    for _ in range(B):
        i = np.concatenate([by[x] for x in rng.choice(subs, len(subs), replace=True)])
        D.append(((c1[i] * keep[i]).sum() / max(1, keep[i].sum())) - c0[i].mean())
    return np.percentile(D, [2.5, 97.5])

def letter_prior_test(pred_all, pr, fixed, orig, rng, B=100000):
    """Null: on each relabel item the model's choice between the corrected and original letter follows its marginal letter
    rates pi (estimated on all evaluated items). P(pick fixed | picks one of the two) = pi_f / (pi_f + pi_o).
    One-sided Monte Carlo p-value for the observed number of corrected-key picks among items where one of the two was picked."""
    pi = np.bincount(np.asarray(pred_all, int), minlength=4) / len(pred_all)
    sel = (pr == fixed) | (pr == orig)
    if sel.sum() == 0: return 1.0
    q = pi[fixed[sel]] / (pi[fixed[sel]] + pi[orig[sel]])
    sims = (rng.rand(B, len(q)) < q).sum(1)
    return float((np.sum(sims >= (pr[sel] == fixed[sel]).sum()) + 1) / (B + 1))

def main():
    rng = np.random.RandomState(0)
    er = errata()
    rows, subj_rows = [], []
    preds = {}
    for f in sorted(glob.glob(P("results/preds/*/*.parquet"))):
        model = f.split("/")[-2]; tag = os.path.basename(f)[:-8]
        preds[(model, tag)] = pd.read_parquet(f).set_index("uid")["pred"]
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    redux_u = list(dict.fromkeys(list(rx.uid) + list(er.index)))
    can = pd.read_parquet(P("data/items/canonical.parquet"))
    for (model, tag), pred in preds.items():
        key = labels_for(tag)
        universes = {"redux": redux_u}
        if tag.startswith("en_full"): universes["full"] = list(can.uid)
        for uname, U in universes.items():
            u, c0, c1, keep = score_sets(pred, key, er, U)
            orig = c0.mean(); relab = c1.mean(); clean = (c1 * keep).sum() / keep.sum()
            ci_r = boot_delta(c0, c1, np.ones_like(keep), rng); ci_c = boot_delta(c0, c1, keep, rng)
            subj = np.array([x.split("/")[0] for x in u]); rc = np.random.RandomState(1)
            cl_r = boot_delta_cluster(c0, c1, np.ones_like(keep), subj, rc); cl_c = boot_delta_cluster(c0, c1, keep, subj, rc)
            # exact test on relabelled items: model picks fixed key vs original key
            rel = er[er.fix_action == "relabel"]
            pr = pred.reindex([x for x in rel.index if x in pred.index]); kk = key.reindex(pr.index)
            b = int((pr.values == rel.loc[pr.index].fixed_answer.values.astype(int)).sum()); c = int((pr.values == kk.values).sum())
            p = binomtest(b, b + c, 0.5).pvalue if b + c > 0 else 1.0
            p_lp = letter_prior_test(pred.reindex(u).values, pr.values.astype(int), rel.loc[pr.index].fixed_answer.values.astype(int),
                                     kk.values.astype(int), np.random.RandomState(2))
            rows.append(dict(model=model, set=tag, universe=uname, n=len(u), n_clean=int(keep.sum()), acc_orig=orig, acc_relabel=relab,
                             acc_clean=clean, d_relabel=relab - orig, d_relabel_lo=ci_r[0], d_relabel_hi=ci_r[1],
                             d_clean=clean - orig, d_clean_lo=ci_c[0], d_clean_hi=ci_c[1],
                             d_relabel_cl_lo=cl_r[0], d_relabel_cl_hi=cl_r[1], d_clean_cl_lo=cl_c[0], d_clean_cl_hi=cl_c[1],
                             relabel_picks_fixed=b, relabel_picks_orig=c, p_fixed_vs_orig=p, p_letter_prior=p_lp))
            if uname == "redux" and tag in ("en_t1",):
                df = pd.DataFrame({"uid": u, "c0": c0, "c1": c1, "keep": keep})
                df["subject"] = df.uid.str.split("/").str[0]
                for s, g in df.groupby("subject"):
                    subj_rows.append(dict(model=model, subject=s, n=len(g), acc_orig=g.c0.mean(),
                                          acc_clean=(g.c1 * g.keep).sum() / g.keep.sum(), d_clean=(g.c1 * g.keep).sum() / g.keep.sum() - g.c0.mean()))
    S = pd.DataFrame(rows)
    S["p_holm"] = np.nan
    for (st, un), g in S.groupby(["set", "universe"]):
        S.loc[g.index, "p_holm"] = holm(g.p_fixed_vs_orig.values)
        S.loc[g.index, "p_letter_prior_holm"] = holm(g.p_letter_prior.values)
    S.to_csv(P("results/consequences_scores.csv"), index=False)
    pd.DataFrame(subj_rows).to_csv(P("results/consequences_subject.csv"), index=False)
    # rankings
    R = []
    for (st, un), g in S.groupby(["set", "universe"]):
        if len(g) < 3: continue
        for alt in ["acc_relabel", "acc_clean"]:
            t, _ = kendalltau(g.acc_orig, g[alt])
            o0 = g.sort_values("acc_orig", ascending=False).model.tolist(); o1 = g.sort_values(alt, ascending=False).model.tolist()
            swaps = [(a, b) for a, b in itertools.combinations(o0, 2) if o1.index(a) > o1.index(b)]
            R.append(dict(set=st, universe=un, alt=alt, n_models=len(g), kendall_tau=t, n_swaps=len(swaps), swaps=";".join(f"{a}>{b}" for a, b in swaps),
                          top1_changed=o0[0] != o1[0]))
    pd.DataFrame(R).to_csv(P("results/consequences_rank.csv"), index=False)
    print(S[["model", "set", "universe", "acc_orig", "d_relabel", "d_clean", "relabel_picks_fixed", "relabel_picks_orig", "p_holm"]].round(4).to_string())
    if R: print(pd.DataFrame(R)[["set", "universe", "alt", "kendall_tau", "n_swaps", "swaps"]].to_string())

if __name__ == "__main__":
    main()
