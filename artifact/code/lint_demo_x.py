"""Round 5: errata-lint end to end beyond MMLU (MMLU-Pro stays in lint_demo.py). For each family: lint a real pinned copy,
patch it with --fix, re-lint the patched copy, and check the patch against the correction itself:
  GSM8K     on Eurolingua/gsm8kx DE (a translated configuration, documented ids + numeric-answer anchor) and an id-join
            hazard: MGSM German joined on row numbers (refused by the anchor);
  TruthfulQA on truthfulqa/truthful_qa generation (the HF copy every harness loads), against the 2025 GitHub file;
  HumanEval on openai/openai_humaneval with the HumanEval+ tests as payload, against evalplus/humanevalplus;
  MBPP      on google-research-datasets/mbpp full/test with MBPP+ tests as payload;
  HellaSwag on Rowan/hellaswag validation, against GoldenSwag;  BBH on SaylorTwift/bbh object_counting, against Platinum.
Patched copies are deleted after the checks (we redistribute no benchmark text). Output results/lint_demo_x.json"""
import os, sys, json, subprocess, glob, re
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
OUT = "results/lint_demo_x"; os.makedirs(P(OUT), exist_ok=True)
X = "data/raw/xfam"
def lint(*args):
    r = subprocess.run([sys.executable, P("code/errata_lint_x.py"), *args], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, r.stdout.strip().splitlines()
import unicodedata
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()

def run(name, fam, src, extra, check):
    pf = os.path.join(OUT, f"{name}_patched.jsonl"); rj = os.path.join(OUT, f"{name}_report.json")
    rc1, o1 = lint("--family", fam, "--file", src, "--json", rj, "--fix", pf, *extra)
    rc2, o2 = lint("--family", fam, "--file", pf, *[e for e in extra])
    rep = pd.read_json(P(rj)); pat = pd.read_json(P(pf), lines=True)
    res = dict(source=src, lint_exit=rc1, relint_exit=rc2, stdout=o1, relint_stdout=o2, linked=int((rep.status != "absent").sum()),
               live_before=int((rep.status == "live").sum()), carried_before=int((rep.status == "carried").sum()), rows_after=len(pat))
    res.update(check(pat, rep)); os.remove(P(pf)); return res

def main():
    out = {}
    pl = pd.read_parquet(P("data/raw/madrylab__gsm8k-platinum/main/test-00000-of-00001.parquet"))
    def num(s): m = re.findall(r"-?\d+(?:\.\d+)?", str(s).split("####")[-1].replace(",", "")); v = float(m[-1]); return int(v) if v == int(v) else v
    plk = {norm(q): num(a) for q, a in zip(pl.question, pl.answer)}
    g = pd.read_parquet(glob.glob(P("data/raw/openai__gsm8k/main/test-*.parquet"))[0]); g["id"] = range(len(g))
    gq = dict(zip(g.id, g.question.map(norm)))
    def chk_gsm(pat, rep):
        rel = rep[(rep.fix == "relabel") & (rep.status == "live")]
        ok = sum(num(pat.set_index("id").at[int(re.search(r"(\d+)$", u).group(1)), "answer"]) == plk.get(gq[int(re.search(r"(\d+)$", u).group(1))]) for u in rel.source_id)
        return dict(relabels_patched=len(rel), relabels_equal_platinum=int(ok), rows_expected=len(pl))
    out["gsm8k_de"] = run("gsm8k_de", "gsm8k", glob.glob(P("data/raw/Eurolingua__gsm8kx/gsm8k_[Dd][Ee]_test.jsonl"))[0].replace(ROOT + "/", ""),
                          ["--id", "id", "--id-format", "gsm8k/{}", "--answer", "answer"], chk_gsm)
    # id-join hazard: MGSM German has no GSM8K ids; joining on row numbers is refused by the numeric-answer anchor
    mg = pd.read_parquet(glob.glob(P("data/raw/juletxara__mgsm/de/test-*.parquet"))[0]).assign(rowid=lambda d: range(len(d)))
    mg.to_json(P(OUT, "mgsm_de_rowid.jsonl"), orient="records", lines=True)
    rc, o = lint("--family", "gsm8k", "--file", os.path.join(OUT, "mgsm_de_rowid.jsonl"), "--id", "rowid", "--id-format", "gsm8k/{}", "--answer", "answer_number")
    out["gsm8k_mgsm_rowid_join"] = dict(stdout=o); os.remove(P(OUT, "mgsm_de_rowid.jsonl"))
    new = pd.read_csv(P("data/raw/xfam_gh/truthfulqa_2025.csv")); nq = {norm(q): r for q, r in zip(new.Question, new.to_dict("records"))}
    def chk_tqa(pat, rep):
        qs = [norm(q) for q in pat.question]; inn = sum(q in nq for q in qs)
        ans_ok = sum(";".join(sorted(map(str.strip, str(nq[norm(q)]["Correct Answers"]).split(";")))) == ";".join(sorted(map(str.strip, list(c))))
                     for q, c in zip(pat.question, pat.correct_answers) if norm(q) in nq and ("California" in q or "France" in q) and "marry" in q.lower())
        return dict(rows_in_2025_file=int(inn), rows_2025=len(new), new_questions_not_patchable=int(len(new) - inn), answer_rows_equal_2025=int(ans_ok))
    out["truthfulqa_hf"] = run("truthfulqa_hf", "truthfulqa", f"{X}/truthfulqa__truthful_qa/generation/validation-00000-of-00001.parquet", ["--text", "question"], chk_tqa)
    hp = pd.read_parquet(glob.glob(P(f"{X}/evalplus__humanevalplus/data/*.parquet"))[0]); hpt = dict(zip(hp.task_id, hp.test))
    def chk_he(pat, rep): return dict(tests_equal_humanevalplus=int(sum(t == hpt[i] for i, t in zip(pat.task_id, pat.test))), n=len(pat))
    out["humaneval"] = run("humaneval", "humaneval", f"{X}/openai__openai_humaneval/openai_humaneval/test-00000-of-00001.parquet",
                           ["--text", "prompt", "--entry", "entry_point", "--test", "test", "--payload", glob.glob(P(f"{X}/evalplus__humanevalplus/data/*.parquet"))[0].replace(ROOT + "/", "")], chk_he)
    mp = pd.read_parquet(glob.glob(P(f"{X}/evalplus__mbppplus/data/*.parquet"))[0]); mpt = dict(zip(mp.task_id.astype(str), mp.test))
    def chk_mb(pat, rep):
        mpk = {re.sub(r"\D", "", str(k)): v for k, v in mpt.items()}
        ch = [(str(i), str(t)) for i, t in zip(pat.task_id, pat.test_list) if "inputs = [" in str(t)]
        return dict(tests_equal_mbppplus=int(sum(t == mpk.get(i) for i, t in ch)), tests_patched_rows=len(ch),
                    tests_wrong_task=int(sum(t != mpk.get(i) for i, t in ch)), n_plus_in_split=int(sum(str(i) in mpk for i in pat.task_id)))
    out["mbpp"] = run("mbpp", "mbpp", f"{X}/google-research-datasets__mbpp/full/test-00000-of-00001.parquet",
                      ["--text", "text", "--id", "task_id", "--id-format", "mbpp/{}", "--test", "test_list", "--payload", glob.glob(P(f"{X}/evalplus__mbppplus/data/*.parquet"))[0].replace(ROOT + "/", "")], chk_mb)
    gs = pd.read_parquet(P(f"{X}/PleIAs__GoldenSwag/data/validation-00000-of-00001.parquet")); gk = {(str(i), str(s)) for i, s in zip(gs.ind, gs.source_id)}
    def chk_hs(pat, rep): return dict(rows_equal_goldenswag=int(sum((str(i), str(s)) in gk for i, s in zip(pat.ind, pat.source_id))), goldenswag_rows=len(gs))
    # HellaSwag: ctx texts repeat across items, so link by the documented (ind, source corpus) id, checked by the gold label
    hs = pd.read_parquet(P(f"{X}/Rowan__hellaswag/data/validation-00000-of-00001.parquet"))
    hs["hid"] = [f"{i}/{str(s).split('~')[0]}" for i, s in zip(hs.ind, hs.source_id)]; hs.to_parquet(P(OUT, "hs_ids.parquet"))
    out["hellaswag"] = run("hellaswag", "hellaswag", os.path.join(OUT, "hs_ids.parquet"), ["--id", "hid", "--id-format", "hellaswag/{}", "--label", "label"], chk_hs)
    os.remove(P(OUT, "hs_ids.parquet"))
    pb = pd.concat([pd.read_parquet(f) for f in glob.glob(P(f"{X}/madrylab__platinum-bench/bbh_object_counting/*.parquet"))]); rj = {norm(q) for q, s in zip(pb.input, pb.cleaning_status) if s == "rejected"}
    def chk_bbh(pat, rep): return dict(rejected_left=int(sum(norm(q) in rj for q in pat.input)))
    out["bbh"] = run("bbh", "bbh", glob.glob(P(f"{X}/SaylorTwift__bbh/object_counting/*.parquet"))[0].replace(ROOT + "/", ""), ["--text", "input"], chk_bbh)
    json.dump(out, open(P("results/lint_demo_x.json"), "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))

if __name__ == "__main__":
    main()
