"""Round 6: MMLU census supplement for the per-candidate log (results/xfam_candidates.csv).
The MMLU census (2026-11-10) predates the uniform inclusion rule. Re-running its discovery query (data/xfam/discover_mmlu.json,
top 200 by downloads, 2026-11-19) and applying the cross-family rule (>= 300 downloads in 30 days or a harness reference;
holds the evaluated test split; loads without a script) gives eligible repos that are not in the census. Each is fetched
(test split only, pinned by sha in data/xfam/manifest_mmlu_supp.json) and linked with the light linkers of the other
families, never with the GPU embedding cascade:
  * English copies: exact normalised question text within subject (options mapped by text, so permuted copies are fine);
  * translations: row position within subject, accepted only if the subject has the canonical row count and the copy's
    key agrees with MMLU's on >= 95% of non-flagged rows (as for GSM8K); subjects that fail are 'not linked'.
A configuration with fewer than 90% of MMLU's test items linked is reported as not linkable (it stays in the log, not in
the census). Status per (fix, configuration): removed / published / corrected / other; the census statistics are those of
xfam_analysis.py (targeted removal: one-sided Fisher test, Holm within the supplement, credited above the copy's removal
rate for other items).
Outputs results/mmlu_supplement_items.parquet, results/mmlu_supplement_copies.csv"""
import os, re, sys, json, glob, time, fnmatch, unicodedata
import numpy as np, pandas as pd
from scipy.stats import fisher_exact
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
R = P("data/raw/xfam_mmlu"); MAN = P("data/xfam/manifest_mmlu_supp.json")
# repo -> (edge, language or "en", file patterns of the test split)
SUPP = {
 "jiedabawang/mmlu": ("mirror", "en", ["*/test-*.parquet"]), "zzzzzzzk/mmlu": ("mirror", "en", ["*/test-*.parquet"]),
 "Priya678910/mmlu": ("mirror", "en", ["*/test-*.parquet"]), "Grigory70/mmlu": ("mirror", "en", ["*/test-*.parquet"]),
 "flunardelli/mmlu": ("mirror", "en", ["*/test-*.parquet"]), "llamastack/mmlu_cot": ("derivation", "en", ["*/test-*.parquet"]),
 "SungJoo/mmlu_dgen": ("derivation", "en", ["*/test-*.parquet"]), "PromptEval/MMLU_multi_prompt_v0": ("derivation", "en", ["*/test-*.parquet"]),
 "Zaid/mmlu-random-A": ("derivation", "en", ["*/test-*.parquet"]), "Zaid/mmlu-random-D": ("derivation", "en", ["*/test-*.parquet"]),
 "Zaid/mmlu-random-1": ("derivation", "en", ["*/test-*.parquet"]), "Zaid/mmlu-random-2": ("derivation", "en", ["*/test-*.parquet"]),
 "nthngdy/mmlu_olmo_contamination": ("subset", "en", ["*/test-*.parquet"]), "nthngdy/mmlu_olmo_decontaminated": ("subset", "en", ["*/test-*.parquet"]),
 "nthngdy/mmlu_olmo3_contamination": ("subset", "en", ["*/test-*.parquet"]),
 "FreedomIntelligence/MMLU_Portuguese": ("translation", "pt", ["*/test/*.csv"]), "FreedomIntelligence/MMLU_Spanish": ("translation", "es", ["*/test/*.csv"]),
 "FreedomIntelligence/MMLU_Indonesian": ("translation", "id", ["*/test/*.csv"]), "Q-bert/mmlu-turkish": ("translation", "tr", ["*-test.csv"]),
 "malhajar/mmlu-tr": ("translation", "tr", ["*/test-*.jsonl"]), "malhajar/mmlu_tr-v0.2": ("translation", "tr", ["*/test-*.jsonl"]),
 "marlosb/mmlu-pt": ("translation", "pt", ["*/test-*.parquet"]), "neuralmagic/mmlu_pt": ("translation", "pt", ["*.parquet"]),
 "alvarobartt/mmlu-okapi-eval-es": ("re-upload", "es", ["*/test-*.parquet"]), "LumiOpen/opengpt-x_mmlux": ("translation", "multi", ["*_test.jsonl"]),
 "akanepajs/mmlux-research": ("translation", "multi", ["*_test.jsonl"]), "TalTechNLP/MMLU_et": ("translation", "et", ["test_*.jsonl"]),
 "INSAIT-Institute/rit-mmlu": ("translation", "multi", ["*/test-*.parquet"]), "fair-forward/mmlu-autotranslated": ("translation", "multi", ["*/test-*.parquet"]),
 "OALL/Arabic_MMLU": ("translation", "ar", ["*/test-*.parquet"]), "arcee-globe/Arabic_MMLU-10percent": ("subset", "ar", ["*/test-*.parquet"]),
 "NYTK/hu-mmlu": ("translation", "hu", ["*/test-*.parquet"]), "CIIRC-NLP/mmlu-cs": ("translation", "cs", ["*/test-*.parquet"]),
}

def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()
LET = {"A": 0, "B": 1, "C": 2, "D": 3}

def fetch():
    from huggingface_hub import HfApi, snapshot_download
    api = HfApi(); man = json.load(open(MAN)) if os.path.exists(MAN) else {}
    for repo, (edge, lang, pats) in SUPP.items():
        if repo in man and "error" not in man[repo]: continue
        for att in range(4):
            try:
                info = api.dataset_info(repo); files = [s.rfilename for s in info.siblings]
                sel = [f for f in files if any(fnmatch.fnmatch(f, p) for p in pats)]
                if sel: snapshot_download(repo, repo_type="dataset", revision=info.sha, allow_patterns=sel, local_dir=os.path.join(R, repo.replace("/", "__")), max_workers=4)
                man[repo] = dict(sha=info.sha, downloads_30d=info.downloads, created=str(info.created_at), files=sel); print("OK", repo, len(sel), flush=True); break
            except Exception as e:
                man[repo] = dict(error=repr(e)[:200]); print("ERR", repo, repr(e)[:100], flush=True); time.sleep(2 ** att)
        json.dump(man, open(MAN, "w"), indent=1); time.sleep(0.5)
    man["_accessed"] = "2026-11-19"; json.dump(man, open(MAN, "w"), indent=1)

SUBJ = None
def subj_of(path, row):
    """Subject from a row field or from the file path (matched against MMLU's 57 subject names, longest first)."""
    for k in ("subject", "Subject", "category"):
        if k in row and str(row[k]) in SUBJ: return str(row[k])
    for s in sorted(SUBJ, key=len, reverse=True):
        if s in path: return s
    return None

def _choices(x):
    if isinstance(x, (list, np.ndarray)): return [str(c) for c in x]
    import ast
    if re.search(r"'\s+'", str(x)):  # numpy-style "['a' 'b' ...]": literal_eval would concatenate the strings
        v = re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", str(x)); return [a or b for a, b in v]
    try: v = ast.literal_eval(str(x)); return [str(c) for c in v]
    except Exception:  # numpy-style "['a' 'b' ...]" without commas
        v = re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", str(x))
        return [a or b for a, b in v] if v else None

def rows_of(repo, path):
    """Return a DataFrame with columns subject, question, choices (list of 4), answer (0-3), en_question/en_choices
    (English source columns, if the copy ships them) and cfg; None if the file has no recognisable item fields."""
    f = path
    try:
        if f.endswith(".csv"):
            d = pd.read_csv(f, header=None, keep_default_na=False, dtype=str)
            if d.shape[1] >= 6 and str(d.iloc[0, 5]).strip() in LET:   # FreedomIntelligence / hendrycks layout, no header
                out = pd.DataFrame({"question": d[0].values, "choices": d[[1, 2, 3, 4]].values.tolist(), "answer": d[5].str.strip().map(LET).values})
            else:
                d = pd.read_csv(f, keep_default_na=False, dtype=str); cols = set(d.columns)
                if not {"question", "choices", "answer"} <= cols: return None
                out = pd.DataFrame({"question": d.question.values, "choices": [_choices(x) for x in d.choices], "answer": d.answer.values})
        else:
            d = pd.read_parquet(f) if f.endswith(".parquet") else pd.read_json(f, lines=True)
            cols = set(d.columns)
            if {"en_question", "en_choices"} <= cols and "question" not in cols:  # parallel English/target layout (okapi re-upload)
                tq = next(c for c in d.columns if c.endswith("_question") and not c.startswith("en_"))
                d = d.rename(columns={tq: "question", tq.replace("_question", "_choices"): "choices", tq.replace("_question", "_answer"): "answer",
                                      "en_question": "question_eng", "en_choices": "choices-eng"}); cols = set(d.columns)
            if "choices" in cols: ch = [_choices(x) for x in d.choices]
            elif {"A", "B", "C", "D"} <= cols: ch = d[["A", "B", "C", "D"]].astype(str).values.tolist()
            elif {"option_a", "option_b", "option_c", "option_d"} <= cols: ch = d[["option_a", "option_b", "option_c", "option_d"]].astype(str).values.tolist()
            else: return None
            qc = next((c for c in ("question", "Question", "input", "instruction") if c in cols), None)
            ac = next((c for c in ("answer", "Answer", "target", "label", "answer_idx") if c in cols), None)
            if qc is None or ac is None: return None
            out = pd.DataFrame({"question": d[qc].values, "choices": ch, "answer": d[ac].values})
            if "subject" in cols: out["subject_field"] = d["subject"].astype(str).values
            if "question_eng" in cols: out["en_question"] = d["question_eng"].values; out["en_choices"] = [_choices(x) for x in d["choices-eng"]] if "choices-eng" in cols else None
    except Exception as e:
        print("unreadable", f, repr(e)[:80]); return None
    out["answer"] = out.answer.map(lambda x: LET.get(str(x).strip()) if str(x).strip() in LET else (int(float(x)) if str(x).strip().lstrip("-").replace(".", "", 1).isdigit() else None))
    out = out[out.choices.map(lambda c: isinstance(c, list) and len(c) == 4)]
    out["subject"] = [r if isinstance(r, str) and r in SUBJ else subj_of(f, {}) for r in out.get("subject_field", pd.Series([None] * len(out), index=out.index))]
    m = re.search(r"_([A-Z]{2})_(test|validation)\.jsonl$", f) or re.search(r"/([a-z]{2,3}(?:[-_][A-Za-z]+)?)/test-", f)
    out["cfg"] = m.group(1) if m and SUPP[repo][1] == "multi" else SUPP[repo][1]
    return out

def main():
    global SUBJ
    can = pd.read_parquet(P("data/items/canonical.parquet")); SUBJ = set(can.subject)
    er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
    key = dict(zip(can.uid, can.answer.astype(int))); fixed = er.fixed_answer.to_dict(); act = er.fix_action.to_dict()
    ch_can = dict(zip(can.uid, [list(map(norm, c)) for c in can.choices]))
    by_subj = {s: g.reset_index(drop=True) for s, g in can.groupby("subject")}
    qidx = {}
    for u, s, q in zip(can.uid, can.subject, can.question): qidx.setdefault((s, norm(q)), []).append(u)
    qidx_any = {}
    for u, q in zip(can.uid, can.question): qidx_any.setdefault(norm(q), []).append(u)
    man = json.load(open(MAN)); items, copies = [], []
    for repo, (edge, lang, pats) in SUPP.items():
        m = man.get(repo, {})
        if "error" in m or not m: copies.append(dict(copy=repo, cfg="", edge=edge, linked=0, n_rows=0, note="fetch error")); continue
        fs = [f for f in sorted(glob.glob(os.path.join(R, repo.replace("/", "__"), "**", "*.*"), recursive=True))
              if "/all/" not in f and "auxiliary" not in f and "/.cache/" not in f and not f.endswith((".md", ".lock", ".metadata"))]
        parts = [x for x in (rows_of(repo, f) for f in fs) if x is not None]
        if not parts: copies.append(dict(copy=repo, cfg="", edge=edge, linked=0, n_rows=0, note="unreadable format")); continue
        D = pd.concat(parts, ignore_index=True)
        for cfg, d in D.groupby("cfg"):
            link = {}  # uid -> copy key in source option order (or -1 if unknown)
            meth = ""
            use_en = "en_question" in d.columns and d.en_question.notna().all()
            if (lang == "en" and cfg == "en") or use_en:
                meth = "exact text" if not use_en else "exact text (English source column)"
                qs = d.en_question if use_en else d.question
                cs = [c if isinstance(c, list) and len(c) == 4 else o for c, o in zip(d.en_choices, d.choices)] if use_en and "en_choices" in d else d.choices
                for q, chs, a, s in zip(qs, cs, d.answer, d.subject):
                    us = qidx.get((s, norm(q))) or qidx_any.get(norm(q)) or []
                    for u in us:
                        cn = [norm(c) for c in chs]
                        if sorted(cn) != sorted(ch_can[u]): continue
                        k = ch_can[u].index(cn[int(a)]) if a is not None and not pd.isna(a) and int(a) < 4 and cn[int(a)] in ch_can[u] else -1
                        link[u] = k; break
            else:
                meth = "row position (key-validated)"
                for s, g in d.groupby("subject"):
                    if s is None or s not in by_subj: continue
                    c = by_subj[s]
                    if len(g) != len(c): continue
                    ga = g.answer.values; ok = [i for i in range(len(c)) if c.uid[i] not in er.index]
                    agree = np.mean([ga[i] == c.answer[i] for i in ok]) if ok else 0
                    if agree >= 0.95:
                        for i in range(len(c)): link[c.uid[i]] = int(ga[i]) if not pd.isna(ga[i]) else -1
            nl = len(link); nu = d.drop_duplicates(["question"]).shape[0]
            linkable = nl >= 0.9 * min(nu, len(can))   # at least 90% of the copy's distinct items are linked
            copies.append(dict(copy=repo, cfg=cfg, edge=edge, lang=lang, linked=nl, n_rows=len(d), n_distinct=nu, method=meth, linkable=bool(linkable),
                               created=m["created"][:10], downloads_30d=m["downloads_30d"], sha=m["sha"]))
            if not linkable: continue
            for u in er.index:
                if u not in link: st = "removed"
                else:
                    k = link[u]
                    st = "corrected" if act[u] == "relabel" and k == int(fixed[u]) else ("published" if k == key[u] else "other")
                items.append(dict(copy=repo, config=cfg, uid=u, fix_action=act[u], status=st))
            n_ok_kept = sum(1 for u in link if u not in er.index); n_ok = len(can) - len(er)
            items.append(dict(copy=repo, config=cfg, uid="__ok__", fix_action="ok", status=f"{n_ok_kept}/{n_ok}"))
    I = pd.DataFrame(items); C = pd.DataFrame(copies)
    I.to_parquet(P("results/mmlu_supplement_items.parquet")); C.to_csv(P("results/mmlu_supplement_copies.csv"), index=False)
    print(C.to_string())

if __name__ == "__main__":
    fetch() if "--fetch" in sys.argv else main()

def census_rows():
    """Per-copy rows in the schema of xfam_analysis.mmlu_copies (configurations pooled), for the linkable supplement copies.
    Targeted removal: one-sided Fisher test of removal of flagged vs other items per configuration, Holm over all supplement
    configurations, credited above the configuration's removal rate for other items (as everywhere else)."""
    if not os.path.exists(P("results/mmlu_supplement_items.parquet")): return pd.DataFrame()
    I = pd.read_parquet(P("results/mmlu_supplement_items.parquet")); C = pd.read_csv(P("results/mmlu_supplement_copies.csv"))
    C = C[C.linkable == True]; tests = []
    for (c, k), g in I.groupby(["copy", "config"]):
        ok = g[g.uid == "__ok__"].status.iloc[0]; kept, tot = map(int, ok.split("/")); fl = g[g.uid != "__ok__"]
        a = int((fl.status == "removed").sum()); b = len(fl) - a; orr = tot - kept
        p = fisher_exact([[a, b], [orr, kept]], alternative="greater")[1]; rf = a / len(fl); ro = orr / tot
        tests.append(dict(copy=c, config=k, p=p, rf=rf, excess=max(0.0, (rf - ro) / (1 - ro)) if ro < 1 else 0.0))
    T = pd.DataFrame(tests)
    if len(T):
        o = np.argsort(T.p.values); m = len(T); adj = np.empty(m); run = 0.0
        for r, i in enumerate(o): run = max(run, min(1.0, (m - r) * T.p.values[i])); adj[i] = run
        T["p_holm"] = adj
    rows = []
    for c, g in I[I.uid != "__ok__"].groupby("copy"):
        cc = C[C["copy"] == c]
        if cc.empty: continue
        car = []
        for (cfg,), h in g.groupby(["config"]):
            t = T[(T["copy"] == c) & (T.config == cfg)].iloc[0]
            cr = (t.excess / max(t.rf, 1e-9)) if (t.p_holm < 0.05) else 0.0
            v = np.where(h.status == "corrected", 1.0, np.where(h.status == "removed", min(1.0, cr), 0.0))
            car.append(pd.DataFrame({"fix_action": h.fix_action.values, "v": v}))
        A = pd.concat(car); ncf = len(car); rel = A.fix_action == "relabel"
        r0 = cc.iloc[0]
        rows.append(dict(family="mmlu", copy=c, repo=c, edge=r0.edge, harness="", created=str(r0.created)[:10], downloads_30d=float(r0.downloads_30d),
                         n_fix=len(A) / ncf, carried=float(A.v.sum() / ncf), live_fix=float(((A.v < 1)).sum() / ncf), n_items=float(r0.n_distinct),
                         n_fix_rel=float(rel.sum() / ncf), carried_rel=float(A.v[rel].sum() / ncf), supplement=True))
    return pd.DataFrame(rows)
