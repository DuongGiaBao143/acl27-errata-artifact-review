"""Check the denominator behind the search for two graders with different keys on one snapshot."""
from pathlib import Path
from shutil import copyfile
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import verify_tasks as t


def entry(framework, items, snapshot, family="X"):
    return dict(family=family, framework=framework, competing_items=str(items), snapshot=snapshot)


def test_funnel_needs_both_sides_and_one_snapshot():
    tasks = [entry("a", 5, "s"), entry("b", 5, "s"), entry("b", 5, "other"), entry("c", 0, ""),
             entry("a", 5, "s"), entry("d", 5, "s", family="Y")]
    steps = {name: len(pairs) for name, pairs in t.funnel(tasks).items()}
    # Ten pairs share family X. The two entries from a, and the two from b, are not cross-framework.
    assert steps == dict(within_family=10, cross_framework=8, both_competing=4, same_snapshot=2)


def test_released_screen():
    result = t.verify_tasks(HERE / "study")
    assert result["tasks"] == 45
    assert result["pairs"] == dict(within_family=139, cross_framework=124, both_competing=3, same_snapshot=1)
    assert result["spanish_task"] == dict(items=100, source_flags=11, local_flags=10,
                                         competing_items=5, published_on_flags=11)
    pair = result["opportunity"]
    assert pair["shared_items"] == pair["items_with_different_keys"] == 100
    assert pair["letters"] == dict(only_left=100, only_right=100, both=0, neither=200)
    for column, name in enumerate(result["pairs"], 1):
        assert sum(row[column] for row in result["by_family"].values()) == result["pairs"][name]


def test_changed_screen_is_rejected(tmp_path):
    for name in ("task_screen.csv", "census_terms.csv", "redux_alignment.csv"):
        copyfile(HERE / "study" / name, tmp_path / name)
    path = tmp_path / "task_screen.csv"
    path.write_bytes(path.read_bytes().replace(b"competing", b"compared", 1))
    with pytest.raises(ValueError, match="Unexpected task screen hash"):
        t.verify_tasks(tmp_path)


def test_distinct_mechanisms_share_pairs_but_do_not_pool():
    report = t.verify_tasks(HERE / "study", details=True)["mechanisms"]
    pairs = {(r["left"], r["right"]): r for r in report["pairs"]}
    assert len(pairs) == len(report["pairs"]) == 124
    assert report["same_variant"] == 70
    assert report["inclusion"] == dict(screened=57, same=46, different=2, unresolved=9)
    assert report["in_place"] == dict(screened=14, same=9, unresolved=5)
    assert report["fields"] == dict(screened=3, different=1, different_language=2)
    assert report["tests"] == dict(screened=6, different=6)
    assert pairs["T093", "T095"]["inclusion"] == "same"
    assert pairs["T093", "T095"]["tests"] == "different"
    assert pairs["T093", "T097"]["tests"] == "different"
    assert pairs["T166", "T169"]["inclusion"] == "same"
    assert pairs["T166", "T169"]["fields"] == "different"
    assert pairs["T166", "T171"]["inclusion"] == "different"
    assert pairs["T166", "T172"]["inclusion"] is None
    assert pairs["T166", "T172"]["fields"] == "different_language"
    assert pairs["T186", "T191"]["in_place"] == "unresolved"
