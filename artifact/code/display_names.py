"""Round 6: one naming rule for every table and figure. Repositories of individual Hub users (not organisations) with
< 1,000 downloads in 30 days are shown as 'personal copy 1, 2, ...' (owner types: data/xfam/owner_types.json from
code/owner_types.py). Ids stay in the artefact (results/*.csv)."""
import os, json
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
_CACHE = None
def names():
    global _CACHE
    if _CACHE is not None: return _CACHE
    T = json.load(open(P("data/xfam/owner_types.json"))) if os.path.exists(P("data/xfam/owner_types.json")) else {}
    D = pd.read_csv(P("results/xfam_table_copies.csv"))
    D = D[D.downloads_30d.notna()].sort_values(["family", "copy"])
    out, k = {}, 0
    for c, r, dl in zip(D["copy"], D.repo.astype(str), D.downloads_30d):
        o = r.split("/")[0] if "/" in r else ""
        if o and T.get(o) == "user" and dl < 1000:
            if r not in out: k += 1; out[r] = f"personal copy {k}"
            out[c] = out[r]
            for base in [c.split(" [")[0]]: out[base] = out[r]
    _CACHE = out; return out
def show(name):
    return names().get(str(name), str(name))
