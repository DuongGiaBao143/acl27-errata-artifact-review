"""Re-link rows of subjects whose documented/positional lineage disagrees with the canonical key (found by key-agreement
audit) using the content-based cross-lingual matcher, restricted to the subject (runs on CPU; small).
Decides whether rows are merely re-ordered (key travels with the item) or questions and keys were decoupled.
Output: results/misalignment.csv, results/misalignment_summary.json"""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lineage as LN
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from sentence_transformers import SentenceTransformer
LN._enc["bge-m3"] = SentenceTransformer("BAAI/bge-m3", device="cpu"); LN._enc["bge-m3"].max_seq_length = 256

def main():
    can = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    M = pd.read_parquet(os.path.join(ROOT, "data/copies/openai__MMMLU.parquet"))
    rows, summ = [], {}
    for L in ["ZH-CN", "KO-KR"]:
        d = M[M.config == L].reset_index(drop=True); d["pos_uid"] = can.uid.values
        sub = "high_school_world_history"
        t = d[d.subject == sub].reset_index(drop=True); s = can[can.subject == sub].reset_index(drop=True)
        src = s.rename(columns={"uid": "sid"})[["sid", "subject", "question", "choices"]]
        tgt = t.assign(tid=t.pos_uid)[["tid", "subject", "question", "choices"]]
        lk = LN.link(src, tgt, dict(use_exact=False, use_norm=False, use_minhash=False, tau=0.0))
        lk["key_copy"] = lk.tid.map(dict(zip(t.pos_uid, t.answer_idx)))
        lk["mapped"] = [LN.map_answer(p, k) for p, k in zip(lk.perm, lk.key_copy)]
        lk["key_canon"] = lk.sid.map(dict(zip(s.uid, s.answer)))
        lk["same_position"] = lk.sid == lk.tid
        lk["config"] = L
        rows.append(lk)
        summ[L] = dict(n_rows=len(t), n_linked=len(lk), same_position=int(lk.same_position.sum()),
                       key_agrees_after_relink=float((lk.mapped == lk.key_canon).mean()),
                       key_agrees_positional=float((t.answer_idx.values == s.answer.values).mean()),
                       mean_link_score=float(lk.score.mean()), min_link_score=float(lk.score.min()))
    R = pd.concat(rows); R["perm"] = R.perm.map(lambda p: list(map(int, p)))
    R.to_csv(os.path.join(ROOT, "results/misalignment.csv"), index=False)
    json.dump(summ, open(os.path.join(ROOT, "results/misalignment_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))

if __name__ == "__main__":
    main()
