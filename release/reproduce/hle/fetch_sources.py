"""Retrieve public source only; never downloads benchmark data or credentials."""
from __future__ import annotations
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

HERE = Path(__file__).resolve().parent
I = "https://raw.githubusercontent.com/UKGovernmentBEIS/inspect_evals/4a585c76ec67397e99b6331ef4aad1dd2060bb74/"
G = "https://raw.githubusercontent.com/google-deepmind/gbench/0a796535c5f3ca7dcc185b14a86b4d885f26005b/"
SOURCES = {
    "inspect_dataset.py": I + "src/inspect_evals/hle/dataset.py",
    "inspect_hle.py": I + "src/inspect_evals/hle/hle.py",
    "inspect_run_config.py": I + "src/inspect_evals/hle/run_config.py",
    "inspect_prompts.py": I + "src/inspect_evals/hle/prompts.py",
    "inspect_metrics.py": I + "src/inspect_evals/hle/metrics.py",
    "inspect_scorers.py": I + "src/inspect_evals/hle/scorers.py",
    "inspect_scorers_wrapper.py": I + "src/inspect_evals/utils/scorers.py",
    "default.yaml": I + "src/inspect_evals/hle/run_configs/default.yaml",
    "gbench_hle.py": G + "gbench/third_party/eval_suites/humanitys_last_exam.py",
    "gbench_base.py": G + "gbench/runners/eval_suites/base.py",
    "gbench_sampling.py": G + "gbench/runners/eval_suites/sampling.py",
    "gbench_limit_plan.py": G + "gbench/runners/eval_suites/limit_plan.py",
    "gbench_metrics.py": G + "gbench/runners/eval_suites/metrics.py",
}


def metadata(n, b):
    return {"url": SOURCES[n], "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def main():
    manifest_path = HERE / "source_manifest.json"
    previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    def fetch(pair):
        name, url = pair
        data = urllib.request.urlopen(url, timeout=90).read()
        item = metadata(name, data)
        if name in previous:
            assert item == previous[name], "Pinned source changed: " + name
        (HERE / name).write_bytes(data)
        return name, item
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        manifest = dict(pool.map(fetch, SOURCES.items()))
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Public source files verified:", len(manifest))


if __name__ == "__main__":
    main()
