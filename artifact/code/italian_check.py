"""R3-Q2: are sapienzanlp/mmlu_italian 'removed' items lineage misses? For each removed flagged item and each removed ok
item, the best rapidfuzz ratio between the canonical English question and any English-source question in the copy.
If flagged items were removed only because their (often odd) text failed to link, they would more often have a near match.
Output: results/italian_removed_check.json"""
import os, sys, json, numpy as np, pandas as pd
from rapidfuzz import process, fuzz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lineage as LN
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
it = pd.read_parquet(P("results/propagation_items.parquet")); d = it[it["copy"] == "sapienzanlp/mmlu_italian"]
can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
qs = [LN.norm(q) for q in pd.read_parquet(P("data/copies/sapienzanlp__mmlu_italian.parquet")).question]
out = {}
for lab, sel in [("flagged", d[(d.error_type != "ok") & (d.status == "removed")]), ("ok", d[(d.error_type == "ok") & (d.status == "absent-ok")])]:
    sc = np.array([process.extractOne(LN.norm(can.loc[u, "question"]), qs, scorer=fuzz.ratio)[1] for u in sel.uid])
    out[lab] = dict(n_removed=int(len(sc)), share_near_match_ge90=float((sc >= 90).mean()), share_ge80=float((sc >= 80).mean()), median_best=float(np.median(sc)))
json.dump(out, open(P("results/italian_removed_check.json"), "w"), indent=1); print(out)
