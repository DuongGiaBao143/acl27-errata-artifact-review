"""Re-score Open LLM Leaderboard v1 per-item MMLU predictions (5-shot, lm-eval-harness, original keys)
under errata-forwarded keys, on full MMLU (14,042) and on the MMLU-Redux subset.
Outputs results/olb_scores.csv, results/olb_rank.json, results/olb_pairs.csv"""
import os, glob, json, itertools
import numpy as np, pandas as pd
from scipy.stats import kendalltau, spearmanr, binomtest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
rng = np.random.RandomState(0)

def main():
    can = pd.read_parquet(P("data/items/canonical.parquet"))
    er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    uid = can.uid.values; key = can.answer.values.astype(int)
    fixed = key.copy(); drop = np.zeros(len(can), bool); isrel = np.zeros(len(can), bool)
    pos = {u: i for i, u in enumerate(uid)}
    for u, r in er.iterrows():
        i = pos[u]
        if r.fix_action == "relabel": fixed[i] = int(r.fixed_answer); isrel[i] = True
        else: drop[i] = True
    inredux = np.isin(uid, list(set(rx.uid) | set(er.index)))
    rows, preds = [], {}
    man = json.load(open(P("data/olb/manifest.json")))
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000: continue
        d = d.reindex(uid)
        ll = d[["llA", "llB", "llC", "llD"]].values; pr = ll.argmax(1)
        gv = d.gold.values; gm = gv >= 0
        gold_ok = float((gv[gm] == key[gm]).mean()) if gm.any() else float("nan")  # newer detail files carry no gold index
        preds[m] = pr
        c0 = pr == key; c1 = pr == fixed
        for un, mask in [("full", np.ones(len(uid), bool)), ("redux", inredux)]:
            o = c0[mask].mean(); r_ = c1[mask].mean(); cl = c1[mask & ~drop].mean()
            rows.append(dict(model=m, universe=un, n=int(mask.sum()), acc_orig=o, acc_relabel=r_, acc_clean=cl, d_relabel=r_ - o, d_clean=cl - o,
                             picks_fixed=int((pr[isrel] == fixed[isrel]).sum()), picks_orig=int((pr[isrel] == key[isrel]).sum()), gold_agrees=gold_ok))
    S = pd.DataFrame(rows); S.to_csv(P("results/olb_scores.csv"), index=False)
    out = {}
    for un, g in S.groupby("universe"):
        g = g.set_index("model")
        for alt in ["acc_relabel", "acc_clean"]:
            t = kendalltau(g.acc_orig, g[alt])[0]
            r0 = g.acc_orig.rank(ascending=False, method="min"); r1 = g[alt].rank(ascending=False, method="min")
            pairs = list(itertools.combinations(g.index, 2))
            sw = [(a, b) for a, b in pairs if np.sign(g.acc_orig[a] - g.acc_orig[b]) * np.sign(g[alt][a] - g[alt][b]) < 0]
            out[f"{un}/{alt}"] = dict(n_models=len(g), kendall_tau=t, n_pairs=len(pairs), n_swaps=len(sw),
                                      max_rank_shift=int((r0 - r1).abs().max()), n_models_moved=int(((r0 - r1).abs() > 0).sum()),
                                      mean_delta_pts=100 * float((g[alt] - g.acc_orig).mean()),
                                      min_delta_pts=100 * float((g[alt] - g.acc_orig).min()), max_delta_pts=100 * float((g[alt] - g.acc_orig).max()),
                                      spearman_delta_vs_acc=float(spearmanr(g.acc_orig, g[alt] - g.acc_orig)[0]),
                                      swaps=[f"{a} vs {b}" for a, b in sw])
    # sampling-noise baseline: how often would a swapped pair flip under an item bootstrap of the ORIGINAL key?
    g = S[S.universe == "full"].set_index("model"); models = list(g.index)
    PR = np.stack([preds[m] for m in models]); C0 = (PR == key).astype(float); C1 = ((PR == fixed) & ~drop).astype(float)
    sw = [tuple(s.split(" vs ")) for s in out["full/acc_clean"]["swaps"]]
    pr_rows = []
    for a, b in sw:
        ia, ib = models.index(a), models.index(b)
        diff0 = C0[ia].mean() - C0[ib].mean()
        flips = 0
        for _ in range(1000):
            i = rng.randint(0, C0.shape[1], C0.shape[1])
            flips += np.sign(C0[ia, i].mean() - C0[ib, i].mean()) != np.sign(diff0)
        pr_rows.append(dict(a=a, b=b, acc_orig_a=g.acc_orig[a], acc_orig_b=g.acc_orig[b], acc_clean_a=g.acc_clean[a], acc_clean_b=g.acc_clean[b],
                            gap_orig_pts=100 * diff0, boot_flip_rate=flips / 1000))
    pd.DataFrame(pr_rows).to_csv(P("results/olb_pairs.csv"), index=False)
    # placebo control: drop the same number of RANDOM ok items (no relabel); swaps from that alone, per universe
    from scipy.stats import kendalltau as _kt
    for un, mask in [("full", np.ones(C0.shape[1], bool)), ("redux", inredux)]:
        okidx = np.where(~(drop | isrel) & mask)[0]; n_er = int((drop | isrel).sum())
        A0 = C0[:, mask].mean(1); sw_pl, dm_pl, rho_pl = [], [], []
        for _ in range(200):
            dr = np.zeros(C0.shape[1], bool); dr[rng.choice(okidx, n_er, replace=False)] = True
            A1 = C0[:, mask & ~dr].mean(1)
            sw_pl.append(sum(1 for a, b in itertools.combinations(range(len(models)), 2) if np.sign(A0[a] - A0[b]) * np.sign(A1[a] - A1[b]) < 0))
            dm_pl.append(100 * float(np.mean(A1 - A0))); rho_pl.append(spearmanr(A0, A1 - A0)[0])
        out[f"placebo_{un}"] = dict(draws=200, swaps_mean=float(np.mean(sw_pl)), swaps_p95=float(np.percentile(sw_pl, 95)), swaps_max=int(np.max(sw_pl)),
                                    delta_mean_pts=float(np.mean(dm_pl)), rho_mean=float(np.nanmean(rho_pl)), rho_p95=float(np.nanpercentile(rho_pl, 95)),
                                    p_rho_ge_observed=float(np.mean(np.array(rho_pl) >= out[f"{un}/acc_clean"]["spearman_delta_vs_acc"])), p_swaps_ge_observed=float(np.mean(np.array(sw_pl) >= out[f"{un}/acc_clean"]["n_swaps"])))
    # difficulty-matched placebo: drop random ok items whose difficulty (share of models correct) matches the errata
    diff = C0.mean(0)
    for un, mask in [("full", np.ones(C0.shape[1], bool)), ("redux", inredux)]:
        er_idx = np.where((drop | isrel) & mask)[0]; ok_idx = np.where(~(drop | isrel) & mask)[0]
        bins = np.linspace(0, 1, 11); eb = np.clip(np.digitize(diff[er_idx], bins) - 1, 0, 9); ob = np.clip(np.digitize(diff[ok_idx], bins) - 1, 0, 9)
        A0 = C0[:, mask].mean(1); rho_m, sw_m = [], []
        for _ in range(200):
            pick = []
            for b in range(10):
                need = int((eb == b).sum()); pool = ok_idx[ob == b]
                if need: pick += list(rng.choice(pool, min(need, len(pool)), replace=False))
            dr = np.zeros(C0.shape[1], bool); dr[pick] = True
            A1 = C0[:, mask & ~dr].mean(1)
            rho_m.append(spearmanr(A0, A1 - A0)[0])
            sw_m.append(sum(1 for a, b in itertools.combinations(range(len(models)), 2) if np.sign(A0[a] - A0[b]) * np.sign(A1[a] - A1[b]) < 0))
        out[f"placebo_matched_{un}"] = dict(rho_mean=float(np.nanmean(rho_m)), rho_p95=float(np.nanpercentile(rho_m, 95)),
                                            p_rho_ge_observed=float(np.mean(np.array(rho_m) >= out[f"{un}/acc_clean"]["spearman_delta_vs_acc"])),
                                            swaps_mean=float(np.mean(sw_m)), swaps_p95=float(np.percentile(sw_m, 95)),
                                            p_swaps_ge_observed=float(np.mean(np.array(sw_m) >= out[f"{un}/acc_clean"]["n_swaps"])))
    # relabel-only rho needs no placebo (no items removed); above-chance subset; bootstrap CI over models; leave-virology-out
    G = S[S.universe == "redux"].set_index("model")
    above = G[G.acc_orig >= 0.35]
    def rho_ci(g, col, B=2000):
        v = []; idx = np.arange(len(g))
        for _ in range(B):
            i = rng.choice(idx, len(idx), replace=True)
            if len(set(i)) > 3: v.append(spearmanr(g.acc_orig.values[i], g[col].values[i])[0])
        return [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
    out["rho_extra"] = dict(
        relabel_all=float(spearmanr(G.acc_orig, G.d_relabel)[0]), relabel_all_ci=rho_ci(G, "d_relabel"),
        clean_all_ci=rho_ci(G, "d_clean"),
        n_above=int(len(above)), clean_above=float(spearmanr(above.acc_orig, above.d_clean)[0]), clean_above_ci=rho_ci(above, "d_clean"),
        relabel_above=float(spearmanr(above.acc_orig, above.d_relabel)[0]),
        n_chance=int((G.acc_orig < 0.35).sum()))
    # subject-cluster bootstrap of rho (items resampled by subject, models fixed)
    subj = np.array([u.split("/")[0] for u in uid]); subs = np.unique(subj[inredux])
    idx_by = {sname: np.where(inredux & (subj == sname))[0] for sname in subs}
    A_all = []
    for _ in range(1000):
        pick = np.concatenate([idx_by[x] for x in rng.choice(subs, len(subs), replace=True)])
        a0 = (PR[:, pick] == key[pick]).mean(1)
        a1r = (PR[:, pick] == fixed[pick]).mean(1)
        keep = ~drop[pick]; a1c = ((PR[:, pick] == fixed[pick]) & keep).sum(1) / max(1, keep.sum())
        A_all.append((spearmanr(a0, a1r - a0)[0], spearmanr(a0, a1c - a0)[0]))
    A_all = np.array(A_all)
    out["rho_cluster_ci"] = dict(relabel=[float(np.nanpercentile(A_all[:, 0], 2.5)), float(np.nanpercentile(A_all[:, 0], 97.5))],
                                 clean=[float(np.nanpercentile(A_all[:, 1], 2.5)), float(np.nanpercentile(A_all[:, 1], 97.5))])
    # relabel placebo: relabel 100 random ok items to a random other option (no removal)
    okr = np.where(~(drop | isrel) & inredux)[0]; rp = []
    A0r = (PR[:, inredux] == key[inredux]).mean(1)
    for _ in range(200):
        pick = rng.choice(okr, int(isrel.sum()), replace=False); k2 = key.copy()
        k2[pick] = (key[pick] + rng.randint(1, 4, len(pick))) % 4
        A1r = (PR[:, inredux] == k2[inredux]).mean(1); rp.append(spearmanr(A0r, A1r - A0r)[0])
    out["placebo_relabel"] = dict(rho_mean=float(np.nanmean(rp)), rho_p95=float(np.nanpercentile(rp, 95)))
    # leave-virology-out (virology holds a third of the wrong-key errata)
    nv = np.array([not u.startswith("virology/") for u in uid])
    m2 = inredux & nv
    dv = [(c1[m2 & ~drop].mean() - c0[m2].mean()) for c0, c1 in zip(C0.astype(bool), C1.astype(bool))] if False else None
    lv = []
    for k, m in enumerate(models):
        pr = PR[k]; a0 = (pr == key)[m2].mean(); a1 = ((pr == fixed) & ~drop)[m2].sum() / (m2 & ~drop).sum()
        lv.append((m, a0, a1 - a0))
    LV = pd.DataFrame(lv, columns=["model", "acc", "d"])
    out["leave_virology_out"] = dict(mean_delta_pts=100 * float(LV.d.mean()), rho=float(spearmanr(LV.acc, LV.d)[0]))
    lr = []
    for k, m in enumerate(models):
        pr = PR[k]; a0 = (pr == key)[m2].mean(); a1 = (pr == fixed)[m2].mean(); lr.append((a0, a1 - a0))
    lr = np.array(lr)
    out["leave_virology_out_relabel"] = dict(mean_delta_pts=100 * float(lr[:, 1].mean()), rho=float(spearmanr(lr[:, 0], lr[:, 1])[0]))
    # aggregate: do models prefer the Redux-corrected key? (validation of the corrections)
    tot_f = int(S[S.universe == "full"].picks_fixed.sum()); tot_o = int(S[S.universe == "full"].picks_orig.sum())
    out["picks_fixed_total"] = tot_f; out["picks_orig_total"] = tot_o
    out["n_models_prefer_fixed"] = int((S[S.universe == "full"].picks_fixed > S[S.universe == "full"].picks_orig).sum())
    out["gold_agreement_min"] = float(S.gold_agrees.min())
    # CI of the relabel rho among above-chance models (separate RNG so earlier draws are unchanged)
    r2 = np.random.RandomState(1); v = []; idx = np.arange(len(above))
    for _ in range(2000):
        i = r2.choice(idx, len(idx), replace=True)
        if len(set(i)) > 3: v.append(spearmanr(above.acc_orig.values[i], above.d_relabel.values[i])[0])
    out["rho_extra"]["relabel_above_ci"] = [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
    # ---- round-3 additions (separate RNG, so every number above is unchanged) ----
    r3 = np.random.RandomState(3)
    # (a) swap placebo for RELABEL (R1-W5, R3-W6): relabel |relabel errata| random ok items to a random other option
    for un, mask in [("redux", inredux), ("full", np.ones(len(uid), bool))]:
        okr_ = np.where(~(drop | isrel) & mask)[0]; A0_ = (PR[:, mask] == key[mask]).mean(1); sws = []
        for _ in range(200):
            pick = r3.choice(okr_, int(isrel.sum()), replace=False); k2 = key.copy(); k2[pick] = (key[pick] + r3.randint(1, 4, len(pick))) % 4
            A1_ = (PR[:, mask] == k2[mask]).mean(1)
            sws.append(sum(1 for a, b in itertools.combinations(range(len(models)), 2) if np.sign(A0_[a] - A0_[b]) * np.sign(A1_[a] - A1_[b]) < 0))
        out[f"placebo_relabel_swaps_{un}"] = dict(draws=200, observed=out[f"{un}/acc_relabel"]["n_swaps"], swaps_mean=float(np.mean(sws)),
                                                   swaps_p95=float(np.percentile(sws, 95)), p_swaps_ge_observed=float(np.mean(np.array(sws) >= out[f"{un}/acc_relabel"]["n_swaps"])))
    # (b) leave-one-subject-out (jackknife) range of the relabel rho on the Redux subset (R1-W8)
    jk = []
    for sname in subs:
        mk = inredux & (subj != sname)
        a0 = (PR[:, mk] == key[mk]).mean(1); a1 = (PR[:, mk] == fixed[mk]).mean(1); jk.append(spearmanr(a0, a1 - a0)[0])
    out["rho_relabel_jackknife"] = dict(min=float(np.nanmin(jk)), max=float(np.nanmax(jk)), argmin=str(subs[int(np.nanargmin(jk))]), n_subjects=len(subs))
    # (c) coverage: Redux audited 100 items per subject (40.6% of MMLU); full-MMLU relabel gain if each subject's audited error
    #     rate held for the whole subject (subject-size reweighting of the per-subject Redux gain) (R1-W5)
    nsub = pd.Series(subj).value_counts(); W = (nsub / nsub.sum())
    rw = []
    for k in range(len(models)):
        g_s = {sname: ((PR[k, idx_by[sname]] == fixed[idx_by[sname]]).mean() - (PR[k, idx_by[sname]] == key[idx_by[sname]]).mean()) for sname in subs}
        rw.append(100 * sum(W[sname] * g_s[sname] for sname in subs))
    out["full_relabel_reweighted"] = dict(mean_pts=float(np.mean(rw)), max_pts=float(np.max(rw)), coverage=float(inredux.mean()))
    # (d) difficulty-matched removal placebo with difficulty computed under the corrected key (R1-W2.3)
    C1f = (PR == fixed).astype(float); diff_c = C1f.mean(0); mask = inredux
    er_idx = np.where((drop | isrel) & mask)[0]; ok_idx = np.where(~(drop | isrel) & mask)[0]
    bins = np.linspace(0, 1, 11); eb = np.clip(np.digitize(diff_c[er_idx], bins) - 1, 0, 9); ob = np.clip(np.digitize(diff_c[ok_idx], bins) - 1, 0, 9)
    A0 = C0[:, mask].mean(1); rho_m, sw_m = [], []
    for _ in range(200):
        pick = []
        for b in range(10):
            need = int((eb == b).sum()); pool = ok_idx[ob == b]
            if need: pick += list(r3.choice(pool, min(need, len(pool)), replace=False))
        dr = np.zeros(C0.shape[1], bool); dr[pick] = True; A1 = C0[:, mask & ~dr].mean(1)
        rho_m.append(spearmanr(A0, A1 - A0)[0])
        sw_m.append(sum(1 for a, b in itertools.combinations(range(len(models)), 2) if np.sign(A0[a] - A0[b]) * np.sign(A1[a] - A1[b]) < 0))
    out["placebo_matched_redux_corrkey"] = dict(rho_mean=float(np.nanmean(rho_m)), rho_p95=float(np.nanpercentile(rho_m, 95)),
                                                swaps_mean=float(np.mean(sw_m)), swaps_p95=float(np.percentile(sw_m, 95)),
                                                p_swaps_ge_observed=float(np.mean(np.array(sw_m) >= out["redux/acc_clean"]["n_swaps"])))
    out["bootstrap_counts"] = dict(model_bootstrap_rho=2000, subject_cluster_rho=1000, pair_flip=1000, placebos=200)
    json.dump(out, open(P("results/olb_rank.json"), "w"), indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "swaps"}) for k, v in out.items()}, indent=1))

if __name__ == "__main__":
    main()
