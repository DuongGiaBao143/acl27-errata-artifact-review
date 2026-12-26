"""Offline regression checks for the study archive and both manuscript tables."""
import hashlib
import os
from pathlib import Path

import pandas as pd
import pytest

import make_tables as tables
from evalscope_runtime import TASK, check_census, check_edge, load_scope

ROOT = Path(__file__).resolve().parents[2]


ARCHIVE = Path(os.environ.get("ERRATA_ARCHIVE", ROOT / "artifact"))


@pytest.mark.skipif(not (ARCHIVE / "data/errata/redux2_all.parquet").exists(), reason="private data absent")
def test_evalscope_native_inventory():
    runtime = ROOT / "analyses/redux-runtime"
    scope = load_scope()
    trace = pd.read_csv(runtime / "graded-targets.csv.gz")
    ids = pd.read_parquet(ARCHIVE / "data/errata/redux2_all.parquet")
    # Question hashes repeat. Use the native split and row order, then verify the full alignment.
    ids = ids.sort_values(["subject", "redux_idx"]).reset_index(drop=True)
    assert not ids.duplicated(["subject", "redux_idx"]).any()
    assert len(trace) == len(ids) == scope["graded"]
    assert ids.question.map(lambda q: hashlib.sha256(q.encode()).hexdigest()).equals(trace.question_sha256)
    assert (ids.answer.astype(int) == trace.published_index).all()
    relabels = ids.fix_action.eq("relabel")
    expected = ids.loc[relabels, "fixed_answer"].map(lambda i: "ABCD"[int(i)])
    assert len(expected) == scope["inventory_relabels_applied"]
    assert expected.equals(trace.loc[relabels, "evalscope_targets"])
    assert trace.evalscope_targets.str.contains("A").sum() == scope["correct"]


def test_evalscope_tables_and_ledgers(tmp_path, monkeypatch):
    applied = load_scope()["inventory_relabels_applied"]
    ledger = pd.read_csv(ROOT / "release/study/census_copies.csv")
    check_census(ledger, applied)
    if (ARCHIVE / "results/lineage_edges.csv").exists():
        check_edge(pd.read_csv(ARCHIVE / "results/lineage_edges.csv"), applied)
    monkeypatch.setattr(tables, "_sec_path", lambda name: tmp_path / name)
    for render, filename, prefix, expected in (
        (tables.tab_redux_consumers, "tab_redux_consumers.tex", "EvalScope &", " & 0 & 100 & 0 "),
        (tables.tab_redux_consumers, "tab_redux_consumers.tex", "lm-eval (English) &", " & 0 & 0 & 100 "),
        (tables.tab_outcomes, "tab_outcomes.tex", "Post &", " & 47 & 2 & 31 & 1 & 0 & 1 & 10 & 9 "),
        (tables.tab_xfam_copies, "tab_xfam_copies.tex", r"MMLU & CohereForAI/Global-MMLU-Lite &", " & A "),
    ):
        render()
        assert (tmp_path / filename).read_text(encoding="utf-8") == (
            ROOT / "manuscript/sections" / filename).read_text(encoding="utf-8")
        for folder in (tmp_path, ROOT / "manuscript/sections"):
            rows = (folder / filename).read_text(encoding="utf-8").splitlines()
            match = [r for r in rows if r.startswith(prefix)]
            assert len(match) == 1 and expected in match[0]

    ledger.loc[ledger["copy"].eq(TASK), "carried_rel"] = 95
    with pytest.raises(ValueError, match="EvalScope"):
        check_census(ledger, applied)
