"""Prepare MMLU supplement counts for the shared removal gate."""

from pathlib import Path

import pandas as pd


KEY = ["family", "copy", "config"]
TEST_COLUMNS = KEY + ["a", "b", "c", "d"]
CREDIT_COLUMNS = KEY + ["n_fix", "n_fix_rel", "direct", "direct_rel", "possible", "possible_rel"]


def prepare(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read the pinned artifact outputs and return per-config counts and credits.

    Possible credits are conditional on a pass in the caller's global gate.
    Both wrong-key and no-key flags enter the removal test, as in the census.
    The census unit is an archived repository and configuration. LumiOpen's
    MMLUX and Alvarobartt's Spanish Okapi re-upload retain their own rows.
    """
    results = root / "results" if (root / "results").is_dir() else root / "artifact" / "results"
    copies = pd.read_csv(results / "mmlu_supplement_copies.csv", dtype={"cfg": str})
    eligible = copies.loc[copies.linkable.eq(True), ["copy", "cfg"]]
    eligible = eligible.rename(columns={"cfg": "config"})
    items = pd.read_parquet(results / "mmlu_supplement_items.parquet")
    items = items.merge(eligible, on=["copy", "config"], validate="many_to_one")
    if len(items[["copy", "config"]].drop_duplicates()) != len(eligible):
        raise ValueError("Missing item data for an eligible MMLU supplement configuration")

    tests, credits = [], []
    for (copy, config), group in items.groupby(["copy", "config"], sort=True):
        ok = group.uid.eq("__ok__")
        kept, total = map(int, group.loc[ok, "status"].item().split("/"))
        flags = group.loc[~ok]
        relabel = flags.fix_action.eq("relabel")
        removed = flags.status.eq("removed")
        corrected = flags.status.eq("corrected")
        a, c, d = int(removed.sum()), total - kept, kept
        b = len(flags) - a

        # Each removed flag receives the original excess divided by the flagged
        # removal rate, so both reporting denominators use the same item weight.
        rf, ro = a / len(flags), c / total
        excess = max(0.0, (rf - ro) / (1 - ro)) if ro < 1 else 0.0
        weight = min(1.0, excess / max(rf, 1e-9))
        key = ("mmlu", copy, config)
        tests.append((*key, a, b, c, d))
        credits.append((
            *key, len(flags), int(relabel.sum()), int(corrected.sum()),
            int((corrected & relabel).sum()), a * weight, int((removed & relabel).sum()) * weight,
        ))

    return pd.DataFrame(tests, columns=TEST_COLUMNS), pd.DataFrame(credits, columns=CREDIT_COLUMNS)
