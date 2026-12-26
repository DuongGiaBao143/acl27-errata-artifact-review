"""Creation / last-modified dates of each Hub copy vs. the release of the correction sets.
Output: results/copy_dates.csv, results/copy_dates_summary.json"""
import os, json
import pandas as pd
from huggingface_hub import HfApi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
api = HfApi()
man = json.load(open(os.path.join(ROOT, "data/manifest.json")))
rows = []
for repo in list(man) + ["edinburgh-dawg/mmlu-redux-2.0", "edinburgh-dawg/mmlu-redux"]:
    try:
        i = api.dataset_info(repo)
        rows.append(dict(repo=repo, created_at=str(i.created_at), last_modified=str(i.last_modified), downloads=i.downloads))
    except Exception as e:
        rows.append(dict(repo=repo, error=repr(e)[:80]))
D = pd.DataFrame(rows).drop_duplicates("repo")
D.to_csv(os.path.join(ROOT, "results/copy_dates.csv"), index=False)
r2 = pd.to_datetime(D.set_index("repo").created_at["edinburgh-dawg/mmlu-redux-2.0"])
r1 = pd.to_datetime(D.set_index("repo").created_at["edinburgh-dawg/mmlu-redux"])
it = pd.read_parquet(os.path.join(ROOT, "results/propagation_items.parquet"))
live = it[it.error_type != "ok"].groupby("copy").apply(lambda d: d[d.status != "removed"].status.isin(["preserved", "changed"]).mean())
D["created"] = pd.to_datetime(D.created_at, errors="coerce"); D["modified"] = pd.to_datetime(D.last_modified, errors="coerce")
D["after_redux2"] = D.created > r2; D["modified_after_redux2"] = D.modified > r2
D["live_share"] = D.repo.map(live)
import re
def repo_of(c):
    m = re.search(r"\(([^)]+/[^)]+)\)", c)
    if m: return m.group(1)
    return c.split(" (")[0]
kinds = it.groupby("copy").kind.first(); kinds.index = [repo_of(c) for c in kinds.index]; kinds = kinds[~kinds.index.duplicated()]
it = it.assign(copy=it["copy"].map(repo_of))
live = it[it.error_type != "ok"].groupby("copy").apply(lambda d: d[d.status != "removed"].status.isin(["preserved", "changed"]).mean())
D["live_share"] = D.repo.map(live)
x = D[D.repo.isin(set(it["copy"])) & ~D.repo.str.startswith("edinburgh")]
x = x[x.repo.map(kinds) != "redux-derivative"]  # copies of the correction set itself are excluded from the timing argument
summ = dict(redux1_created=str(r1), redux2_created=str(r2), n_hub_copies=int(len(x)),
            n_created_after_redux2=int(x.after_redux2.sum()), n_modified_after_redux2=int(x.modified_after_redux2.sum()),
            live_share_created_after=float(x[x.after_redux2].live_share.mean()), copies_created_after=x[x.after_redux2].repo.tolist())
json.dump(summ, open(os.path.join(ROOT, "results/copy_dates_summary.json"), "w"), indent=1)
print(json.dumps(summ, indent=1)); print(x[["repo", "created", "modified", "live_share"]].sort_values("created").to_string())
