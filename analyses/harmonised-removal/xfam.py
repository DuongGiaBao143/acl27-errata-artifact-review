"""Prepare the archived non-MMLU census for a common removal gate."""

from pathlib import Path

import pandas as pd


KEY = ["family", "copy", "config"]
FAMILY_SCOPE = {
    "bbh": 250,
    "gsm8k": 1319,
    "hellaswag": 10042,
    "humaneval": 164,
    "mbpp": 974,
    "truthfulqa": 817,
}


def prepare(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read the archive at root and return hypotheses and per-config credit."""
    results = root / "results"
    if not (results / "xfam_copies.csv").is_file():
        results = root / "artifact" / "results"
    copies = pd.read_csv(results / "xfam_copies.csv", dtype={"config": str})
    copies = copies.set_index(KEY, verify_integrity=True)
    items = pd.read_parquet(
        results / "xfam_items.parquet", columns=KEY + ["fix_type", "status"]
    )
    items["config"] = items["config"].astype(str)

    tasks = copies["edge"].str.startswith("harness task")
    tested = copies.loc[~tasks & copies["drop_n"].gt(0)].reset_index()
    scope = tested["n_scope"].fillna(tested["family"].map(FAMILY_SCOPE)).astype(int)
    tested["a"] = tested["drop_removed"].astype(int)
    tested["b"] = tested["drop_n"].astype(int) - tested["a"]
    tested["d"] = (tested["n_linked"] - tested["b"]).clip(lower=0).astype(int)
    tested["c"] = (scope - tested["drop_n"] - tested["d"]).clip(lower=0).astype(int)
    tests = tested[KEY + ["a", "b", "c", "d"]]

    # The census compares drop flags with other items in each underlying scope.
    flagged_rate = tested["a"] / (tested["a"] + tested["b"])
    other_rate = tested["c"] / (tested["c"] + tested["d"]).clip(lower=1)
    excess = ((flagged_rate - other_rate) / (1 - other_rate)).where(other_rate < 1, 0)
    excess = excess.clip(lower=0)
    excess.index = pd.MultiIndex.from_frame(tested[KEY])

    scored = items.loc[~items["status"].isin(["out_of_scope", "undetermined"])].copy()
    drops = scored["fix_type"].eq("drop")
    scored["direct"] = ~drops & scored["status"].eq("forwarded")
    scored["removed_drop"] = drops & scored["status"].eq("removed")
    scored["drop"] = drops
    # Count direct credit from the task's own rows, including evaluator overrides.
    credits = scored.groupby(KEY).agg(
        n_fix=("status", "size"),
        direct=("direct", "sum"),
        drop=("drop", "sum"),
        removed_drop=("removed_drop", "sum"),
    ).join(copies[["edge", "parent"]], validate="one_to_one").reset_index()

    is_task = credits["edge"].str.startswith("harness task")
    source_copy = credits["copy"].where(~is_task, credits["parent"])
    source_keys = pd.MultiIndex.from_arrays(
        [credits["family"], source_copy, credits["config"]], names=KEY
    )
    source_excess = excess.reindex(source_keys).set_axis(credits.index)
    credits["test_copy"] = source_copy.where(source_excess.notna(), None)
    credits["test_config"] = credits["config"].where(source_excess.notna(), None)

    removed_rate = credits["removed_drop"] / credits["drop"].clip(lower=1)
    weight = source_excess.fillna(0) / removed_rate.clip(lower=1e-9)
    credits["possible"] = credits["removed_drop"] * weight.clip(upper=1)

    # The published cross-family primary denominator changes only for MMLU.
    for column in ("n_fix", "direct", "possible"):
        credits[f"{column}_rel"] = credits[column]

    edge_counts = (
        copies.loc[copies["edge"].ne("original")].groupby(level=KEY[:2])["edge"].nunique()
    )
    edge_counts = edge_counts.reindex(pd.MultiIndex.from_frame(credits[KEY[:2]]))
    split = (edge_counts.to_numpy() > 1) & credits["edge"].ne("original")
    credits.loc[split, "copy"] += " [" + credits.loc[split, "edge"] + "]"
    return tests, credits[
        KEY + ["n_fix", "n_fix_rel", "direct", "direct_rel", "possible",
               "possible_rel", "test_copy", "test_config"]
    ]
