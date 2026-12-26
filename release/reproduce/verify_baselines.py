"""Verify the two aggregate CSVs and compute the translated-patch comparisons offline."""
import hashlib
from pathlib import Path

import pandas as pd

PINS = {
    "summary": "5461615742c21140e574ac63e9371034f88e0ecddbfeb5a7f8ddf930f69926d4",
    "development": "2cf3056db2028cbecc5b9906849f20fd35b89311c78201fada836555ae68774b",
}
GROUPS = {
    "original": ["bn", "hi", "HI-IN", "id", "it", "pt", "yo"],
    "subset": ["zh_subset", "ko_subset"],
    "permuted": ["zh_permuted", "ko_permuted"],
}
COLUMNS = ["requests", "edits", "correct", "wrong_question", "wrong_option",
           "unresolved", "skipped", "absent_ok"]


def verify_baselines(study: Path):
    frames = {}
    for name, digest in PINS.items():
        file = study / f"baseline_{name}.csv"
        data = file.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected aggregate digest for {file.name}")
        frames[name] = pd.read_csv(file)
    df = frames["summary"]
    grid = frames["development"]
    key = ["config", "method", "setting", "policy", "action"]
    if len(df) != 2148 or df.duplicated(key).any() or df.config.nunique() != 22:
        raise ValueError("Incomplete or duplicated baseline rows")
    if not (df.edits == df.correct + df.wrong_question + df.wrong_option + df.unresolved).all():
        raise ValueError("Edit counts do not reconcile")
    if not (df.requests == df.edits + df.skipped + df.absent_ok).all():
        raise ValueError("Request counts do not reconcile")
    all_rows = df[df.action == "all"]
    split = df[df.action != "all"].groupby(key[:-1])[COLUMNS].sum()
    if not all_rows.set_index(key[:-1])[COLUMNS].sort_index().equals(split.sort_index()):
        raise ValueError("Action subtotals differ")
    feasible = grid[grid.false_rate <= .05].sort_values(
        ["f1", "false_rate", "tau"], ascending=[False, True, False])
    chosen = feasible.drop_duplicates("method").set_index("method").tau.to_dict()
    for method, block in df[df.setting == "budget"].groupby("method"):
        if not block.tau.eq(chosen[method.removesuffix("_aligned")]).all():
            raise ValueError(f"Development threshold mismatch for {method}")
    output = {}
    for cohort, configs in GROUPS.items():
        d = df[df.config.isin(configs)]
        output[cohort] = {}
        for policy, n in [("primary", 341), ("full", 373)]:
            methods = {}
            for (name, setting), group in d[d.policy == policy].groupby(["method", "setting"]):
                block = group[group.action == "all"]
                if (set(block.config) != set(configs) or block.content.nunique() != len(configs)
                        or not block.requests.eq(n).all()):
                    raise ValueError("Missing or duplicated copy content")
                totals = block[COLUMNS].sum().to_dict()
                totals["correct_relabels"] = int(group[group.action == "relabel"].correct.sum())
                totals["tau"] = None if setting == "fixed" else float(block.tau.iloc[0])
                methods[f"{name}/{setting}"] = totals
            output[cohort][policy] = methods
    return output
