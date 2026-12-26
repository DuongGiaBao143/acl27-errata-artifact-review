"""Round 4: every consequence estimate recomputed with only the corrections that the LLM adjudication upholds
(results/adjudication.csv, final == "corrected"). Corrections the adjudicators reject keep the published key; items they
judge to have no correct option ("neither") or leave unresolved are dropped under CLEAN, like the no-key flags.
Label sets:  RELABEL_U = published key, upheld items relabelled;  CLEAN_U = RELABEL_U minus no-key flags minus neither/unresolved.
The original (all-100) numbers are in results/olb_rank.json and results/consequences_scores.csv; this script recomputes the
same quantities side by side (same code paths, RNG seeds fixed here). LLM adjudication, not human adjudication.
Outputs results/upheld_consequences.json"""
import os, glob, json, itertools
import numpy as np, pandas as pd
from scipy.stats import spearmanr, kendalltau
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

def main():
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid")
    up = set(A.index[A.final == "corrected"]); cons = set(A.index[(A.haiku == "corrected") & (A.codex == "corrected")]); rej = set(A.index[A.final == "original"]); bad = set(A.index[A.final.isin(["neither", "unresolved"])])
    can = pd.read_parquet(P("data/items/canonical.parquet")); er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    uid = can.uid.values; key = can.answer.values.astype(int); pos = {u: i for i, u in enumerate(uid)}
    sets = {}
    for name, relset, dropextra in [("all", set(er.index[er.fix_action == "relabel"]), set()), ("upheld", up, bad), ("consensus", cons, bad)]:
        fx = key.copy(); dr = np.zeros(len(uid), bool); isrel = np.zeros(len(uid), bool)
        for u, r in er.iterrows():
            i = pos[u]
            if r.fix_action == "relabel":
                if u in relset: fx[i] = int(r.fixed_answer); isrel[i] = True
                elif u in dropextra: dr[i] = True
            else: dr[i] = True
        sets[name] = (fx, dr, isrel)
    inredux = np.isin(uid, list(set(rx.uid) | set(er.index)))
    subj = np.array([u.split("/")[0] for u in uid]); subs = np.unique(subj[inredux])
    idx_by = {s: np.where(inredux & (subj == s))[0] for s in subs}
    # ---- Open LLM Leaderboard predictions (same loading as olb_rerank.py)
    man = json.load(open(P("data/olb/manifest.json"))); models, PRs = [], []
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000: continue
        d = d.reindex(uid); PRs.append(d[["llA", "llB", "llC", "llD"]].values.argmax(1)); models.append(m)
    PR = np.stack(PRs); C0 = PR == key
    out = dict(n_consensus=len(cons), n_upheld=len(up), n_rejected=len(rej), n_neither_or_unresolved=len(bad), n_models=len(models))
    def swaps(a0, a1):
        return sum(1 for a, b in itertools.combinations(range(len(a0)), 2) if np.sign(a0[a] - a0[b]) * np.sign(a1[a] - a1[b]) < 0)
    for name, (fx, dr, isrel) in sets.items():
        o = {}; C1 = PR == fx
        for un, mask in [("redux", inredux), ("full", np.ones(len(uid), bool))]:
            a0 = C0[:, mask].mean(1); ar = C1[:, mask].mean(1); ac = (C1 & ~dr)[:, mask].sum(1) / (mask & ~dr).sum()
            o[un] = dict(relabel_mean_pts=100 * float((ar - a0).mean()), relabel_max_pts=100 * float((ar - a0).max()),
                         clean_mean_pts=100 * float((ac - a0).mean()), clean_max_pts=100 * float((ac - a0).max()),
                         rho_relabel=float(spearmanr(a0, ar - a0)[0]), relabel_swaps=swaps(a0, ar), clean_swaps=swaps(a0, ac),
                         kendall_min=float(min(kendalltau(a0, ar)[0], kendalltau(a0, ac)[0])))
        # rho CIs: models bootstrap (2,000) and subject-cluster bootstrap (1,000), Redux subset, relabel
        rng = np.random.RandomState(4); a0 = C0[:, inredux].mean(1); d = C1[:, inredux].mean(1) - a0; v = []
        for _ in range(2000):
            i = rng.choice(len(a0), len(a0), replace=True)
            if len(set(i)) > 3: v.append(spearmanr(a0[i], d[i])[0])
        o["rho_relabel_ci_models"] = [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
        v = []
        for _ in range(1000):
            pk = np.concatenate([idx_by[x] for x in rng.choice(subs, len(subs), replace=True)])
            b0 = C0[:, pk].mean(1); v.append(spearmanr(b0, C1[:, pk].mean(1) - b0)[0])
        o["rho_relabel_ci_subjects"] = [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
        # coverage reweighting (as olb_rerank.py (c))
        nsub = pd.Series(subj).value_counts(); W = nsub / nsub.sum(); rw = []
        for k in range(len(models)):
            rw.append(100 * sum(W[s] * ((PR[k, idx_by[s]] == fx[idx_by[s]]).mean() - (PR[k, idx_by[s]] == key[idx_by[s]]).mean()) for s in subs))
        o["full_relabel_reweighted"] = dict(mean_pts=float(np.mean(rw)), max_pts=float(np.max(rw)))
        # relabel swap placebo on the Redux subset: relabel as many random ok items as there are relabels in this set
        okr = np.where(~(dr | isrel) & inredux & ~np.isin(uid, list(er.index)))[0]; A0 = C0[:, inredux].mean(1); sws = []
        for _ in range(200):
            pk = rng.choice(okr, int(isrel.sum()), replace=False); k2 = key.copy(); k2[pk] = (key[pk] + rng.randint(1, 4, len(pk))) % 4
            sws.append(swaps(A0, (PR[:, inredux] == k2[inredux]).mean(1)))
        o["placebo_relabel_swaps_redux"] = dict(mean=float(np.mean(sws)), p95=float(np.percentile(sws, 95)),
                                                p=float(np.mean(np.array(sws) >= o["redux"]["relabel_swaps"])))
        # difficulty-matched removal placebo for CLEAN on the Redux subset (as olb_rerank.py): drop as many ok items as this
        # set drops, matched on difficulty (share of models correct under the published key), and count swaps
        # as olb_rerank.py: drop as many ok items as there are errata (dropped or relabelled) in this set
        diff = C0.mean(0); er_idx = np.where((dr | isrel) & inredux)[0]
        ok_idx = np.where(~(dr | isrel) & inredux & ~np.isin(uid, list(er.index)))[0]
        bins = np.linspace(0, 1, 11); eb = np.clip(np.digitize(diff[er_idx], bins) - 1, 0, 9); ob = np.clip(np.digitize(diff[ok_idx], bins) - 1, 0, 9)
        sw_m = []
        for _ in range(200):
            pk = []
            for b in range(10):
                need = int((eb == b).sum()); pool = ok_idx[ob == b]
                if need: pk += list(rng.choice(pool, min(need, len(pool)), replace=False))
            d2 = np.zeros(len(uid), bool); d2[pk] = True
            sw_m.append(swaps(A0, C0[:, inredux & ~d2].mean(1)))
        o["placebo_matched_clean_swaps_redux"] = dict(mean=float(np.mean(sw_m)), p95=float(np.percentile(sw_m, 95)),
                                                      p=float(np.mean(np.array(sw_m) >= o["redux"]["clean_swaps"])))
        rel_idx = np.where(isrel)[0]
        o["picks_fixed"] = int((PR[:, rel_idx] == fx[rel_idx]).sum()); o["picks_orig"] = int((PR[:, rel_idx] == key[rel_idx]).sum())
        out[name] = o
    # model picks on the corrections the adjudicators REJECT (do models side with the published key there?)
    ri = np.array([pos[u] for u in sorted(rej)]); fr = np.array([int(er.at[u, "fixed_answer"]) for u in sorted(rej)])
    out["rejected_picks_fixed"] = int((PR[:, ri] == fr).sum()); out["rejected_picks_orig"] = int((PR[:, ri] == key[ri]).sum())
    # ---- local models (results/preds/<model>/en_t1.parquet), Redux-covered English items, subject-cluster CIs
    loc = {}
    U = [u for u in uid[inredux]]
    for f in sorted(glob.glob(P("results/preds/*/en_t1.parquet"))):
        m = f.split("/")[-2]; pr = pd.read_parquet(f).set_index("uid")["pred"].reindex(U).values
        ii = np.array([pos[u] for u in U]); k0 = key[ii]; sj = subj[ii]; r = {}
        for name, (fx, dr, isrel) in sets.items():
            c0 = pr == k0; c1 = pr == fx[ii]; keep = ~dr[ii]
            dR = c1.mean() - c0.mean(); dC = (c1 & keep).sum() / keep.sum() - c0.mean()
            rng = np.random.RandomState(5); by = {s: np.where(sj == s)[0] for s in np.unique(sj)}; DR, DC = [], []
            for _ in range(2000):
                pk = np.concatenate([by[s] for s in rng.choice(list(by), len(by), replace=True)])
                DR.append(c1[pk].mean() - c0[pk].mean()); DC.append((c1[pk] & keep[pk]).sum() / keep[pk].sum() - c0[pk].mean())
            r[name] = dict(d_relabel_pts=100 * dR, d_relabel_ci=[100 * float(np.percentile(DR, 2.5)), 100 * float(np.percentile(DR, 97.5))],
                           d_clean_pts=100 * dC, d_clean_ci=[100 * float(np.percentile(DC, 2.5)), 100 * float(np.percentile(DC, 97.5))])
        loc[m] = r
    out["local"] = loc
    for name in sets:
        out[f"local_{name}_relabel_range"] = [min(v[name]["d_relabel_pts"] for v in loc.values()), max(v[name]["d_relabel_pts"] for v in loc.values())]
        out[f"local_{name}_clean_range"] = [min(v[name]["d_clean_pts"] for v in loc.values()), max(v[name]["d_clean_pts"] for v in loc.values())]
        out[f"local_{name}_relabel_ci_incl0"] = int(sum(v[name]["d_relabel_ci"][0] <= 0 for v in loc.values()))
    # ---- harness view: EvalScope applies which corrections? lighteval's cost = OLB Redux relabel gain (above)
    ev = pd.read_csv(P("results/evalscope_items.csv")).set_index("uid")
    out["evalscope_applied_upheld"] = int(ev.applied.reindex(sorted(up)).sum())
    out["evalscope_applied_rejected"] = int(ev.applied.reindex(sorted(rej)).sum())
    out["evalscope_applied_bad"] = int(ev.applied.reindex(sorted(bad)).sum())
    # ---- propagation: live share of UPHELD wrong keys among surviving pairs
    it = pd.read_parquet(P("results/propagation_items.parquet")); rp = it[(it.fix_action == "relabel") & (it.status != "removed")]
    ru = rp[rp.uid.isin(up)]
    out["upheld_pairs"] = int(len(ru)); out["upheld_pairs_pub_pct"] = 100 * float((ru.status == "preserved").mean())
    out["upheld_pairs_fwd"] = int((ru.status == "forwarded").sum())
    fw = rp[rp.status == "forwarded"]
    out["forwarded_uids"] = {u: A.at[u, "final"] for u in sorted(fw.uid.unique())}
    json.dump(out, open(P("results/upheld_consequences.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "local"}, indent=1))

if __name__ == "__main__":
    main()
