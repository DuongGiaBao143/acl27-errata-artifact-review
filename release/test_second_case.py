"""Check the documented comparison units and the boundary between observations and gaps."""
import csv
import json
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).resolve().parent / "study"


def test_pairs_and_evidence():
    with (STUDY / "second_case_pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({row["id"] for row in rows}) == len(rows) == 9
    assert len({(r["benchmark"], frozenset([r["task_a"], r["task_b"]])) for r in rows}) == len(rows)
    assert Counter((r["scope"], r["status"]) for r in rows) == {
        ("search", "target_match"): 2, ("search", "other_repo"): 1,
        ("search", "revision"): 1, ("search", "unverified"): 2,
        ("supplement", "score_match"): 2, ("supplement", "dropped"): 1,
    }
    for r in rows:
        assert r["evidence"] and r["task_a"] and r["task_b"] and r["task_a"] != r["task_b"]
        assert r["source_a"].startswith("https://")
        if r["status"] == "unverified":
            assert not r["source_b"] and r["snapshot"] == "unconfirmed"
        else:
            assert r["source_b"].startswith("https://") and r["snapshot"]
        if r["status"] == "score_match":
            assert r["method"] == "scorers"
    assert {r["id"] for r in rows if r["status"] == "score_match"} == {"hle_original", "pro"}
    assert {r["id"] for r in rows if r["status"] == "target_match"} == {"hle_loaders", "tqa_mc1"}


def test_hle_comparisons_are_distinct():
    loaders = json.loads((STUDY / "hle_loader.json").read_text(encoding="utf-8"))
    assert loaders["inspect_default"] == 668
    assert loaders["inspect_filter_off"] == loaders["gbench_no_limit_no_shard"] == 2500
    scores = json.loads((STUDY / "hle_graders.json").read_text(encoding="utf-8"))
    shared = scores["shared_letters"]
    assert scores["configs"] * scores["replaced_items"] == 3738
    assert shared["original_key_task_disagreements"] == 0
    assert shared["evalchemy_only"] + shared["alphadiana_only"] == 2460
