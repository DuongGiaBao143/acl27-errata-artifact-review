"""Cross-family census, step 1: list candidate Hub copies per benchmark family (same rule for every family).
Query the Hub API for datasets matching each family's search terms, sorted by downloads (top 60 per term), and record
id, 30-day downloads, created/last-modified dates and sha. Polite: one request per term, 1 s sleep, cached.
Output data/xfam/discover.json (accessed date recorded)."""
import os, json, time
from huggingface_hub import HfApi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
TERMS = {"gsm8k": ["gsm8k"], "humaneval": ["humaneval"], "mbpp": ["mbpp"], "hellaswag": ["hellaswag", "goldenswag"],
         "truthfulqa": ["truthfulqa", "truthful_qa", "truthful-qa"], "bbh": ["bbh", "bigbenchhard", "big-bench-hard"]}
out = P("data/xfam/discover.json")
D = json.load(open(out)) if os.path.exists(out) else {}
api = HfApi()
for fam, terms in TERMS.items():
    for t in terms:
        k = f"{fam}:{t}"
        if k in D: continue
        rows = []
        for d in api.list_datasets(search=t, sort="downloads", limit=60, full=False):
            rows.append(dict(id=d.id, downloads=getattr(d, "downloads", None), created=str(getattr(d, "created_at", "")),
                             modified=str(getattr(d, "last_modified", "")), sha=getattr(d, "sha", None)))
        D[k] = rows; time.sleep(1.0)
        json.dump(D, open(out, "w"), indent=1)
D["_accessed"] = "2026-11-19"; json.dump(D, open(out, "w"), indent=1)
for k, v in D.items():
    if k.startswith("_"): continue
    print("==", k); print(", ".join(f"{r['id']}({r['downloads']})" for r in v[:40]))
