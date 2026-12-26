"""Download every MMLU copy / correction set used in the paper (test splits only).
Records the exact HF commit sha of each snapshot in data/manifest.json."""
import json, os, sys
from huggingface_hub import snapshot_download, HfApi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
api = HfApi()

# repo -> allow_patterns (test split only where possible)
REPOS = {
    # correction sets
    "edinburgh-dawg/mmlu-redux-2.0": ["*"],
    "edinburgh-dawg/mmlu-redux": ["*"],
    "madrylab/platinum-bench": ["mmlu_math/*", "README.md"],
    # original + English mirrors
    "cais/mmlu": ["all/test-*", "README.md"],
    "hails/mmlu_no_train": ["*/test-*", "README.md"],
    "tasksource/mmlu": ["*/test-*", "README.md"],
    "lighteval/mmlu": ["*/test-*", "README.md"],
    "Stevross/mmlu": ["data.tar", "README.md"],
    "jadeyang12/mmlu": ["*/test-*", "README.md"],
    "navitrix/mmlu": ["*/test-*", "README.md"],
    "nthngdy/mmlu_shuffled": ["*/test-*", "README.md"],
    "TIGER-Lab/MMLU-STEM": ["*"],
    "tinyBenchmarks/tinyMMLU": ["*"],
    "NiniCat/MMLU-SR": ["question_and_answer_test/*", "question_only_test/*", "answer_only_test/*", "README.md"],
    # downstream copies of the correction set itself
    "fxmarty/mmlu-redux-2.0-ok": ["*"],
    "Green-Sky/mmlu-redux-2.0-for-llama.cpp": ["*"],
    "HuggingFaceFW/MMLU-Redux-2.0-Generative": ["*"],
    # derived benchmarks
    "TIGER-Lab/MMLU-Pro": ["data/test-*", "README.md"],
    "li-lab/MMLU-ProX": ["*/test-*", "README.md"],
    "li-lab/MMLU-ProX-Lite": ["*/test-*", "README.md"],
    # translations
    "openai/MMMLU": ["*"],
    "CohereForAI/Global-MMLU": ["*/test-*", "README.md"],
    "CohereForAI/Global-MMLU-Lite": ["*/test-*", "README.md"],
    "alexandrainst/m_mmlu": ["data/*/test.jsonl", "README.md"],
    "jon-tow/okapi_mmlu": ["data/*_test.json", "README.md", "*.py"],
    "Eurolingua/mmlux": ["*_test.jsonl", "README.md"],
    "baber/multilingual_mmlu": ["*"],
    "giuliolovisotto/openai_multilingual_mmlu": ["*"],
    "khalidalt/openai_mmlu_arabic": ["*"],
    "ilsp/mmlu_greek": ["*/test-*", "README.md"],
    "LeoLM/MMLU_de": ["*"],
    "sapienzanlp/mmlu_italian": ["mmlu.test.json", "README.md"],
    "MBZUAI/human_translated_arabic_mmlu": ["*"],
    "FreedomIntelligence/MMLU_Chinese": ["*/test/*", "README.md"],
    "FreedomIntelligence/MMLU_Arabic": ["*/test/*", "README.md"],
    "FreedomIntelligence/MMLU_Hindi": ["*/test/*", "README.md"],
    "CIIRC-NLP/mmlu-cs": ["*/test-*", "README.md"],
    "EC-DGT-AI/EU-MMLU": ["data/test/*", "README.md"],
    "NYTK/hu-mmlu": ["*/test-*", "README.md"],
    "OpenLLM-Ro/ro_mmlu": ["ro_test.json", "README.md"],
    "OVHaiLLM/MMLU_ru": ["*/test/*", "README.md"],
    "NLPCoreTeam/mmlu_ru": ["*"],
    "malhajar/mmlu_tr-v0.2": ["*/test-*", "README.md"],
    "sarvamai/mmlu-indic": ["*/test-*", "README.md"],
    # harness-referenced sources found in task configs
    "amias-mx/mmlu-redux-2.0-spanish": ["*"],
    "opencompass/mmlu": ["*"],
    "giovanivaldrighi/mmlu": ["*test*", "README.md"],
    # second case study: GSM8K + Platinum corrections
    "openai/gsm8k": ["*/test-*", "README.md"],
    "madrylab/gsm8k-platinum": ["*"],
    "juletxara/mgsm": ["*/test-*", "README.md"],
    "ellamind/gsm8k-platinum-multilingual": ["*"],
    "Eurolingua/gsm8kx": ["*_test.jsonl", "README.md"],
    "sarvamai/gsm8k-indic": ["*/test-*", "README.md"],
    "OpenLLM-Ro/ro_gsm8k": ["*test*", "README.md"],
    "zhuzilin/gsm8k": ["test.parquet", "README.md"],
    "MU-NLPC/Calc-gsm8k": ["original-splits/test-*", "data/test-*", "README.md"],
    "swulling/gsm8k_chinese": ["data/test-*", "README.md"],
    "pss0204/gsm8k_test": ["*"],
    "lightonai/mgsm-rev2": ["*"],
}

def main():
    os.makedirs(RAW, exist_ok=True)
    man_path = os.path.join(ROOT, "data", "manifest.json")
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    only = sys.argv[1:]
    for repo, pats in REPOS.items():
        if only and repo not in only:
            continue
        if repo in manifest and not only:
            continue
        try:
            sha = api.dataset_info(repo).sha
            local = snapshot_download(repo, repo_type="dataset", revision=sha, allow_patterns=pats,
                                      local_dir=os.path.join(RAW, repo.replace("/", "__")))
            manifest[repo] = {"sha": sha, "local": os.path.relpath(local, ROOT), "allow": pats}
            print("OK", repo, sha, flush=True)
        except Exception as e:
            print("FAIL", repo, repr(e)[:200], flush=True)
            manifest[repo] = {"error": repr(e)[:200]}
        json.dump(manifest, open(man_path, "w"), indent=1)

if __name__ == "__main__":
    main()
