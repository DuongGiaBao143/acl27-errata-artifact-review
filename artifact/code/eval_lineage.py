"""Evaluate the lineage matcher against documented gold links.
Gold: Global-MMLU sample_id, Okapi m_mmlu id, MMMLU row position (validated: subject+answer agree 100%),
MMLU-ProX question_id -> MMLU-Pro question_id.
Protocol: queries = 5,700 MMLU-Redux items (English canonical) [or 3,000 MMLU-Pro rows for ProX];
targets = the full copy config with 20% of rows deleted (seeds 0,1,2) so that deleted items are gold negatives.
tau is tuned on the dev config (Global-MMLU de, seed 0) and frozen.
Output: results/lineage_eval.csv, results/lineage_eval_summary.json"""
import os, sys, json, time, argparse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lineage as LN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = lambda f: pd.read_parquet(os.path.join(ROOT, "data/copies", f))

def load_src():
    can = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    rx = pd.read_parquet(os.path.join(ROOT, "data/errata/redux2_all.parquet"))
    s = can[can.uid.isin(set(rx.uid))].copy()
    s["sid"] = s.uid
    return s[["sid", "subject", "question", "choices", "answer"]].reset_index(drop=True), can

def target(copy, config, can):
    if copy == "global":
        d = C("CohereForAI__Global-MMLU.parquet"); d = d[d.config == config].copy(); d["gold"] = d.doc_uid
    elif copy == "okapi":
        d = C("alexandrainst__m_mmlu.parquet"); d = d[d.config == config].copy(); d["gold"] = d.doc_uid
    elif copy == "mmmlu":
        d = C("openai__MMMLU.parquet"); d = d[d.config == config].copy().reset_index(drop=True); d["gold"] = can.uid.values[: len(d)]
    elif copy == "prox":
        d = C("li-lab__MMLU-ProX.parquet"); d = d[d.config == config].copy()
        # gold = the MMLU-Pro question id the ProX row translates (question_id_src); ProX's own question_id is a different
        # numbering (equal in only 0.5% of rows) -- using it was a bug in the round-1/2 runs, fixed 2026-11-18
        d["gold"] = d.meta.map(lambda m: "pro/" + str(json.loads(m)["question_id_src"]))
    d["tid"] = d["gold"]
    return d.reset_index(drop=True)

def load_pro_src(n=3000, seed=0):
    p = C("TIGER-Lab__MMLU-Pro.parquet").copy()
    p["sid"] = p.meta.map(lambda m: "pro/" + str(json.loads(m)["question_id"]))
    p = p.sample(n=n, random_state=seed)
    p["answer"] = p.answer_idx
    return p[["sid", "subject", "question", "choices", "answer"]].reset_index(drop=True)

def score(src, tgt_kept, links, deleted_gold):
    gold_pos = set(src.sid) & set(tgt_kept.gold)
    pred = dict(zip(links.sid, links.tid))
    tp = sum(1 for s, t in pred.items() if t == s)
    fp = len(pred) - tp
    P = tp / max(1, len(pred)); R = tp / max(1, len(gold_pos)); F = 2 * P * R / max(1e-9, P + R)
    # false links on deleted (gold-negative) queries
    neg = [s for s in src.sid if s in deleted_gold]
    fl = sum(1 for s in neg if s in pred) / max(1, len(neg))
    # answer-mapping accuracy on correct links
    ta = dict(zip(tgt_kept.tid, tgt_kept.answer_idx)); sa = dict(zip(src.sid, src.answer))
    ok = [LN.map_answer(p, ta[t]) == sa[s] for s, t, p in zip(links.sid, links.tid, links.perm) if s == t]
    return dict(P=P, R=R, F1=F, false_link_rate_on_deleted=fl, ans_map_acc=float(np.mean(ok)) if ok else None,
                n_pred=len(pred), n_gold=len(gold_pos), n_neg=len(neg))

METHODS = {
    "exact": dict(use_norm=False, use_minhash=False, use_embed=False),
    "minhash": dict(use_exact=False, use_norm=False, use_embed=False),
    "embed-nn": dict(use_exact=False, use_norm=False, use_minhash=False, use_optalign=False, use_anchor=False,
                     use_block=False, one_to_one=False, k=1),
    "full": dict(),
    "-optalign": dict(use_optalign=False),
    "-anchor": dict(use_anchor=False),
    "-block": dict(use_block=False),
    "-1to1": dict(one_to_one=False),
    "full(e5)": dict(encoder="e5"),
}

def run(copy, config, method, seed, src, can, tau=None, shuffle=False):
    tgt = target(copy, config, can)
    rng = np.random.RandomState(seed)
    keep = rng.rand(len(tgt)) >= 0.2
    deleted = set(tgt.gold[~keep])
    tk = tgt[keep].reset_index(drop=True)
    if shuffle:  # randomly permute target options to test option alignment
        tk = tk.copy(); newc, newa = [], []
        for c, a in zip(tk.choices, tk.answer_idx):
            p = rng.permutation(len(c)); newc.append([c[i] for i in p]); newa.append(int(np.where(p == a)[0][0]))
        tk["choices"] = newc; tk["answer_idx"] = newa
    cfg = dict(METHODS[method])
    if tau is not None: cfg["tau"] = tau
    enc = cfg.get("encoder", "bge-m3")
    # embeddings cached for the FULL target, so slice: we pass a tag only when not deleting... use per-seed tag
    tag = f"{copy}_{config}_s{seed}{'_sh' if shuffle else ''}_{enc}"
    srctag = f"src_{'pro' if copy=='prox' else 'redux'}"
    t0 = time.time()
    # cache src embeddings separately by giving link() a tag; link() appends _src/_tgt
    if copy == "prox":  # embeddings precomputed once on the GPU by lineage_sweep.py --dump; scoring then runs on CPU
        import lineage_sweep as LS
        for t in ["src_pro", "li-lab__MMLU-ProX_" + config]:
            if os.path.exists(LS.cache_path(t)): LS.preload(t)
    links = LN.link(src, tk, cfg, tag=tag)
    r = score(src, tk, links, deleted)
    r.update(copy=copy, config=config, method=method, seed=seed, tau=cfg.get("tau", LN.DEFAULT["tau"]), shuffle=shuffle,
             secs=time.time() - t0, stages=links.stage.value_counts().to_dict())
    return r, links

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--stage", default="all"); a = ap.parse_args()
    src, can = load_src()
    out = os.path.join(ROOT, "results/lineage_eval.csv")
    rows = pd.read_csv(out).to_dict("records") if os.path.exists(out) else []
    done = {(r["copy"], r["config"], r["method"], r["seed"], r["shuffle"]) for r in rows}
    def go(copy, config, method, seed, tau=None, shuffle=False, s=None):
        if (copy, config, method, seed, shuffle) in done: return
        r, _ = run(copy, config, method, seed, s if s is not None else src, can, tau, shuffle)
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}), flush=True)
        rows.append(r); pd.DataFrame(rows).to_csv(out, index=False)
    # 1) tune tau for full and embed-nn on dev (global de, seed 0)
    tune_p = os.path.join(ROOT, "results/lineage_tau.json")
    if os.path.exists(tune_p): taus = json.load(open(tune_p))
    else:
        taus = {}
        for m in ["full", "embed-nn"]:
            best = None
            for tau in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85]:
                r, _ = run("global", "de", m, 0, src, can, tau)
                print("tune", m, tau, round(r["F1"], 4), flush=True)
                if best is None or r["F1"] > best[1]: best = (tau, r["F1"])
            taus[m] = best[0]
        json.dump(taus, open(tune_p, "w"))
    tau_for = lambda m: taus["embed-nn"] if m == "embed-nn" else taus["full"]
    test = [("global", "sw"), ("okapi", "zh"), ("global", "ar"), ("mmmlu", "JA-JP")]  # reduced to fit the shared-GPU budget
    main_methods = ["exact", "minhash", "embed-nn", "full"]
    abl = ["-optalign", "-anchor", "-block", "-1to1", "full(e5)"]
    for copy, config in test:
        LN.clear_cache()
        for m in main_methods:
            for seed in [0, 1, 2]:
                go(copy, config, m, seed, tau_for(m))
        if (copy, config) in [("global", "sw")]:
            for m in abl:
                for seed in [0]:
                    go(copy, config, m, seed, tau_for(m))
            for m in ["full", "-optalign"]:
                go(copy, config, m, 0, tau_for(m), shuffle=True)
    # ProX (10 options, MMLU-Pro English -> translated), harder: no subject blocking beyond category
    psrc = load_pro_src()
    for config in ["fr"]:
        LN.clear_cache()
        for m in main_methods:
            go("prox", config, m, 0, tau_for(m), s=psrc)
    df = pd.DataFrame(rows)
    summ = df.groupby(["method"])[["P", "R", "F1", "false_link_rate_on_deleted", "ans_map_acc"]].mean().round(4).to_dict("index")
    json.dump({"taus": taus, "by_method_mean": summ}, open(os.path.join(ROOT, "results/lineage_eval_summary.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
