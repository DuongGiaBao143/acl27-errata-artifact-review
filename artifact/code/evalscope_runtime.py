"""Consistency checks for the pinned native EvalScope run, distinct from raw Arrow replay."""
import json
from math import isclose
from pathlib import Path

TASK = "EvalScope mmlu_redux (task)"


def load_scope():
    root = Path(__file__).resolve().parents[2] / "analyses" / "redux-runtime"
    scope = json.loads((root / "evalscope-summary.json").read_text(encoding="utf-8"))
    paired = json.loads((root / "paired-rerun-98f3c74d.json").read_text(encoding="utf-8"))
    # check_paired.py checks the exact singleton target on every relabel.
    # A partial run would need item-level outcomes, never infer which IDs passed.
    if not (scope["inventory_relabels_applied"] == paired["checked_relabel_items"] == 100
            and scope["graded"] == scope["items"] == paired["items"] == 5700
            and scope["correct"] == paired["evalscope_correct"]):
        raise ValueError("Inconsistent EvalScope native run or incomplete relabel coverage")
    return scope


def check_edge(edges, applied):
    e = edges[edges.child == TASK]
    if len(e) != 1 or e.iloc[0].fix_available != 100 or e.iloc[0].fix_carried != applied:
        raise ValueError("Stale EvalScope edge. Regenerate lineage_loss.py outputs.")


def check_census(copies, applied):
    """Both tables and the release must agree even when the >50% label is unchanged."""
    rows = copies[copies["copy"] == TASK]
    if len(rows) != 1 or applied != 100:
        raise ValueError("Expected one EvalScope Redux task and 100 native relabels")
    r = rows.iloc[0]
    # Historical expanded inventory: 373. Immediate Redux parent: 370 flags.
    # Keep the historical replay valid, while checking the new parent-specific
    # denominator and its complement rather than hard-coding the old universe.
    if not (r.family == "mmlu" and r.edge == "harness task (correction)" and r.n_items == 5700
            and r.n_fix_rel == 100 and r.n_fix in (370, 373)
            and r.carried_rel == r.carried == applied and r.live_fix == r.n_fix - applied
            and isclose(r.carry_rate, applied / r.n_fix_rel, rel_tol=1e-12)
            and isclose(r.carry_rate_all, applied / r.n_fix, rel_tol=1e-12)
            and r.carries == True and r.carries_all == False):
        raise ValueError("EvalScope census disagrees with native grading. Regenerate xfam_analysis.py outputs.")
