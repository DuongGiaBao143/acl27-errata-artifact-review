"""MGSM-Rev2 (corrected MGSM translations) vs the MGSM copies harnesses use (juletxara/mgsm, simple-evals TSVs).
Parallel rows (same index = same item). We count rows whose question text Rev2 changed and whether the copies carry
Rev2's text (forwarded) or the old text (live); answers are compared too.
Output: results/mgsm_rev2.csv, results/mgsm_rev2_summary.json"""
import os, glob, json, re
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data/raw")
n = lambda s: re.sub(r"\s+", " ", str(s)).strip()
rows = []
for f in sorted(glob.glob(f"{R}/lightonai__mgsm-rev2/*/test-*.parquet")):
    L = f.split("/")[-2]
    rev = pd.read_parquet(f); old = pd.read_parquet(glob.glob(f"{R}/juletxara__mgsm/{L}/test-*.parquet")[0])
    se_f = f"{R}/harness_sources/mgsm/mgsm_{L}.tsv"
    se = pd.read_csv(se_f, sep="\t", header=None, quoting=3, keep_default_na=False) if os.path.exists(se_f) else None
    for i in range(min(len(rev), len(old))):
        qc = n(rev.question[i]) != n(old.question[i]); ac = str(rev.answer_number[i]).strip() != str(old.answer_number[i]).strip()
        if not (qc or ac): continue
        se_q = n(se[0][i]) if se is not None else None
        rows.append(dict(lang=L, row=i, question_changed=qc, answer_changed=ac,
                         simpleevals_has_old=(se_q == n(old.question[i])) if se is not None else None,
                         simpleevals_has_rev=(se_q == n(rev.question[i])) if se is not None else None))
D = pd.DataFrame(rows); D.to_csv(os.path.join(ROOT, "results/mgsm_rev2.csv"), index=False)
S = dict(n_langs=int(D.lang.nunique()), n_items_changed=int(len(D)), n_answer_changed=int(D.answer_changed.sum()),
         juletxara_live=int(len(D)),  # juletxara/mgsm is the pre-Rev2 file by construction of the comparison
         simpleevals_old=int(D.simpleevals_has_old.fillna(False).sum()), simpleevals_rev=int(D.simpleevals_has_rev.fillna(False).sum()),
         per_lang=D.groupby("lang").size().to_dict())
json.dump(S, open(os.path.join(ROOT, "results/mgsm_rev2_summary.json"), "w"), indent=1); print(json.dumps(S, indent=1))
