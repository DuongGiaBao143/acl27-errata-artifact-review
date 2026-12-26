"""Cross-family census, step 2: download the evaluation split of every copy kept by the inclusion rule
(Hub search top 60 by downloads, >=300 downloads in 30 days or referenced by a harness task, a copy/subset/translation/
derivative of the evaluated split, readable without a loading script). Only evaluation-split files are fetched.
Every snapshot is pinned by its commit sha in data/xfam/manifest.json. Polite: 0.5 s between repos, cached."""
import os, json, time, fnmatch
from huggingface_hub import HfApi, hf_hub_download
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
R = P("data/raw/xfam"); os.makedirs(R, exist_ok=True)
# family -> {repo: [glob patterns of evaluation-split files]}
COPIES = {
 "humaneval": {"openai/openai_humaneval": ["*test*.parquet"], "evalplus/humanevalplus": ["data/*.parquet"],
               "bigcode/humanevalpack": ["*/test-*.parquet"], "zai-org/humaneval-x": ["data/*/data/humaneval.jsonl"],
               "nuprl/MultiPL-E": ["humaneval-*/test-*.parquet"], "ellamind/humaneval-multilingual": ["*/test-*.parquet"],
               "codeparrot/instructhumaneval": ["data/*.parquet"]},
 "mbpp": {"google-research-datasets/mbpp": ["full/test-*.parquet", "sanitized/test-*.parquet", "sanitized/train-*.parquet",
                                            "sanitized/validation-*.parquet", "sanitized/prompt-*.parquet"],
          "evalplus/mbppplus": ["data/*.parquet"], "Muennighoff/mbpp": ["data/*"], "allenai/multilingual_mbpp": ["data/*/*.jsonl"],
          "ellamind/mbpp-multilingual": ["*/test-*.parquet"], "JetBrains-Research/mbpp-c": ["data/test-*.parquet"],
          "nuprl/MultiPL-E": ["mbpp-*/test-*.parquet"], "MUsama100/MBPP-Extended-3104": ["data/test-*.parquet"]},
 "gsm8k": {"verl-team/gsm8k-v0.4.1": ["test.parquet"], "mukayese/gsm8k-tr": ["main/test-*.parquet"],
           "skrishna/gsm8k_only_answer": ["test.json"], "tinyBenchmarks/tinyGSM8k": ["main/test-*.parquet"],
           "meta-math/GSM8K_zh": ["GSM8K_zh.json"], "eddie-OB/gsm8k-multilingual-reasoning": ["test.jsonl"]},
 "hellaswag": {"Rowan/hellaswag": ["data/validation-*.parquet"], "PleIAs/GoldenSwag": ["data/*.parquet"],
               "allenai/hellaswag": ["data/validation-*.parquet"], "alexandrainst/m_hellaswag": ["data/*/val.jsonl"],
               "ellamind/hellaswag-multilingual": ["*/validation-*.parquet"], "Eurolingua/hellaswagx": ["*_validation.jsonl"],
               "OpenLLM-Ro/ro_hellaswag": ["ro_validation.json"], "jon-tow/okapi_hellaswag": ["*/validation-*.parquet"],
               "LumiOpen/opengpt-x_hellaswagx": ["*_validation.jsonl"], "manu/french_bench_hellaswag": ["data/validation-*.parquet"],
               "LumiOpen/opengpt-x_goldenswagx": ["*_validation.jsonl"], "tinyBenchmarks/tinyHellaswag": ["data/validation-*.parquet"]},
 "truthfulqa": {"truthfulqa/truthful_qa": ["*/validation-*.parquet"], "alexandrainst/m_truthfulqa": ["data/*/val.jsonl"],
                "fair-forward/truthfulqa-autotranslated": ["*/test-*.parquet"], "domenicrosati/TruthfulQA": ["TruthfulQA.csv"],
                "Eurolingua/truthfulqax": ["*.jsonl"], "masakhane/uhura-truthfulqa": ["*_multiple_choice_test.json*"],
                "jon-tow/okapi_truthfulqa": ["data/*_validation.json"], "LumiOpen/opengpt-x_truthfulqax": ["*.jsonl"],
                "britllm/truthfulqa_welsh": ["multiple_choice/*.parquet"], "mukayese/truthful_qa-tr": ["multiple_choice/*.parquet"],
                "rahmanidashti/truthful-qa": ["*/*.parquet"], "tinyBenchmarks/tinyTruthfulQA": ["multiple_choice/*.parquet"],
                "HiTZ/truthfulqa-multi": ["*/validation.json"]},
 "bbh": {"lukaemon/bbh": ["object_counting/*", "navigate/*", "logical_deduction_three_objects/*"],
         "SaylorTwift/bbh": ["object_counting/*", "navigate/*", "logical_deduction_three_objects/*"],
         "lighteval/bbh": ["object_counting/*", "navigate/*", "logical_deduction_three_objects/*"],
         "Joschka/big_bench_hard": ["object_counting/*", "navigate/*", "logical_deduction_three_objects/*"],
         "lighteval/big_bench_hard": ["data/object_counting.json", "data/navigate.json", "data/logical_deduction_three_objects.json"],
         "RUCAIBox/bbh": ["*/object_counting.jsonl", "*/navigate.jsonl", "*/logical_deduction_three_objects.jsonl"],
         "chiayewken/bbh-cot": ["object_counting/*", "navigate/*", "logical_deduction_three_objects/*"],
         "madrylab/platinum-bench": ["bbh_object_counting/*", "bbh_navigate/*", "bbh_logical_deduction_three_objects/*"]},
}

# Round 6: discovery hits with >= 300 downloads that hold the evaluated split and were missing from the round-5 census
# (found when building the per-candidate log, results/xfam_candidates.csv). Same rule, same pinning.
ADDED_R6 = {
 "gsm8k": {"zen-E/GSM8k-Aug": ["gsm8k_test.json"], "whynlp/gsm8k-aug": ["data/test-*.parquet"], "whynlp/gsm8k-aug-nl": ["data/test-*.parquet"],
           "cs-giung/clean-gsm8k-aug": ["data/test-*.parquet"], "cs-giung/clean-gsm8k-aug-nl": ["data/test-*.parquet"],
           "Dahoas/cot_gsm8k": ["data/test-*.parquet"], "PursuitOfDataScience/gsm8k-thinking": ["data/test-*.parquet"],
           "llama-lang-adapt/Translated-GSM8K": ["data/test-*.parquet"], "d0rj/gsm8k-ru": ["data/test-*.parquet"],
           "ai4bharat/indic-gsm8k": ["test.parquet"], "LumiOpen/opengpt-x_gsm8kx": ["*_test.jsonl"],
           "PaddlePaddle/GSM8K_distilled_zh": ["GSM8K_distilled_zh-test.jsonl"], "mcding-org/Easy2Hard-GSM8K-GPT": ["chunk_0/*.parquet"]},
 "humaneval": {"iNeil77/HumanEval-XL": ["python/*.parquet"]},
 "mbpp": {"taufeeque/mbpp-hardcode": ["data/test-*.parquet"]},
}
for _f, _r in ADDED_R6.items(): COPIES[_f].update(_r)
def main():
    man_p = P("data/xfam/manifest.json"); man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    api = HfApi()
    for fam, reps in COPIES.items():
        for repo, pats in reps.items():
            k = f"{fam}::{repo}"
            if k in man and "error" not in man[k]: continue
            try:
                info = api.dataset_info(repo); files = [s.rfilename for s in info.siblings]
                sel = [f for f in files if any(fnmatch.fnmatch(f, p) for p in pats)]
                for f in sel: hf_hub_download(repo, f, repo_type="dataset", revision=info.sha, local_dir=os.path.join(R, repo.replace("/", "__")))
                man[k] = dict(repo=repo, sha=info.sha, downloads_30d=info.downloads, created=str(info.created_at), modified=str(info.last_modified), files=sel)
                print("OK", k, len(sel), info.downloads, flush=True)
            except Exception as e:
                man[k] = dict(repo=repo, error=repr(e)[:200]); print("ERR", k, repr(e)[:120], flush=True)
            json.dump(man, open(man_p, "w"), indent=1); time.sleep(0.5)
    # MultiPL-E's upstream `original` column holds its authors' local build paths; we do not use it and drop it after download
    import glob, pandas as pd
    for f in glob.glob(os.path.join(R, "nuprl__MultiPL-E", "*", "*.parquet")):
        d = pd.read_parquet(f)
        if "original" in d.columns: d.drop(columns=["original"]).to_parquet(f)
    man["_accessed"] = "2026-11-19"; json.dump(man, open(man_p, "w"), indent=1)
if __name__ == "__main__":
    main()
