"""Export the errata table as machine-readable patch records (the schema proposed in App. B, version 2 in round 4):
schema, source_id, source, content_hash (normalised question + sorted option set, as in lineage.norm_key), fix,
key (index in SOURCE option order, relabels only), published_key, key_text (text of the corrected option, so a copy that
reorders or rewrites options can be patched by text), error_type, provenance, adjudication (round 4: LLM adjudication of
relabels, results/adjudication.csv; never human).
Output: results/errata_records.jsonl"""
import os, sys, json, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lineage as LN
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid"); er = pd.read_parquet(P("data/errata/errata.parquet"))
adj = pd.read_csv(P("results/adjudication.csv")).set_index("uid") if os.path.exists(P("results/adjudication.csv")) else None
VERD = {"corrected": "upheld", "original": "rejected", "neither": "no correct option", "unresolved": "unresolved"}
with open(P("results/errata_records.jsonl"), "w") as f:
    for r in er.itertuples():
        c = can.loc[r.uid]; key = None if pd.isna(r.fixed_answer) else int(r.fixed_answer)
        rec = dict(schema="errata-patch/2", source_id=r.uid, source="cais/mmlu test", content_hash=LN.norm_key(c.question, list(c.choices)),
                   fix=r.fix_action, key=key, published_key=int(c.answer), key_text=None if key is None else str(list(c.choices)[key]),
                   error_type=r.error_type,
                   provenance=dict(correction_set=r.source_set, annotator="human (correction set authors)"))
        if adj is not None and r.uid in adj.index:
            rec["adjudication"] = dict(method="LLM (claude-haiku-5-5 + gpt-5.3-codex, claude-sonnet-5-5 tie-break); not human",
                                       verdict=VERD[adj.at[r.uid, "final"]])
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
print(len(er), "records")
