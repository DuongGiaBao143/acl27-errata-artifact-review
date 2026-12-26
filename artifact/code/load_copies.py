"""Normalise every downloaded MMLU copy into one schema:
copy, config, lang, row, subject, question, choices(list), answer_idx, doc_uid, kind, meta
doc_uid = the canonical uid that the copy itself documents (e.g. Global-MMLU sample_id), else None.
Output: data/copies/<copy>.parquet and data/copies/registry.json"""
import os, re, glob, json, tarfile, io
import pandas as pd, numpy as np
from datasets import Dataset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "copies")
L = "ABCDEFGHIJ"

def sid2uid(s):
    # "abstract_algebra/test/0" -> "abstract_algebra/0"
    m = re.match(r"([a-z_]+)/test/(\d+)$", str(s))
    return f"{m.group(1)}/{m.group(2)}" if m else None

def letter(a):
    if isinstance(a, (int, np.integer)): return int(a)
    a = str(a).strip()
    if a in L: return L.index(a)
    if re.fullmatch(r"\d+", a): return int(a)
    return None

def frame(rows, copy, kind):
    df = pd.DataFrame(rows)
    if kind in ("translation",) and "doc_uid" not in df:
        # drop exact duplicate rows (some community copies ship each subject twice)
        k = df.question.astype(str) + "\x1f" + df.choices.map(lambda c: "\x1f".join(map(str, c))) + "\x1f" + df.answer_idx.astype(str)
        df = df[~k.duplicated()].reset_index(drop=True)
    df["copy"] = copy; df["kind"] = kind
    for c in ["doc_uid", "meta", "config", "lang", "subject"]:
        if c not in df: df[c] = None
    df["row"] = np.arange(len(df)) if "row" not in df else df["row"]
    df["choices"] = df["choices"].map(lambda x: [str(y) for y in x])
    df["answer_idx"] = df["answer_idx"].map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else int(x))
    return df[["copy", "kind", "config", "lang", "row", "subject", "question", "choices", "answer_idx", "doc_uid", "meta"]]

# ---------------- English mirrors in cais layout -----------------
def cais_layout(repo, copy, kind="mirror", pattern="*/test-*.parquet"):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, pattern))):
        sub = f.split("/")[-2]
        if sub == "all" and len(glob.glob(os.path.join(RAW, repo, pattern))) > 1: continue
        d = pd.read_parquet(f)
        for i, r in enumerate(d.itertuples()):
            rows.append(dict(config=sub, lang="en", row=i, subject=getattr(r, "subject", sub) or sub, question=r.question,
                             choices=list(r.choices), answer_idx=letter(r.answer)))
    return frame(rows, copy, kind)

def berkeley_tar(repo, copy):
    rows = []
    with tarfile.open(os.path.join(RAW, repo, "data.tar")) as t:
        for m in sorted(t.getmembers(), key=lambda m: m.name):
            if re.search(r"/test/[a-z_]+_test\.csv$", m.name):
                sub = os.path.basename(m.name)[:-9]
                d = pd.read_csv(io.BytesIO(t.extractfile(m).read()), header=None, keep_default_na=False)
                for i, r in d.iterrows():
                    rows.append(dict(config=sub, lang="en", row=i, subject=sub, question=r[0], choices=[r[1], r[2], r[3], r[4]],
                                     answer_idx=letter(r[5])))
    return frame(rows, copy, "mirror")

def arrow_layout(repo, copy, kind):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/data-*.arrow"))):
        sub = f.split("/")[-2]
        for i, r in enumerate(Dataset.from_file(f)):
            rows.append(dict(config=sub, lang="en", row=i, subject=sub, question=r["question"], choices=r["choices"],
                             answer_idx=letter(r["answer"]), meta=json.dumps({"error_type": r.get("error_type"), "correct_answer": str(r.get("correct_answer"))})))
    return frame(rows, copy, kind)

def hf_generative(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
        sub = f.split("/")[-2]
        for i, r in enumerate(pd.read_parquet(f).itertuples()):
            rows.append(dict(config=sub, lang="en", row=i, subject=sub, question=r.question, choices=list(r.choices),
                             answer_idx=letter(r.answer), meta=json.dumps({"error_type": r.error_type, "correct_answer": str(r.correct_answer)})))
    return frame(rows, copy, "redux-derivative")

def tiny(repo, copy):
    d = pd.read_parquet(glob.glob(os.path.join(RAW, repo, "all/test-*.parquet"))[0])
    rows = [dict(config="all", lang="en", row=i, subject=r.subject, question=r.question, choices=list(r.choices), answer_idx=letter(r.answer))
            for i, r in enumerate(d.itertuples())]
    return frame(rows, copy, "subset")

def mmlu_stem(repo, copy):
    d = pd.read_parquet(glob.glob(os.path.join(RAW, repo, "data/test-*.parquet"))[0])
    rows = [dict(config="all", lang="en", row=i, subject=r.subject, question=r.question, choices=list(r.choices), answer_idx=letter(r.answer))
            for i, r in enumerate(d.itertuples())]
    return frame(rows, copy, "subset")

def mmlu_sr(repo, copy):
    rows = []
    for var in ["question_only", "answer_only", "question_and_answer"]:
        for f in sorted(glob.glob(os.path.join(RAW, repo, f"{var}_test/*.csv"))):
            sub = os.path.basename(f)[len(var) + 1:-9]
            d = pd.read_csv(f, header=None, keep_default_na=False)
            for i, r in d.iterrows():
                rows.append(dict(config=var, lang="en", row=i, subject=sub, question=r[0], choices=[r[1], r[2], r[3], r[4]],
                                 answer_idx=letter(r[5])))
    return frame(rows, copy, "derived-rewrite")

def mmlu_pro(repo, copy):
    d = pd.read_parquet(glob.glob(os.path.join(RAW, repo, "data/test-*.parquet"))[0])
    rows = [dict(config="all", lang="en", row=i, subject=r.category, question=r.question, choices=list(r.options),
                 answer_idx=int(r.answer_index), meta=json.dumps({"src": r.src, "question_id": int(r.question_id)}))
            for i, r in enumerate(d.itertuples())]
    return frame(rows, copy, "derived")

def mmlu_prox(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
        lang = f.split("/")[-2]
        d = pd.read_parquet(f)
        oc = [c for c in d.columns if c.startswith("option_")]
        for i, r in enumerate(d.to_dict("records")):
            ch = [r[c] for c in oc if r[c] is not None and str(r[c]) != "N/A" and str(r[c]) != "nan"]
            rows.append(dict(config=lang, lang=lang, row=i, subject=r["category"], question=r["question"], choices=ch,
                             answer_idx=int(r["answer_index"]), meta=json.dumps({"src": r["src"], "question_id": int(r["question_id"]),
                                                                                "question_id_src": str(r.get("question_id_src"))})))
    return frame(rows, copy, "derived-translation")

def mmmlu(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "test/mmlu_*.csv"))):
        lang = os.path.basename(f)[5:-4]
        d = pd.read_csv(f, keep_default_na=False)
        for i, r in enumerate(d.to_dict("records")):
            rows.append(dict(config=lang, lang=lang.split("-")[0].lower(), row=i, subject=r["Subject"], question=r["Question"],
                             choices=[r["A"], r["B"], r["C"], r["D"]], answer_idx=letter(r["Answer"]),
                             meta=json.dumps({"orig_row": int(r["Unnamed: 0"])})))
    return frame(rows, copy, "translation")

def global_mmlu(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
        lang = f.split("/")[-2]
        d = pd.read_parquet(f)
        for i, r in enumerate(d.to_dict("records")):
            rows.append(dict(config=lang, lang=lang, row=i, subject=r["subject"], question=r["question"],
                             choices=[r["option_a"], r["option_b"], r["option_c"], r["option_d"]], answer_idx=letter(r["answer"]),
                             doc_uid=sid2uid(r["sample_id"]), meta=json.dumps({"is_annotated": bool(r["is_annotated"]),
                                                                              "cs_label": r["cultural_sensitivity_label"]})))
    return frame(rows, copy, "translation")

def okapi_jsonl(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "data/*/test.jsonl"))):
        lang = f.split("/")[-2]
        d = pd.read_json(f, lines=True)
        for i, r in enumerate(d.to_dict("records")):
            rows.append(dict(config=lang, lang=lang, row=i, subject=str(r["id"]).split("/")[0], question=r["instruction"],
                             choices=[r["option_a"], r["option_b"], r["option_c"], r["option_d"]], answer_idx=letter(r["answer"]),
                             doc_uid=sid2uid(r["id"])))
    return frame(rows, copy, "translation")

def okapi_json(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "data/*_test.json"))):
        lang = os.path.basename(f).split("_")[0]
        d = json.load(open(f))
        if isinstance(d, dict): d = list(d.values())[0] if len(d) == 1 else d
        for i, r in enumerate(d):
            rows.append(dict(config=lang, lang=lang, row=i, subject=str(r.get("id", "")).split("/")[0], question=r["instruction"],
                             choices=[r["option_a"], r["option_b"], r["option_c"], r["option_d"]], answer_idx=letter(r["answer"]),
                             doc_uid=sid2uid(r.get("id"))))
    return frame(rows, copy, "translation")

def mmlux(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "hendrycks_*_test.jsonl"))):
        m = re.match(r"hendrycks_(.+)_([A-Z]{2}(?:-[A-Z]{2})?)_test\.jsonl", os.path.basename(f))
        sub, lang = m.group(1), m.group(2).lower()
        d = pd.read_json(f, lines=True)
        for i, r in enumerate(d.to_dict("records")):
            ch = r.get("choices")
            rows.append(dict(config=f"{lang}", lang=lang, row=i, subject=sub, question=r["question"], choices=list(ch),
                             answer_idx=letter(r["answer"]), doc_uid=str(r["id"]) if re.fullmatch(r"[a-z_]+/\d+", str(r.get("id"))) else None))
    return frame(rows, copy, "translation")

def per_subject_parquet(repo, copy, lang, pattern="*/test-*.parquet", kind="translation"):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, pattern))):
        sub = f.split("/")[-2]
        d = pd.read_parquet(f)
        for i, r in enumerate(d.to_dict("records")):
            ch = r.get("choices")
            if ch is None: ch = [r.get(k) for k in ("A", "B", "C", "D")]
            rows.append(dict(config=lang, lang=lang, row=i, subject=r.get("subject", sub) or sub, question=r["question"],
                             choices=list(ch), answer_idx=letter(r["answer"])))
    return frame(rows, copy, kind)

CANON_UIDS = None
def canon_uid(i):
    global CANON_UIDS
    if CANON_UIDS is None:
        CANON_UIDS = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet")).uid.tolist()
    return CANON_UIDS[int(i)]

def mmmlu_mirror(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/*/*.parquet"))):
        lang, sub = f.split("/")[-3], f.split("/")[-2]
        d = pd.read_parquet(f)
        ic = "" if "" in d.columns else ("id" if "id" in d.columns else None)
        for i, r in enumerate(d.to_dict("records")):
            rows.append(dict(config=lang, lang=lang.split("_")[0].lower(), row=i, subject=sub, question=r["Question"],
                             choices=[r["A"], r["B"], r["C"], r["D"]], answer_idx=letter(r["Answer"]),
                             doc_uid=f"{sub}/{int(r[ic])}" if ic is not None else None))
    return frame(rows, copy, "translation")

def khalidalt(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
        sub = f.split("/")[-2]
        for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
            rows.append(dict(config="ar", lang="ar", row=i, subject=sub, question=r["Question"], choices=[r["A"], r["B"], r["C"], r["D"]],
                             answer_idx=letter(r["Answer"]), doc_uid=f"{sub}/{int(r['id'])}"))
    return frame(rows, copy, "translation")

def eu_mmlu(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "data/test/*/*.parquet"))):
        lang = f.split("/")[-2]
        for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
            if letter(r["Answer"]) is None or not isinstance(letter(r["Answer"]), int): continue
            rows.append(dict(config=lang, lang=lang.split("_")[0].lower(), row=i, subject=r["Subject"], question=r["Question"],
                             choices=[r[f"Choice_{k}"] for k in range(4)], answer_idx=letter(r["Answer"]),
                             doc_uid=f"{r['Subject']}/{int(r['Index'])}" if re.fullmatch(r"\d+", str(r["Index"])) else None))
    return frame(rows, copy, "translation")

def nytk(repo, copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
        sub = f.split("/")[-2]
        for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
            m = re.match(r"test_(\d+)$", str(r["id"]))
            # NB: the 'test_N' ids do not reliably point to canonical row N (verified: key mismatches in whole subjects),
            # so we keep them only as metadata and treat the copy as undocumented.
            rows.append(dict(config="hu", lang="hu", row=i, subject=sub, question=r["question"], choices=list(r["choices"]),
                             answer_idx=letter(r["answer"]), meta=json.dumps({"claimed_id": f"{sub}/{m.group(1)}" if m else None})))
    return frame(rows, copy, "translation")

def ro_mmlu(repo, copy):
    d = json.load(open(os.path.join(RAW, repo, "ro_test.json")))
    rows = [dict(config="ro", lang="ro", row=i, subject=str(r["id"]).split("/")[0], question=r["instruction"],
                 choices=[r["option_a"], r["option_b"], r["option_c"], r["option_d"]], answer_idx=letter(r["answer"]),
                 doc_uid=sid2uid(r["id"])) for i, r in enumerate(d)]
    return frame(rows, copy, "translation")

def via_english(repo, copy, kind, lang):
    """Copies that ship the English source text next to the translation: link on the English side."""
    rows = []
    if repo.startswith("sapienzanlp"):
        for i, line in enumerate(open(os.path.join(RAW, repo, "mmlu.test.json"))):
            r = json.loads(line)
            rows.append(dict(config=lang, lang=lang, row=i, subject=r["metadata"]["subject"], question=r["input"], choices=r["choices"],
                             answer_idx=int(r["label"]), meta=json.dumps({"linked_via": "english_source_field"})))
    elif repo.startswith("ilsp"):
        for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test-*.parquet"))):
            if "/all/" in f: continue
            for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
                rows.append(dict(config=lang, lang=lang, row=i, subject=r["orig_subject"], question=r["orig_question"],
                                 choices=list(r["orig_choices"]), answer_idx=letter(r["answer"]), meta=json.dumps({"linked_via": "english_source_field"})))
    elif repo.startswith("LeoLM"):
        for f in sorted(glob.glob(os.path.join(RAW, repo, "data/*.parquet"))):
            sub = os.path.basename(f)[:-8]
            for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
                rows.append(dict(config=lang, lang=lang, row=i, subject=sub, question=r["question"], choices=list(r["choices"]),
                                 answer_idx=letter(r["answer"]), meta=json.dumps({"linked_via": "english_source_field"})))
    return frame(rows, copy, kind)

def undocumented(repo, copy, lang, kind="translation"):
    rows = []
    if repo.startswith("FreedomIntelligence"):
        for f in sorted(glob.glob(os.path.join(RAW, repo, "*/test/*_test.csv"))):
            sub = os.path.basename(f)[:-9]
            d = pd.read_csv(f, header=None, keep_default_na=False)
            for i, r in d.iterrows():
                rows.append(dict(config=lang, lang=lang, row=i, subject=sub, question=r[0], choices=[r[1], r[2], r[3], r[4]], answer_idx=letter(r[5])))
    elif repo.startswith("CIIRC") or repo.startswith("MBZUAI") or repo.startswith("OVHai"):
        pat = {"CIIRC": "*/test-*.parquet", "MBZUAI": "*/train-*.parquet", "OVHaiLLM": "*/test/data.parquet"}[repo.split("-")[0].split("__")[0]]
        for f in sorted(glob.glob(os.path.join(RAW, repo, pat))):
            if "/all/" in f: continue
            sub = f.split("/")[-2] if not repo.startswith("OVHai") else f.split("/")[-3]
            for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
                q = r.get("question", r.get("question_ru")); ch = r.get("choices", r.get("choices_ru"))
                rows.append(dict(config=lang, lang=lang, row=i, subject=sub, question=q, choices=list(ch), answer_idx=letter(r["answer"])))
    elif repo.startswith("sarvamai"):
        for f in sorted(glob.glob(os.path.join(RAW, repo, f"{lang}/test-*.parquet"))):
            for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
                rows.append(dict(config=lang, lang=lang, row=i, subject=None, question=r["question"], choices=list(r["choices"]), answer_idx=letter(r["answer"])))
    return frame(rows, copy, kind)

def redux_es(repo, copy):
    """Spanish MMLU-Redux: per-subject files in Redux order; options left in English. Lineage = (subject, position),
    accepted only when the option lists are identical to the Redux row (documented-by-construction)."""
    rx = pd.read_parquet(os.path.join(ROOT, "data/errata/redux2_all.parquet"))
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, repo, "configs/*/test.parquet"))):
        sub = f.split("/")[-2]
        rs = rx[rx.subject == sub].sort_values("redux_idx").reset_index(drop=True)
        for i, r in enumerate(pd.read_parquet(f).to_dict("records")):
            du = rs.uid[i] if i < len(rs) and [str(x) for x in rs.choices[i]] == [str(x) for x in r["choices"]] else None
            rows.append(dict(config="es", lang="es", row=i, subject=sub, question=r["question"], choices=list(r["choices"]),
                             answer_idx=letter(r["answer"]), doc_uid=du,
                             meta=json.dumps({"error_type": r.get("error_type"), "correct_answer": str(r.get("correct_answer"))})))
    return frame(rows, copy, "redux-derivative")

def giovanivaldrighi(repo, copy):
    d = pd.read_parquet(os.path.join(RAW, repo, "data/test-00000-of-00001.parquet"))
    rows = [dict(config="all", lang="en", row=i, subject=r["subject"], question=r["question"], choices=list(r["choices"]),
                 answer_idx=letter(r["answer"])) for i, r in enumerate(d.to_dict("records"))]
    return frame(rows, copy, "subset")

def simple_evals(copy):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "harness_sources", "simple-evals_mmlu*.csv"))):
        lang = "en" if f.endswith("_mmlu.csv") else os.path.basename(f)[:-4].split("_")[-1].split("-")[0].lower()
        d = pd.read_csv(f, keep_default_na=False)
        for i, r in enumerate(d.to_dict("records")):
            rows.append(dict(config=os.path.basename(f)[:-4], lang=lang, row=i, subject=r.get("Subject"), question=r["Question"],
                             choices=[r["A"], r["B"], r["C"], r["D"]], answer_idx=letter(r["Answer"]),
                             doc_uid=(re.match(r"([a-z_]+?)(?:_test.*)?$", str(r.get("Subject"))).group(1) + f"/{int(r['Unnamed: 0'])}") if "Unnamed: 0" in r else None))
    return frame(rows, copy, "harness")

def berkeley_original(copy):
    rows = []
    with tarfile.open(os.path.join(RAW, "harness_sources", "berkeley_data.tar")) as t:
        for m in sorted(t.getmembers(), key=lambda m: m.name):
            if re.search(r"/test/[a-z_]+_test\.csv$", m.name):
                sub = os.path.basename(m.name)[:-9]
                d = pd.read_csv(io.BytesIO(t.extractfile(m).read()), header=None, keep_default_na=False)
                for i, r in d.iterrows():
                    rows.append(dict(config="all", lang="en", row=i, subject=sub, question=r[0], choices=[r[1], r[2], r[3], r[4]], answer_idx=letter(r[5])))
    return frame(rows, copy, "harness")

def opencompass_zip(copy):
    import zipfile
    rows = []
    with zipfile.ZipFile(os.path.join(RAW, "harness_sources", "opencompass_mmlu.zip")) as z:
        for n in sorted(z.namelist()):
            if re.search(r"/test/[a-z_]+_test\.csv$", n):
                sub = os.path.basename(n)[:-9]
                d = pd.read_csv(io.BytesIO(z.read(n)), header=None, keep_default_na=False)
                for i, r in d.iterrows():
                    rows.append(dict(config="all", lang="en", row=i, subject=sub, question=r[0], choices=[r[1], r[2], r[3], r[4]], answer_idx=letter(r[5])))
    return frame(rows, copy, "harness")

REGISTRY = {
    # copy_id: (loader, repo)
    "cais/mmlu": (lambda: cais_layout("cais__mmlu", "cais/mmlu", "original", "all/test-*.parquet"),),
    "hendrycks-tar (Stevross/mmlu)": (lambda: berkeley_tar("Stevross__mmlu", "hendrycks-tar (Stevross/mmlu)"),),
    "hails/mmlu_no_train": (lambda: cais_layout("hails__mmlu_no_train", "hails/mmlu_no_train"),),
    "tasksource/mmlu": (lambda: cais_layout("tasksource__mmlu", "tasksource/mmlu"),),
    "lighteval/mmlu": (lambda: cais_layout("lighteval__mmlu", "lighteval/mmlu"),),
    "jadeyang12/mmlu": (lambda: cais_layout("jadeyang12__mmlu", "jadeyang12/mmlu"),),
    "navitrix/mmlu": (lambda: cais_layout("navitrix__mmlu", "navitrix/mmlu"),),
    "nthngdy/mmlu_shuffled": (lambda: cais_layout("nthngdy__mmlu_shuffled", "nthngdy/mmlu_shuffled", "mirror-shuffled"),),
    "tinyBenchmarks/tinyMMLU": (lambda: tiny("tinyBenchmarks__tinyMMLU", "tinyBenchmarks/tinyMMLU"),),
    "TIGER-Lab/MMLU-STEM": (lambda: mmlu_stem("TIGER-Lab__MMLU-STEM", "TIGER-Lab/MMLU-STEM"),),
    "NiniCat/MMLU-SR": (lambda: mmlu_sr("NiniCat__MMLU-SR", "NiniCat/MMLU-SR"),),
    "fxmarty/mmlu-redux-2.0-ok": (lambda: arrow_layout("fxmarty__mmlu-redux-2.0-ok", "fxmarty/mmlu-redux-2.0-ok", "redux-derivative"),),
    "Green-Sky/mmlu-redux-2.0-for-llama.cpp": (lambda: arrow_layout("Green-Sky__mmlu-redux-2.0-for-llama.cpp", "Green-Sky/mmlu-redux-2.0-for-llama.cpp", "redux-derivative"),),
    "HuggingFaceFW/MMLU-Redux-2.0-Generative": (lambda: hf_generative("HuggingFaceFW__MMLU-Redux-2.0-Generative", "HuggingFaceFW/MMLU-Redux-2.0-Generative"),),
    "TIGER-Lab/MMLU-Pro": (lambda: mmlu_pro("TIGER-Lab__MMLU-Pro", "TIGER-Lab/MMLU-Pro"),),
    "li-lab/MMLU-ProX": (lambda: mmlu_prox("li-lab__MMLU-ProX", "li-lab/MMLU-ProX"),),
    "li-lab/MMLU-ProX-Lite": (lambda: mmlu_prox("li-lab__MMLU-ProX-Lite", "li-lab/MMLU-ProX-Lite"),),
    "openai/MMMLU": (lambda: mmmlu("openai__MMMLU", "openai/MMMLU"),),
    "CohereForAI/Global-MMLU": (lambda: global_mmlu("CohereForAI__Global-MMLU", "CohereForAI/Global-MMLU"),),
    "CohereForAI/Global-MMLU-Lite": (lambda: global_mmlu("CohereForAI__Global-MMLU-Lite", "CohereForAI/Global-MMLU-Lite"),),
    "alexandrainst/m_mmlu": (lambda: okapi_jsonl("alexandrainst__m_mmlu", "alexandrainst/m_mmlu"),),
    "jon-tow/okapi_mmlu": (lambda: okapi_json("jon-tow__okapi_mmlu", "jon-tow/okapi_mmlu"),),
    "Eurolingua/mmlux": (lambda: mmlux("Eurolingua__mmlux", "Eurolingua/mmlux"),),
    "baber/multilingual_mmlu": (lambda: mmmlu_mirror("baber__multilingual_mmlu", "baber/multilingual_mmlu"),),
    "giuliolovisotto/openai_multilingual_mmlu": (lambda: mmmlu_mirror("giuliolovisotto__openai_multilingual_mmlu", "giuliolovisotto/openai_multilingual_mmlu"),),
    "khalidalt/openai_mmlu_arabic": (lambda: khalidalt("khalidalt__openai_mmlu_arabic", "khalidalt/openai_mmlu_arabic"),),
    "EC-DGT-AI/EU-MMLU": (lambda: eu_mmlu("EC-DGT-AI__EU-MMLU", "EC-DGT-AI/EU-MMLU"),),
    "NYTK/hu-mmlu": (lambda: nytk("NYTK__hu-mmlu", "NYTK/hu-mmlu"),),
    "OpenLLM-Ro/ro_mmlu": (lambda: ro_mmlu("OpenLLM-Ro__ro_mmlu", "OpenLLM-Ro/ro_mmlu"),),
    "sapienzanlp/mmlu_italian": (lambda: via_english("sapienzanlp__mmlu_italian", "sapienzanlp/mmlu_italian", "translation", "it"),),
    "ilsp/mmlu_greek": (lambda: via_english("ilsp__mmlu_greek", "ilsp/mmlu_greek", "translation", "el"),),
    "LeoLM/MMLU_de": (lambda: via_english("LeoLM__MMLU_de", "LeoLM/MMLU_de", "translation", "de"),),
    "FreedomIntelligence/MMLU_Chinese": (lambda: undocumented("FreedomIntelligence__MMLU_Chinese", "FreedomIntelligence/MMLU_Chinese", "zh"),),
    "FreedomIntelligence/MMLU_Arabic": (lambda: undocumented("FreedomIntelligence__MMLU_Arabic", "FreedomIntelligence/MMLU_Arabic", "ar"),),
    "FreedomIntelligence/MMLU_Hindi": (lambda: undocumented("FreedomIntelligence__MMLU_Hindi", "FreedomIntelligence/MMLU_Hindi", "hi"),),
    "CIIRC-NLP/mmlu-cs": (lambda: undocumented("CIIRC-NLP__mmlu-cs", "CIIRC-NLP/mmlu-cs", "cs"),),
    "MBZUAI/human_translated_arabic_mmlu": (lambda: undocumented("MBZUAI__human_translated_arabic_mmlu", "MBZUAI/human_translated_arabic_mmlu", "ar"),),
    "OVHaiLLM/MMLU_ru": (lambda: undocumented("OVHaiLLM__MMLU_ru", "OVHaiLLM/MMLU_ru", "ru"),),
    "sarvamai/mmlu-indic (hi)": (lambda: undocumented("sarvamai__mmlu-indic", "sarvamai/mmlu-indic (hi)", "hi"),),
    "amias-mx/mmlu-redux-2.0-spanish": (lambda: redux_es("amias-mx__mmlu-redux-2.0-spanish", "amias-mx/mmlu-redux-2.0-spanish"),),
    "giovanivaldrighi/mmlu": (lambda: giovanivaldrighi("giovanivaldrighi__mmlu", "giovanivaldrighi/mmlu"),),
    "simple-evals CSVs (openaipublic)": (lambda: simple_evals("simple-evals CSVs (openaipublic)"),),
    "HELM source (berkeley data.tar)": (lambda: berkeley_original("HELM source (berkeley data.tar)"),),
    "OpenCompass mmlu.zip": (lambda: opencompass_zip("OpenCompass mmlu.zip"),),
    "sarvamai/mmlu-indic (en)": (lambda: undocumented("sarvamai__mmlu-indic", "sarvamai/mmlu-indic (en)", "en", "mirror-reordered"),),
}

def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    reg = {}
    regp = os.path.join(OUT, "registry.json")
    if os.path.exists(regp): reg = json.load(open(regp))
    for cid, (fn,) in REGISTRY.items():
        if only and cid not in only: continue
        try:
            df = fn()
            fp = os.path.join(OUT, cid.replace("/", "__").replace(" ", "_").replace("(", "").replace(")", "") + ".parquet")
            df.to_parquet(fp)
            reg[cid] = {"file": os.path.relpath(fp, ROOT), "n": int(len(df)), "kind": df.kind.iloc[0],
                        "configs": int(df.config.nunique()), "langs": sorted(set(map(str, df.lang.unique())))}
            print("OK", cid, len(df), df.config.nunique(), flush=True)
        except Exception as e:
            print("FAIL", cid, repr(e)[:300], flush=True)
    json.dump(reg, open(regp, "w"), indent=1)

if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
