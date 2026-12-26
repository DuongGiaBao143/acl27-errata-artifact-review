"""Round 5 (R1-W3, R3-W5): bounds instead of non-rejection for the 'no aggregate effect' claims. Margins were set in this
revision (after the round-4 estimates were known), not pre-registered; we state this in the paper.
(a) Per-model full-MMLU accuracy change (RELABEL and CLEAN) for the consensus (68) and tie-broken (79) upheld sets, with a
    subject-cluster bootstrap (1,000) 90% CI; TOST equivalence with margin +-1 accuracy point (a model's change is
    'equivalent to zero' at alpha=.05 iff its 90% CI lies inside (-1, 1)).
(b) Ranking: discordant model pairs (swaps) among the 69 leaderboard models on the Redux subset, observed minus the
    placebo mean (results/upheld_consequences.json), with a subject-cluster bootstrap 90% CI for the observed swaps; margin
    = 1% of the 2,346 model pairs. One-sided test that the excess exceeds the margin.
Outputs results/equivalence.json"""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)

def swaps(a0, a1):
    d0 = np.sign(a0[:, None] - a0[None, :]); d1 = np.sign(a1[:, None] - a1[None, :])
    return int((np.triu(d0 * d1 < 0, 1)).sum())

def main():
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid")
    sets = {"consensus": set(A.index[(A.haiku == "corrected") & (A.codex == "corrected")]), "upheld": set(A.index[A.final == "corrected"])}
    bad = set(A.index[A.final.isin(["neither", "unresolved"])])
    can = pd.read_parquet(P("data/items/canonical.parquet")); er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    uid = can.uid.values; key = can.answer.values.astype(int); pos = {u: i for i, u in enumerate(uid)}
    subj = np.array([u.split("/")[0] for u in uid]); subs = np.unique(subj)
    inredux = np.isin(uid, list(set(rx.uid) | set(er.index)))
    man = json.load(open(P("data/olb/manifest.json"))); PRs = []
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000: continue
        PRs.append(d.reindex(uid)[["llA", "llB", "llC", "llD"]].values.argmax(1))
    PR = np.stack(PRs); C0 = PR == key; nM = len(PR); npairs = nM * (nM - 1) // 2
    U = json.load(open(P("results/upheld_consequences.json"))); out = dict(n_models=nM, n_pairs=npairs, margin_pts=1.0, margin_swaps=round(0.01 * npairs))
    by_full = {s: np.where(subj == s)[0] for s in subs}; by_rx = {s: np.where((subj == s) & inredux)[0] for s in subs if ((subj == s) & inredux).any()}
    for name, relset in sets.items():
        fx = key.copy(); dr = np.zeros(len(uid), bool)
        for u, r in er.iterrows():
            i = pos[u]
            if r.fix_action == "relabel":
                if u in relset: fx[i] = int(r.fixed_answer)
                elif u in bad: dr[i] = True
            else: dr[i] = True
        C1 = PR == fx; rng = np.random.RandomState(11); o = {}
        for lab, keep in [("relabel", np.ones(len(uid), bool)), ("clean", ~dr)]:
            est = (C1 & keep).sum(1) / keep.sum() - C0.mean(1)
            B = []
            for _ in range(1000):
                pk = np.concatenate([by_full[s] for s in rng.choice(subs, len(subs), replace=True)])
                B.append((C1[:, pk] & keep[pk]).sum(1) / keep[pk].sum() - C0[:, pk].mean(1))
            B = 100 * np.array(B); lo, hi = np.percentile(B, 5, axis=0), np.percentile(B, 95, axis=0)
            o[lab] = dict(est_min=float(100 * est.min()), est_max=float(100 * est.max()), est_mean=float(100 * est.mean()),
                          ci90_upper_max=float(hi.max()), ci90_lower_min=float(lo.min()),
                          n_equivalent=int(((lo > -1) & (hi < 1)).sum()), n_models=nM)
        # ranking on the Redux subset
        idx = np.where(inredux)[0]; a0 = C0[:, idx].mean(1)
        for lab, plac_key, keep in [("relabel", "placebo_relabel_swaps_redux", np.ones(len(uid), bool)), ("clean", "placebo_matched_clean_swaps_redux", ~dr)]:
            obs = swaps(a0, (C1[:, idx] & keep[idx]).sum(1) / keep[idx].sum())
            pm = U[name][plac_key]["mean"] if name in U else None
            Bs = []
            for _ in range(500):
                pk = np.concatenate([by_rx[s] for s in rng.choice(list(by_rx), len(by_rx), replace=True)])
                b0 = C0[:, pk].mean(1); b1 = (C1[:, pk] & keep[pk]).sum(1) / keep[pk].sum(); Bs.append(swaps(b0, b1))
            Bs = np.array(Bs); exc = Bs - pm
            o[f"swaps_{lab}"] = dict(observed=obs, placebo_mean=pm, excess=obs - pm, excess_ci90=[float(np.percentile(exc, 5)), float(np.percentile(exc, 95))],
                                     share_pairs_ci90_upper=float(np.percentile(Bs, 95) / npairs),
                                     p_excess_ge_margin=float(np.mean(exc >= out["margin_swaps"])))
        out[name] = o
    json.dump(out, open(P("results/equivalence.json"), "w"), indent=1); print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
