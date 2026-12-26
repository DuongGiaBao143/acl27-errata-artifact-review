"""Round 4: the MMLU-Pro -> MMLU-ProX (fr) transfer row of the lineage evaluation (App. C), alone, so it can run where the
ProX embeddings were computed (CPU scoring from data/emb_cache; same protocol as eval_lineage.py: 3,000 MMLU-Pro queries,
20% target rows deleted, seed 0, frozen tau). Appends to results/lineage_eval.csv (or writes results/lineage_eval_prox_r4.csv
with --out)."""
import os, sys, json, argparse
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eval_lineage as EL, lineage as LN
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results/lineage_eval.csv"); a = ap.parse_args()
taus = json.load(open(P("results/lineage_tau.json"))); psrc = EL.load_pro_src(); can = pd.read_parquet(P("data/items/canonical.parquet"))
rows = []
for m in ["exact", "minhash", "embed-nn", "full"]:
    LN.clear_cache()
    r, _ = EL.run("prox", "fr", m, 0, psrc, can, taus["embed-nn"] if m == "embed-nn" else taus["full"])
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}), flush=True); rows.append(r)
out = P(a.out); old = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame()
if len(old) and "copy" in old: old = old[old["copy"] != "prox"]
pd.concat([old, pd.DataFrame(rows)]).to_csv(out, index=False)
