"""Download per-item 5-shot MMLU predictions (lm-eval-harness, original labels) from the Open LLM Leaderboard v1
details datasets for a fixed list of public models, and reduce them to Redux-covered items.
Output: data/olb/<model>.parquet (uid, ll_A..ll_D, gold), data/olb/manifest.json"""
import os, re, json, sys
import pandas as pd, numpy as np
from huggingface_hub import HfApi, hf_hub_download
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data/olb"); os.makedirs(OUT, exist_ok=True)
api = HfApi()
MODELS = """meta-llama/Llama-2-7b-hf meta-llama/Llama-2-13b-hf meta-llama/Llama-2-70b-hf meta-llama/Llama-2-7b-chat-hf meta-llama/Llama-2-13b-chat-hf
mistralai/Mistral-7B-v0.1 mistralai/Mistral-7B-Instruct-v0.1 mistralai/Mistral-7B-Instruct-v0.2 mistralai/Mixtral-8x7B-v0.1 mistralai/Mixtral-8x7B-Instruct-v0.1
tiiuae/falcon-7b tiiuae/falcon-40b tiiuae/falcon-7b-instruct mosaicml/mpt-7b mosaicml/mpt-30b
EleutherAI/gpt-j-6b EleutherAI/pythia-12b EleutherAI/gpt-neox-20b EleutherAI/pythia-6.9b facebook/opt-30b facebook/opt-66b
bigscience/bloom-7b1 huggyllama/llama-7b huggyllama/llama-13b huggyllama/llama-30b huggyllama/llama-65b
01-ai/Yi-6B 01-ai/Yi-34B Qwen/Qwen-7B Qwen/Qwen-14B Qwen/Qwen-72B Qwen/Qwen1.5-7B Qwen/Qwen1.5-14B
HuggingFaceH4/zephyr-7b-beta HuggingFaceH4/zephyr-7b-alpha lmsys/vicuna-7b-v1.5 lmsys/vicuna-13b-v1.5 teknium/OpenHermes-2.5-Mistral-7B
openchat/openchat_3.5 upstage/SOLAR-10.7B-v1.0 upstage/SOLAR-10.7B-Instruct-v1.0 google/gemma-7b google/gemma-2b microsoft/phi-2
deepseek-ai/deepseek-llm-7b-base deepseek-ai/deepseek-llm-67b-base internlm/internlm2-7b stabilityai/stablelm-3b-4e1t
WizardLM/WizardLM-13B-V1.2 NousResearch/Nous-Hermes-2-Mixtral-8x7B-DPO berkeley-nest/Starling-LM-7B-alpha allenai/tulu-2-dpo-70b
codellama/CodeLlama-34b-hf tiiuae/falcon-180B Intel/neural-chat-7b-v3-1 meta-llama/Llama-2-70b-chat-hf
meta-llama/Meta-Llama-3-8B meta-llama/Meta-Llama-3-8B-Instruct meta-llama/Meta-Llama-3-70B meta-llama/Meta-Llama-3-70B-Instruct
Qwen/Qwen1.5-32B Qwen/Qwen1.5-72B Qwen/Qwen1.5-72B-Chat Qwen/Qwen1.5-110B mistralai/Mixtral-8x22B-v0.1 mistralai/Mixtral-8x22B-Instruct-v0.1
01-ai/Yi-1.5-34B 01-ai/Yi-1.5-9B microsoft/Phi-3-mini-4k-instruct microsoft/Phi-3-medium-4k-instruct CohereForAI/c4ai-command-r-plus
databricks/dbrx-base databricks/dbrx-instruct google/gemma-1.1-7b-it Qwen/Qwen1.5-14B-Chat 01-ai/Yi-34B-Chat""".split()

import unicodedata
def _n(x): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(x))).strip().lower()
def nk(q, ch): return _n(q) + "||" + "|".join(_n(c) for c in ch)
def parse_example(e):
    """lm-eval MMLU query: '<question>\nA. <a>\nB. <b>\nC. <c>\nD. <d>\nAnswer:'"""
    m = re.match(r"(.*)\nA\. (.*)\nB\. (.*)\nC\. (.*)\nD\. (.*)\nAnswer:\s*$", e, re.S)
    if not m: return e, []
    return m.group(1), [m.group(i) for i in range(2, 6)]

def main():
    can = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    rx = pd.read_parquet(os.path.join(ROOT, "data/errata/redux2_all.parquet"))
    er = pd.read_parquet(os.path.join(ROOT, "data/errata/errata.parquet")); U = set(rx.uid) | set(er.uid)
    man_p = os.path.join(OUT, "manifest.json")
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    for m in MODELS:
        if m in man: continue
        repo = "open-llm-leaderboard-old/details_" + m.replace("/", "__")
        try:
            files = [f for f in api.list_repo_files(repo, repo_type="dataset") if "hendrycksTest-" in f and f.endswith(".parquet")]
        except Exception as e:
            man[m] = {"error": repr(e)[:120]}; print("MISS", m, flush=True); json.dump(man, open(man_p, "w"), indent=1); continue
        runs = sorted({f.split("/")[0] for f in files})
        run = None
        for r in reversed(runs):  # latest run that has all 57 subjects with full (unsubsampled) item counts
            fr = [f for f in files if f.startswith(r + "/")]
            if len(fr) < 57: continue
            probe = [f for f in fr if "hendrycksTest-virology|" in f]
            if not probe: continue
            pp = hf_hub_download(repo, probe[0], repo_type="dataset")
            if len(pd.read_parquet(pp, columns=["gold"])) == 166: run = r; break
        if run is None:
            man[m] = {"error": "no complete run"}; print("INCOMPLETE", m, flush=True); continue
        rows = []; n_unl = [0]
        try:
          for f in [f for f in files if f.startswith(run + "/")]:
            sub = re.search(r"hendrycksTest-([a-z_]+)\|", f).group(1)
            p = hf_hub_download(repo, f, repo_type="dataset")
            d = pd.read_parquet(p, columns=["example", "predictions", "gold"])
            cs = can[can.subject == sub]
            # the leaderboard files are NOT in canonical order: link each row by its question+options text
            km = {}
            for u, q, ch in zip(cs.uid, cs.question, cs.choices):
                km.setdefault(nk(q, ch), []).append(u)
            for r in d.itertuples():
                q, ch = parse_example(str(r.example))
                cand = km.get(nk(q, ch), [])
                if not cand: n_unl[0] += 1; continue
                u = cand.pop(0)
                if True:  # keep all 14,042 items so full-MMLU scores can be recomputed
                    ll = [float(x) for x in np.array(r.predictions).ravel()] if not isinstance(r.predictions, str) else \
                        [float(x) for x in r.predictions.strip("[]").split()]
                    rows.append(dict(uid=u, llA=ll[0], llB=ll[1], llC=ll[2], llD=ll[3], gold=int(np.array(r.gold).ravel()[0]) if np.size(r.gold) else -1, order_ok=1.0))
            try: os.remove(p)
            except OSError: pass
        except Exception as e:
            man[m] = {"error": "parse: " + repr(e)[:100]}; json.dump(man, open(man_p, "w"), indent=1); print("PARSEFAIL", m, flush=True); continue
        df = pd.DataFrame(rows)
        if len(df) < 13000:
            man[m] = {"error": f"only {len(df)} rows"}; json.dump(man, open(man_p, "w"), indent=1); print("SHORT", m, flush=True); continue
        df.to_parquet(os.path.join(OUT, m.replace("/", "__") + ".parquet"))
        man[m] = {"repo": repo, "run": run, "n": len(df), "unlinked_rows": n_unl[0]}
        print("OK", m, len(df), n_unl[0], flush=True)
        json.dump(man, open(man_p, "w"), indent=1)

if __name__ == "__main__":
    main()
