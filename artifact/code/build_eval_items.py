"""Build the item files models are evaluated on (errata-covered items keyed by canonical uid) and the matching
copy-key files. MMMLU/Global-MMLU zh/ko high_school_world_history rows are re-linked by content (results/misalignment.csv)."""
import os, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
can = pd.read_parquet(P("data/items/canonical.parquet")); rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
er = pd.read_parquet(P("data/errata/errata.parquet")); U = set(rx.uid) | set(er.uid)
mis = pd.read_csv(P("results/misalignment.csv"))
OVR = {L.split("-")[0].lower(): dict(zip(g.tid, g.sid)) for L, g in mis.groupby("config")}

def fix(uids, lang):
    o = OVR.get(lang)
    if not o: return list(uids)
    return [o.get(u) if u.startswith("high_school_world_history/") else u for u in uids]

def save(d, tag):
    d = d[d.uid.isin(U)].drop_duplicates("uid")
    d[["uid", "subject", "question", "choices"]].to_parquet(P(f"data/items/eval_{tag}.parquet"))
    d[["uid", "answer_idx"]].to_parquet(P(f"data/items/key_{tag}.parquet")); print(tag, len(d))

can[["uid", "subject", "question", "choices"]].to_parquet(P("data/items/eval_en_full.parquet"))
save(can.assign(answer_idx=can.answer), "en")
m = pd.read_parquet(P("data/copies/openai__MMMLU.parquet"))
for L in ["FR-FR", "ZH-CN", "SW-KE"]:
    d = m[m.config == L].reset_index(drop=True).copy()
    d["uid"] = fix(can.uid.values, L[:2].lower()); d["subject"] = can.subject.values
    save(d.dropna(subset=["uid"]), f"mmmlu_{L}")
g = pd.read_parquet(P("data/copies/CohereForAI__Global-MMLU.parquet"))
for L in ["fr"]:
    d = g[g.config == L].copy(); d["uid"] = fix(d.doc_uid.values, L); save(d.dropna(subset=["uid"]), f"global_{L}")
