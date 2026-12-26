"""Round-2 lineage analyses that need many matcher runs (R1-W2/W3). To keep GPU use to a minimum, bge-m3 embeddings of
every text the matcher can touch (item texts and option strings of the 5,703 Redux queries and of every row of a target
configuration) are computed ONCE per configuration on the GPU (--dump) and stored in data/emb_cache/. All matcher runs then
happen on CPU from the cache (--analyze); lineage.embed() never calls the encoder because every text is pre-loaded.

Analyses (--analyze):
 A) tau curves: P/R/F1/false-link over tau for full, -anchor, -one-to-one and embed-NN (20% random deletion, seed 0);
    the operating point under a criterion stated before looking (max recall s.t. false-link <= 5%) per variant.
 B) deletion regimes at the frozen tau: random 20/50/90% row deletion and subject-block deletion (20% of subjects), 3 seeds.
 C) key-independent census validation: the cascade (frozen tau, no deletion) vs. the documented links of whole configurations;
    disagreements by subject (documentation errors show up without using keys).
Outputs: results/lineage_tau_curves.csv, results/lineage_deletion.csv, results/lineage_census_check.csv, results/lineage_sweep_summary.json"""
import os, sys, json, argparse, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lineage as LN
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
CACHE = P("data/emb_cache")
# (copy file, config, role); gold = documented id (Global-MMLU sample_id, m_mmlu id, mmlux / EU-MMLU index)
CONFIGS = [("CohereForAI__Global-MMLU", "sw"), ("alexandrainst__m_mmlu", "zh"), ("Eurolingua__mmlux", "de"),
           ("CohereForAI__Global-MMLU", "zh"), ("CohereForAI__Global-MMLU", "ko"), ("CohereForAI__Global-MMLU", "ru"),
           ("EC-DGT-AI__EU-MMLU", "ES_ES")]
SWEEP = CONFIGS[:3]  # tau curves + deletion regimes: the ablation config, Okapi (independent ChatGPT MT), mmlux (independent MT)

def load_src():
    can = pd.read_parquet(P("data/items/canonical.parquet")); rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    s = can[can.uid.isin(set(rx.uid))].copy(); s["sid"] = s.uid
    return s[["sid", "subject", "question", "choices", "answer"]].reset_index(drop=True)

def load_tgt(f, cfg, root=ROOT):
    d = pd.read_parquet(os.path.join(root, "data/copies", f + ".parquet")); d = d[d.config == cfg].copy().reset_index(drop=True)
    d["gold"] = d.doc_uid; d["tid"] = np.arange(len(d)).astype(str)
    d.loc[d.gold.notna(), "tid"] = d.gold[d.gold.notna()]
    d = d.drop_duplicates("tid").reset_index(drop=True)
    return d

def texts_for(df):
    t = [LN.item_text(q, c) for q, c in zip(df.question, df.choices)]
    for c in df.choices: t += [str(x) for x in c]
    return t

def cache_path(tag): return os.path.join(CACHE, f"{tag}_bge-m3.npz")

def dump(only=None):
    os.makedirs(CACHE, exist_ok=True)
    import eval_lineage as EL  # MMLU-Pro queries and the ProX (fr) target for the transfer row of Table 2
    jobs = [("src_redux", load_src)] + [(f"{f}_{c}", (lambda f=f, c=c: load_tgt(f, c))) for f, c in CONFIGS]
    jobs += [("src_pro", EL.load_pro_src), ("li-lab__MMLU-ProX_fr", lambda: EL.target("prox", "fr", None))]
    for tag, loader in jobs:  # loaders run lazily, so a GPU host only needs the copies whose embeddings are missing
        if only and tag not in only: continue
        fp = cache_path(tag)
        if os.path.exists(fp): print("cached", tag, flush=True); continue
        df = loader(); t0 = time.time(); T = sorted(set(texts_for(df)), key=len)
        E = LN.encoder("bge-m3").encode(T, batch_size=64, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
        np.savez(fp, texts=np.array(T, dtype=object), E=E.astype(np.float16))
        print("dumped", tag, len(T), f"{time.time()-t0:.0f}s", flush=True)

def preload(tag):
    z = np.load(cache_path(tag), allow_pickle=True)
    for t, e in zip(z["texts"], z["E"]): LN._mem[("bge-m3", str(t))] = e.astype(np.float32)

def score(src, tk, links, deleted):
    gold_pos = set(src.sid) & set(tk.gold.dropna()); pred = dict(zip(links.sid, links.tid))
    tp = sum(1 for s, t in pred.items() if t == s); n = len(pred)
    P_ = tp / n if n else np.nan; R = tp / max(1, len(gold_pos)); F = 2 * P_ * R / (P_ + R) if n and (P_ + R) > 0 else 0.0
    neg = [s for s in src.sid if s in deleted]; fl = sum(1 for s in neg if s in pred) / max(1, len(neg))
    return dict(P=P_, R=R, F1=F, false_link=fl, n_pred=n, n_tp=tp, n_gold=len(gold_pos), n_neg=len(neg))

def deletion_mask(tgt, regime, seed):
    rng = np.random.RandomState(100 + seed)
    if regime.startswith("random"):
        keep = rng.rand(len(tgt)) >= int(regime[6:]) / 100
    else:
        subs = np.array(sorted(tgt.subject.dropna().unique())); drop = set(rng.choice(subs, int(round(0.2 * len(subs))), replace=False))
        keep = ~tgt.subject.isin(drop).values
    return keep


def run_config(args):
    f, cfg = args
    pp = P("results/lineage_sweep_parts", f"{f}_{cfg}.pkl"); os.makedirs(os.path.dirname(pp), exist_ok=True)
    if os.path.exists(pp):
        import pickle; return pickle.load(open(pp, "rb"))
    out = _run_config(f, cfg)
    if out[2]:
        import pickle; pickle.dump(out, open(pp, "wb"))
    return out

def _run_config(f, cfg):
    src = load_src(); TAU = json.load(open(P("results/lineage_tau.json")))
    VAR = {"full": {}, "-anchor": dict(use_anchor=False), "-1to1": dict(one_to_one=False),
           "embed-nn": dict(use_exact=False, use_norm=False, use_minhash=False, use_optalign=False, use_anchor=False, use_block=False, one_to_one=False, k=1)}
    taus = [round(x, 2) for x in np.arange(0.45, 0.91, 0.05)]
    A, B, Cc = [], [], []
    if not os.path.exists(cache_path(f"{f}_{cfg}")): print("no cache", f, cfg, flush=True); return A, B, Cc
    preload("src_redux"); preload(f"{f}_{cfg}"); tgt = load_tgt(f, cfg)
    cols = ["tid", "subject", "question", "choices"]
    if (f, cfg) in SWEEP:
        rng = np.random.RandomState(0); keep = rng.rand(len(tgt)) >= 0.2; tk = tgt[keep].reset_index(drop=True); dele = set(tgt.gold[~keep].dropna())
        for v, c in VAR.items():
            outs = LN.link(src, tk[cols], {**c, "taus": taus})
            for tau, l in outs.items(): A.append(dict(copy=f, config=cfg, variant=v, tau=tau, **score(src, tk, l, dele)))
            print("tau curve", f, cfg, v, flush=True)
        for regime in ["random20", "random50", "random90", "subject20"]:
            for seed in [0, 1, 2]:
                keep = deletion_mask(tgt, regime, seed)
                tk = tgt[keep].reset_index(drop=True); dele = set(tgt.gold[~keep].dropna())
                for v in ["full", "embed-nn"]:
                    l = LN.link(src, tk[cols], {**VAR[v], "tau": TAU[v]})
                    B.append(dict(copy=f, config=cfg, regime=regime, seed=seed, variant=v, **score(src, tk, l, dele)))
            print("deletion", f, cfg, regime, flush=True)
    # C) census check: whole configuration, frozen tau, compare with documented links (no keys used)
    l = LN.link(src, tgt[cols], {"tau": TAU["full"]})
    pred = dict(zip(l.sid, l.tid)); docs = set(tgt.gold.dropna())
    for s_ in src.sid:
        if s_ not in docs and s_ not in pred: continue
        Cc.append(dict(copy=f, config=cfg, uid=s_, subject=s_.split("/")[0], documented=s_ in docs, linked_to=pred.get(s_),
                       agree=(pred.get(s_) == s_) if s_ in docs else False))
    print("census check", f, cfg, flush=True)
    return A, B, Cc

def analyze():
    from multiprocessing import Pool
    TAU = json.load(open(P("results/lineage_tau.json")))
    with Pool(4) as pool: res = pool.map(run_config, CONFIGS)
    A = pd.DataFrame([r for x in res for r in x[0]]); B = pd.DataFrame([r for x in res for r in x[1]]); Cc = pd.DataFrame([r for x in res for r in x[2]])
    A.to_csv(P("results/lineage_tau_curves.csv"), index=False); B.to_csv(P("results/lineage_deletion.csv"), index=False); Cc.to_csv(P("results/lineage_census_check.csv"), index=False)
    summ = {}
    if len(A):
        op = []
        for (f, cfg, v), g in A.groupby(["copy", "config", "variant"]):
            ok = g[g.false_link <= 0.05]
            best = ok.sort_values(["R", "P"], ascending=False).iloc[0] if len(ok) else None
            at = g[np.isclose(g.tau, TAU["embed-nn" if v == "embed-nn" else "full"])]
            op.append(dict(copy=f, config=cfg, variant=v, tau_at_fl5=None if best is None else float(best.tau),
                           R_at_fl5=None if best is None else float(best.R), P_at_fl5=None if best is None else float(best.P),
                           F1_at_fl5=None if best is None else float(best.F1), F1_max=float(g.F1.max()),
                           F1_frozen=float(at.F1.iloc[0]) if len(at) else None, FL_frozen=float(at.false_link.iloc[0]) if len(at) else None))
        summ["operating_points"] = op
    if len(B):
        summ["deletion"] = B.groupby(["regime", "variant"])[["P", "R", "F1", "false_link", "n_pred", "n_tp"]].mean().round(4).reset_index().to_dict("records")
    if len(Cc):
        d = Cc[Cc.documented]
        g = d.groupby(["copy", "config"]).agg(n=("agree", "size"), linked=("linked_to", lambda x: x.notna().mean()), agree=("agree", "mean"))
        dis = d[(~d.agree) & d.linked_to.notna()]
        summ["census_check"] = g.round(4).reset_index().to_dict("records")
        summ["census_disagree_by_subject"] = dis.groupby(["copy", "config", "subject"]).size().sort_values(ascending=False).head(15).reset_index().rename(columns={0: "n"}).to_dict("records")
    json.dump(summ, open(P("results/lineage_sweep_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str)[:5000])

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dump", action="store_true"); ap.add_argument("--only", nargs="*"); ap.add_argument("--analyze", action="store_true"); a = ap.parse_args()
    if a.dump: dump(a.only)
    if a.analyze: analyze()
    ap2 = os.environ.get("SWEEP_ONE")
    if ap2:
        f_, c_ = ap2.split(":"); r = run_config((f_, c_)); print("done", ap2, [len(x) for x in r])
