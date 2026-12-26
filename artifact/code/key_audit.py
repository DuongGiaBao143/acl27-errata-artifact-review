"""Key-agreement audit of documented / positional lineage (no content matching involved).
For every copy configuration linked by a documented id or by row position, and for every subject, compute
  agreement = share of the subject's rows whose copy key (answer_idx, same option order) equals the canonical key
of the canonical item the documentation (or the row position) points to. A faithful copy agrees on ~all rows;
a shifted or reordered subject agrees at about chance (25%). A subject is FLAGGED if agreement < 0.90 with n >= 20.
Flagged subjects are re-linked by content (verify_misalignment.py) or excluded (propagation.FLAGGED_UNRELINKED).
Output: results/key_audit.csv (one row per copy/config/subject), results/key_audit_summary.json"""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
THRESH, NMIN = 0.90, 20
can = pd.read_parquet(P("data/items/canonical.parquet")); key = dict(zip(can.uid, can.answer.astype(int)))
REG = json.load(open(P("data/copies/registry.json")))
rows = []
for copy, info in REG.items():
    d = pd.read_parquet(P(info["file"]), columns=["config", "subject", "answer_idx", "doc_uid"])
    for cfg, g in d.groupby("config"):
        g = g.reset_index(drop=True)
        if g.doc_uid.notna().mean() > 0.9:
            how = "documented-id"; uid = g.doc_uid
        elif copy == "openai/MMMLU" and len(g) == len(can):
            how = "row-position"; uid = pd.Series(can.uid.values)
        else:
            continue
        x = pd.DataFrame({"uid": uid.values, "ans": g.answer_idx.values})
        x = x[x.uid.isin(key.keys())]
        x["subject"] = x.uid.str.split("/").str[0]
        x["agree"] = [a == key[u] if a is not None and not pd.isna(a) else False for u, a in zip(x.uid, x.ans)]
        for s, h in x.groupby("subject"):
            rows.append(dict(copy=copy, config=cfg, method=how, subject=s, n=len(h), agreement=float(h.agree.mean())))
A = pd.DataFrame(rows)
A["flagged"] = (A.agreement < THRESH) & (A.n >= NMIN)
A.to_csv(P("results/key_audit.csv"), index=False)
fl = A[A.flagged]
summ = dict(threshold=THRESH, n_min=NMIN, n_copies=int(A["copy"].nunique()), n_configs=int(A.groupby(["copy", "config"]).ngroups),
            n_subject_cells=int(len(A)), n_flagged_cells=int(len(fl)),
            n_flagged_configs=int(fl.groupby(["copy", "config"]).ngroups) if len(fl) else 0,
            median_agreement_unflagged=float(A[~A.flagged].agreement.median()),
            p01_agreement_unflagged=float(A[~A.flagged].agreement.quantile(0.01)),
            flagged=fl[["copy", "config", "subject", "n", "agreement"]].round(3).to_dict("records"))
json.dump(summ, open(P("results/key_audit_summary.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in summ.items() if k != "flagged"}, indent=1))
print(fl.round(3).to_string())
