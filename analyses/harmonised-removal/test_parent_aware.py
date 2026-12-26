"""Regressions for parent opportunity, unknown joins and multiplicity."""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import hypergeom
from statsmodels.stats.multitest import multipletests

import parent_aware as pa
import pytest


def rows(ids, questions):
    return pd.DataFrame(dict(uid=ids, subject="subject", question=questions,
                             choices=[["A", "B", "C", "D"] for _ in ids]))


def test_duplicate_fingerprint_requires_complete_occurrences_and_validated_order():
    source = rows(["s/1", "s/2"], ["same", "same"])
    assert pa.exact_manifest(source, source) is None
    assert pa.exact_manifest(source, source, ordered_duplicates=True) == ["s/1", "s/2"]
    assert pa.exact_manifest(source, source.iloc[:1], ordered_duplicates=True) is None
    changed = source.copy()
    changed.at[0, "choices"] = ["B", "A", "C", "D"]
    assert pa.exact_manifest(source, changed, ordered_duplicates=True) is None


def test_unknown_join_cannot_be_counted_as_present_or_removed():
    items = pd.DataFrame(dict(copy="copy", config="en", uid=["s/1", "s/2", "s/3", "s/4"],
        error_type=["flag", "flag", "ok", "flag"], fix_action=["relabel", "drop", "ok", "drop"],
        status=["missing-link", "removed", "consistent", "inherited-absence"],
        opportunity=[True, True, True, False], parent="source", parent_presence=["present"]*3+["absent"]))
    resolved = pa.resolved_opportunities(items)
    assert list(resolved.uid) == ["s/2", "s/3"]
    tests, credits = pa.lineage_parts(items)
    assert tests[["a", "b", "c", "d"]].iloc[0].tolist() == [1, 0, 0, 1]
    assert credits.n_fix.item() == 3  # unknown outcome remains in end-state denominator
    assert credits.direct.item() == 0


def test_common_gate_agrees_with_independent_tail_and_holm():
    cells = pd.DataFrame([[8, 2, 1, 29], [0, 10, 0, 30], [2, 8, 2, 28]], columns=["a", "b", "c", "d"])
    table = cells.assign(family="test", copy=["a", "b", "c"], config="en")
    result = pa.compare.common_gate([table])
    raw = [hypergeom.sf(a-1, a+b+c+d, a+c, a+b) for a,b,c,d in cells.itertuples(index=False, name=None)]
    np.testing.assert_allclose(result.p, raw, rtol=1e-12)
    np.testing.assert_allclose(result.p_holm, multipletests(raw, method="holm")[1])


def test_saved_outputs_are_complete_and_consistent():
    folder = Path(__file__).with_name("results-parent-aware")
    c = pd.read_csv(folder / "census_copies.csv").set_index("copy")
    assert len(c) == 192 and not c.reset_index().duplicated(["family", "copy"]).any()
    fx = c.loc["fxmarty/mmlu-redux-2.0-ok"]
    assert fx.n_fix == fx.carried == 370 and fx.n_fix_rel == fx.carried_rel == 100
    assert fx.retained_ok == 5330 and fx.supported_removed_ok == 0 and fx.recovered_links == 28
    es = c.loc["EvalScope mmlu_redux (task)"]
    assert es.n_fix == 370 and es.historical_n_fix == 373 and es.carried == 100 and es.live_fix == 270
    spanish = c.loc["amias-mx/mmlu-redux-2.0-spanish"]
    assert spanish.carried == 0 and spanish.n_fix == 370 and spanish.inherited_absent_flags == 3
    en_task = c.loc["lm-eval mmlu_redux (task)"]
    assert en_task.carried == 370 and en_task.opportunity_n_fix == 0 and pd.isna(en_task.opportunity_rate_rel)
    gold = c.loc["LumiOpen/opengpt-x_goldenswagx"]
    assert gold.carried == 8517 and gold.opportunity_n_fix == 0 and pd.isna(gold.opportunity_rate_rel)
    assert (c.carried <= c.n_fix + 1e-9).all()
    assert (c.carried_rel <= c.n_fix_rel + 1e-9).all()
    assert c.opportunity_rate_rel.dropna().between(0, 1).all()
    assert not c.coverage_is_adoption.any()
    assert c.loc["sylinrl/TruthfulQA (GitHub, 2025)", "carry_rate"] == 1
    assert c.loc["personal copy 31", "carry_rate"] == 1
    assert np.isclose(c.loc["CohereForAI/Global-MMLU-Lite", "carried_rel"], 93.0324752905398)


def test_all_exported_common_tests_have_independent_holm():
    folder = Path(__file__).with_name("results-parent-aware")
    for name in ("common_tests", "gate_only_tests"):
        t = pd.read_csv(folder / (name + ".csv"))
        valid = t[t.testable]
        raw = [hypergeom.sf(a-1, a+b+c+d, a+c, a+b) for a,b,c,d in valid[["a","b","c","d"]].itertuples(index=False, name=None)]
        np.testing.assert_allclose(valid.p, raw, atol=1e-14)
        np.testing.assert_allclose(valid.p_holm, multipletests(raw, method="holm")[1], atol=1e-13)
    r = pd.read_csv(folder / "removal_tests.csv")
    columns = ["p", "p_MH_difficulty", "p_MH_subject", "p_MH_subjdiff"]
    values = [(i, col) for col in columns for i in r.index if pd.notna(r.at[i,col])]
    adjusted = multipletests([r.at[i,col] for i,col in values], method="holm")[1]
    np.testing.assert_allclose([r.at[i,col+"_holm_joint"] for i,col in values], adjusted, atol=1e-13)
    assert set(r.n_tests_joint_family) == {len(values)}
    assert "amias-mx/mmlu-redux-2.0-spanish" not in set(r["copy"])


def test_summary_keeps_coverage_and_child_opportunity_separate():
    s = json.loads(Path(__file__).with_name("results-parent-aware").joinpath("summary.json").read_text())
    for policy in ["primary", "common", "gate_only"]:
        assert s["policies"][policy]["end_state"]["post_plus_built"] == dict(rows=52, measured=52, carrying=3)
        assert s["policies"][policy]["child_action"]["built"]["carrying"] == 1


@pytest.mark.skipif(not os.environ.get("ERRATA_ARCHIVE"), reason="Requires pinned local archive")
def test_original_arrow_fxmarty_projection_includes_ordered_choices():
    import pyarrow.ipc as ipc
    root = Path(os.environ["ERRATA_ARCHIVE"])
    def read(name):
        rows = []
        for path in sorted((root / "data/raw" / name).glob("*/data-*.arrow")):
            with path.open("rb") as fh:
                for row in ipc.open_stream(fh).read_all().to_pylist():
                    rows.append((path.parent.name, row["question"], tuple(row["choices"]), int(row["answer"])))
        return rows
    parent = read("edinburgh-dawg__mmlu-redux-2.0")
    rx = pd.read_parquet(root / "data/errata/redux2_all.parquet").sort_values(["subject", "redux_idx"])
    assert len(parent) == len(rx) == 5700
    assert parent == [(r.subject, r.question, tuple(r.choices), int(r.answer)) for r in rx.itertuples()]
    child = read("fxmarty__mmlu-redux-2.0-ok")
    keep = rx.error_type.eq("ok").to_numpy()
    assert len(child) == 5330
    assert child == [row for row, retained in zip(parent, keep) if retained]

def test_inherited_filter_requires_same_uids_not_just_counts():
    copies = pd.DataFrame(dict(family="sample", copy=["source", "derived"],
                               config=["a", "b"], parent=["root", "source"],
                               drop_n=2, n_rows=3, n_linked=3))
    items = pd.DataFrame(dict(family="sample", copy=["source"]*2 + ["derived"]*2,
                              config=["a"]*2 + ["b"]*2, fix_type="drop", status="removed",
                              uid=["i", "j", "j", "i"]))
    assert pa.inherited_drops(copies, items).item() == 2
    items.at[3, "uid"] = "k"
    with pytest.raises(ValueError, match="inconsistent"):
        pa.inherited_drops(copies, items)


def test_inherited_edges_never_retested_across_gates():
    folder = Path(__file__).with_name("results-parent-aware")
    for prefix in ("primary", "common", "gate_only"):
        tests = pd.read_csv(folder / (prefix + "_tests.csv"))
        copies = pd.read_csv(folder / (("census" if prefix == "primary" else prefix) + "_copies.csv"))
        child = copies.loc[copies.family.ne("mmlu") & copies.inherited_absent_flags.gt(0)]
        assert len(child) == 7
        assert not set(child["copy"]) & set(tests["copy"])
        assert child.supported_removed_flags.eq(0).all()
        assert (child.n_fix - child.inherited_absent_flags).equals(child.opportunity_n_fix)
        assert copies.loc[copies.opportunity_n_fix_rel.eq(0), "opportunity_carries"].isna().all()
