"""Round 6 (meta items 4-5): bounds that can fail, one primary set, honest controls.
(a) Arithmetic ceilings. Relabelling r items of N can change a model's accuracy by at most r/N; CLEAN (relabel r, drop d)
    by at most max((c + r)/(N - d) - c/N, c/N - (c - min(c, d) - r)/(N - d)) for a model with c correct items. Reported
    for the agreed set (68) and the tie-broken set (79), with the observed maxima.
(b) Ranking. Swaps on the Redux subset against the placebos of upheld.py, now with the placebo drawn inside every
    subject-cluster bootstrap replicate (joint bootstrap of observed minus placebo swaps; 1,000 replicates), and the
    one-sided placebo p (share of placebo draws with at least the observed swaps). No margin.
(c) Primary set everywhere: per-subject CLEAN gain on Redux's virology sample, lighteval's Redux-task cost, EvalScope's
    applied corrections that both adjudicators reject, MMLU-Pro lint counts, all with the agreed 68.
(d) Hard control restricted to items whose distractor is preferred by >= 50% of the strongest third of leaderboard models.
Outputs results/bounds_r6.json and ../analyses/virology.json (primary policy)."""
import os, json, itertools
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
def cp(k, n): return [0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))]
def swaps(a0, a1):
    d0 = np.sign(a0[:, None] - a0[None, :]); d1 = np.sign(a1[:, None] - a1[None, :]); return int(np.triu(d0 * d1 < 0, 1).sum())

def main():
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid")
    cons = set(A.index[(A.haiku == "corrected") & (A.codex == "corrected")]); up = set(A.index[A.final == "corrected"])
    bad = set(A.index[A.final.isin(["neither", "unresolved"])])
    can = pd.read_parquet(P("data/items/canonical.parquet")); er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    uid = can.uid.values; key = can.answer.values.astype(int); pos = {u: i for i, u in enumerate(uid)}; N = len(uid)
    subj = np.array([u.split("/")[0] for u in uid]); inredux = np.isin(uid, list(set(rx.uid) | set(er.index)))
    virology = inredux & (subj == "virology")
    man = json.load(open(P("data/olb/manifest.json"))); PRs = []
    columns = ["llA", "llB", "llC", "llD"]
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet"), columns=["uid", *columns]).drop_duplicates("uid").set_index("uid")
        if len(d) < 14000: continue
        likelihoods = d.reindex(uid)[columns].to_numpy()
        if not np.isfinite(likelihoods[virology]).all():
            raise ValueError(f"Incomplete virology predictions for {m}")
        PRs.append(likelihoods.argmax(1))
    PR = np.stack(PRs); C0 = PR == key; nM = len(PR)
    out = dict(n_models=nM, n_items=N)
    for name, relset in [("consensus", cons), ("upheld", up)]:
        fx = key.copy(); dr = np.zeros(N, bool); isrel = np.zeros(N, bool)
        for u, r in er.iterrows():
            i = pos[u]
            if r.fix_action == "relabel":
                if u in relset: fx[i] = int(r.fixed_answer); isrel[i] = True
                elif u in bad: dr[i] = True
            else: dr[i] = True
        C1 = PR == fx; o = {}
        r_, d_ = int(isrel.sum()), int(dr.sum()); c = C0.sum(1)
        up_ = (c + r_) / (N - d_) - c / N; dn = c / N - (c - np.minimum(c, d_) - r_) / (N - d_)
        o["ceiling"] = dict(n_relabel=r_, n_drop=d_, relabel_pts=100 * r_ / N, clean_pts_max=float(100 * np.maximum(up_, dn).max()),
                            clean_pts_min=float(100 * np.maximum(up_, dn).min()), clean_up_pts_max=float(100 * up_.max()))
        est_r = 100 * (C1.mean(1) - C0.mean(1)); est_c = 100 * ((C1 & ~dr).sum(1) / (~dr).sum() - C0.mean(1))
        o["observed"] = dict(relabel_max=float(est_r.max()), relabel_min=float(est_r.min()), clean_max=float(est_c.max()), clean_min=float(est_c.min()))
        # (b) joint bootstrap of observed swaps minus a placebo drawn inside the same replicate (Redux subset)
        idx_by = {s: np.where(inredux & (subj == s))[0] for s in np.unique(subj[inredux])}; subs = list(idx_by)
        diff = C0.mean(0); okmask = ~(dr | isrel) & inredux & ~np.isin(uid, list(er.index))
        rng = np.random.RandomState(61); res = {}
        for lab in ["relabel", "clean"]:
            E = []; obs_full = None
            for b in range(1001):
                pk = np.concatenate([idx_by[s] for s in subs]) if b == 0 else np.concatenate([idx_by[s] for s in rng.choice(subs, len(subs), replace=True)])
                a0 = C0[:, pk].mean(1)
                # placebos work on positions of the replicate (an item drawn twice can be chosen twice), so the placebo
                # changes exactly as many positions as the corrections do
                if lab == "relabel":
                    ob = swaps(a0, C1[:, pk].mean(1))
                    okpos = np.where(okmask[pk])[0]; nr = int(isrel[pk].sum())
                    sel = rng.choice(okpos, min(nr, len(okpos)), replace=False)
                    kp = key[pk].copy(); kp[sel] = (kp[sel] + rng.randint(1, 4, len(sel))) % 4
                    pl = swaps(a0, (PR[:, pk] == kp).mean(1))
                else:
                    keep = ~dr[pk]; ob = swaps(a0, (C1[:, pk] & keep).sum(1) / keep.sum())
                    erpos = np.where((dr | isrel)[pk])[0]; okpos = np.where(okmask[pk])[0]
                    bins = np.linspace(0, 1, 11); eb = np.clip(np.digitize(diff[pk[erpos]], bins) - 1, 0, 9); obn = np.clip(np.digitize(diff[pk[okpos]], bins) - 1, 0, 9)
                    drop = []
                    for bb in range(10):
                        need = int((eb == bb).sum()); pool = okpos[obn == bb]
                        if need and len(pool): drop += list(rng.choice(pool, min(need, len(pool)), replace=False))
                    keep2 = np.ones(len(pk), bool); keep2[drop] = False; pl = swaps(a0, C0[:, pk][:, keep2].mean(1))
                if b == 0: obs_full = ob; continue
                E.append(ob - pl)
            E = np.array(E)
            res[lab] = dict(observed=obs_full, excess_mean=float(E.mean()), excess_ci95=[float(np.percentile(E, 2.5)), float(np.percentile(E, 97.5))],
                            share_excess_le0=float(np.mean(E <= 0)))
        U = json.load(open(P("results/upheld_consequences.json")))[name]
        res["relabel"].update(placebo_mean=U["placebo_relabel_swaps_redux"]["mean"], placebo_p=U["placebo_relabel_swaps_redux"]["p"])
        res["clean"].update(placebo_mean=U["placebo_matched_clean_swaps_redux"]["mean"], placebo_p=U["placebo_matched_clean_swaps_redux"]["p"],
                            placebo_p95=U["placebo_matched_clean_swaps_redux"]["p95"])
        o["swaps"] = res
        # (c) per-subject CLEAN gain on Redux's samples (mean over models)
        sg = {}
        for s in np.unique(subj[inredux]):
            ii = np.where(inredux & (subj == s))[0]; keep = ~dr[ii]
            sg[s] = float(100 * ((C1[:, ii] & keep).sum(1) / keep.sum() - C0[:, ii].mean(1)).mean())
        o["subject_clean_gain"] = dict(virology=sg.get("virology"), max_subject=max(sg, key=sg.get), max_gain=max(sg.values()),
                                       n_virology_flagged=int(((dr | isrel) & inredux & (subj == "virology")).sum()), n_virology_sample=int((inredux & (subj == "virology")).sum()))
        if name == "consensus":
            retained = virology & ~dr
            orig = 100 * C0[:, virology].mean(axis=1)
            relabel = 100 * C1[:, virology].mean(axis=1)
            clean = 100 * C1[:, retained].mean(axis=1)
            virology_summary = {
                "policy": name, "n_models": nM, "n_items": int(virology.sum()),
                "n_relabel": int(isrel[virology].sum()), "n_drop": int(dr[virology].sum()),
                "n_retained": int(retained.sum()),
                "mean_accuracy_pct": {"orig": orig.mean(), "relabel": relabel.mean(), "clean": clean.mean()},
                "mean_gain_points": {"relabel_minus_orig": (relabel - orig).mean(),
                                     "clean_minus_relabel": (clean - relabel).mean(),
                                     "clean_minus_orig": (clean - orig).mean()},
            }
            np.testing.assert_allclose(virology_summary["mean_gain_points"]["clean_minus_orig"], sg["virology"])
        out[name] = o
    # (c) EvalScope: applied corrections that both adjudicators reject / uphold
    ev = pd.read_csv(P("results/evalscope_items.csv")).set_index("uid"); ap = ev.index[ev.applied.astype(str) == "True"]
    a = A.reindex(ap)
    out["evalscope"] = dict(applied=int(len(ap)), both_reject=int(((a.haiku == "original") & (a.codex == "original")).sum()),
                            both_uphold=int(((a.haiku == "corrected") & (a.codex == "corrected")).sum()), final_rejected=int((a.final == "original").sum()))
    U = json.load(open(P("results/upheld_consequences.json")))
    out["lighteval_cost"] = dict(consensus_mean=U["consensus"]["redux"]["relabel_mean_pts"], consensus_max=U["consensus"]["redux"]["relabel_max_pts"],
                                 upheld_mean=U["upheld"]["redux"]["relabel_mean_pts"], upheld_max=U["upheld"]["redux"]["relabel_max_pts"])
    # (c) MMLU-Pro lint with the agreed set (report written by lint_demo.py)
    r = pd.DataFrame(json.load(open(P("results/lint_demo/pro_report.json")))); r2 = pd.DataFrame(json.load(open(P("results/lint_demo/pro_patched_report.json"))))
    dd = pd.read_csv(P("results/lint_demo/pro_patch_diff.csv"))
    rel = r[(r.fix == "relabel") & (r.status != "absent")]; rel2 = r2[(r2.fix == "relabel") & (r2.status != "absent")]
    out["mmlu_pro_lint"] = dict(found=int(rel.uid.isin(cons).sum()), live=int(((rel.status == "UNFORWARDED") & rel.uid.isin(cons)).sum()),
                                patched=int(dd.uid.isin(cons).sum()), live_after=int(((rel2.status == "UNFORWARDED") & rel2.uid.isin(cons)).sum()),
                                nokey_live_after=int(((r2.fix == "drop") & (r2.status == "UNFORWARDED")).sum()), relint_exit=json.load(open(P("results/lint_demo.json")))["relint_exit"])
    # (d) hard control in the regime that matters
    H = pd.read_csv(P("results/adjudication_controls.csv"))
    hc = {}
    for t in [0.5]:
        s = H[H.strong_share >= t]; k = int(((s.haiku == "distractor") & (s.codex == "distractor")).sum())
        hc = dict(threshold=t, n=int(len(s)), both_distractor=k, both_distractor_ci=cp(k, len(s)), haiku_distractor=int((s.haiku == "distractor").sum()),
                  codex_distractor=int((s.codex == "distractor").sum()))
    hc["strong_share_mean"] = float(H.strong_share.mean()); hc["strong_share_median"] = float(H.strong_share.median())
    out["hard_control_strong"] = hc
    json.dump(out, open(P("results/bounds_r6.json"), "w"), indent=1, default=float); print(json.dumps(out, indent=1, default=float))
    with open(P("..", "analyses", "virology.json"), "w", encoding="utf-8") as stream:
        json.dump(virology_summary, stream, indent=2)
        stream.write("\n")

if __name__ == "__main__":
    main()
