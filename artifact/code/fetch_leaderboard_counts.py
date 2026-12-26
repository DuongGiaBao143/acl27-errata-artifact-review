"""Round 4: how many leaderboard entries were scored on copies that carry the errata?
(a) Open LLM Leaderboard v1: number of per-model details datasets under open-llm-leaderboard-old (each holds the per-item
    MMLU predictions that lm-evaluation-harness scored against hails/mmlu_no_train's keys, i.e. the published keys);
(b) Open LLM Leaderboard v2: the contents table (one row per evaluated model) with its MMLU-Pro accuracy; MMLU-Pro carries
    the Redux wrong keys it did not fix. Snapshot pinned by commit sha.
Outputs data/olb2/contents.parquet, results/leaderboard_counts.json"""
import os, json, shutil
import pandas as pd
from huggingface_hub import HfApi, hf_hub_download
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
api = HfApi()
n1 = sum(1 for d in api.list_datasets(author="open-llm-leaderboard-old", search="details_"))
sha = api.dataset_info("open-llm-leaderboard/contents").sha
os.makedirs(P("data/olb2"), exist_ok=True)
shutil.copyfile(hf_hub_download("open-llm-leaderboard/contents", "data/train-00000-of-00001.parquet", repo_type="dataset", revision=sha), P("data/olb2/contents.parquet"))
d = pd.read_parquet(P("data/olb2/contents.parquet"))
out = dict(olb1_details_datasets=n1, olb2_contents_sha=sha, olb2_entries=int(len(d)), olb2_with_mmlu_pro=int(d["MMLU-PRO Raw"].notna().sum()),
           accessed="2026-11-19")
json.dump(out, open(P("results/leaderboard_counts.json"), "w"), indent=1); print(out)
