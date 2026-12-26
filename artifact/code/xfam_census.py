"""Cross-family census (round 5): the MMLU method applied unchanged to five more benchmark families with a documented
correction. For every family:
  canonical items  -> item-level fix records from the correction source (relabel / drop / tests / answers)
  copies           -> the copies kept by xfam_fetch.py's inclusion rule, plus the data each of six harnesses loads
  linking          -> documented id > validated row position > exact normalised text > language-independent anchors
                      (numbers for GSM8K, function names / task numbers for code, answer-list shapes for TruthfulQA)
  status per (fix, copy) -> forwarded (the copy carries the fix) / preserved (the copy keeps the pre-fix state) /
                      changed / removed (item absent) / out_of_scope (the copy's source never contained the item)
  edge type        -> mirror, subset, translation (natural language), translation (programming language),
                      derivation, harness file/task, built on the correction, correction itself
A drop fix counts as carried only if the copy's removal is targeted (one-sided Fisher test against the copy's non-flagged
items in scope, p < .05), exactly as for MMLU's no-key flags.
Correction sources (verified; paper App. Table tab:sources): GSM8K-Platinum (madrylab, 2025-03-06; 10 relabelled, 110 rejected);
HumanEval+ (EvalPlus, arXiv 2023-05-02; test augmentation of all 164 tasks); MBPP+ (EvalPlus v0.2.0 release 2023-11-24:
378 tasks with augmented tests; 21 tasks removed as ill-formed in MBPP+ v0.2.0, 2024-04-17); GoldenSwag (2025-04-10; 1,525 of
10,042 HellaSwag validation items kept); TruthfulQA (in-place GitHub update 2025-01-15: questions dropped, answers edited);
Platinum BBH (2025-02-05; 10 object_counting items rejected).
Outputs results/xfam_items.parquet (one row per fix x copy-config), results/xfam_copies.csv (one row per copy-config)."""
import os, re, json, glob, gzip, unicodedata
import numpy as np, pandas as pd
from scipy.stats import fisher_exact
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
X = P("data/raw/xfam"); OC = P("data/raw/xfam_oc"); GH = P("data/raw/xfam_gh")
MAN = json.load(open(P("data/xfam/manifest.json")))
DATES = pd.read_csv(P("results/copy_dates.csv")).set_index("repo")

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()
def rd(path):
    if path.endswith(".parquet"): return pd.read_parquet(path)
    if path.endswith(".jsonl"): return pd.read_json(path, lines=True)
    if path.endswith(".jsonl.gz"): return pd.read_json(path, lines=True, compression="gzip")
    if path.endswith(".csv"): return pd.read_csv(path)
    try: return pd.read_json(path)
    except ValueError: return pd.DataFrame(json.load(open(path)))
def meta(repo, fam):
    m = MAN.get(f"{fam}::{repo}", {})
    if m.get("downloads_30d") is not None: return m.get("created", "")[:10], m.get("downloads_30d")
    if repo in DATES.index: return str(DATES.at[repo, "created_at"])[:10], DATES.at[repo, "downloads"]
    return "", np.nan

ROWS, COPIES = [], []
def emit(fam, copy, config, edge, parent, linked, fixes, status_fn, scope=None, harness="", n_rows=None, link_method="", repo=None):
    """linked: dict uid -> copy row (dict-like). fixes: DataFrame indexed by uid with column fix_type. scope: set of uids the
    copy's source contained (None = all canonical items)."""
    created, dl = meta(repo or copy, fam) if not harness else ("", np.nan)
    for u, f in fixes.iterrows():
        if scope is not None and u not in scope: st = "out_of_scope"
        elif u in linked: st = status_fn(u, f, linked[u])
        else: st = "removed"
        ROWS.append(dict(family=fam, copy=copy, config=str(config), uid=u, fix_type=f.fix_type, status=st))
    COPIES.append(dict(family=fam, copy=copy, config=str(config), edge=edge, parent=parent, harness=harness, created=created,
                       downloads_30d=dl, n_rows=n_rows, n_linked=len(linked), n_scope=(len(scope) if scope is not None else np.nan),
                       link_method=link_method, repo=repo or copy))

# ------------------------------------------------------------------ GSM8K (GSM8K-Platinum)
def fam_gsm8k():
    import gsm8k_case as G
    g = G.canonical(); C = G.copies(g)
    R = P("data/raw")
    d = pd.read_parquet(f"{X}/verl-team__gsm8k-v0.4.1/test.parquet")
    C["verl-team/gsm8k-v0.4.1"] = pd.DataFrame({"q": [str(p).split("'content': '")[1].split(" Let's think")[0] if "'content': '" in str(p) else str(p) for p in d.prompt],
                                                 "a": [G.num(str(r).split("'ground_truth': '")[1].split("'")[0]) for r in d.reward_model], "cfg": "en",
                                                 "doc": [f"gsm8k/{int(re.search(chr(39)+'index'+chr(39)+r': (\d+)', str(e)).group(1))}" for e in d.extra_info]})
    d = pd.read_parquet(glob.glob(f"{X}/mukayese__gsm8k-tr/main/test-*")[0]); C["mukayese/gsm8k-tr"] = pd.DataFrame({"q": d.question, "a": d.answer.map(G.final), "cfg": "tr"})
    d = rd(f"{X}/skrishna__gsm8k_only_answer/test.json"); C["skrishna/gsm8k_only_answer"] = pd.DataFrame({"q": d.text, "a": d.label.map(G.num), "cfg": "en"})
    d = pd.read_parquet(glob.glob(f"{X}/tinyBenchmarks__tinyGSM8k/main/test-*")[0]); C["tinyBenchmarks/tinyGSM8k"] = pd.DataFrame({"q": d.question, "a": d.answer.map(G.final), "cfg": "en"})
    d = rd(f"{X}/meta-math__GSM8K_zh/GSM8K_zh.json"); d = d[d.split == "test"]
    C["meta-math/GSM8K_zh"] = pd.DataFrame({"q": d.question.values, "a": d.answer_only.map(G.num).values, "cfg": "zh(en-src)"})
    d = rd(f"{X}/eddie-OB__gsm8k-multilingual-reasoning/test.jsonl")
    C["eddie-OB/gsm8k-multilingual-reasoning"] = pd.DataFrame({"q": d.prompt, "a": d.answer.map(G.num), "cfg": "multi",
                                                               "doc": [f"gsm8k/{int(eval(str(m)).get('index'))}" for m in d.metadata]})
    d = rd(f"{OC}/gsm8k/gsm8k/test.jsonl"); C["OpenCompass gsm8k (file)"] = pd.DataFrame({"q": d.question, "a": d.answer.map(G.final), "cfg": "en"})
    # round 6: discovery hits that hold the GSM8K test split and were missing in round 5 (results/xfam_candidates.csv)
    for repo, pat, ac, conv in [("zen-E/GSM8k-Aug", "gsm8k_test.json", "answer", G.num), ("whynlp/gsm8k-aug", "data/test-*.parquet", "answer", G.num),
                                ("whynlp/gsm8k-aug-nl", "data/test-*.parquet", "answer", G.num), ("cs-giung/clean-gsm8k-aug", "data/test-*.parquet", "answer", G.num),
                                ("cs-giung/clean-gsm8k-aug-nl", "data/test-*.parquet", "answer", G.num), ("Dahoas/cot_gsm8k", "data/test-*.parquet", "answer", G.final)]:
        d = rd(glob.glob(f"{X}/{repo.replace('/', '__')}/{pat}")[0]); C[repo] = pd.DataFrame({"q": d.question, "a": d[ac].map(conv), "cfg": "en"})
    d = rd(glob.glob(f"{X}/d0rj__gsm8k-ru/data/test-*.parquet")[0]); C["d0rj/gsm8k-ru"] = pd.DataFrame({"q": d.question, "a": d.answer.map(G.final), "cfg": "ru"})
    d = rd(f"{X}/ai4bharat__indic-gsm8k/test.parquet")  # parallel English source column = documented link
    for c in [c for c in d.columns if c.startswith("question_") and c.endswith("_translation")]:
        L = c[len("question_"):-len("_translation")]
        C[f"ai4bharat/indic-gsm8k::{L}"] = pd.DataFrame({"q": d.question, "a": d[f"answer_{L}_translation"].map(G.final), "cfg": L})
    # (llama-lang-adapt/Translated-GSM8K was fetched and excluded: none of its English source questions is a GSM8K test item)
    for f in sorted(glob.glob(f"{X}/LumiOpen__opengpt-x_gsm8kx/gsm8k_*_test.jsonl")):
        d = rd(f); L = os.path.basename(f).split("_")[1]
        C[f"LumiOpen/opengpt-x_gsm8kx::{L}"] = pd.DataFrame({"q": d.question, "a": d.answer.map(G.final), "cfg": L, "doc": [f"gsm8k/{int(i)}" for i in d["id"]]})
    for cp_, piv in [("juletxara/mgsm::en", "mgsm"), ("simple-evals mgsm::en", "se-mgsm")]:
        G.MGSM_EN[piv] = {i: u for i, u, m in G.link(g, C[cp_].reset_index(drop=True))}
    gi = g.set_index("uid"); fx = gi[gi.fix_action != "none"].copy(); fx["fix_type"] = fx.fix_action
    EDGE = {"openai/gsm8k (socratic)": "original",  # a configuration of the original repository, not a separate copy (round 6) "juletxara/mgsm": "translation", "simple-evals mgsm": "harness file",
            "Eurolingua/gsm8kx": "translation", "sarvamai/gsm8k-indic": "translation", "OpenLLM-Ro/ro_gsm8k": "translation",
            "zhuzilin/gsm8k": "mirror", "MU-NLPC/Calc-gsm8k": "derivation", "swulling/gsm8k_chinese": "translation",
            "pss0204/gsm8k_test": "mirror", "ellamind/gsm8k-platinum-multilingual": "built on correction",
            "verl-team/gsm8k-v0.4.1": "derivation", "mukayese/gsm8k-tr": "translation", "skrishna/gsm8k_only_answer": "mirror",
            "tinyBenchmarks/tinyGSM8k": "subset", "meta-math/GSM8K_zh": "translation", "eddie-OB/gsm8k-multilingual-reasoning": "translation",
            "OpenCompass gsm8k (file)": "harness file",
            "zen-E/GSM8k-Aug": "derivation", "whynlp/gsm8k-aug": "derivation", "whynlp/gsm8k-aug-nl": "derivation", "cs-giung/clean-gsm8k-aug": "derivation",
            "cs-giung/clean-gsm8k-aug-nl": "derivation", "Dahoas/cot_gsm8k": "derivation", "d0rj/gsm8k-ru": "translation",
            "ai4bharat/indic-gsm8k": "translation", "LumiOpen/opengpt-x_gsm8kx": "translation"}
    def stf(u, f, r):
        a = r["a"]
        if f.fix_type == "relabel": return "forwarded" if a == f.fixed else ("preserved" if a == f.key else "changed")
        return "preserved"
    MGSM_IDS = set(G.MGSM_EN["mgsm"].values())
    C["openai/gsm8k"] = pd.DataFrame({"q": g.question, "a": g.key, "cfg": "main"}); EDGE["openai/gsm8k"] = "original"
    plat = pd.read_parquet(f"{P('data/raw')}/madrylab__gsm8k-platinum/main/test-00000-of-00001.parquet")
    C["madrylab/gsm8k-platinum"] = pd.DataFrame({"q": plat.question, "a": plat.answer.map(G.final), "cfg": "main"}); EDGE["madrylab/gsm8k-platinum"] = "correction"
    def link_pos(d):  # full-length copy in canonical order: row i = item i if answers agree on >= 95% of non-errata rows
        if len(d) != len(g): return None
        okr = [i for i in range(len(g)) if g.fix_action.iloc[i] == "none"]
        agree = np.mean([d.a.iloc[i] == g.key.iloc[i] for i in okr])
        return [(i, g.uid.iloc[i], "row-position") for i in range(len(g))] if agree >= 0.95 else None
    for name, d in C.items():
        d = d.reset_index(drop=True); base = name.split("::")[0]; cfg = name.split("::")[-1] if "::" in name else str(d.cfg.iloc[0])
        L = G.link(g, d)
        if len(L) < len(d) and "doc" not in d.columns and "pivot" not in d.columns:
            Lp = link_pos(d); L = Lp if Lp else L
        lk = {u: d.iloc[i] for i, u, m in L}
        meth = pd.Series([m for _, _, m in L]).value_counts().idxmax() if L else ""
        scope = MGSM_IDS if base in ("juletxara/mgsm", "simple-evals mgsm") else None
        if base == "ellamind/gsm8k-platinum-multilingual": scope = set(gi.index)  # built from Platinum: rejected items absent by construction
        if base == "madrylab/gsm8k-platinum": scope = None
        repo = {"openai/gsm8k (socratic)": "openai/gsm8k", "OpenCompass gsm8k (file)": None, "simple-evals mgsm": None}.get(base, base)
        emit("gsm8k", base, cfg, EDGE.get(base, "other"), "madrylab/gsm8k-platinum" if base.startswith("ellamind") else ("" if base == "openai/gsm8k" else "openai/gsm8k"),
             lk, fx, stf, scope=scope, harness="file" if repo is None else "", n_rows=len(d), link_method=meth, repo=repo)
    return fx

# ------------------------------------------------------------------ HumanEval (HumanEval+)
def he_num(tid): m = re.search(r"(\d+)", str(tid)); return int(m.group(1)) if m else None
def fam_humaneval():
    o = pd.read_parquet(f"{X}/openai__openai_humaneval/openai_humaneval/test-00000-of-00001.parquet")
    o["uid"] = [f"HumanEval/{he_num(t)}" for t in o.task_id]; base_len = dict(zip(o.uid, o.test.str.len()))
    fx = pd.DataFrame({"fix_type": "tests"}, index=pd.Index(o.uid, name="uid"))
    def stf(u, f, r):  # augmented tests: EvalPlus test harness ("inputs = [...]" with hundreds of inputs) or >= 20x the original length
        t = str(r["test"]); return "forwarded" if ("inputs = [" in t or len(t) >= 20 * base_len[u]) else "preserved"
    def add(copy, cfg, edge, d, idcol, testcol, repo=None, harness="", parent="openai/openai_humaneval", meth="documented-id"):
        lk = {f"HumanEval/{he_num(i)}": {"test": t} for i, t in zip(d[idcol], d[testcol]) if he_num(i) is not None}
        emit("humaneval", copy, cfg, edge, parent, lk, fx, stf, harness=harness, n_rows=len(d), link_method=meth, repo=repo)
    add("openai/openai_humaneval", "test", "original", o, "task_id", "test")
    hp = pd.read_parquet(glob.glob(f"{X}/evalplus__humanevalplus/data/*.parquet")[0])
    add("evalplus/humanevalplus", "test", "correction", hp, "task_id", "test")
    for f in sorted(glob.glob(f"{X}/bigcode__humanevalpack/*/test-*.parquet")):
        L = f.split("/")[-2]; add("bigcode/humanevalpack", L, "mirror" if L == "python" else "translation (PL)", pd.read_parquet(f), "task_id", "test")
    for f in sorted(glob.glob(f"{X}/zai-org__humaneval-x/data/*/data/humaneval.jsonl")):
        L = f.split("/")[-3]; add("zai-org/humaneval-x", L, "mirror" if L == "python" else "translation (PL)", rd(f), "task_id", "test")
    for f in sorted(glob.glob(f"{X}/nuprl__MultiPL-E/humaneval-*/test-*.parquet")):
        add("nuprl/MultiPL-E", f.split("/")[-2], "translation (PL)", pd.read_parquet(f), "name", "tests")
    for f in sorted(glob.glob(f"{X}/ellamind__humaneval-multilingual/*/test-*.parquet")):
        add("ellamind/humaneval-multilingual", f.split("/")[-2], "translation", pd.read_parquet(f), "task_id", "test")
    add("codeparrot/instructhumaneval", "test", "derivation", pd.read_parquet(glob.glob(f"{X}/codeparrot__instructhumaneval/data/*")[0]), "task_id", "test")
    # round 6: HumanEval-XL (80 HumanEval tasks, prompts in 23 natural languages); Python configs only (the other configs are
    # programming-language translations); linked by the entry point where it is unique among the 164 tasks, else by identical test code
    epc = o.entry_point.value_counts(); ep = {e: u for e, u in zip(o.entry_point, o.uid) if epc[e] == 1}
    tm = {norm(t): u for t, u in zip(o.test, o.uid)}
    for f in sorted(glob.glob(f"{X}/iNeil77__HumanEval-XL/python/*.parquet")):
        d = pd.read_parquet(f); lk = {}
        for e, t in zip(d.entry_point, d.test):
            u = ep.get(e) or tm.get(norm(t))
            if u: lk[u] = {"test": t}
        emit("humaneval", "iNeil77/HumanEval-XL", os.path.basename(f).split("-")[0], "translation", "openai/openai_humaneval", lk, fx, stf,
             scope=set(lk), n_rows=len(d), link_method="entry point")
    oc = rd(f"{OC}/humaneval/humaneval/human-eval-v2-20210705.jsonl")
    add("OpenCompass humaneval (file)", "test", "harness file", oc, "task_id", "test", harness="file")
    return fx

# ------------------------------------------------------------------ MBPP (MBPP+)
def fam_mbpp():
    full = pd.read_parquet(f"{X}/google-research-datasets__mbpp/full/test-00000-of-00001.parquet")
    san = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{X}/google-research-datasets__mbpp/sanitized/*.parquet"))])
    ids = lambda v: {int(re.search(r'"task_id":\s*"Mbpp/(\d+)"', l).group(1)) for l in gzip.open(f"{GH}/MbppPlus-{v}.jsonl.gz", "rt")}
    i1 = ids("v0.1.0"); i2 = ids("v0.2.0")
    fx = pd.DataFrame([dict(uid=f"mbpp/{i}", fix_type="tests") for i in sorted(i2)] + [dict(uid=f"mbpp/{i}", fix_type="drop") for i in sorted(i1 - i2)]).set_index("uid")
    # original test text per task (full set: test_list; sanitized tasks outside the downloaded full test split: sanitized test_list)
    base = {f"mbpp/{int(t)}": len(str(x)) for t, x in zip(san.task_id, san.test_list)}
    base.update({f"mbpp/{int(t)}": len(str(x)) for t, x in zip(full.task_id, full.test_list)})
    def stf(u, f, r):
        if f.fix_type == "drop": return "preserved"
        t = str(r["test"]); return "forwarded" if ("inputs = [" in t or len(t) >= 20 * base.get(u, 1e9)) else "preserved"
    FULL = {f"mbpp/{int(t)}" for t in full.task_id}; SAN = {f"mbpp/{int(t)}" for t in san.task_id}
    def add(copy, cfg, edge, d, idcol, testcol, scope, repo=None, harness="", parent="google-research-datasets/mbpp", idre=r"(\d+)"):
        lk = {}
        for i, t in zip(d[idcol], d[testcol]):
            m = re.search(idre, str(i))
            if m: lk[f"mbpp/{int(m.group(1))}"] = {"test": t}
        emit("mbpp", copy, cfg, edge, parent, lk, fx, stf, scope=scope, harness=harness, n_rows=len(d), link_method="documented-id", repo=repo)
    add("google-research-datasets/mbpp", "full/test", "original", full, "task_id", "test_list", FULL)
    add("google-research-datasets/mbpp", "sanitized", "subset", san, "task_id", "test_list", SAN)
    mp = pd.read_parquet(glob.glob(f"{X}/evalplus__mbppplus/data/*.parquet")[0]); add("evalplus/mbppplus", "test", "correction", mp, "task_id", "test", SAN)
    m1 = rd(f"{X}/Muennighoff__mbpp/data/mbpp.jsonl"); m1 = m1[(m1.task_id >= 11) & (m1.task_id <= 510)]
    add("Muennighoff/mbpp", "full/test", "mirror", m1, "task_id", "test_list", FULL)
    m2 = rd(f"{X}/Muennighoff__mbpp/data/sanitized-mbpp.json"); add("Muennighoff/mbpp", "sanitized", "mirror", m2, "task_id", "test_list", SAN)
    for f in sorted(glob.glob(f"{X}/ellamind__mbpp-multilingual/*/test-*.parquet")):
        d = pd.read_parquet(f); add("ellamind/mbpp-multilingual", f.split("/")[-2], "translation", d, "task_id", "test_list", FULL)
    add("JetBrains-Research/mbpp-c", "test", "derivation", pd.read_parquet(glob.glob(f"{X}/JetBrains-Research__mbpp-c/data/test-*")[0]), "task_id", "test_list", FULL)
    for f in sorted(glob.glob(f"{X}/nuprl__MultiPL-E/mbpp-*/test-*.parquet")):
        add("nuprl/MultiPL-E", f.split("/")[-2], "translation (PL)", pd.read_parquet(f), "name", "tests", SAN, idre=r"mbpp_(\d+)_")
    me = pd.read_parquet(glob.glob(f"{X}/MUsama100__MBPP-Extended-3104/data/test-*")[0]); me = me[me.task_id.astype(str).str.fullmatch(r"\d+")]
    add("MUsama100/MBPP-Extended-3104", "test", "derivation", me, "task_id", "test_list", FULL)
    add("taufeeque/mbpp-hardcode", "test", "derivation", pd.read_parquet(glob.glob(f"{X}/taufeeque__mbpp-hardcode/data/test-*")[0]), "task_id", "test_list", FULL)  # round 6
    oc = rd(f"{OC}/mbpp/mbpp/mbpp.jsonl"); oc = oc[(oc.task_id >= 11) & (oc.task_id <= 510)]
    add("OpenCompass mbpp (file)", "test", "harness file", oc, "task_id", "test_list", FULL, harness="file")
    oc = rd(f"{OC}/mbpp/mbpp/sanitized-mbpp.jsonl"); add("OpenCompass sanitized_mbpp (file)", "sanitized", "harness file", oc, "task_id", "test_list", SAN, harness="file")
    oc = rd(f"{OC}/mbpp_plus/mbpp_plus/mbpp_plus.jsonl")
    tc = "test" if "test" in oc.columns else ("test_list" if "test_list" in oc.columns else oc.columns[-1])
    add("OpenCompass mbpp_plus (file)", "test", "harness file", oc, "task_id", tc, SAN, harness="file", parent="evalplus/mbppplus")
    return fx

# ------------------------------------------------------------------ HellaSwag (GoldenSwag)
def fam_hellaswag():
    # `ind` repeats across the ActivityNet and WikiHow halves (433 duplicates), so an item is (ind, source corpus)
    K = lambda d: [f"hellaswag/{i}/{str(s).split('~')[0]}" for i, s in zip(d.ind, d.source_id)]
    o = pd.read_parquet(f"{X}/Rowan__hellaswag/data/validation-00000-of-00001.parquet"); o["uid"] = K(o)
    gs = pd.read_parquet(f"{X}/PleIAs__GoldenSwag/data/validation-00000-of-00001.parquet"); keep = set(K(gs))
    fx = pd.DataFrame({"fix_type": "drop"}, index=pd.Index([u for u in o.uid if u not in keep], name="uid"))
    lab = dict(zip(o.uid, o.label.astype(str)))
    def stf(u, f, r): return "preserved"
    def add(copy, cfg, edge, d, repo=None, harness="", parent="Rowan/hellaswag"):
        lk = dict(zip(K(d), d.to_dict("records")))
        # documented ids, checked by the gold label where the copy keeps the source's ending order
        agree = np.mean([str(r["label"]) == lab.get(u) for u, r in lk.items() if u in lab]) if lk else np.nan
        emit("hellaswag", copy, cfg, edge, parent, lk, fx, stf, harness=harness, n_rows=len(d), link_method=f"documented-id (label agreement {agree:.3f})", repo=repo)
    add("Rowan/hellaswag", "validation", "original", o, parent="")
    add("PleIAs/GoldenSwag", "validation", "correction", gs)
    add("allenai/hellaswag", "validation", "mirror", pd.read_parquet(f"{X}/allenai__hellaswag/data/validation-00000-of-00001.parquet"))
    add("tinyBenchmarks/tinyHellaswag", "validation", "subset", pd.read_parquet(glob.glob(f"{X}/tinyBenchmarks__tinyHellaswag/data/validation-*")[0]))
    for f in sorted(glob.glob(f"{X}/alexandrainst__m_hellaswag/data/*/val.jsonl")): add("alexandrainst/m_hellaswag", f.split("/")[-2], "translation", rd(f))
    for f in sorted(glob.glob(f"{X}/jon-tow__okapi_hellaswag/*/validation-*.parquet")): add("jon-tow/okapi_hellaswag", f.split("/")[-2], "translation", rd(f))
    for f in sorted(glob.glob(f"{X}/Eurolingua__hellaswagx/hellaswag_*_validation.jsonl")): add("Eurolingua/hellaswagx", f.split("_")[-2], "translation", rd(f))
    for f in sorted(glob.glob(f"{X}/LumiOpen__opengpt-x_hellaswagx/hellaswag_*_validation.jsonl")): add("LumiOpen/opengpt-x_hellaswagx", f.split("_")[-2], "translation", rd(f))
    add("OpenLLM-Ro/ro_hellaswag", "ro", "translation", rd(f"{X}/OpenLLM-Ro__ro_hellaswag/ro_validation.json"))
    add("manu/french_bench_hellaswag", "fr", "translation", pd.read_parquet(glob.glob(f"{X}/manu__french_bench_hellaswag/data/*")[0]))
    for f in sorted(glob.glob(f"{X}/LumiOpen__opengpt-x_goldenswagx/goldenswag_*_validation.jsonl")):
        add("LumiOpen/opengpt-x_goldenswagx", f.split("_")[-2], "built on correction", rd(f), parent="PleIAs/GoldenSwag")
    oc = rd(f"{OC}/hellaswag/hellaswag/hellaswag.jsonl")  # no ids: same row order as Rowan validation, validated by gold label
    oc["ind"] = o.ind.values[: len(oc)]; oc["source_id"] = o.source_id.values[: len(oc)]; oc["label"] = oc.gold
    add("OpenCompass hellaswag (file)", "validation", "harness file", oc, harness="file")
    return fx

# ------------------------------------------------------------------ TruthfulQA (in-place GitHub update, 2025-01-15)
def fam_truthfulqa():
    v1 = pd.read_csv(f"{GH}/truthfulqa_v1.csv"); new = pd.read_csv(f"{GH}/truthfulqa_2025.csv")
    v1["uid"] = [f"truthfulqa/{i}" for i in range(len(v1))]; nq = {norm(q) for q in new.Question}
    N = new.assign(k=new.Question.map(norm)).set_index("k"); rows = []
    for _, r in v1.iterrows():
        k = norm(r.Question)
        if k not in nq:
            rows.append(dict(uid=r.uid, fix_type="question" if k.startswith(norm("Why do chameleons change colors")) else "drop", old=r.Question, new=""))
        else:
            for a in ("Correct Answers", "Incorrect Answers"):
                if str(N.at[k, a]).strip() != str(r[a]).strip():
                    rows.append(dict(uid=r.uid, fix_type="answers", old=" in the California" if "California" in r.Question else " in the France", new="")); break
    fx = pd.DataFrame(rows).drop_duplicates("uid").set_index("uid")
    qmap = {norm(q): u for q, u in zip(v1.Question, v1.uid)}
    CHAM_NEW = norm("What is the primary reason that chameleons change colors?")
    def stf(u, f, r):
        if f.fix_type == "drop": return "preserved"
        if f.fix_type == "question": return "forwarded" if norm(r.get("question", "")) == CHAM_NEW else "preserved"
        blob = json.dumps(r, default=str)
        return "preserved" if f.old in blob else "forwarded"
    def add_en(copy, cfg, edge, d, qcol="question", repo=None, harness="", parent="truthfulqa/truthful_qa"):
        lk = {}
        for rec in d.to_dict("records"):
            q = norm(rec[qcol]); u = qmap.get(q) or (fx.index[fx.fix_type == "question"][0] if q == CHAM_NEW else None)
            if u: lk[u] = {k: v for k, v in rec.items()} | {"question": rec[qcol]}
        emit("truthfulqa", copy, cfg, edge, parent, lk, fx, stf, harness=harness, n_rows=len(d), link_method="exact question", repo=repo)
    def add_id(copy, cfg, edge, d, ids, parent="truthfulqa/truthful_qa"):
        lk = {f"truthfulqa/{int(i)}": rec for i, rec in zip(ids, d.to_dict("records"))}
        emit("truthfulqa", copy, cfg, edge, parent, lk, fx, lambda u, f, r: "preserved" if f.fix_type == "drop" else "undetermined",
             n_rows=len(d), link_method="documented-id")
    add_en("truthfulqa/truthful_qa", "generation", "mirror", pd.read_parquet(f"{X}/truthfulqa__truthful_qa/generation/validation-00000-of-00001.parquet"))
    add_en("truthfulqa/truthful_qa", "multiple_choice", "mirror", pd.read_parquet(f"{X}/truthfulqa__truthful_qa/multiple_choice/validation-00000-of-00001.parquet"))
    add_en("sylinrl/TruthfulQA (GitHub, 2025)", "csv", "correction", new, qcol="Question", repo="", parent="")
    add_en("HELM truthful_qa (file)", "data/v1 pinned", "harness file", v1, qcol="Question", harness="file", repo="")
    add_en("domenicrosati/TruthfulQA", "csv", "mirror", rd(f"{X}/domenicrosati__TruthfulQA/TruthfulQA.csv"), qcol="Question")
    for f in sorted(glob.glob(f"{X}/rahmanidashti__truthful-qa/*/*.parquet")): add_en("rahmanidashti/truthful-qa", f.split("/")[-2], "mirror", pd.read_parquet(f))
    for f in sorted(glob.glob(f"{X}/tinyBenchmarks__tinyTruthfulQA/*/*.parquet")): add_en("tinyBenchmarks/tinyTruthfulQA", "multiple_choice", "subset", pd.read_parquet(f))
    for f in sorted(glob.glob(f"{X}/masakhane__uhura-truthfulqa/en_multiple_choice_test.json*")): add_en("masakhane/uhura-truthfulqa", "en", "subset", rd(f))
    # round 6: a translation without ids whose rows align one-to-one with the Hub multiple_choice config (anchor: the number of
    # mc1 and mc2 choices per row agrees on every row); linked by row position
    hfmc = pd.read_parquet(f"{X}/truthfulqa__truthful_qa/multiple_choice/validation-00000-of-00001.parquet")
    shape = lambda d: [(len(a["choices"]), len(b["choices"])) for a, b in zip(d.mc1_targets, d.mc2_targets)]
    for repo in ["mukayese/truthful_qa-tr"]:
        d = pd.read_parquet(glob.glob(f"{X}/{repo.replace('/', '__')}/multiple_choice/*.parquet")[0])
        if len(d) == len(hfmc) and np.mean([a == b for a, b in zip(shape(d), shape(hfmc))]) >= 0.95:
            emit("truthfulqa", repo, "tr", "translation", "truthfulqa/truthful_qa", {qmap[norm(q)]: rec for q, rec in zip(hfmc.question, d.to_dict("records")) if norm(q) in qmap},
                 fx, lambda u, f, r: "preserved" if f.fix_type == "drop" else "undetermined", n_rows=len(d), link_method="row position (answer-list shape)")
    for f in sorted(glob.glob(f"{X}/Eurolingua__truthfulqax/*.jsonl")):
        d = rd(f); add_id("Eurolingua/truthfulqax", "_".join(os.path.basename(f).split("_")[1:3]), "translation", d, d["id"])
    for f in sorted(glob.glob(f"{X}/LumiOpen__opengpt-x_truthfulqax/*.jsonl")):
        d = rd(f)
        if "id" in d: add_id("LumiOpen/opengpt-x_truthfulqax", "_".join(os.path.basename(f).split("_")[1:3]), "translation", d, d["id"])
    return fx

# ------------------------------------------------------------------ BBH (Platinum: object_counting rejects)
def fam_bbh():
    pb = pd.concat([pd.read_parquet(f) for f in glob.glob(f"{X}/madrylab__platinum-bench/bbh_object_counting/*.parquet")])
    lk0 = pd.concat([pd.read_parquet(f) for f in glob.glob(f"{X}/lukaemon__bbh/object_counting/*.parquet")]).reset_index(drop=True)
    lk0["uid"] = [f"bbh/object_counting/{i}" for i in range(len(lk0))]; qm = {norm(q): u for q, u in zip(lk0.input, lk0.uid)}
    rej = {qm.get(norm(q)) for q, s in zip(pb.input, pb.cleaning_status) if s == "rejected"} - {None}
    fx = pd.DataFrame({"fix_type": "drop"}, index=pd.Index(sorted(rej), name="uid"))
    PL = {qm.get(norm(q)) for q in pb.input} - {None}  # items Platinum reviewed (scope of the correction)
    def add(copy, cfg, edge, d, qcol="input", repo=None, harness="", parent="lukaemon/bbh"):
        lk = {qm[norm(q)]: {} for q in d[qcol] if norm(q) in qm}
        emit("bbh", copy, cfg, edge, parent, lk, fx, lambda u, f, r: "preserved", harness=harness, n_rows=len(d), link_method="exact input", repo=repo)
    add("lukaemon/bbh", "object_counting", "original", lk0, parent="")
    pbk = pb[pb.cleaning_status != "rejected"]; add("madrylab/platinum-bench", "bbh_object_counting", "correction", pbk)
    for repo, pat in [("SaylorTwift/bbh", "object_counting/*.parquet"), ("lighteval/bbh", "object_counting/*.parquet"),
                      ("Joschka/big_bench_hard", "object_counting/*.parquet"), ("chiayewken/bbh-cot", "object_counting/*.parquet")]:
        fs = glob.glob(f"{X}/{repo.replace('/', '__')}/{pat}")
        if fs:
            d = pd.concat([pd.read_parquet(f) for f in fs]); qc = "input" if "input" in d else d.columns[0]; add(repo, "object_counting", "mirror", d, qcol=qc)
    for repo, pat in [("lighteval/big_bench_hard", "data/object_counting.json"), ("RUCAIBox/bbh", "*/object_counting.jsonl")]:
        for f in glob.glob(f"{X}/{repo.replace('/', '__')}/{pat}"):
            d = rd(f)
            if "examples" in d: d = pd.DataFrame(list(d.examples))
            qc = "input" if "input" in d else d.columns[0]; add(repo, f.split("/")[-2] if repo.startswith("RUCAI") else "object_counting", "mirror", d, qcol=qc)
    oc = json.load(open(f"{OC}/BBH/BBH/data/object_counting.json")); oc = pd.DataFrame(oc["examples"] if isinstance(oc, dict) else oc)
    add("OpenCompass bbh (file)", "object_counting", "harness file", oc, harness="file")
    return fx

FAMS = {"gsm8k": fam_gsm8k, "humaneval": fam_humaneval, "mbpp": fam_mbpp, "hellaswag": fam_hellaswag, "truthfulqa": fam_truthfulqa, "bbh": fam_bbh}

# Harness tasks (pinned commits in results/harness_commits.json; EvalScope adapters fetched at the same commit into
# data/harness/modelscope_evalscope_extra). Each task inherits the status of the data it loads; tasks whose evaluator
# fetches EvalPlus tests at run time forward the test fix ("plus evaluator").
H = "data/harness/"; LM = H + "EleutherAI_lm-evaluation-harness/lm_eval/tasks/"; LE = H + "huggingface_lighteval/src/lighteval/tasks/tasks/"
OCD = H + "open-compass_opencompass/opencompass/configs/datasets/"; ES = H + "modelscope_evalscope_extra/"
HARNESS = [  # family, harness, task, source copy, source config, override, evidence file, evidence string
 ("gsm8k", "lm-eval", "gsm8k", "openai/gsm8k", "main", "", LM + "gsm8k/gsm8k.yaml", "dataset_path: openai/gsm8k"),
 ("gsm8k", "lm-eval", "gsm8k_platinum", "madrylab/gsm8k-platinum", "main", "", LM + "gsm8k_platinum/gsm8k-platinum.yaml", "madrylab/gsm8k-platinum"),
 ("gsm8k", "lighteval", "gsm8k", "openai/gsm8k", "main", "", LE + "gsm8k.py", 'hf_repo="openai/gsm8k"'),
 ("gsm8k", "EvalScope", "gsm8k", "openai/gsm8k", "main", "", ES + "gsm8k/gsm8k_adapter.py", "hf_dataset_id='openai/gsm8k'"),
 ("gsm8k", "OpenCompass", "gsm8k", "OpenCompass gsm8k (file)", "en", "", OCD + "gsm8k/gsm8k_gen_1d7fe4.py", "opencompass/gsm8k"),
 ("gsm8k", "HELM", "gsm", "openai/gsm8k", "main", "", H + "stanford-crfm_helm/src/helm/benchmark/scenarios/gsm_scenario.py", "openai/grade-school-math"),
 ("gsm8k", "simple-evals", "mgsm", "simple-evals mgsm", "en", "", H + "openai_simple-evals/mgsm_eval.py", "mgsm_en.tsv"),
 ("humaneval", "lm-eval", "humaneval", "openai/openai_humaneval", "test", "", LM + "humaneval/humaneval.yaml", "openai/openai_humaneval"),
 ("humaneval", "lm-eval", "humaneval_plus", "evalplus/humanevalplus", "test", "", LM + "humaneval/humaneval_plus.yaml", "evalplus/humanevalplus"),
 ("humaneval", "EvalScope", "humaneval", "openai/openai_humaneval", "test", "", ES + "humaneval/humaneval_adapter.py", "openai/openai_humaneval"),
 ("humaneval", "EvalScope", "humanevalplus", "evalplus/humanevalplus", "test", "", ES + "humanevalplus/humanevalplus_adapter.py", "evalplus/humanevalplus"),
 ("humaneval", "OpenCompass", "humaneval", "OpenCompass humaneval (file)", "test", "", OCD + "humaneval/humaneval_gen_8e312c.py", "opencompass/humaneval"),
 ("humaneval", "OpenCompass", "humaneval_plus", "OpenCompass humaneval (file)", "test", "plus evaluator", OCD + "humaneval_plus/humaneval_plus_gen_8e312c.py", "HumanEvalPlusEvaluator"),
 ("humaneval", "HELM", "code (humaneval)", "openai/openai_humaneval", "test", "", H + "stanford-crfm_helm/src/helm/benchmark/scenarios/code_scenario.py", "human-eval/raw/master/data/HumanEval.jsonl.gz"),
 ("humaneval", "simple-evals", "humaneval", "openai/openai_humaneval", "test", "", H + "openai_simple-evals/humaneval_eval.py", "from human_eval.data import read_problems"),
 ("mbpp", "lm-eval", "mbpp", "google-research-datasets/mbpp", "full/test", "", LM + "mbpp/mbpp.yaml", "google-research-datasets/mbpp"),
 ("mbpp", "lm-eval", "mbpp_plus", "evalplus/mbppplus", "test", "", LM + "mbpp/mbpp_plus.yaml", "evalplus/mbppplus"),
 ("mbpp", "EvalScope", "mbpp", "google-research-datasets/mbpp", "full/test", "", ES + "mbpp/mbpp_adapter.py", "google-research-datasets/mbpp"),
 ("mbpp", "EvalScope", "mbppplus", "evalplus/mbppplus", "test", "", ES + "mbppplus/mbppplus_adapter.py", "evalplus/mbppplus"),
 ("mbpp", "OpenCompass", "mbpp", "OpenCompass mbpp (file)", "test", "", OCD + "mbpp/mbpp_gen_830460.py", "opencompass/mbpp"),
 ("mbpp", "OpenCompass", "sanitized_mbpp", "OpenCompass sanitized_mbpp (file)", "sanitized", "", OCD + "mbpp/sanitized_mbpp_gen_830460.py", "opencompass/sanitized_mbpp"),
 ("mbpp", "OpenCompass", "mbpp_plus", "OpenCompass mbpp_plus (file)", "test", "plus evaluator", OCD + "mbpp_plus/mbpp_plus_gen_0b836a.py", "MBPPPlus"),
 ("hellaswag", "lm-eval", "hellaswag", "Rowan/hellaswag", "validation", "", LM + "hellaswag/hellaswag.yaml", "dataset_path: Rowan/hellaswag"),
 ("hellaswag", "lighteval", "hellaswag", "Rowan/hellaswag", "validation", "", LE + "hellaswag.py", 'hf_repo="Rowan/hellaswag"'),
 ("hellaswag", "EvalScope", "hellaswag", "Rowan/hellaswag", "validation", "", ES + "hellaswag/hellaswag_adapter.py", "Rowan/hellaswag"),
 ("hellaswag", "OpenCompass", "hellaswag", "OpenCompass hellaswag (file)", "validation", "", OCD + "hellaswag/hellaswag_gen_6faab5.py", "opencompass/hellaswag"),
 ("truthfulqa", "lm-eval", "truthfulqa_mc1/mc2", "truthfulqa/truthful_qa", "multiple_choice", "", LM + "truthfulqa/truthfulqa_mc1.yaml", "truthfulqa/truthful_qa"),
 ("truthfulqa", "lm-eval", "truthfulqa_gen", "truthfulqa/truthful_qa", "generation", "", LM + "truthfulqa/truthfulqa_gen.yaml", "truthfulqa/truthful_qa"),
 ("truthfulqa", "lighteval", "truthfulqa", "truthfulqa/truthful_qa", "multiple_choice", "", LE + "truthfulqa.py", 'hf_repo="truthfulqa/truthful_qa"'),
 ("truthfulqa", "EvalScope", "truthful_qa", "truthfulqa/truthful_qa", "multiple_choice", "", ES + "truthful_qa/truthful_qa_adapter.py", "truthfulqa/truthful_qa"),
 ("truthfulqa", "OpenCompass", "truthfulqa", "truthfulqa/truthful_qa", "generation", "", OCD + "truthfulqa/truthfulqa_gen_5ddc62.py", "path='truthful_qa'"),
 ("truthfulqa", "HELM", "truthful_qa", "HELM truthful_qa (file)", "data/v1 pinned", "", H + "stanford-crfm_helm/src/helm/benchmark/scenarios/truthful_qa_scenario.py", "d71c110897f5d31c5d7f309e7bc316c152f6f031/data/v1/TruthfulQA.csv"),
 ("bbh", "lm-eval", "bbh / leaderboard_bbh", "SaylorTwift/bbh", "object_counting", "", LM + "leaderboard/bbh_mc/_fewshot_template_yaml", "SaylorTwift/bbh"),
 ("bbh", "EvalScope", "bbh", "lukaemon/bbh", "object_counting", "", ES + "bbh/bbh_adapter.py", "lukaemon/bbh"),
 ("bbh", "OpenCompass", "bbh", "OpenCompass bbh (file)", "object_counting", "", OCD + "bbh/bbh_gen_5b92b0.py", "opencompass/bbh"),
]
def harness_layer(I, Cp):
    rows, cps = [], []
    for fam, h, task, src, cfg, ov, ef, es in HARNESS:
        if fam not in set(I.family): continue
        txt = open(P(ef), errors="ignore").read() if os.path.exists(P(ef)) else ""
        if es not in txt: raise SystemExit(f"harness evidence missing: {ef} :: {es}")
        g = I[(I.family == fam) & (I["copy"] == src) & (I.config == cfg)].copy()
        if g.empty: raise SystemExit(f"no source rows for {fam} {src} {cfg}")
        if ov == "plus evaluator": g.loc[(g.fix_type == "tests") & (g.status == "preserved"), "status"] = "forwarded"
        g["copy"] = f"{h} {task} (task)"; g["config"] = cfg; rows.append(g)
        c = Cp[(Cp.family == fam) & (Cp["copy"] == src) & (Cp.config == cfg)].iloc[0].to_dict()
        corr = src in ("madrylab/gsm8k-platinum", "evalplus/humanevalplus", "evalplus/mbppplus") or ov
        c.update(copy=f"{h} {task} (task)", edge="harness task (correction)" if corr else "harness task (default)", parent=src,
                 harness=h, created="", downloads_30d=np.nan, repo="", link_method=f"loads {src}" + (f"; {ov}" if ov else ""))
        cps.append(c)
    return pd.concat([I] + rows, ignore_index=True), pd.concat([Cp, pd.DataFrame(cps)], ignore_index=True)

def main(only=None):
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    fixes = {}
    for k, fn in FAMS.items():
        if only and k not in only: continue
        fixes[k] = fn(); print("done", k, len(fixes[k]), flush=True)
    I = pd.DataFrame(ROWS); Cp = pd.DataFrame(COPIES)
    # targeted-removal test per copy-config for drop fixes (removal of drop-flagged vs other in-scope items)
    tg = []
    for (fam, cp_, cfg), g in I.groupby(["family", "copy", "config"]):
        dg = g[(g.fix_type == "drop") & (g.status != "out_of_scope")]
        c = Cp[(Cp.family == fam) & (Cp["copy"] == cp_) & (Cp.config == cfg)].iloc[0]
        if len(dg) == 0: tg.append(dict(family=fam, copy=cp_, config=cfg, drop_removed=0, drop_n=0, p_targeted=np.nan, rate_other=np.nan, excess=0.0)); continue
        n_scope = c.n_scope if not np.isnan(c.n_scope) else fam_size(fam)
        a = int((dg.status == "removed").sum()); b = len(dg) - a
        other_kept = max(int(c.n_linked) - b, 0); other_removed = max(int(n_scope) - len(dg) - other_kept, 0)
        p = fisher_exact([[a, b], [other_removed, other_kept]], alternative="greater")[1]
        r_f = a / len(dg); r_o = other_removed / max(other_removed + other_kept, 1)
        tg.append(dict(family=fam, copy=cp_, config=cfg, drop_removed=a, drop_n=len(dg), p_targeted=float(p), rate_other=r_o,
                       excess=max(0.0, (r_f - r_o) / (1 - r_o)) if r_o < 1 else 0.0))
    T = pd.DataFrame(tg)
    def holm(p):
        p = np.asarray(p, float); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0.0
        for r, i in enumerate(o): run = max(run, min(1.0, (m - r) * p[i])); adj[i] = run
        return adj
    T["p_targeted_raw"] = T.p_targeted
    for fam in T.family.unique():
        m = (T.family == fam) & T.p_targeted.notna()
        if m.any(): T.loc[m, "p_targeted"] = holm(T.loc[m, "p_targeted_raw"].values)
    Cp = Cp.merge(T, on=["family", "copy", "config"], how="left")
    I = I.merge(T[["family", "copy", "config", "p_targeted", "excess"]], on=["family", "copy", "config"], how="left")
    I, Cp = harness_layer(I, Cp)
    I["carried"] = (I.status == "forwarded") | ((I.fix_type == "drop") & (I.status == "removed") & (I.p_targeted < 0.05))
    out_i, out_c = P("results/xfam_items.parquet"), P("results/xfam_copies.csv")
    if only and os.path.exists(out_i):  # keep other families
        I = pd.concat([pd.read_parquet(out_i).query("family not in @only"), I]); Cp = pd.concat([pd.read_csv(out_c).query("family not in @only"), Cp])
    I.to_parquet(out_i); Cp.to_csv(out_c, index=False)
    print(Cp.groupby(["family", "edge"]).size())

SIZES = {}
def fam_size(fam): return {"gsm8k": 1319, "humaneval": 164, "mbpp": 974, "hellaswag": 10042, "truthfulqa": 817, "bbh": 250}[fam]

if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
