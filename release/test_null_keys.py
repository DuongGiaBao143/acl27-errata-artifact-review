"""Checks for the random-replacement baseline behind the key contrast."""
from itertools import product
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent/"reproduce"))
import null_keys as n

# Two items, three models. Columns count the models choosing A, B, C, D.
COUNTS = np.array([[1, 2, 0, 0], [0, 0, 1, 2]])
OLD = np.array([0, 2])


@pytest.fixture(scope="module")
def result():
    return n.verify_null()


def test_mean_gain_matches_hand_count():
    # Item 1: A to B gains 2 - 1. Item 2: C to D gains 2 - 1. Three models, 10 items.
    gain = n.mean_gain(COUNTS, OLD, np.array([[1, 3], [0, 2]]), models=3, items=10)
    assert np.allclose(gain, [100 * 2 / 3 / 10, 0.0])


def test_expected_uniform_equals_exhaustive_mean():
    keys = np.array([k for k in product(range(4), repeat=2) if k[0] != OLD[0] and k[1] != OLD[1]])
    assert len(keys) == 9
    every = n.mean_gain(COUNTS, OLD, keys, models=3, items=10)
    assert np.isclose(n.expected_uniform(COUNTS, OLD, models=3, items=10), every.mean())


def test_uniform_draws_never_reuse_the_published_letter():
    old = np.arange(40) % 4
    keys = n.draw_uniform(old, np.random.default_rng(1), 500)
    assert keys.shape == (500, 40) and (keys != old).all()
    for letter in range(4):
        assert set(keys[:, old == letter].ravel()) == set(range(4)) - {letter}


def test_permuted_draws_keep_letters_within_each_published_key():
    old = np.arange(40) % 4
    new = (old + 1 + np.arange(40) % 3) % 4
    keys = n.draw_permuted(old, new, np.random.default_rng(1), 50)
    assert (keys != old).all() and (keys != new).any()
    for letter in range(4):
        group = old == letter
        assert (np.sort(keys[:, group], axis=1) == np.sort(new[group])).all()


def test_ledger_reproduces_the_reported_key_contrast(result):
    result = {r["panel"]: r for r in result["panels"]}
    assert result["original"]["models"] == 69 and result["extension"]["models"] == 100
    assert round(result["original"]["observed_pp"], 4) == 0.6081
    assert round(result["extension"]["observed_pp"], 3) == 0.483
    for row in result.values():
        for null in ("uniform", "permuted", "stratified"):
            assert row[null]["low_pp"] < row[null]["mean_pp"] < row[null]["high_pp"]
            assert row[null]["max_pp"] < row["observed_pp"]


def test_ledger_without_the_two_heaviest_subjects(result):
    result = {r["panel"]: r for r in result["without_two_subjects"]}
    for row in result.values():
        assert row["items"] == 5484 and row["replaced"] == 46
    # The observed values must match the omission analysis of the key contrast.
    assert round(result["original"]["observed_pp"], 3) == 0.247
    assert round(result["extension"]["observed_pp"], 3) == 0.203


def test_stratified_draws_stay_within_subject_and_key():
    old = np.array([0, 0, 0, 0, 1])
    new = np.array([1, 2, 1, 3, 0])
    groups = n.strata(["a", "a", "b", "b", "a"], old)
    keys = n.draw_within(groups, new, np.random.default_rng(1), 200)
    assert {tuple(row) for row in keys} == {(1, 2, 1, 3, 0), (2, 1, 1, 3, 0), (1, 2, 3, 1, 0), (2, 1, 3, 1, 0)}


def test_ledger_reports_how_many_items_can_move(result):
    full = {r["panel"]: r["stratified"] for r in result["panels"]}
    for row in full.values():
        assert (row["groups"], row["movable_groups"], row["movable_items"]) == (44, 15, 69)
    assert round(full["original"]["mean_pp"], 3) == 0.363 and round(full["extension"]["mean_pp"], 3) == 0.297
    rest = {r["panel"]: r for r in result["without_two_subjects"]}
    for row in rest.values():
        assert (row["stratified"]["movable_items"], row["stratified"]["assignments"]) == (15, 192)


def test_exact_contributions_keep_multiplicity_and_denominator():
    counts = np.array([[0, 2, 0, 0], [0, 1, 1, 0], [0, 0, 2, 0], [1, 1, 0, 0]])
    old, new = np.array([0, 0, 0, 1]), np.array([1, 1, 2, 0])
    d = n.subject_excess(counts, old, new, np.array(["x", "x", "x", "y"]), 2, 10)
    # AAB pattern in the proposals has three equiprobable assignments, not six distinct ones.
    keys = np.array([[1, 1, 2, 0], [1, 2, 1, 0], [2, 1, 1, 0]])
    assert d["all"]["expected_pp"] == pytest.approx(n.mean_gain(counts, old, keys, 2, 10).mean())
    assert d["by_subject"]["y"]["excess_pp"] == 0
    assert d["all"]["observed_pp"] == 25


def test_exact_subject_accounting(result):
    for full, rest, share in zip(result["panels"], result["without_two_subjects"], [78.3, 75.5], strict=True):
        dec = full["decomposition"]
        assert dec["fixed"]["keys"] == 31 and dec["fixed"]["excess_pp"] == 0
        assert dec["others"]["movable"] == 15
        assert dec["all"]["observed_pp"] == pytest.approx(full["observed_pp"])
        assert round(100 * dec["two_subjects"]["excess_pp"] / dec["all"]["excess_pp"], 1) == share
        for key in ("expected_pp", "observed_pp", "excess_pp"):
            assert sum(x[key] for x in dec["by_subject"].values()) == pytest.approx(dec["all"][key])
            assert dec["others"][key] * full["items"] == pytest.approx(
                rest["decomposition"]["all"][key] * rest["items"])
        assert rest["stratified"]["mean_pp"] == pytest.approx(rest["decomposition"]["all"]["expected_pp"])
