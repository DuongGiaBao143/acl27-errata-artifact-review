"""Cross-family census: correction sources that live on GitHub (pinned). TruthfulQA (in-place update of TruthfulQA.csv on
2025-01-15; the pre-update file is kept as data/v1/TruthfulQA.csv) and MBPP+ release assets v0.1.0 / v0.2.0 (the 21 tasks
removed as ill-formed in v0.2.0). Polite: one request per file, 1 s apart. Output data/raw/xfam_gh/, data/xfam/github.json"""
import os, json, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
OUT = P("data/raw/xfam_gh"); os.makedirs(OUT, exist_ok=True)
def get(url, dest):
    if not os.path.exists(dest):
        req = urllib.request.Request(url, headers={"User-Agent": "benchmark-census-script"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f: f.write(r.read())
        time.sleep(1.0)
    return dest
def main():
    meta = {}
    api = "https://api.github.com/repos/sylinrl/TruthfulQA/commits/main"
    req = urllib.request.Request(api, headers={"User-Agent": "benchmark-census-script", "Accept": "application/vnd.github+json"})
    sha = json.load(urllib.request.urlopen(req, timeout=60))["sha"]; time.sleep(1.0)
    meta["truthfulqa_sha"] = sha
    get(f"https://raw.githubusercontent.com/sylinrl/TruthfulQA/{sha}/TruthfulQA.csv", os.path.join(OUT, "truthfulqa_2025.csv"))
    get(f"https://raw.githubusercontent.com/sylinrl/TruthfulQA/{sha}/data/v1/TruthfulQA.csv", os.path.join(OUT, "truthfulqa_v1.csv"))
    for v in ("v0.1.0", "v0.2.0"):
        get(f"https://github.com/evalplus/mbppplus_release/releases/download/{v}/MbppPlus.jsonl.gz", os.path.join(OUT, f"MbppPlus-{v}.jsonl.gz"))
    meta["mbppplus_release"] = "https://github.com/evalplus/mbppplus_release/releases (v0.1.0, v0.2.0)"
    meta["accessed"] = "2026-11-19"
    json.dump(meta, open(P("data/xfam/github.json"), "w"), indent=1); print(meta)
if __name__ == "__main__":
    main()
