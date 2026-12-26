"""Undocumented (embedding-linked) translations, round 3 (R1-W4): (1) dump every wrong-key pair that is not 'preserved'
(forwarded or changed) with the English source and the copy's question/options/key, for side-by-side inspection;
(2) recompute the status of all their wrong-key pairs under IDENTITY option alignment (copy option i = source option i;
these copies keep MMLU's option order), instead of the Hungarian alignment used in the census.
Outputs results/undoc_nonpreserved.csv (inspection notes are added by hand in results/undoc_inspection.csv),
results/undoc_identity.json"""
import os, json
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
EMB = ["FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi",
       "MBZUAI/human_translated_arabic_mmlu", "OVHaiLLM/MMLU_ru"]
REG = json.load(open(P("data/copies/registry.json")))
it = pd.read_parquet(P("results/propagation_items.parquet"))
can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
e = it[it["copy"].isin(EMB) & (it.fix_action == "relabel") & (it.status != "removed")].copy()
rows = []
for r in e[e.status != "preserved"].itertuples():
    d = pd.read_parquet(P(REG[r.copy]["file"]))
    d = d[d.config == r.config].reset_index(drop=True) if "config" in d else d
    row = d.iloc[int(r.rowi)]; c = can.loc[r.uid]
    rows.append(dict(copy=r.copy, uid=r.uid, status=r.status, method=r.method, perm=list(r.perm) if r.perm is not None else None,
                     src_question=c.question, src_choices=" || ".join(c.choices), published_key=int(c.answer), corrected_key=int(r.fixed_answer),
                     copy_question=row.question, copy_choices=" || ".join(map(str, row.choices)), copy_key_raw=int(row.answer_idx), mapped=r.mapped))
pd.DataFrame(rows).to_csv(P("results/undoc_nonpreserved.csv"), index=False)
# identity alignment
def st(x):
    m = x.copy_answer_raw
    if pd.isna(m): return "removed"
    if int(m) == int(x.fixed_answer): return "forwarded"
    if int(m) == int(x.answer): return "preserved"
    return "changed"
e["status_identity"] = e.apply(st, axis=1)
S = dict(n_pairs=int(len(e)), hungarian=e.status.value_counts().to_dict(), identity=e.status_identity.value_counts().to_dict(),
         per_copy_identity={c: g.status_identity.value_counts().to_dict() for c, g in e.groupby("copy")})
json.dump(S, open(P("results/undoc_identity.json"), "w"), indent=1)
print(json.dumps(S, indent=1))
