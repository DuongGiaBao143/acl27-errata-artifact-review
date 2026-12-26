"""R1-W12: verify the text-based linking of Open LLM Leaderboard v1 predictions for ALL models (44 of 69 detail files
carry no usable gold index). For each model, recompute per-subject accuracy under the canonical (published) key from the
linked predictions and compare it with the per-subject 'acc' the leaderboard archived in the same run's results_*.json.
Also count errata in duplicate-text groups (same subject, same question+options), where the linking order is ambiguous.
Output: results/olb_verify.csv, results/olb_verify_summary.json"""
import os, re, json, glob
import numpy as np, pandas as pd
from huggingface_hub import HfApi, hf_hub_download
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
import importlib.util
spec = importlib.util.spec_from_file_location("fo", P("code/fetch_olb.py")); fo = importlib.util.module_from_spec(spec); spec.loader.exec_module(fo)
api = HfApi()
can = pd.read_parquet(P("data/items/canonical.parquet")); key = dict(zip(can.uid, can.answer.astype(int)))
er = pd.read_parquet(P("data/errata/errata.parquet"))
# duplicate-text groups
can["nk"] = [fo.nk(q, c) for q, c in zip(can.question, can.choices)]
grp = can.groupby(["subject", "nk"]).uid.transform("size")
dup = set(can.uid[grp > 1]); dup_keydiff = set()
for _, g in can[grp > 1].groupby(["subject", "nk"]):
    if g.answer.nunique() > 1: dup_keydiff |= set(g.uid)
man = json.load(open(P("data/olb/manifest.json"))); rows = []
for m, info in man.items():
    if "error" in info: continue
    d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid")
    if len(d) < 14000: continue
    d["sub"] = d.uid.str.split("/").str[0]
    d["c"] = d[["llA", "llB", "llC", "llD"]].values.argmax(1) == np.array([key[u] for u in d.uid])
    ours = d.groupby("sub").c.mean()
    try:
        files = api.list_repo_files(info["repo"], repo_type="dataset")
        rf = [f for f in files if re.search(r"results_.*\.json$", f)]
        ts = info["run"].replace(":", "-")
        cand = [f for f in rf if ts[:16] in f.replace(":", "-")] or rf
        best = None
        for f in sorted(cand, reverse=True):
            j = json.load(open(hf_hub_download(info["repo"], f, repo_type="dataset")))
            res = j.get("results", j)
            arch = {re.search(r"hendrycksTest-([a-z_]+)", k).group(1): v.get("acc") for k, v in res.items() if "hendrycksTest-" in k and isinstance(v, dict)}
            if len(arch) >= 57:
                diff = np.array([abs(ours[s] - arch[s]) for s in ours.index if s in arch and arch[s] is not None])
                if best is None or diff.max() < best[1]: best = (f, float(diff.max()), float(np.mean([arch[s] for s in ours.index])), float(ours.mean()))
                if best[1] < 1e-6: break
        if best is None: rows.append(dict(model=m, error="no results json with 57 subjects")); continue
        rows.append(dict(model=m, results_file=best[0], max_abs_subject_diff=best[1], archived_macro_acc=best[2], ours_macro_acc=best[3]))
    except Exception as e:
        rows.append(dict(model=m, error=repr(e)[:120]))
    print(rows[-1], flush=True)
V = pd.DataFrame(rows); V.to_csv(P("results/olb_verify.csv"), index=False)
ok = V.dropna(subset=["max_abs_subject_diff"]) if "max_abs_subject_diff" in V else V.iloc[:0]
summ = dict(n_models=int(len(V)), n_verified=int(len(ok)), n_exact=int((ok.max_abs_subject_diff < 1e-6).sum()),
            max_abs_subject_diff=float(ok.max_abs_subject_diff.max()) if len(ok) else None,
            max_abs_macro_diff=float((ok.archived_macro_acc - ok.ours_macro_acc).abs().max()) if len(ok) else None,
            n_canon_in_dup_groups=len(dup), n_errata_in_dup_groups=int(er.uid.isin(dup).sum()),
            n_canon_in_dup_groups_keys_differ=len(dup_keydiff), n_errata_in_dup_groups_keys_differ=int(er.uid.isin(dup_keydiff).sum()))
json.dump(summ, open(P("results/olb_verify_summary.json"), "w"), indent=1); print(summ)
