"""Prepare the archived MMLU lineage tables and conditional removal credits."""

from pathlib import Path

import pandas as pd


KEY = ["family", "copy", "config"]
TEST_COLUMNS = KEY + ["a", "b", "c", "d"]
CREDIT_COLUMNS = KEY + [
    "n_fix", "n_fix_rel", "direct", "direct_rel", "possible", "possible_rel",
]


def _read_items(root: Path) -> pd.DataFrame:
    items = pd.read_parquet(
        root / "results" / "propagation_items.parquet",
        columns=["copy", "config", "uid", "error_type", "fix_action", "status"],
    )
    item_key = ["copy", "config", "uid"]
    if items[item_key].isna().any().any() or items.duplicated(item_key).any():
        raise ValueError("Expected one lineage record per copy, config, and item")
    return items.assign(
        flagged=items["error_type"].ne("ok"),
        removed=items["status"].isin(["removed", "absent-ok"]),
    )


def _cells_and_excess(flagged: pd.Series, removed: pd.Series) -> tuple[dict, float]:
    a = int((flagged & removed).sum())
    b = int((flagged & ~removed).sum())
    c = int((~flagged & removed).sum())
    d = int((~flagged & ~removed).sum())
    if not (a + b and c + d):
        return {}, 0.0
    rate_flagged = a / (a + b)
    rate_other = c / (c + d)
    excess = max(0.0, (rate_flagged - rate_other) / (1 - rate_other)) if d else 0.0
    return dict(a=a, b=b, c=c, d=d), excess


def _credit(group: pd.DataFrame, excess: float) -> dict:
    relabel = group["fix_action"].eq("relabel")
    fixes = relabel | group["fix_action"].eq("drop")
    direct = int((relabel & group["status"].eq("forwarded")).sum())
    removed_fixes = fixes & group["status"].eq("removed")
    n_fix = int(fixes.sum())
    n_removed_fixes = int(removed_fixes.sum())
    weight = min(1.0, excess / (n_removed_fixes / n_fix)) if n_removed_fixes else 0.0
    return dict(
        n_fix=n_fix,
        n_fix_rel=int(relabel.sum()),
        direct=direct,
        direct_rel=direct,
        possible=n_removed_fixes * weight,
        possible_rel=int((removed_fixes & relabel).sum()) * weight,
    )


def prepare(root: Path, items=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return Fisher tables and per-configuration credits before Holm correction.

    Pass the cells to a greater-tail Fisher test, including tables with zero
    removals. Apply the common gate to the possible credit per configuration,
    then average the credit and denominator counts over each copy's configs.
    """
    tests = []
    credits = []
    for (copy, config), group in (_read_items(root) if items is None else items).groupby(["copy", "config"]):
        key = {"family": "mmlu", "copy": copy, "config": config}
        cells, excess = _cells_and_excess(group["flagged"], group["removed"])
        if cells:
            tests.append(dict(key, **cells))
        credits.append(dict(key, **_credit(group, excess)))

    return (
        pd.DataFrame.from_records(tests, columns=TEST_COLUMNS),
        pd.DataFrame.from_records(credits, columns=CREDIT_COLUMNS),
    )


def prepare_pooled(root: Path, items=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return one majority-removal table and averaged credit row per copy.

    The pooled excess determines the weight for all removed fix pairs across
    configurations. The caller applies the pooled gate to those possible credits.
    """
    tests = []
    credits = []
    for copy, group in (_read_items(root) if items is None else items).groupby("copy"):
        key = {"family": "mmlu", "copy": copy, "config": "__pooled__"}
        by_uid = group.groupby("uid").agg(
            flagged=("flagged", "first"), removal_rate=("removed", "mean"),
        )
        cells, excess = _cells_and_excess(by_uid["flagged"], by_uid["removal_rate"] > 0.5)
        if cells:
            tests.append(dict(key, **cells))
        n_configs = group["config"].nunique()
        per_pair = _credit(group, excess)
        credits.append(dict(key, **{name: count / n_configs for name, count in per_pair.items()}))

    return (
        pd.DataFrame.from_records(tests, columns=TEST_COLUMNS),
        pd.DataFrame.from_records(credits, columns=CREDIT_COLUMNS),
    )
