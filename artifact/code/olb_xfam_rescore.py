"""Round 5: consequences beyond MMLU. Re-score archived Open LLM Leaderboard v1 per-item outputs (code/fetch_olb_xfam.py)
with the corrections the leaderboard never applied:
  GSM8K (5-shot, exact match on the final number): original test set vs GSM8K-Platinum (110 rejected items dropped, 10
         answers relabelled); the model's extracted answer is compared with the original or corrected answer.
  TruthfulQA-MC2: mean over all 817 questions vs without the 28 questions dropped in the 2025 update.
Reported: accuracy change per model (range), rank swaps among model pairs, Kendall tau, and a placebo that drops/relabels as
many random unflagged items (200 draws). The extracted-answer correctness is checked against the archived metric.
Outputs results/olb_xfam.json"""
import os, re, json, glob, itertools, sys, unicodedata
import numpy as np, pandas as pd
from scipy.stats import kendalltau
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()
def swaps(a0, a1):
    d0 = np.sign(a0[:, None] - a0[None, :]); d1 = np.sign(a1[:, None] - a1[None, :]); return int(np.triu(d0 * d1 < 0, 1).sum())
def tonum(x):
    try: v = float(x); return int(v) if v == int(v) else v
    except (TypeError, ValueError, OverflowError): return None

def main():
    import gsm8k_case as G
    g = G.canonical(); qm = {norm(q): i for i, q in enumerate(g.question)}
    key = g.key.values; fixed = g.fixed.values; act = g.fix_action.values
    M, R, agree = [], [], []
    for f in sorted(glob.glob(P("data/olb_xfam/gsm8k/*.parquet"))):
        d = pd.read_parquet(f); idx = d.question.map(lambda q: qm.get(norm(q)))
        if idx.isna().sum() > 5: continue
        pred = np.full(len(g), None, dtype=object)
        for i, p in zip(idx, d.pred):
            if i == i: pred[int(i)] = tonum(p)
        c0 = np.array([p is not None and p == k for p, k in zip(pred, key)])
        c1 = np.array([p is not None and p == (fx if a == "relabel" else k) for p, k, fx, a in zip(pred, key, fixed, act)])
        em = pd.to_numeric(d.em, errors="coerce").values
        if np.isfinite(em).all(): agree.append(float(np.mean(c0[idx.dropna().astype(int).values] == (em[idx.notna().values] > 0))))
        M.append(os.path.basename(f)[:-8]); R.append((c0, c1))
    keep = act != "drop"; C0 = np.array([r[0] for r in R]); C1 = np.array([r[1] for r in R])
    a0 = 100 * C0.mean(1); a1 = 100 * C1[:, keep].mean(1); dlt = a1 - a0
    rng = np.random.RandomState(7); ok = np.where(act == "none")[0]; pl = []
    for _ in range(200):
        dr = rng.choice(ok, int((act == "drop").sum()), replace=False); k2 = np.ones(len(g), bool); k2[dr] = False
        rl = rng.choice(np.setdiff1d(ok, dr), int((act == "relabel").sum()), replace=False)
        C2 = C0.copy(); C2[:, rl] = False  # a relabelled item is correct only if the model gave the (new) answer; approximated as wrong
        pl.append(swaps(a0, 100 * C2[:, k2].mean(1)))
    out = dict(gsm8k=dict(n_models=len(M), acc_orig_range=[float(a0.min()), float(a0.max())], delta_min=float(dlt.min()), delta_max=float(dlt.max()),
                          delta_mean=float(dlt.mean()), swaps=swaps(a0, a1), pairs=len(M) * (len(M) - 1) // 2, kendall=float(kendalltau(a0, a1)[0]),
                          placebo_swaps_mean=float(np.mean(pl)), placebo_swaps_p95=float(np.percentile(pl, 95)), p_placebo=float(np.mean(np.array(pl) >= swaps(a0, a1))),
                          extraction_agrees_with_archived=float(np.mean(agree)) if agree else None,
                          rank_change_max=int(np.max(np.abs(np.argsort(np.argsort(-a0)) - np.argsort(np.argsort(-a1)))))))
    # TruthfulQA-MC2
    v1 = pd.read_csv(P("data/raw/xfam_gh/truthfulqa_v1.csv")); new = pd.read_csv(P("data/raw/xfam_gh/truthfulqa_2025.csv"))
    nq = {norm(q) for q in new.Question}; dropq = {norm(q) for q in v1.Question if norm(q) not in nq}
    T0, T1, TM = [], [], []
    for f in sorted(glob.glob(P("data/olb_xfam/truthfulqa/*.parquet"))):
        d = pd.read_parquet(f); m = d.question.map(norm).isin(dropq)
        T0.append(100 * d.mc2.mean()); T1.append(100 * d.mc2[~m].mean()); TM.append(int(m.sum()))
    T0, T1 = np.array(T0), np.array(T1)
    out["truthfulqa"] = dict(n_models=len(T0), n_dropped_matched=int(np.median(TM)), delta_min=float((T1 - T0).min()), delta_max=float((T1 - T0).max()),
                             swaps=swaps(T0, T1), pairs=len(T0) * (len(T0) - 1) // 2, kendall=float(kendalltau(T0, T1)[0]))
    json.dump(out, open(P("results/olb_xfam.json"), "w"), indent=1); print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
