"""Audit how evaluation harnesses (pinned commits) source MMLU-family data.
Scans lm-evaluation-harness task YAMLs, lighteval task modules, OpenCompass dataset registry, simple-evals and HELM.
Output: results/harness_audit.csv (+ commit hashes in results/harness_commits.json)"""
import os, re, glob, json
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "data/harness")
COMMITS = {"lm-evaluation-harness": "d6de81643928d653435c431bae19945d41d32520", "lighteval": "b97a6533bec22c4184b88526366fdf5d73d502c9",
           "opencompass": "75175f30cb5c086dbe3aa2a3dadc82e7ffa7b577", "simple-evals": "652c89d0ca9df547706735883097e9537d40dc47",
           "helm": "63754d05db6f874e41a395880fb573890a13e791",
           # added in the round-3 revision after a reviewer pointed to it (not part of the original selection)
           "evalscope": "fb61a8ddb4127e56162873d3c3bf1a6293e68ea1"}
TRACKED = json.load(open(os.path.join(ROOT, "data/copies/registry.json")))
MMLU_RE = re.compile(r"mmlu|MMLU|hendrycks", re.I)

def lm_eval():
    rows = []
    for f in glob.glob(os.path.join(H, "EleutherAI_lm-evaluation-harness/lm_eval/tasks/**/*"), recursive=True):
        if not (f.endswith(".yaml") or "template" in os.path.basename(f)) or os.path.isdir(f): continue
        try: t = open(f, encoding="utf-8").read()
        except Exception: continue
        m = re.search(r"^dataset_path:\s*\"?([^\s\"]+)", t, re.M)
        if not m or not MMLU_RE.search(m.group(1)): continue
        tgt = re.search(r"^doc_to_target:\s*(.+)$", t, re.M)
        rows.append(dict(harness="lm-evaluation-harness", task_dir=os.path.relpath(os.path.dirname(f), os.path.join(H, "EleutherAI_lm-evaluation-harness")),
                         dataset=m.group(1), revision_pinned=bool(re.search(r"revision", t)),
                         label_field=tgt.group(1).strip() if tgt else "(inherited)"))
    return rows

def lighteval():
    rows = []
    for f in glob.glob(os.path.join(H, "huggingface_lighteval/src/lighteval/tasks/**/*.py"), recursive=True):
        t = open(f, encoding="utf-8").read()
        for m in re.finditer(r"hf_repo=\"([^\"]+)\"", t):
            if MMLU_RE.search(m.group(1)) and not re.search(r"cmmlu|kmmlu|tmmlu|Arabic|afrimmlu|turkish|kyrgyz", m.group(1), re.I) or "human_translated" in m.group(1):
                gold = "line['answer']" if "line[\"answer\"]" in t or "line['answer']" in t else ("answer_index" if "answer_index" in t else "?")
                rows.append(dict(harness="lighteval", task_dir=os.path.relpath(f, os.path.join(H, "huggingface_lighteval")), dataset=m.group(1),
                                 revision_pinned="hf_revision" in t, label_field=gold))
    return pd.DataFrame(rows).drop_duplicates().to_dict("records")

def others():
    rows = []
    t = open(os.path.join(H, "open-compass_opencompass/opencompass/utils/datasets_info.py")).read()
    for m in re.finditer(r"\"(https?://[^\"]*mmlu[^\"]*)\"", t):
        rows.append(dict(harness="opencompass", task_dir="opencompass/utils/datasets_info.py", dataset=m.group(1), revision_pinned=False, label_field="CSV col 6"))
    t = open(os.path.join(H, "openai_simple-evals/mmlu_eval.py")).read()
    for m in re.finditer(r"\"(https://openaipublic[^\"]+)\"", t):
        rows.append(dict(harness="simple-evals", task_dir="mmlu_eval.py", dataset=m.group(1), revision_pinned=False, label_field="Answer"))
    t = open(os.path.join(H, "stanford-crfm_helm/src/helm/benchmark/scenarios/mmlu_scenario.py")).read()
    for m in re.finditer(r"source_url=\"([^\"]+)\"", t):
        rows.append(dict(harness="helm", task_dir="scenarios/mmlu_scenario.py", dataset=m.group(1), revision_pinned=False, label_field="CSV col 6"))
    return rows

def evalscope():
    """EvalScope (ModelScope) benchmark adapters; added in round 3. Data source = hf_dataset_id (default ModelScope mirror ids differ)."""
    rows = []
    for f in sorted(glob.glob(os.path.join(H, "modelscope_evalscope/evalscope/benchmarks/*mmlu*/*_adapter.py"))):
        t = open(f, encoding="utf-8").read()
        m = re.search(r"hf_dataset_id='([^']+)'", t)
        if not m: continue
        if "int(correct_answer)" in t: lf = "correct_answer (wrong_groundtruth); answer otherwise"
        else:
            g = re.search(r"target=\(?([^,\n]+)", t); lf = g.group(1).strip().rstrip(')') if g else "?"
        rows.append(dict(harness="evalscope", task_dir=os.path.relpath(f, os.path.join(H, "modelscope_evalscope")), dataset=m.group(1),
                         revision_pinned=False, label_field=lf))
    return rows

SRC2COPY = {"cais/mmlu": "cais/mmlu", "hails/mmlu_no_train": "hails/mmlu_no_train", "lighteval/mmlu": "lighteval/mmlu",
            "tinyBenchmarks/tinyMMLU": "tinyBenchmarks/tinyMMLU", "TIGER-Lab/MMLU-Pro": "TIGER-Lab/MMLU-Pro", "openai/MMMLU": "openai/MMMLU",
            "CohereForAI/Global-MMLU": "CohereForAI/Global-MMLU", "CohereForAI/Global-MMLU-Lite": "CohereForAI/Global-MMLU-Lite",
            "CohereLabs/Global-MMLU-Lite": "CohereForAI/Global-MMLU-Lite", "li-lab/MMLU-ProX": "li-lab/MMLU-ProX", "li-lab/MMLU-ProX-Lite": "li-lab/MMLU-ProX-Lite",
            "alexandrainst/m_mmlu": "alexandrainst/m_mmlu", "jon-tow/okapi_mmlu": "jon-tow/okapi_mmlu", "NiniCat/MMLU-SR": "NiniCat/MMLU-SR",
            "fxmarty/mmlu-redux-2.0-ok": "fxmarty/mmlu-redux-2.0-ok", "amias-mx/mmlu-redux-2.0-spanish": "amias-mx/mmlu-redux-2.0-spanish",
            "edinburgh-dawg/mmlu-redux-2.0": "edinburgh-dawg/mmlu-redux-2.0 (answer field)", "giovanivaldrighi/mmlu": "giovanivaldrighi/mmlu",
            "MBZUAI/human_translated_arabic_mmlu": "MBZUAI/human_translated_arabic_mmlu",
            "https://people.eecs.berkeley.edu/~hendrycks/data.tar": "HELM source (berkeley data.tar)",
            "http://opencompass.oss-cn-shanghai.aliyuncs.com/datasets/data/mmlu.zip": "OpenCompass mmlu.zip",
            "https://openaipublic.blob.core.windows.net/simple-evals/mmlu.csv": "simple-evals CSVs (openaipublic)"}
EVALSCOPE_REDUX = "edinburgh-dawg/mmlu-redux-2.0 (correct_answer field)"

def main():
    df = pd.DataFrame(lm_eval() + lighteval() + others() + evalscope())
    df["dataset"] = df.dataset.str.strip('"')
    df["tracked_copy"] = df.dataset.map(lambda d: SRC2COPY.get(d, "simple-evals CSVs (openaipublic)" if "simple-evals/mmlu_" in d else None))
    df.loc[(df.harness == "evalscope") & (df.dataset == "edinburgh-dawg/mmlu-redux-2.0"), "tracked_copy"] = EVALSCOPE_REDUX
    agg = df.groupby(["harness", "dataset", "tracked_copy"], dropna=False).agg(n_task_files=("task_dir", "size"),
            any_revision_pinned=("revision_pinned", "max"), label_field=("label_field", lambda s: "; ".join(sorted(set(map(str, s)))))).reset_index()
    agg.to_csv(os.path.join(ROOT, "results/harness_audit.csv"), index=False)
    json.dump(COMMITS, open(os.path.join(ROOT, "results/harness_commits.json"), "w"), indent=1)
    print(agg.to_string())

if __name__ == "__main__":
    main()
