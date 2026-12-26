"""Rescore archived predictions using the observed targets from the two CPU runs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "artifact/code"))
from harness_compare import load_hf_arrow_dir, pairwise_stats


def events(path, stage):
    with path.open(encoding="utf-8") as f:
        return [r for line in f if (r := json.loads(line))["stage"] == stage]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("traces", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = args.artifact / "data"
    raw = load_hf_arrow_dir(data / "raw/edinburgh-dawg__mmlu-redux-2.0")
    ids = pd.read_parquet(data / "errata/redux2_all.parquet")
    raw = raw.merge(ids[["subject", "redux_idx", "uid", "fix_action", "fixed_answer"]],
                    on=["subject", "redux_idx"], validate="one_to_one")
    samples = events(args.traces / "evalscope-mirror_all.jsonl", "sample")
    docs = events(args.traces / "lighteval-trace.jsonl", "doc")
    assert len(samples) == len(raw) == raw.uid.nunique() == 5700
    hashes = [hashlib.sha256(q.encode()).hexdigest() for q in raw.question]
    assert Counter((r["task"].split(":")[1].split("|")[0], r["q"], r["gold"]) for r in docs) == Counter(zip(raw.subject, hashes, raw.answer))
    assert all((s["q"], s["published"], s["annotation"]) == (q, a, e)
               for s, q, a, e in zip(samples, hashes, raw.answer, raw.error_type))
    labels = np.array([[k in s["target"] for k in "ABCD"] for s in samples])
    published = raw.answer.to_numpy(int)
    unchanged = np.array([not s["rewrite"] for s in samples])
    ok = raw.error_type.eq("ok").to_numpy()
    relabel = raw.fix_action.eq("relabel").to_numpy()
    fixed = raw.loc[relabel, "fixed_answer"].to_numpy(int)
    assert labels[relabel].sum() == len(fixed) == 100 and labels[relabel, fixed].all()
    scores = []
    manifest = json.loads((data / "olb/manifest.json").read_text())
    for model, info in manifest.items():
        if "error" in info:
            continue
        path = data / "olb" / (model.replace("/", "__") + ".parquet")
        logp = pd.read_parquet(path).drop_duplicates("uid").set_index("uid")
        if len(logp) < 14000:
            continue
        values = logp.loc[raw.uid, ["llA", "llB", "llC", "llD"]].to_numpy()
        assert np.isfinite(values).all()
        pred = values.argmax(axis=1)
        old = pred == published
        native = labels[np.arange(len(pred)), pred]
        verified_correct = native[unchanged].sum()
        scores.append(dict(model=model, old=old.mean(), es=native.mean(), lm=old[ok].mean(),
                           old_common=old[unchanged].mean(), es_common=native[unchanged].mean(),
                           old_100=old[relabel].mean(), es_100=native[relabel].mean(),
                           es_lo=verified_correct/len(pred), es_hi=(verified_correct+(~unchanged).sum())/len(pred)))
        assert np.array_equal(old[ok], native[ok])
    df = pd.DataFrame(scores)
    assert len(df)==69
    summary = {}
    for a,b in [("old","lm"),("old","es"),("es","lm"),("old_common","es_common"),("old_100","es_100")]:
        summary[a+"_"+b] = pairwise_stats(df[a].to_numpy(),df[b].to_numpy(),df.model.tolist())
    for name,lo,hi in [("old_es_bounds",df.es_lo-df.old,df.es_hi-df.old),
                       ("es_lm_bounds",df.lm-df.es_hi,df.lm-df.es_lo)]:
        summary[name] = [100*lo.mean(),100*hi.mean(),100*np.maximum(np.maximum(lo,-hi),0).max(),100*np.maximum(abs(lo),abs(hi)).max()]
    summary["max_spread"] = 100*(df[["old","lm","es"]].max(axis=1)-df[["old","lm","es"]].min(axis=1)).max()
    summary["common_n"] = int(unchanged.sum())
    summary["published_only_flagged"] = sum(s["annotation"]!="ok" and not s["rewrite"] and s["target"]==["ABCD"[s["published"]]] for s in samples)
    args.output.mkdir(parents=True,exist_ok=True)
    df.to_csv(args.output/"runtime-model-scores.csv", index=False)
    (args.output/"runtime-rescoring.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
