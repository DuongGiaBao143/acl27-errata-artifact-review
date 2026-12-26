"""Recompare published carrying credit under a common directional removal test."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.stats import fisher_exact

import lineage
import supplement
import xfam


KEY = ["family", "copy", "config"]
COPY = KEY[:2]
CELLS = ["a", "b", "c", "d"]
INHERITED = {
    "lm-eval mmlu_redux (task)": "fxmarty/mmlu-redux-2.0-ok",
    "lm-eval mmlu_redux_spanish (task)": "amias-mx/mmlu-redux-2.0-spanish",
}


def progress(**fields):
    print("::orx:: " + json.dumps(fields), flush=True)


def common_gate(parts):
    tests = pd.concat(parts, ignore_index=True)
    if tests.duplicated(KEY).any() or tests[CELLS].isna().any().any() or (tests[CELLS] < 0).any().any():
        raise ValueError("Duplicate hypotheses, missing cells or negative counts")
    tests["testable"] = (tests.a + tests.b > 0) & (tests.c + tests.d > 0)
    valid = tests.loc[tests.testable]
    raw = [fisher_exact([[a, b], [c, d]], alternative="greater").pvalue
           for a, b, c, d in valid[CELLS].itertuples(index=False, name=None)]
    tests.loc[valid.index, "p"] = raw
    ordered = valid.assign(p=raw).sort_values("p", kind="stable")
    m = len(ordered)
    adjusted = np.minimum(1, np.maximum.accumulate(ordered.p.to_numpy() * np.arange(m, 0, -1)))
    tests.loc[ordered.index, "p_holm"] = adjusted
    tests["pass"] = tests.p_holm.lt(.05) & (tests.a * tests.d > tests.b * tests.c)
    return tests


def archive_gate(root, pooled_tests):
    path = root / "results"
    old = pooled_tests.copy()
    removal = pd.read_csv(path / "removal_tests.csv").set_index("copy")
    mask = old.source.eq("lineage")
    old.loc[mask, "pass"] = old.loc[mask, "copy"].isin(removal.index[(removal.OR > 1) & (removal.p_holm_joint < .05)])
    mask = old.source.eq("supplement")
    supp = common_gate([old.loc[mask, KEY + CELLS]])
    old.loc[mask, "pass"] = supp["pass"].to_numpy()
    mask = old.source.eq("xfam")
    archived = pd.read_csv(path / "xfam_copies.csv", dtype={"config": str}).set_index(KEY)
    old.loc[mask, "pass"] = archived.loc[pd.MultiIndex.from_frame(old.loc[mask, KEY]), "p_targeted"].lt(.05).to_numpy()
    return old


def inclusion_sensitivity(tests, archived):
    """Recompute Holm after restricting source copies to the census inclusion rule."""
    keys = pd.MultiIndex.from_frame(tests[COPY])
    included = archived.loc[keys, "rule_ok"].to_numpy(dtype=bool)
    original = tests.loc[included].reset_index(drop=True)
    restricted = common_gate([original[KEY + CELLS]])
    changed = restricted["pass"].ne(original["pass"])
    return {
        "tests": int(restricted.testable.sum()),
        "passing": int(restricted["pass"].sum()),
        "changed_decisions": restricted.loc[changed, KEY].to_dict("records"),
    }


def scores(tests, parts, archived):
    credits = []
    for frame in parts:
        frame = frame.copy()
        if "test_copy" not in frame:
            frame["test_copy"], frame["test_config"] = frame["copy"], frame.config
        credits.append(frame)
    credits = pd.concat(credits, ignore_index=True)
    if credits.duplicated(KEY).any():
        raise ValueError("Duplicate credit rows")
    gate = tests[KEY + ["pass"]].rename(columns={"copy": "test_copy", "config": "test_config"})
    credits = credits.merge(gate, how="left", on=["family", "test_copy", "test_config"], validate="many_to_one")
    if (credits["pass"].isna() & (credits.possible.gt(0) | credits.possible_rel.gt(0))).any():
        raise ValueError("Unmatched removal credit")
    passed = credits["pass"].eq(True)
    credits["carried"] = credits.direct + credits.possible * passed
    credits["carried_rel"] = credits.direct_rel + credits.possible_rel * passed
    cols = ["n_fix", "n_fix_rel", "carried", "carried_rel"]
    result = credits.groupby(COPY)[cols].mean()
    for task, copy in INHERITED.items():
        result.loc[("mmlu", task), :] = result.loc[("mmlu", copy), :].values
    missing = archived.index.difference(result.index)
    fixed = archived.loc[missing]
    if len(result.index.difference(archived.index)) or not (
        (fixed.index.get_level_values("family") == "mmlu") &
        (fixed.edge.isin(["correction", "harness task (default)"]) |
         fixed.index.get_level_values("copy").isin(["lighteval mmlu_redux_2 (task)", "EvalScope mmlu_redux (task)"]))
    ).all():
        raise ValueError(f"Unexpected archive coverage: {missing}")
    result = pd.concat([result, fixed[cols]]).reindex(archived.index)
    np.testing.assert_allclose(result[["n_fix", "n_fix_rel"]], archived[["n_fix", "n_fix_rel"]], atol=1e-9)
    return result


def main(root, output):
    output.mkdir(parents=True, exist_ok=True)
    path = root / "results"
    archived = pd.read_csv(path / "xfam_table_copies.csv").set_index(COPY, verify_integrity=True)
    parts = {}
    print("One greater-tail Fisher per underlying copy/config; global Holm p < .05, positive excess; carrying > .5.")
    progress(phase="read", step=0, of=3, unit="sources")
    for name, adapter in [("lineage", lineage), ("supplement", supplement), ("xfam", xfam)]:
        tests, credits = adapter.prepare(root)
        parts[name] = tests.assign(source=name), credits
        progress(step=len(parts))
    progress(phase="compare", step=0, of=2, unit="policies")
    pooled_tests, pooled_credits = lineage.prepare_pooled(root)
    comparison = archived[["edge", "rule_ok", "applicable", "post_release", "kind", "n_fix", "n_fix_rel",
                           "carry_rate", "carry_rate_all", "carries", "carries_all"]].copy()
    comparison = comparison.rename(columns={"carry_rate": "published", "carry_rate_all": "published_all"})
    other_parts = [parts["supplement"], parts["xfam"]]
    summary = {}
    for step, (name, lin) in enumerate([("gate_only", (pooled_tests.assign(source="lineage"), pooled_credits)),
                                       ("common", parts["lineage"])], 1):
        groups, credits = zip(lin, *other_parts)
        tests = common_gate(groups)
        if name == "gate_only":
            replay = scores(archive_gate(root, tests), credits, archived)
            np.testing.assert_allclose(replay[["carried", "carried_rel"]], archived[["carried", "carried_rel"]],
                                       atol=1e-8, rtol=0)
            print(f"Replayed published primary and all-record credit on all {len(replay)} archive rows.")
        updated = scores(tests, credits, archived)
        comparison[name] = updated.carried_rel / updated.n_fix_rel
        comparison[name + "_all"] = updated.carried / updated.n_fix
        tests.to_csv(output / (name + "_tests.csv"), index=False)
        summary[name] = {"tests": int(tests.testable.sum()), "passing": int(tests["pass"].sum()),
                         "not_testable": int((~tests.testable).sum()), "per_source": tests.groupby("source").testable.sum().astype(int).to_dict()}
        summary[name]["inclusion_rule_only"] = inclusion_sensitivity(tests, archived)
        progress(step=step)
    for suffix, old_label in [("", "carries"), ("_all", "carries_all")]:
        for method in ["gate_only", "common"]:
            col = method + suffix
            comparison[col + "_changed_credit"] = (comparison[col] - comparison["published" + suffix]).abs() > 1e-9
            comparison[col + "_changed_label"] = comparison[col].gt(.5) != comparison[old_label]
    ordinary = (~comparison.edge.isin(["original", "correction", "correction (annotation layer)", "built on correction"]) &
                ~comparison.edge.str.startswith("harness task") & comparison.rule_ok & comparison.applicable)
    comparison["ordinary_eligible"] = ordinary
    for name, mask in {"all_rows": np.ones(len(comparison), dtype=bool), "ordinary": ordinary,
                       "post": ordinary & comparison.post_release, "built": comparison.rule_ok & comparison.edge.eq("built on correction"),
                       "post_error": ordinary & comparison.post_release & comparison.kind.eq("error fix"),
                       "post_successor": ordinary & comparison.post_release & comparison.kind.eq("re-version")}.items():
        subset = comparison.loc[mask]
        summary[name] = {"n": len(subset), **{col: int(subset[col].gt(.5).sum()) for col in
                          ["published", "common", "gate_only", "published_all", "common_all", "gate_only_all"]},
                         **{col: int(subset[col].sum()) for col in subset.columns if "_changed_" in col}}
    files = ["xfam_table_copies.csv", "removal_tests.csv", "xfam_copies.csv", "xfam_items.parquet",
             "propagation_items.parquet", "mmlu_supplement_items.parquet", "mmlu_supplement_copies.csv"]
    summary["inputs_sha256"] = {f: hashlib.sha256((path / f).read_bytes()).hexdigest() for f in files}
    summary["versions"] = {"scipy": scipy.__version__, "pandas": pd.__version__, "numpy": np.__version__}
    comparison.to_csv(output / "copies.csv")
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    changed = comparison.common_changed_credit | comparison.common_all_changed_credit
    print(comparison.loc[changed, ["published", "gate_only", "common", "published_all", "common_all"]].to_string())
    print("SUMMARY " + json.dumps({k: v for k, v in summary.items() if k not in ["inputs_sha256", "versions"]}))
    progress(m={"classification_changes": summary["all_rows"]["common_changed_label"],
                "credit_changes": summary["all_rows"]["common_changed_credit"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    main(args.artifact, args.output)
