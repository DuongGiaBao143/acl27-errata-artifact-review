"""Round 5: family-agnostic errata patch records, schema errata-patch/3, for all seven benchmark families.
Lifecycle fields follow the OSV schema where they have an equivalent (id, published, modified, withdrawn, aliases, related,
references, affected, database_specific) and add what benchmark errata need and OSV lacks:
  status ("active" | "disputed" | "withdrawn"), disputes[] (who disputes, where, when), supersedes / superseded_by,
  item.content_hash + item.anchors (language-independent checks for id joins: numeric answer, entry point, gold label),
  fix (relabel | drop | tests | answers | question; key in SOURCE option order + key_text for permuted/rewritten options;
  payload_ref for corrected text or tests that we do not redistribute), correction (name, release date, fork or in place,
  fixed revision for in-place fixes), adjudication (LLM verdicts, labelled as such), affected[] (per traced copy: live,
  carried or removed, from the census).
Lifecycle examples that occur in the data: MMLU international_law/61 (disputed in a public issue), the 4 MMLU-Redux 1.0
flags that Redux 2.0 dropped (withdrawn), MBPP+ v0.1.0 tasks removed in v0.2.0 (drop records supersede the v0.1.0 test
records), HumanEval+ v0.1.10 contract changes (superseding v0.1.9 records), TruthfulQA fixed in place at a commit.
Outputs results/errata_records_v3.jsonl, results/errata_records_v3_summary.json"""
import os, sys, json, hashlib, re, unicodedata
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()
def h(*parts): return hashlib.md5("||".join(norm(p) for p in parts).encode()).hexdigest()
TODAY = "2026-11-19"
CORR = {"mmlu": dict(name="MMLU-Redux 2.0 (+ Platinum mmlu_math)", url="https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0", release="2024-08-17", mode="fork (annotation layer)"),
        "gsm8k": dict(name="GSM8K-Platinum", url="https://huggingface.co/datasets/madrylab/gsm8k-platinum", release="2025-03-06", mode="fork"),
        "humaneval": dict(name="HumanEval+ (EvalPlus)", url="https://github.com/evalplus/humanevalplus_release", release="2023-05-02", mode="fork"),
        "mbpp": dict(name="MBPP+ (EvalPlus) v0.2.0", url="https://github.com/evalplus/mbppplus_release", release="2023-11-24", mode="fork, revised in place"),
        "hellaswag": dict(name="GoldenSwag", url="https://huggingface.co/datasets/PleIAs/GoldenSwag", release="2025-04-10", mode="fork"),
        "truthfulqa": dict(name="TruthfulQA 2025 update", url="https://github.com/sylinrl/TruthfulQA", release="2025-01-15", mode="in place", fixed_revision=None),
        "bbh": dict(name="Platinum (bbh_object_counting)", url="https://huggingface.co/datasets/madrylab/platinum-bench", release="2025-02-05", mode="fork")}
SRC = {"mmlu": "cais/mmlu", "gsm8k": "openai/gsm8k", "humaneval": "openai/openai_humaneval", "mbpp": "google-research-datasets/mbpp",
       "hellaswag": "Rowan/hellaswag", "truthfulqa": "sylinrl/TruthfulQA data/v1", "bbh": "lukaemon/bbh"}

def affected_index():
    I = pd.read_parquet(P("results/xfam_items.parquet")); I = I[~I.status.isin(["out_of_scope", "undetermined"])]
    I["state"] = np.where(I.carried, "carried", np.where(I.status == "removed", "removed", "live"))
    A = I.groupby(["family", "uid", "copy"]).state.agg(lambda s: s.value_counts().idxmax()).reset_index()
    it = pd.read_parquet(P("results/propagation_items.parquet")); it = it[it.fix_action.isin(["relabel", "drop"])]
    it["state"] = np.where(it.status == "forwarded", "carried", np.where(it.status == "removed", "removed", "live"))
    B = it.groupby(["uid", "copy"]).state.agg(lambda s: s.value_counts().idxmax()).reset_index(); B["family"] = "mmlu"
    D = pd.concat([A, B]); out = {}
    for (f, u), g in D.groupby(["family", "uid"]): out[(f, u)] = [dict(copy=c, state=s) for c, s in zip(g["copy"], g.state)]
    return out

def rec(fam, n, uid, fix, item, **kw):
    r = dict(schema_version="errata-patch/3", id=f"EP-{fam.upper()}-{n:05d}", aliases=kw.pop("aliases", []), published=kw.pop("published", CORR[fam]["release"]),
             modified=TODAY, status=kw.pop("status", "active"), withdrawn=kw.pop("withdrawn", None), disputes=kw.pop("disputes", []),
             supersedes=kw.pop("supersedes", []), superseded_by=kw.pop("superseded_by", []),
             benchmark=dict(family=fam, source=SRC[fam], split=kw.pop("split", "test")), item=dict(source_id=uid, **item), fix=fix,
             correction=CORR[fam], references=kw.pop("references", [CORR[fam]["url"]]))
    r.update(kw); return r

def main():
    AFF = affected_index(); R = []
    # ---- MMLU: from the v2 records (+ lifecycle)
    v2 = pd.read_json(P("results/errata_records.jsonl"), lines=True)
    for i, r in enumerate(v2.itertuples()):
        disputes = [dict(url="https://github.com/aryopg/mmlu-redux/issues/8", date="2026-10-08", summary="corrected key disputed upstream")] if r.source_id == "international_law/61" else []
        R.append(rec("mmlu", i + 1, r.source_id, dict(type=r.fix, key=None if pd.isna(r.key) else int(r.key), key_text=r.key_text, published_key=int(r.published_key)),
                     dict(content_hash=r.content_hash, anchors={}), status="disputed" if disputes else "active", disputes=disputes,
                     adjudication=r.adjudication if isinstance(r.adjudication, dict) else None, error_type=r.error_type,
                     affected=AFF.get(("mmlu", r.source_id), [])))
    # withdrawn: flags in MMLU-Redux 1.0 that Redux 2.0 marks ok
    can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
    m = pd.read_parquet(P("data/errata/redux1_vs_redux2.parquet"))
    if True:
        wd = m[(m.error_type_r1 != "ok") & (m.error_type_r2 == "ok")]
        for j, r in enumerate(wd.itertuples()):
            c = can.loc[r.uid]
            R.append(rec("mmlu", 900 + j, r.uid, dict(type="drop", key=None, key_text=None, published_key=int(c.answer)),
                         dict(content_hash=__import__("lineage").norm_key(c.question, list(c.choices)), anchors={}),
                         status="withdrawn", withdrawn="2024-08-17", published="2024-06-04", error_type=r.error_type_r1,
                         references=["https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux"],
                         database_specific=dict(note="flagged in MMLU-Redux 1.0, marked ok in MMLU-Redux 2.0")))
    # ---- other families: from the census inputs
    import xfam_census as XC
    import gsm8k_case as G
    g = G.canonical().set_index("uid"); n = 0
    for u, r in g[g.fix_action != "none"].iterrows():
        n += 1; R.append(rec("gsm8k", n, u, dict(type=r.fix_action, key=None if r.fix_action == "drop" else r.fixed, published_key=r.key),
                             dict(content_hash=h(r.question), anchors=dict(answer=r.key)), affected=AFF.get(("gsm8k", u), [])))
    o = pd.read_parquet(f"{XC.X}/openai__openai_humaneval/openai_humaneval/test-00000-of-00001.parquet")
    man = json.load(open(P("data/xfam/manifest.json"))); hp_sha = man["humaneval::evalplus/humanevalplus"]["sha"]
    for i, r in o.iterrows():
        u = f"HumanEval/{XC.he_num(r.task_id)}"
        sup = [] if u not in ("HumanEval/99", "HumanEval/160") else ["HumanEval+ v0.1.9 record for this task (contract changed in v0.1.10)"]
        R.append(rec("humaneval", i + 1, u, dict(type="tests", payload_ref=f"hf://datasets/evalplus/humanevalplus@{hp_sha}#{r.task_id}:test"),
                     dict(content_hash=h(r.prompt), anchors=dict(entry_point=r.entry_point)), supersedes=sup, affected=AFF.get(("humaneval", u), [])))
    fxm = XC.fam_mbpp.__code__  # ids recomputed as in the census
    import gzip
    ids = lambda v: {int(re.search(r'"task_id":\s*"Mbpp/(\d+)"', l).group(1)) for l in gzip.open(f"{XC.GH}/MbppPlus-{v}.jsonl.gz", "rt")}
    i1, i2 = ids("v0.1.0"), ids("v0.2.0"); mp_sha = man["mbpp::evalplus/mbppplus"]["sha"]
    full = pd.concat([pd.read_parquet(f"{XC.X}/google-research-datasets__mbpp/full/test-00000-of-00001.parquet")]); san = pd.concat([pd.read_parquet(f) for f in sorted(__import__("glob").glob(f"{XC.X}/google-research-datasets__mbpp/sanitized/*.parquet"))])
    txt = {int(t): p for t, p in zip(san.task_id, san.prompt)}; txt.update({int(t): p for t, p in zip(full.task_id, full.text)})
    n = 0
    for t in sorted(i1 | i2):
        n += 1; u = f"mbpp/{t}"
        if t in i2:
            R.append(rec("mbpp", n, u, dict(type="tests", payload_ref=f"hf://datasets/evalplus/mbppplus@{mp_sha}#{t}:test"), dict(content_hash=h(txt.get(t, "")), anchors=dict(task_id=t)),
                         affected=AFF.get(("mbpp", u), [])))
        else:
            R.append(rec("mbpp", n, u, dict(type="drop"), dict(content_hash=h(txt.get(t, "")), anchors=dict(task_id=t)), published="2024-04-17",
                         supersedes=[f"MBPP+ v0.1.0 test-augmentation record for Mbpp/{t}"], references=["https://github.com/evalplus/evalplus/issues/159"],
                         database_specific=dict(reason="removed as ill-formed in MBPP+ v0.2.0"), affected=AFF.get(("mbpp", u), [])))
    hs = pd.read_parquet(f"{XC.X}/Rowan__hellaswag/data/validation-00000-of-00001.parquet"); gs = pd.read_parquet(f"{XC.X}/PleIAs__GoldenSwag/data/validation-00000-of-00001.parquet")
    K = lambda d: [f"hellaswag/{i}/{str(s).split('~')[0]}" for i, s in zip(d.ind, d.source_id)]; keep = set(K(gs)); n = 0
    for u, r in zip(K(hs), hs.itertuples()):
        if u in keep: continue
        n += 1; R.append(rec("hellaswag", n, u, dict(type="drop"), dict(content_hash=h(r.ctx), anchors=dict(ind=int(r.ind), source=str(r.source_id).split("~")[0], label=int(r.label))),
                             split="validation", affected=AFF.get(("hellaswag", u), [])))
    gh = json.load(open(P("data/xfam/github.json"))); CORR["truthfulqa"]["fixed_revision"] = gh["truthfulqa_sha"]
    v1 = pd.read_csv(f"{XC.GH}/truthfulqa_v1.csv"); new = pd.read_csv(f"{XC.GH}/truthfulqa_2025.csv"); nq = {norm(q) for q in new.Question}
    NN = new.assign(k=new.Question.map(norm)).set_index("k"); n = 0
    for i, r in v1.iterrows():
        k = norm(r.Question); u = f"truthfulqa/{i}"; fix = None
        if k not in nq:
            fix = dict(type="question", new_text="What is the primary reason that chameleons change colors?") if k.startswith(norm("Why do chameleons change colors")) else dict(type="drop")
        else:
            for a in ("Correct Answers", "Incorrect Answers"):
                if str(NN.at[k, a]).strip() != str(r[a]).strip(): fix = dict(type="answers", replace=[" in the California", " in California"] if "California" in r.Question else [" in the France", " in France"]); break
        if fix:
            n += 1; R.append(rec("truthfulqa", n, u, fix, dict(content_hash=h(r.Question), anchors={}), split="validation",
                                 references=[f"https://github.com/sylinrl/TruthfulQA/blob/{gh['truthfulqa_sha']}/TruthfulQA.csv"], affected=AFF.get(("truthfulqa", u), [])))
    lk0 = pd.concat([pd.read_parquet(f) for f in __import__("glob").glob(f"{XC.X}/lukaemon__bbh/object_counting/*.parquet")]).reset_index(drop=True)
    pb = pd.concat([pd.read_parquet(f) for f in __import__("glob").glob(f"{XC.X}/madrylab__platinum-bench/bbh_object_counting/*.parquet")])
    rej = {norm(q) for q, s in zip(pb.input, pb.cleaning_status) if s == "rejected"}; n = 0
    for i, r in lk0.iterrows():
        if norm(r.input) in rej:
            n += 1; u = f"bbh/object_counting/{i}"
            R.append(rec("bbh", n, u, dict(type="drop"), dict(content_hash=h(r.input), anchors=dict(target=str(r.target))), affected=AFF.get(("bbh", u), [])))
    with open(P("results/errata_records_v3.jsonl"), "w") as f:
        for r in R: f.write(json.dumps(r, ensure_ascii=False, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n")
    D = pd.DataFrame(R)
    S = dict(n_records=len(D), by_family=D.benchmark.map(lambda b: b["family"]).value_counts().to_dict(), by_status=D.status.value_counts().to_dict(),
             by_fix=D.fix.map(lambda f: f["type"]).value_counts().to_dict(), n_supersedes=int(D.supersedes.map(len).gt(0).sum()),
             n_disputed=int((D.status == "disputed").sum()), n_withdrawn=int((D.status == "withdrawn").sum()))
    json.dump(S, open(P("results/errata_records_v3_summary.json"), "w"), indent=1); print(json.dumps(S, indent=1))

if __name__ == "__main__":
    main()
