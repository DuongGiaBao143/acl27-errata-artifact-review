"""Checks for the committed tables. Offline.

  python -m pytest -q analyses/opportunity-and-matching/test_opportunity_matching.py

The last test also rebuilds the tables derived from private ledgers. It runs only when B04_LEDGERS, PATCH_SNAPSHOT and
PATCH_VECTORS point to those inputs.
"""
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"
STUDY = ROOT / "release/study"
sys.path.insert(0, str(HERE))
import matching  # noqa: E402
import opportunity  # noqa: E402
import tiers  # noqa: E402


def table(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def text(path):
    return path.read_text(encoding="utf-8")  # universal newlines


@pytest.fixture(scope="module")
def post():
    """The 47 Post copies, selected here directly from the public census."""
    c = pd.read_csv(STUDY / "census_copies.csv")
    c = c[c.post_opportunity_group.notna() & c.edge.ne("built on correction")]
    assert len(c) == 47 and c.post_release.all() and c.rule_ok.all() and c.applicable.all()
    return c


@pytest.mark.parametrize("module", [opportunity, matching, tiers], ids=lambda m: m.__name__)
def test_committed_tables_rebuild_exactly(module, monkeypatch):
    def blocked(*a, **k):
        raise AssertionError("network access")
    monkeypatch.setattr(socket, "socket", blocked)
    for name, frame in module.build().items():
        assert frame.to_csv(index=False, lineterminator="\n") == text(RESULTS / f"{name}.csv"), name


def test_post_split_and_partial_uptake(post):
    split = post.groupby("post_opportunity_group").carries.agg(["sum", "size"])
    assert {k: tuple(v) for k, v in split.iterrows()} == {
        "annotation_only": (1, 27), "training_format": (0, 6), "downloadable_release": (0, 14)}
    assert list(post[post.carries]["copy"]) == ["CohereForAI/Global-MMLU-Lite"]
    assert (post.carry_rate == 0).sum() == 42
    low = post[(post.carry_rate > 0) & (post.carry_rate <= .5)].set_index("copy").carry_rate.mul(100).round(3)
    assert low.to_dict() == {"akanepajs/mmlux-research": 3.286, "li-lab/MMLU-ProX": 3.0,
                             "ellamind/mbpp-multilingual": 1.585, "MBZUAI/human_translated_arabic_mmlu": 1.0}


def test_threshold_invariance(post):
    for col, low, high in [("carry_rate", .0329, .93), ("carry_rate_all", .0329, .9278)]:
        assert {int((post[col] > t / 10_000).sum()) for t in range(int(low * 1e4), int(high * 1e4) + 1)} == {1}
        released = post[post.post_opportunity_group == "downloadable_release"]
        assert {int((released[col] > t / 10_000).sum()) for t in range(159, 10_001)} == {0}
    other = opportunity.census()
    assert {int((other.carry_rate > t / 100).sum()) for t in range(21, 94)} == {1}
    assert {int((other.carry_rate_all > t / 100).sum()) for t in range(30, 93)} == {1}


def test_record_specific_dates(post):
    d = table("record_opportunity")
    assert sorted(d["copy"] + d.family) == sorted(post["copy"] + post.family)
    assert d.file_timing.value_counts().to_dict() == {"after": 44, "unknown": 2, "before": 1}
    assert list(d[d.file_timing == "before"]["copy"]) == ["codeparrot/instructhumaneval"]
    t = pd.read_csv(STUDY / "timing.csv")  # the published ledger was built separately
    m = d.merge(t, on=["family", "copy"], validate="one_to_one", suffixes=("", "_t"))
    assert len(m) == len(t) == 14 and m.files.sum() == 97
    assert (m.file_timing == m.timing).all() and (m.specific_release_utc == m.release).all()
    assert m.days_min.equals(m.days_min_t) and m.days_max.equals(m.days_max_t)
    later = m[m.file_timing == "after"]
    assert (len(later), later.days_min.min(), later.days_max.max(), later.carries.sum()) == (12, 10, 691, 0)
    mmlu = d[(d.family == "mmlu") & (d.file_timing != "unknown")]
    assert len(mmlu) == 26 and (mmlu.wrong_key_records_public == 100).all()
    assert mmlu.all_records_public.value_counts().to_dict() == {373: 18, 369: 7, 372: 1}


def test_built_copies():
    d = table("built_copies").set_index("copy")
    cols = ["carry_rate", "carry_rate_all", "carry_rate_common_test", "carry_rate_all_common_test"]
    assert len(d) == 5 and [int((d[c] > .5).sum()) for c in cols] == [2, 3, 1, 2]


def test_release_history_counts():
    h = json.loads(text(HERE / "inputs/release_history.json"))
    r = pd.DataFrame(h["mmlu_records"])
    assert r.records.sum() == 373 and r[r.fix == "relabel"].records.sum() == 100
    assert r[r.first_public > "2024-08-17"].groupby("fix").records.sum().to_dict() == {"drop": 4}


def test_matched_regimes_against_public_summary():
    d = table("matched_regimes").set_index(["panel", "regime", "method"])
    assert set(d.loc["natural"].requests) == {2387} and set(d.loc["subset"].requests) == {682}
    assert set(d.loc["permuted"].requests) == {682}
    got = {k: tuple(d.loc[k, ["correct", "harmful"]]) for k in [
        ("natural", "frozen", "v1"), ("natural", "frozen", "mexma"), ("natural", "frozen", "bge"),
        ("natural", "budget", "v1"), ("natural", "budget", "harrier"), ("permuted", "budget", "v1"),
        ("permuted", "budget", "mexma"), ("permuted", "budget", "mexma_aligned")]}
    assert list(got.values()) == [(2138, 3), (2184, 4), (2200, 6), (2289, 6), (2213, 4), (504, 1), (117, 11), (490, 1)]
    b = table("budget_check")
    assert not b.budget_binds.any() and b.highest_false_link_pct.max() < 1


def test_private_tables_agree_with_public_aggregates():
    keys = ["panel", "regime", "method"]
    public = table("matched_regimes").set_index(keys)
    e = table("error_anatomy").replace({"regime": {"fixed": "frozen"}}).set_index(keys)
    assert len(e) == 45 and set(e.index) <= set(public.index)
    for col in ["requests", "correct", "harmful", "wrong_option"]:
        assert (e[col] == public.loc[e.index, col]).all(), col
    assert (e.wrong_question_cross + e.wrong_question_within == public.loc[e.index, "wrong_question"]).all()
    assert (e.wrong_links_cross + e.wrong_links_within == e.wrong_links).all()
    assert (e.correct_cross == 0).all()
    s = table("subject_blocking")
    mexma = s[(s.method == "mexma") & (s.search == "whole copy")]
    assert (mexma.links_equal_to_ledger == mexma.requests).all()
    for r in mexma.itertuples():
        assert r.correct == public.loc[(r.panel, "budget", "mexma"), "correct"]
    assert (s[s.search == "whole copy"].links_equal_to_ledger / s[s.search == "whole copy"].requests).min() > .99


def test_paired_contrasts_are_consistent():
    p = table("paired_vs_linter")
    public = table("matched_regimes").set_index(["panel", "regime", "method"]).correct
    blocked = table("subject_blocking").query("search == 'subject'").set_index(["panel", "method"]).correct
    for r in p.itertuples():
        assert r.v1_correct == public[r.panel, r.regime, "v1"]
        other = (blocked[r.panel, r.comparator.removesuffix("_subject")] if r.comparator.endswith("_subject")
                 else public[r.panel, r.regime, r.comparator])
        assert r.other_correct == other
        assert r.v1_correct - r.other_correct == r.only_v1 - r.only_other
        assert r.diff_per_100 == pytest.approx(100 * (r.v1_correct - other) / r.requests, abs=1e-4)
        assert r.ci_low <= r.diff_per_100 <= r.ci_high


def test_tiers_and_digests():
    r, w = table("reproducibility_results"), table("reproducibility_withheld")
    assert r.tier.value_counts().to_dict() == {1: 22, 3: 2}
    assert r.basis.str.startswith("recomputed").sum() == 17
    assert r.basis.eq("stored aggregate, read back").sum() == 5
    assert len(w) == 12 and w.in_release_archive.all()
    sys.path.insert(0, str(ROOT / "release/reproduce"))
    from verify_baselines import PINS
    digest = w.set_index("public_aggregate").sha256_lf
    for name, pin in PINS.items():
        assert digest[f"release/study/baseline_{name}.csv"] == pin
    c = pd.read_csv(STUDY / "census_copies.csv")
    masked = c[c["copy"].str.startswith("personal copy ")]
    assert len(masked) == masked["copy"].nunique() == 31 and masked.downloads_30d.max() < 1000


def test_verifier_runs_from_the_command_line():
    run = subprocess.run([sys.executable, "-B", str(ROOT / "release/reproduce/verify_study.py")],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["census"]["post_copies"] == [1, 47]


def test_outputs_keep_masks_and_hold_no_text():
    c = pd.read_csv(STUDY / "census_copies.csv")
    key = ["family", "edge", "created", "downloads_30d", "n_items"]
    names = pd.read_csv(opportunity.HISTORY / "inputs/artifact/results/xfam_table_copies.csv")
    masked = c[c["copy"].str.startswith("personal copy ")].merge(names, on=key, suffixes=("_mask", ""))
    hidden = set(masked["copy"])
    assert len(hidden) == 31 and not any(h.startswith("personal copy") for h in hidden)
    files = [p for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    for p in files:
        low = text(p).lower()
        assert not [h for h in hidden if h.lower() in low], p.name
        assert not re.search(r"[a-z]:[\\/]+(users|project)", low), p.name
    allowed = set(c["copy"]) | {"CohereForAI/Global-MMLU-Lite"}
    for p in RESULTS.glob("*.csv"):
        d = pd.read_csv(p)
        assert not {"uid", "row", "question", "choices", "text", "answer"} & set(d.columns), p.name
        if "copy" in d:
            assert set(d["copy"]) <= allowed, p.name


@pytest.mark.skipif(not all(os.environ.get(k) for k in ("B04_LEDGERS", "PATCH_SNAPSHOT", "PATCH_VECTORS")),
                    reason="private ledgers and vectors not supplied")
def test_private_ledger_tables_rebuild_exactly(tmp_path):
    run = subprocess.run([sys.executable, "-B", str(HERE / "ledger_analysis.py"), "--ledgers", os.environ["B04_LEDGERS"],
                          "--snapshot", os.environ["PATCH_SNAPSHOT"], "--vectors", os.environ["PATCH_VECTORS"],
                          "--out", str(tmp_path)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    for p in tmp_path.iterdir():
        assert text(p) == text(RESULTS / p.name), p.name
    assert len(list(tmp_path.iterdir())) == 4
