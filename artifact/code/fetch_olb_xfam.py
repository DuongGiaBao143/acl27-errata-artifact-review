"""Round 5 (stakes beyond MMLU): per-item Open LLM Leaderboard v1 predictions on GSM8K (5-shot), HellaSwag (10-shot) and
TruthfulQA-MC (0-shot) for the same 69 models as fetch_olb.py, reduced to what re-scoring needs:
  gsm8k: question, extracted final number of the model's generation (lm-eval's regex on 'The answer is'/'####' fallback: last
         number), archived em; hellaswag: query text, archived acc_norm; truthfulqa: question, archived mc2.
For each model and task we take the latest run whose file has the full test set. Raw files are deleted after reduction.
Polite: one file at a time. Output data/olb_xfam/<task>/<model>.parquet, data/olb_xfam/manifest.json"""
import os, re, json, sys, time
import numpy as np, pandas as pd
from huggingface_hub import HfApi, hf_hub_download
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_olb import MODELS
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "data/olb_xfam")
TASKS = {"gsm8k": ("harness|gsm8k|5", 1319), "hellaswag": ("harness|hellaswag|10", 10042), "truthfulqa": ("harness|truthfulqa:mc|0", 817)}
def lastnum(s):
    m = re.findall(r"-?\d[\d,]*\.?\d*", str(s).split("\n\n")[0].replace("$", ""))
    if not m: return None
    v = m[-1].replace(",", "").rstrip(".")
    try: v = float(v); return int(v) if v == int(v) else v
    except (ValueError, OverflowError): return None
TMP = os.path.join(ROOT, "data/olb_xfam/_tmp")
def main():
    os.makedirs(TMP, exist_ok=True)
    api = HfApi(); mp = os.path.join(OUT, "manifest.json"); man = json.load(open(mp)) if os.path.exists(mp) else {}
    for t in TASKS: os.makedirs(os.path.join(OUT, t), exist_ok=True)
    for m in MODELS:
        repo = "open-llm-leaderboard-old/details_" + m.replace("/", "__")
        try: files = api.list_repo_files(repo, repo_type="dataset")
        except Exception as e: man[m] = {"error": repr(e)[:100]}; continue
        for t, (pat, n) in TASKS.items():
            if t not in os.environ.get("OLB_TASKS", "gsm8k,truthfulqa").split(","): continue  # HellaSwag files are large; run with OLB_TASKS to include it
            key = f"{m}::{t}"
            if key in man: continue
            cand = sorted([f for f in files if pat in f and f.endswith(".parquet")], reverse=True); got = None
            for f in cand:
                p = hf_hub_download(repo, f, repo_type="dataset", local_dir=TMP)
                d = pd.read_parquet(p)
                if len(d) == n: got = (f, d); break
                os.remove(p)
            if got is None: man[key] = {"error": "no full run"}; json.dump(man, open(mp, "w"), indent=1); continue
            f, d = got
            if "metrics" in d.columns:  # newer runs keep metrics in one dict column
                M = pd.DataFrame([m if isinstance(m, dict) else {} for m in d.metrics]); d = pd.concat([d.drop(columns=["metrics"]), M], axis=1)
            if "example" not in d.columns and "query" in d.columns: d["example"] = d["query"]
            if t == "gsm8k":
                pred = [lastnum(np.array(x).ravel()[0]) if not isinstance(x, str) else lastnum(x) for x in d.predictions]
                r = pd.DataFrame({"question": d.example, "pred": [None if x is None else str(x) for x in pred], "em": d["em"] if "em" in d else (d["acc"] if "acc" in d else np.nan)})
            elif t == "hellaswag":
                r = pd.DataFrame({"query": d.example, "acc_norm": d.acc_norm.astype(float), "acc": d.acc.astype(float)})
            else:
                r = pd.DataFrame({"question": d.question if "question" in d else d.example, "mc2": d.mc2.astype(float), "mc1": d.mc1.astype(str)})
            r.to_parquet(os.path.join(OUT, t, m.replace("/", "__") + ".parquet"))
            man[key] = {"repo": repo, "file": f, "n": len(r)}
            try: os.remove(p)
            except OSError: pass
            json.dump(man, open(mp, "w"), indent=1); print("OK", key, flush=True); time.sleep(0.3)
    import shutil; shutil.rmtree(TMP, ignore_errors=True)
if __name__ == "__main__":
    main()
