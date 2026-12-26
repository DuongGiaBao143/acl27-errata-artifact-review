"""Regression checks for target mechanisms and exact model-pair margins."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent/"reproduce"))
import mechanisms as m


def test_paired_replay(tmp_path):
    result = m.verify_mechanisms(export=tmp_path)
    summary = pd.DataFrame(result["contrasts"]).set_index(["panel", "scope", "policy"]).sort_index()
    assert len(summary) == 20
    assert (summary.higher + summary.tied + summary.lower == summary.models).all()
    assert (summary.gains + summary.losses == summary.changed).all()
    assert np.allclose(summary.mean_pp, 100 * summary.net / (summary.models * summary.n))
    for panel, lower, fallback in [("original", 4, 149), ("extension", 14, 263), ("sampled", 0, 19)]:
        g = summary.loc[panel, "full"]
        assert g.loc["keys", "lower"] == lower
        assert g.loc["keys", "net"] + g.loc["multiple", "net"] == g.loc["combined", "net"]
        assert g.loc["combined", "net"] - g.loc["no_fallback", "net"] == fallback
    assert summary.loc[("extension", "omit_virology", "keys"), "lower"] == 16
    assert result["union"] == 13 and result["shared"] == 0
    pairs = pd.read_csv(tmp_path/"pair_margins.csv")
    assert len(pairs) == 65
    assert (pairs.groupby(["left", "right"]).rule.nunique() == 5).all()
    assert np.array_equal(pairs.reversal, pairs.before * pairs.after < 0)


def test_models_losing_under_replacements():
    rows = pd.read_csv(m.STUDY/"mechanisms.csv")
    losing = rows[(rows.scope == "full") & (rows.key_gain < rows.key_loss)]
    for panel, expected in [("original", (4, 0)), ("extension", (12, 2))]:
        group = losing[losing.panel == panel]
        net = group.key_gain - group.key_loss + group.multi_gain
        assert len(group) == sum(expected)
        assert ((net > 0).sum(), (net == 0).sum()) == expected
        assert (group.fallback[net == 0] == 4).all()


def test_change_is_conditional_on_policy():
    # A loses a key, earns a fallback, and gains on an explicit all-four item.
    frame = pd.DataFrame(dict(subject=["virology", "law", "law", "law"],
                              policy_group=["single_replacement", "multiple", "multiple", "rewrite"],
                              empty_target_fallback=[0, 1, 0, 0],
                              evalscope_mask=["0100", "1111", "1111", "1000"]))
    old = np.array([[True, False, False, False]])
    counts = m.decompose(frame, ["A"], old, ~old, "original")
    full, omit = counts.itertuples(index=False)
    assert (full.n, full.key_loss, full.multi_gain, full.fallback) == (3, 1, 2, 1)
    assert (omit.n, omit.key_loss, omit.multi_gain, omit.fallback) == (2, 0, 2, 1)
    assert m.summarize(counts).net.tolist() == [-1, 2, 1, 0, 0, 2, 2, 1]


def test_tied_margin_is_not_a_reversal():
    scores = pd.DataFrame(dict(model=["A", "B"] * 2, rule=["first"] * 2 + ["uniform"] * 2,
                               units=[1, 1, 12, 12], n=[5] * 4,
                               old=[1, 1, 13, 12], revised=[1, 2, 14, 15]))
    assert m.margins(scores).reversal.tolist() == [0, 1]
