"""Round 6 (meta item 5, R1-W6): difficulty-matched placebo for the translation repair probe, reported as the main result.
Statistic (as in make_numbers.py): dd = (ok - no-key accuracy gap on MMMLU zh/fr) - (same gap in English), five local
models, items common to all runs. Repair of no-key items in translation predicts dd < 0, but any harder-than-average item
set also shrinks in translation (translated copies are harder, which compresses gaps).
Placebo: draw ok items matched to the no-key items on leaderboard difficulty (share of the 69 Open LLM Leaderboard models
correct under the published key; deciles over the common items; this difficulty comes from other models than the five
probe models), and compute the same dd for (remaining ok items) vs (matched ok items), where no repair can happen.
Excess = observed dd - placebo dd, with a joint bootstrap: each replicate resamples ok and no-key items and draws a fresh
matched placebo set from the resampled ok items (2,000 replicates). Also: gap-compression ratios (translated gap / English
gap) for no-key and placebo, and the per-cell (model x language) excess.
Output results/translation_placebo.json"""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
ML = ["Qwen2.5-0.5B-Instruct", "Qwen2.5-1.5B-Instruct", "SmolLM2-1.7B-Instruct", "Qwen2.5-3B-Instruct", "Qwen2.5-7B-Instruct"]
TAGS = ["mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"]

def corr(model, tag):
    pr = pd.read_parquet(P(f"results/preds/{model}/{tag}.parquet")).set_index("uid").pred
    k = pd.read_parquet(P(f"data/items/key_{tag.rsplit('_', 1)[0]}.parquet")).set_index("uid").answer_idx
    return (pr == k.reindex(pr.index)).astype(float)

def main():
    er = pd.read_parquet(P("data/errata/errata.parquet")); rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    nokey = set(er[er.fix_action == "drop"].uid); okset = set(rx[rx.error_type == "ok"].uid)
    CE = pd.concat({m: corr(m, "en_t1") for m in ML}, axis=1); CM = pd.concat({(m, t): corr(m, t) for m in ML for t in TAGS}, axis=1)
    common = CE.dropna().index.intersection(CM.dropna().index)
    okI = np.array([u for u in common if u in okset]); nkI = np.array([u for u in common if u in nokey])
    E, M = CE.values, CM.values; ix = {u: i for i, u in enumerate(CE.index)}; jx = {u: i for i, u in enumerate(CM.index)}
    Eo, En = E[[ix[u] for u in okI]], E[[ix[u] for u in nkI]]; Mo, Mn = M[[jx[u] for u in okI]], M[[jx[u] for u in nkI]]
    def dd(Ea, Eb, Ma, Mb): return 100 * ((Ma.mean() - Mb.mean()) - (Ea.mean() - Eb.mean()))
    def ratio(Ea, Eb, Ma, Mb): return (Ma.mean() - Mb.mean()) / (Ea.mean() - Eb.mean())
    obs = dd(Eo, En, Mo, Mn); obs_ratio = ratio(Eo, En, Mo, Mn)
    # leaderboard difficulty (69 models; published key)
    can = pd.read_parquet(P("data/items/canonical.parquet")); uid = can.uid.values; key = can.answer.values.astype(int)
    man = json.load(open(P("data/olb/manifest.json"))); PR = []
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000: continue
        PR.append(d.reindex(uid)[["llA", "llB", "llC", "llD"]].values.argmax(1))
    diff = pd.Series((np.stack(PR) == key).mean(0), index=uid)
    dec = pd.qcut(diff.loc[common].rank(method="first"), 10, labels=False)
    okdec, nkdec = dec.loc[okI].values, dec.loc[nkI].values
    rng = np.random.RandomState(20261119)
    def placebo(io_pool, need_by_dec):
        pick = []
        for b, c in need_by_dec.items():
            pool = io_pool[okdec[io_pool] == b]
            if c and len(pool): pick += list(rng.choice(pool, min(c, len(pool)), replace=False))
        pick = np.array(pick, int); rest = np.setdiff1d(io_pool, pick)
        return rest, pick
    need = pd.Series(nkdec).value_counts().to_dict()
    PL, PLr = [], []
    for _ in range(2000):
        rest, pick = placebo(np.arange(len(okI)), need)
        PL.append(dd(Eo[rest], Eo[pick], Mo[rest], Mo[pick])); PLr.append(ratio(Eo[rest], Eo[pick], Mo[rest], Mo[pick]))
    PL, PLr = np.array(PL), np.array(PLr)
    # joint bootstrap of the excess: resample items, then draw the placebo inside the replicate
    EX = []
    for _ in range(2000):
        io = rng.randint(0, len(okI), len(okI)); ik = rng.randint(0, len(nkI), len(nkI))
        o_b = dd(Eo[io], En[ik], Mo[io], Mn[ik])
        nb = pd.Series(nkdec[ik]).value_counts().to_dict(); pool = np.unique(io)
        rest, pick = placebo(pool, nb); p_b = dd(Eo[rest], Eo[pick], Mo[rest], Mo[pick])
        EX.append(o_b - p_b)
    EX = np.array(EX)
    # per cell (model x language): observed minus placebo mean
    cells = []
    for j, (m, t) in enumerate(CM.columns):
        i = ML.index(m); oc = 100 * ((Mo[:, j].mean() - Mn[:, j].mean()) - (Eo[:, i].mean() - En[:, i].mean())); pc = []
        for _ in range(300):
            rest, pick = placebo(np.arange(len(okI)), need)
            pc.append(100 * ((Mo[rest, j].mean() - Mo[pick, j].mean()) - (Eo[rest, i].mean() - Eo[pick, i].mean())))
        cells.append(dict(model=m, lang=t, observed=float(oc), placebo_mean=float(np.mean(pc)), excess=float(oc - np.mean(pc))))
    out = dict(n_ok=int(len(okI)), n_nokey=int(len(nkI)), n_models=len(ML), observed_dd=float(obs), observed_ratio=float(obs_ratio),
               gap_en=float(100 * (Eo.mean() - En.mean())), gap_ml=float(100 * (Mo.mean() - Mn.mean())),
               difficulty_nokey=float(diff.loc[nkI].mean()), difficulty_ok=float(diff.loc[okI].mean()),
               placebo_dd_mean=float(PL.mean()), placebo_dd_ci95=[float(np.percentile(PL, 2.5)), float(np.percentile(PL, 97.5))],
               placebo_ratio_mean=float(PLr.mean()), placebo_ratio_ci95=[float(np.percentile(PLr, 2.5)), float(np.percentile(PLr, 97.5))],
               share_placebo_le_observed=float(np.mean(PL <= obs)),
               excess=float(obs - PL.mean()), excess_ci95=[float(np.percentile(EX, 2.5)), float(np.percentile(EX, 97.5))],
               cells=cells, n_cells_excess_negative=int(sum(c["excess"] < 0 for c in cells)),
               cell_excess_min=float(min(c["excess"] for c in cells)), cell_excess_max=float(max(c["excess"] for c in cells)))
    json.dump(out, open(P("results/translation_placebo.json"), "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "cells"}, indent=1))

if __name__ == "__main__":
    main()
