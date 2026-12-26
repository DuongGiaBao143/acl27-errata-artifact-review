"""Robustness checks including exhaustive small examples."""
from itertools import combinations, product
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent/"reproduce"))
import panel
from select_panel import eligible, PREFIX


def test_sampling_rule_is_order_invariant():
    pool = {PREFIX+s: "rev" for s in ["Z__m", "EleutherAI__A", "F__O", "F__P", "a__k"]}
    old = [{"model": "f/o"}, {"model": "EleutherAI/B"}]
    q = eligible(pool, old)
    assert q == eligible(dict(reversed(list(pool.items()))), old)
    assert q[0]["model"] == "EleutherAI/A"
    assert {r["model"] for r in q} == {"Z/m", "EleutherAI/A", "a/k"}


def test_one_per_family_exact_and_no_pseudoreplication():
    x = pd.Series([-3, 0, 10, 4, 1, 2])
    groups = pd.Series(list("aaabbc"))
    result = panel.family_stats(x, groups)
    exhaustive = [np.mean(p) for p in product(*(v for _, v in x.groupby(groups)))]
    assert result["one_per"] == pytest.approx([min(exhaustive), max(exhaustive)])
    assert result["equal"] == pytest.approx(np.mean(exhaustive))
    assert result["omit"]["a"]["mean"] == pytest.approx(7/3)


def test_subject_omission_recomputes_both_denominators():
    sizes = pd.DataFrame({"old": [4, 10], "ok": [2, 9], "common": [3, 10]}, index=["x","y"])
    idx = pd.MultiIndex.from_product([["m"], ["x","y"]], names=["model","subject"])
    counts = pd.DataFrame({"old":[2, 5], "ok":[2, 4], "common":[2, 5],
                           "gains":[1, 0], "losses":[0, 1]}, index=idx)
    result = panel.panel_stats(counts, sizes)
    assert result["filter_pp"]["subjects"]["x"]["mean"] == pytest.approx(100*(4/9-5/10))
    assert result["target_pp"]["subjects"]["y"]["mean"] == pytest.approx(100/3)
    assert result["target_pp"]["full"]["tied"] == 1


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "inflated", "negative"])
def test_invalid_ledger(mutation):
    a = pd.DataFrame([["m","a",1,1,1,1,0]], columns="model subject old ok common gains losses".split())
    sizes = pd.DataFrame(dict(old=[2], ok=[1], common=[2], changed=[1]), index=["a"])
    panel.check_counts(a, ["m"], sizes)
    if mutation == "missing":
        a = a.iloc[:0]
    elif mutation == "duplicate":
        a = pd.concat([a, a])
    else:
        a.loc[0,"gains"] = -1 if mutation == "negative" else 2
    with pytest.raises(ValueError):
        panel.check_counts(a, ["m"], sizes)


def test_adverse_mean_is_exact():
    x = pd.Series([0, 2, -5, 1, -3, 1, 8])
    assert np.mean(x.nsmallest(4)) == min(np.mean(s) for s in combinations(x, 4))


def test_regression():
    out = panel.verify_panel()
    assert out["original"]["filter_pp"]["mean"] == pytest.approx(1.37161908)
    assert out["original"]["target_pp"]["higher"] == 69
    assert sum(out["extension"]["filter_pp"][k] for k in ("higher","lower","tied")) == 100


@pytest.mark.parametrize("mutation", ["order", "duplicate", "subject", "publisher", "network"])
def test_extension_manifest_rejects_drift(tmp_path, mutation):
    for name in ("model_sources.json", "redux_alignment.csv", "weight_audit.json"):
        (tmp_path/name).write_bytes((panel.STUDY/name).read_bytes())
    name = "extension_sources.json"
    data = json.loads((panel.STUDY/name).read_text())
    rows, log = data["models"], data["selection"]
    if mutation == "order":
        log[0], log[1] = log[1], log[0]
    elif mutation == "duplicate":
        rows[1]["likelihood_sha256"] = rows[0]["likelihood_sha256"]
    elif mutation == "subject":
        rows[0]["files"][1] = rows[0]["files"][0]
    elif mutation == "publisher":
        next(x for x in log if x["decision"] == "publisher already included")["decision"] = "included"
    else:
        next(x for x in log if x["decision"] == "no complete five-shot run")["decision"] = "HTTP 429"
    (tmp_path/name).write_text(json.dumps(data))
    with pytest.raises(ValueError):
        panel.manifest(tmp_path)
