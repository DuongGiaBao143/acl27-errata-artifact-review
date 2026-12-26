"""Check the EvalScope release against the audit, and decompose subject weighting."""
import argparse
import ast
import collections
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from rebuild_scores import DEFAULT_SOURCES, STUDY, load_alignment, np, pd, predict, require, unpack
from run_native import compare_trace


SOURCE_HASHES = {
    "lm/lm_eval/tasks/mmlu-redux/generative/_mmlu.yaml": "42e4792499756d2cc41e870e5cfcb9335f7668b362002f1d13523a3cff092623",
    "lm/lm_eval/api/metrics.py": "f4794761c3f53fc036336e79c65dca355ea26a8d4cb00b27155ea2ab4846dbb2",
    "light/src/lighteval/logging/info_loggers.py": "95d4177c4565bb6f14a4eeacc517c77ecdd9db4b08aed7afa586e8fb5888441c",
    "scope/evalscope/metrics/utils/functions.py": "e3fe77c2001ef4dd0d50ea4fdc4ebcfaa3c8a44b5266c08051ec4568fdbaa4e4",
    "wheel/evalscope/metrics/utils/functions.py": "5227be10eef34098242e746003abb50911f953b9c1691dd9167294ce95500212",
    "lm/lm_eval/api/group.py": "e7cc6b6f1c8d34edc45d928d29b4940d60190da63e76192feaddbcf962718f52",
    "scope/evalscope/report/report.py": "1cf8b36a55d99049f7208f3342bc4009b580e7841e68016ec70ebe9370383d5a",
    "wheel/evalscope/report/report.py": "18fa52549c090436c9a2a5e1262c5e2eb9f561a6dd35ca19498b69fe5edca474"
}
LM_YAML = "lm/lm_eval/tasks/mmlu-redux/generative/_mmlu.yaml"
LM = "lm/lm_eval/api/metrics.py"
LIGHT = "light/src/lighteval/logging/info_loggers.py"
SCOPE = [f"{name}/evalscope/metrics/utils/functions.py" for name in ("scope", "wheel")]


def read(path):
    return json.loads(path.read_bytes())


def aggregators(root):
    """Run the original aggregation functions on subject scores, before display rounding.

    Only run code from the trusted source revisions in NATIVE.md. Authenticate
    every source file against the fixed digests before compiling definitions.
    """
    modules = {}
    for path, digest in SOURCE_HASHES.items():
        raw = (root / path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, path)
        modules[path] = raw
    require(modules[LM_YAML].count(b"weight_by_size: true") == 5, "English task weights")

    def function(path, name, owner=None):
        tree = ast.parse(modules[path])
        if owner:
            tree, = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == owner]
        node, = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == name]
        env = dict(collections=collections)
        src = "from __future__ import annotations\n" + ast.unparse(node)
        exec(compile(src, path, "exec"), env)
        return env[name]

    light = function(LIGHT, "aggregate", "MetricsLogger")
    lm = function(LM, "aggregate_subtask_metrics")
    scopes = [function(p, "micro_mean") for p in SCOPE]

    def check(old, kept, base, revised, sizes, common):
        # Use pre-aggregated subject means so that the logger only combines tasks.
        for values, weights in [(old, [100]*57), (base, common), (kept, sizes), (revised, common)]:
            logger = SimpleNamespace(metrics_values={}, metric_aggregated={
                f"mmlu_redux_2:{s}|0": {"acc": v} for s, v in enumerate(values)})
            light(logger, {})
            mean = logger.metric_aggregated["mmlu_redux_2:_average|0"]["acc"]
            require(abs(mean - np.mean(values)) < 1e-12, "lighteval average")
            pooled = np.average(values, weights=weights)
            require(abs(lm(values, weights, True) - pooled) < 1e-12, "lm-eval average")
            items = [SimpleNamespace(score=v, num=w) for v, w in zip(values, weights)]
            for micro in scopes:
                require(abs(micro(items) - pooled) < 1e-12, "EvalScope average")
    return check


def panels(study, a, native=None):
    sizes = a.groupby("subject").lm_eval_included.sum()
    common = a.policy_group.ne("rewrite").groupby(a.subject).sum()
    require(len(sizes) == 57 and sizes.min() > 0 and common.min() > 0, "subject sizes")
    result = {}
    for name, count in [("original", 69), ("extension", 100)]:
        data = pd.read_csv(study / (name + "_subject_counts.csv"))
        require(len(data) == count*57 and data.model.nunique() == count, name)
        rows = []
        for _, group in data.groupby("model"):
            g = group.set_index("subject").sort_index()
            require(g.index.equals(sizes.index), "subjects")
            old, kept = g.old/100, g.ok/sizes
            base, revised = g.common/common, (g.common+g.gains-g.losses)/common
            if native:
                native(old, kept, base, revised, sizes, common)
            fixed = kept.mean() - old.mean()
            micro = g.ok.sum()/5330 - g.old.sum()/5700
            target = (g.gains.sum()-g.losses.sum())/5679
            mixed = (g.common+g.gains-g.losses).sum()/5679 - base.mean()
            rows.append([fixed, micro-fixed, micro, target, (revised-base).mean(), mixed])
        keys = ["within", "weight", "filter", "target", "target_equal", "target_mixed"]
        result[name] = {k:round(float(v)*100, 8) for k,v in zip(keys,np.mean(rows, axis=0))}
        for k in ("within", "filter"):
            result[name][k+"_positive"] = sum(int(r[keys.index(k)] > 1e-12) for r in rows)
    return result


def versions(study, a, trace_dir, predictions):
    current, legacy = [read(trace_dir / (k+".json")) for k in ("evalscope","evalscope190")]
    compare_trace("evalscope", current, study)
    for probe in (legacy, current):
        require(probe["provenance"]["public_responses_checked"] == 684, "need --public-cache")
    require(legacy["provenance"]["revision"] == "1.9.0" and
            not legacy["provenance"]["public_differences"], "1.9.0 public replay")
    def index(probe):
        require(len(probe["rows"]) == 5700, "coverage")
        return {(r["subject"],r["redux_idx"]):r for r in probe["rows"]}
    now, old = index(current), index(legacy)
    masks, changes = [], []
    for item in a.itertuples():
        pos = (item.subject, item.redux_idx)
        x, y = now[pos], old[pos]
        for field in x:
            if field != "targets" and not field.startswith("grade_"):
                require(x[field] == y[field], (pos,field))
        mask = "".join(str(y["grade_"+c]) for c in "ABCD")
        require(set(mask) <= set("01") and len(mask) == 4, item.uid)
        masks.append(mask)
        if mask != item.evalscope_mask:
            require(item.redux_idx >= 6 and item.policy_group == "multiple", item.uid)
            changes.append(dict(uid=item.uid, index=item.redux_idx, legacy=mask, audit=item.evalscope_mask))
    entries = [e for e in read(study / DEFAULT_SOURCES.name)["models"] if e["included"]]
    require(len(entries) == 69, "models")
    pred = np.stack([predict(predictions / (e["model"].replace("/","__")+".parquet"), e,
                             a.uid.tolist()) for e in entries])
    keep = a.policy_group.ne("rewrite").to_numpy()
    def grade(bits):
        return unpack(bits)[np.arange(len(a)),pred][:,keep].astype(int)
    base, audit, earlier = map(grade, (a.lighteval_mask, a.evalscope_mask, masks))
    require((earlier >= audit).all(), "non-nested targets")
    diff = earlier-audit
    for row in changes:
        row["extra"] = int(diff[:,a.uid[keep].to_list().index(row["uid"])].sum())
    def summary(hits):
        u,v = base.sum(1),hits.sum(1)
        return dict(net=int((v-u).sum()), reversals=int(((u[:,None]-u)*(v[:,None]-v)<0).sum()//2))
    return dict(changes=changes, models_changed=int((diff.sum(1)>0).sum()),
                audit=summary(audit), legacy=summary(earlier),
                extraction=current["provenance"]["public_differences"],
                legacy_source=legacy["provenance"]["executed_source_sha256"])


def verify_weights(study=STUDY, root=None, predictions=None):
    study = Path(study)
    a = load_alignment(study / "redux_alignment.csv")
    result = read(study / "version_weights.json")
    require(result["panels"] == panels(study, a, aggregators(root) if root else None), "panel weighting")
    v = result["versions"]
    if root:
        require(v == versions(study, a, root/"traces", predictions), "native replay")
    for row in v["changes"]:
        item = a.set_index("uid").loc[row["uid"]]
        require(item.evalscope_mask == row["audit"] and item.redux_idx == row["index"] >= 6
                and row["legacy"] == "1111", row["uid"])
    require(len({r["uid"] for r in v["changes"]}) == 2 and
            sum(r["audit"].count("0") for r in v["changes"]) == 3, "changed verdicts")
    extra = sum(row["extra"] for row in v["changes"])
    require(len(v["changes"]) == 2 and extra == 29 and v["models_changed"] == 28, "version totals")
    scores = pd.read_csv(study / "runtime_model_scores.csv")
    u = np.rint(scores.old_common.to_numpy()*5679)
    w = np.rint(scores.es_common.to_numpy()*5679)
    require((w-u).sum() == v["audit"]["net"] and
            ((u[:,None]-u)*(w[:,None]-w)<0).sum() == 2*v["audit"]["reversals"], "audit scores")
    require(v["legacy"]["net"] == v["audit"]["net"] + extra == 3033 and
            v["legacy"]["reversals"] == v["audit"]["reversals"] == 8, "rank totals")
    require(len(v["extraction"]) == 1 and v["extraction"][0]["extraction_changed"] and
            v["extraction"][0]["observed"] == v["extraction"][0]["logged"], "extraction")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, help="Trusted source and trace directory per NATIVE.md")
    parser.add_argument("--predictions-dir", type=Path)
    args = parser.parse_args()
    if bool(args.native) != bool(args.predictions_dir):
        parser.error("Supply both paths for the native comparison, or neither for offline checks.")
    print(json.dumps(verify_weights(STUDY, args.native, args.predictions_dir), indent=2))
