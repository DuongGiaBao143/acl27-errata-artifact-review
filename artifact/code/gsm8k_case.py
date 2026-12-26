"""Second case study: do GSM8K-Platinum corrections reach GSM8K copies?
Canonical: openai/gsm8k main/test (1,319). Corrections: madrylab/gsm8k-platinum (rejected items absent, revised answers).
Lineage: documented ids / validated position / exact or normalised question / numeric-anchor matching (numbers in the
question, one-to-one, unique best) for translations. Answers are numbers, so status is language-independent.
Outputs results/gsm8k_items.csv, results/gsm8k_summary.csv, results/gsm8k_summary.json"""
import os, re, json, glob
import numpy as np, pandas as pd
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data/raw")
NUM = re.compile(r"\d+(?:[.,]\d+)*")
def num(s):
    s = str(s).strip().replace(",", "")
    m = re.findall(r"-?\d+(?:\.\d+)?", s)
    if not m: return None
    v = float(m[-1]); return int(v) if v == int(v) else v
def final(ans): return num(str(ans).split("####")[-1]) if "####" in str(ans) else num(ans)
def norm(s): return re.sub(r"\s+", " ", str(s).replace("’", "'")).strip().lower()
def anchors(q): return Counter(x.replace(",", "") for x in NUM.findall(str(q)))
def jac(a, b):
    i = sum((a & b).values()); u = sum((a | b).values()); return i / u if u else 0.0

def canonical():
    g = pd.read_parquet(glob.glob(f"{R}/openai__gsm8k/main/test-*.parquet")[0])
    g["uid"] = [f"gsm8k/{i}" for i in range(len(g))]; g["key"] = g.answer.map(final)
    pl = pd.read_parquet(f"{R}/madrylab__gsm8k-platinum/main/test-00000-of-00001.parquet")
    qm = {norm(q): u for u, q in zip(g.uid, g.question)}
    pl["uid"] = pl.question.map(lambda q: qm.get(norm(q)))
    # unmatched platinum rows (question edited by Platinum): anchor match
    for i in pl.index[pl.uid.isna()]:
        a = anchors(pl.at[i, "question"]); best = max(g.uid, key=lambda u: jac(a, anchors(g.question[int(u.split('/')[1])])))
        pl.at[i, "uid"] = best
    pl["pkey"] = pl.answer.map(final)
    st = dict(zip(pl.uid, pl.cleaning_status)); pk = dict(zip(pl.uid, pl.pkey))
    g["status_pl"] = g.uid.map(lambda u: st.get(u, "rejected"))
    g["fixed"] = g.uid.map(lambda u: pk.get(u))
    g["fix_action"] = np.where(g.status_pl == "rejected", "drop", np.where((g.status_pl == "revised") & (g.fixed != g.key), "relabel", "none"))
    return g

def copies(g):
    C = {}
    C["openai/gsm8k (socratic)"] = pd.DataFrame({"q": pd.read_parquet(glob.glob(f"{R}/openai__gsm8k/socratic/test-*")[0]).question,
                                                 "a": pd.read_parquet(glob.glob(f"{R}/openai__gsm8k/socratic/test-*")[0]).answer.map(final), "cfg": "en"})
    for f in sorted(glob.glob(f"{R}/juletxara__mgsm/*/test-*.parquet")):
        L = f.split("/")[-2]; d = pd.read_parquet(f)
        C[f"juletxara/mgsm::{L}"] = pd.DataFrame({"q": d.question, "a": d.answer_number.map(num), "cfg": L})
        if L != "en": C[f"juletxara/mgsm::{L}"]["pivot"] = "mgsm"
    for f in sorted(glob.glob(f"{R}/harness_sources/mgsm/mgsm_*.tsv")):
        d = pd.read_csv(f, sep="\t", header=None, quoting=3, keep_default_na=False)
        L = os.path.basename(f)[5:-4]
        C[f"simple-evals mgsm::{L}"] = pd.DataFrame({"q": d[0], "a": d[1].map(num), "cfg": L})
        if L != "en": C[f"simple-evals mgsm::{L}"]["pivot"] = "se-mgsm"
    for f in sorted(glob.glob(f"{R}/Eurolingua__gsm8kx/gsm8k_*_test.jsonl")):
        d = pd.read_json(f, lines=True); L = os.path.basename(f).split("_")[1]
        C[f"Eurolingua/gsm8kx::{L}"] = pd.DataFrame({"q": d.question, "a": d.answer.map(final), "cfg": L, "doc": [f"gsm8k/{int(i)}" for i in d.id]})
    for f in sorted(glob.glob(f"{R}/sarvamai__gsm8k-indic/*/test-*.parquet")):
        d = pd.read_parquet(f); L = f.split("/")[-2]
        C[f"sarvamai/gsm8k-indic::{L}"] = pd.DataFrame({"q": d.original_question if "original_question" in d else d.question, "a": d.answer.map(final), "cfg": L, "via_en": True})
    d = pd.DataFrame(json.load(open(glob.glob(f"{R}/OpenLLM-Ro__ro_gsm8k/*test*")[0])))
    C["OpenLLM-Ro/ro_gsm8k"] = pd.DataFrame({"q": d.question, "a": d.answer.map(final), "cfg": "ro"})
    d = pd.read_parquet(f"{R}/zhuzilin__gsm8k/test.parquet"); C["zhuzilin/gsm8k"] = pd.DataFrame({"q": d.question, "a": d.label.map(num), "cfg": "en"})
    d = pd.read_parquet(glob.glob(f"{R}/MU-NLPC__Calc-gsm8k/original-splits/test-*")[0]); C["MU-NLPC/Calc-gsm8k"] = pd.DataFrame({"q": d.question, "a": d.result.map(num), "cfg": "en"})
    d = pd.read_parquet(glob.glob(f"{R}/swulling__gsm8k_chinese/data/test-*")[0]); C["swulling/gsm8k_chinese"] = pd.DataFrame({"q": d.question, "a": d.answer_only.map(num), "cfg": "zh(en-src)"})
    d = pd.read_parquet(glob.glob(f"{R}/pss0204__gsm8k_test/*/test-*")[0]); C["pss0204/gsm8k_test"] = pd.DataFrame({"q": d.problem, "a": d.answer.map(num), "cfg": "en"})
    pl = pd.read_parquet(f"{R}/madrylab__gsm8k-platinum/main/test-00000-of-00001.parquet")
    for f in sorted(glob.glob(f"{R}/ellamind__gsm8k-platinum-multilingual/*/test-*.parquet")):
        d = pd.read_parquet(f); L = f.split("/")[-2]
        idx = d.id.str.extract(r"(\d+)$")[0].astype(int)
        C[f"ellamind/gsm8k-platinum-multilingual::{L}"] = pd.DataFrame({"q": d.question, "a": d.final_answer.map(num), "cfg": L,
                                                                        "plat_q": [pl.question[i] for i in idx]})
    return C

MGSM_EN = {}
def link(g, d):
    """Return list of (row, uid, method)."""
    qm = {norm(q): u for u, q in zip(g.uid, g.question)}
    if "pivot" in d.columns:  # parallel translation of a copy whose English rows are linked: same row = same item
        return [(i, MGSM_EN[d["pivot"].iloc[0]][i], "parallel-row(pivot)") for i in range(len(d)) if i in MGSM_EN[d["pivot"].iloc[0]]]
    if "doc" in d:
        return [(i, u, "documented-id") for i, u in enumerate(d.doc)]
    key = d["plat_q"] if "plat_q" in d else d.q
    out, used = [], set()
    for i, q in enumerate(key):
        u = qm.get(norm(q))
        if u and u not in used: out.append((i, u, "exact")); used.add(u)
    if len(out) >= 0.9 * len(d): return out
    # numeric-anchor matching (translations): one-to-one, best score, require jaccard >= .6 and margin
    A = [anchors(q) for q in g.question]; done = {i for i, _, _ in out}
    cand = []
    for i, q in enumerate(d.q):
        if i in done: continue
        a = anchors(q); s = np.array([jac(a, b) for b in A]); o = np.argsort(-s)
        if s[o[0]] >= 0.6 and s[o[0]] - s[o[1]] >= 0.1: cand.append((s[o[0]], i, g.uid[o[0]]))
    for sc, i, u in sorted(cand, reverse=True):
        if u not in used and i not in done: out.append((i, u, "numeric-anchor")); used.add(u); done.add(i)
    return out

def main():
    g = canonical(); C = copies(g)
    err = g[g.fix_action != "none"].set_index("uid")
    rows = []
    for cp, piv in [("juletxara/mgsm::en", "mgsm"), ("simple-evals mgsm::en", "se-mgsm")]:
        MGSM_EN[piv] = {i: u for i, u, m in link(g, C[cp].reset_index(drop=True))}
    for cp, d in C.items():
        d = d.reset_index(drop=True)
        L = link(g, d); lk = {u: (i, m) for i, u, m in L}
        # validation: key agreement on non-errata linked items
        okk = [d.a[i] == g.key[int(u.split('/')[1])] for i, u, m in L if u not in err.index]
        for u, r in err.iterrows():
            if u in lk:
                i, m = lk[u]; a = d.a[i]
                st = "forwarded" if (r.fix_action == "relabel" and a == r.fixed) else ("preserved" if a == r.key else "changed")
            else: st, m, a = "removed", None, None
            rows.append(dict(copy=cp.split("::")[0], config=cp.split("::")[-1] if "::" in cp else d.cfg[0], uid=u, fix_action=r.fix_action,
                             status=st, method=m, copy_answer=a, key=r.key, fixed=r.fixed, n_rows=len(d), n_linked=len(L),
                             ok_key_agree=float(np.mean(okk)) if okk else None))
    I = pd.DataFrame(rows); I.to_csv(os.path.join(ROOT, "results/gsm8k_items.csv"), index=False)
    S = I.groupby(["copy", "config"]).agg(n_rows=("n_rows", "first"), n_linked=("n_linked", "first"), ok_key_agree=("ok_key_agree", "first"),
        errata=("uid", "size"), present=("status", lambda s: (s != "removed").sum()), live=("status", lambda s: s.isin(["preserved", "changed"]).sum()),
        fwd=("status", lambda s: (s == "forwarded").sum())).reset_index()
    S.to_csv(os.path.join(ROOT, "results/gsm8k_summary.csv"), index=False)
    pres = I[I.status != "removed"]
    nonpl = pres[~pres["copy"].str.startswith("ellamind")]
    summ = dict(n_test=len(g), n_rejected=int((g.fix_action == "drop").sum()), n_revised=int((g.fix_action == "relabel").sum()),
                n_copies=int(I["copy"].nunique()), n_configs=int(I.groupby(["copy", "config"]).ngroups),
                pairs_present=int(len(nonpl)), pct_live=float(100 * nonpl.status.isin(["preserved", "changed"]).mean()),
                fwd_pairs_nonplatinum=int((nonpl.status == "forwarded").sum()),
                ellamind_present=int((pres["copy"].str.startswith("ellamind")).sum()),
                ellamind_live=int(pres[pres["copy"].str.startswith("ellamind")].status.isin(["preserved", "changed"]).sum()),
                min_ok_key_agree=float(S.ok_key_agree.min()),
                rel_pairs_nonpl=int((nonpl.fix_action == "relabel").sum()), rel_live_nonpl=int(((nonpl.fix_action == "relabel") & nonpl.status.isin(["preserved", "changed"])).sum()),
                drop_pairs_nonpl=int((nonpl.fix_action == "drop").sum()),
                ella_rel_fwd=int(((pres["copy"].str.startswith("ellamind")) & (pres.status == "forwarded")).sum()),
                mgsm_relabel=int(((I["copy"] == "juletxara/mgsm") & (I.config == "en") & (I.status != "removed") & (I.fix_action == "relabel")).sum()),
                mgsm_drop=int(((I["copy"] == "juletxara/mgsm") & (I.config == "en") & (I.status != "removed") & (I.fix_action == "drop")).sum()))
    json.dump(summ, open(os.path.join(ROOT, "results/gsm8k_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1)); print(S.to_string())

if __name__ == "__main__":
    main()
