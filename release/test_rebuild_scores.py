"""Regeneration tests: ambiguity, likelihood integrity, exclusions and score drift."""
import json
import hashlib
import io
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "reproduce"))
import fetch_predictions as fetch
import rebuild_scores as rebuild

np, pd = fetch.np, fetch.pd


def test_complete_public_roster_and_pins():
    data = json.loads((ROOT / "study/model_sources.json").read_text())
    models = data["models"]
    assert len(models) == len({x["model"] for x in models}) == 76
    included = [x for x in models if x["included"]]
    assert len(included) == 69
    excluded = [x for x in models if not x["included"]]
    assert sum(x["exclusion_reason"] == "no_complete_run" for x in excluded) == 4
    assert sum(x["exclusion_reason"] == "repository_not_found_at_collection" for x in excluded) == 3
    assert {x["model"] for x in included} == set(pd.read_csv(ROOT / "study/runtime_model_scores.csv").model)
    total_size = 0
    for model in included:
        assert len(model["revision"]) == 40
        assert model["items"] == 14042 and model["unlinked_rows"] == 0
        assert len(model["likelihood_sha256"]) == len(model["cached_parquet_sha256"]) == 64
        assert len(model["files"]) == len({f["path"] for f in model["files"]}) == 57
        for file in model["files"]:
            assert file["path"].startswith(model["run"] + "/")
            assert "|5_" in file["path"] and len(file["sha256"]) == 64
            total_size += file["size"]
    assert total_size == 1591531878


def test_likelihood_digest_is_row_order_independent_but_catches_nonwinning_change():
    frame = pd.DataFrame(dict(uid=["b/2", "a/0"], llA=[5., 6.], llB=[2., 3.], llC=[1., 0.], llD=[-1., -2.]))
    assert fetch.likelihood_digest(frame) == fetch.likelihood_digest(frame.iloc[::-1])
    changed = frame.copy()
    changed.loc[0, "llD"] = -0.5
    assert np.array_equal(frame[fetch.LL].to_numpy().argmax(1), changed[fetch.LL].to_numpy().argmax(1))
    assert fetch.likelihood_digest(frame) != fetch.likelihood_digest(changed)
    with pytest.raises(ValueError, match="Duplicate"):
        fetch.likelihood_digest(pd.concat([frame, frame]))


def query(question, choices):
    return question + "\n" + "\n".join(f"{c}. {s}" for c, s in zip("ABCD", choices)) + "\nAnswer:"


def test_duplicate_keys_use_canonical_fifo_and_keep_option_order():
    choices = ["first", "second", "third", "fourth"]
    can = pd.DataFrame(dict(uid=["s/3", "s/1", "s/9"], question=["Q", "Q", "Q"],
                            choices=[choices, choices, choices[::-1]]))
    raw = pd.DataFrame(dict(example=[query(" q ", choices), query("Q", choices[::-1]), query("Q", choices)],
                            predictions=[[4., 3., 2., 1.], [0., 3., 0., 0.], [0., 0., 0., 5.]]))
    rows, duplicates = fetch.link_subject(raw, can)
    assert duplicates == 1
    assert [r["uid"] for r in rows] == ["s/3", "s/9", "s/1"]
    with pytest.raises(ValueError, match="Incomplete"):
        fetch.link_subject(raw.iloc[:2], can)
    with pytest.raises(ValueError, match="no unused"):
        fetch.link_subject(pd.concat([raw, raw.iloc[:1]]), can)


@pytest.mark.parametrize("value", [[1, 2, 3], [1, 2, 3, float("nan")], [1, 2, 3, float("inf")]])
def test_invalid_likelihoods_rejected(value):
    with pytest.raises(ValueError, match="four finite"):
        fetch.likelihoods(value)


def test_offline_cache_integrity(tmp_path):
    file = dict(path="x.parquet", sha256="0" * 64, size=1)
    with pytest.raises(ValueError, match="Offline cache missing"):
        fetch.cached_source("r/s", "a" * 40, file, tmp_path, offline=True)
    (tmp_path / (file["sha256"] + ".parquet")).write_bytes(b"corruption")
    with pytest.raises(ValueError, match="Corrupt"):
        fetch.cached_source("r/s", "a" * 40, file, tmp_path, offline=True)


def test_download_validation_precedes_atomic_replace(tmp_path, monkeypatch):
    payload = b"a valid test source"
    file = dict(path="run:1/details|5.parquet", sha256=hashlib.sha256(payload).hexdigest(), size=len(payload))
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(fetch, "urlopen", lambda *a, **k: io.BytesIO(b"corrupt"))
    with pytest.raises(ValueError, match="length mismatch"):
        fetch.cached_source("r/s", "a" * 40, file, tmp_path)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(fetch, "urlopen", lambda *a, **k: io.BytesIO(payload))
    output = fetch.cached_source("r/s", "a" * 40, file, tmp_path)
    assert output.read_bytes() == payload
    assert list(tmp_path.iterdir()) == [output]


def test_duplicate_audit_exposes_numeric_ambiguity():
    canonical = pd.DataFrame(dict(uid=["x/0", "x/1"], subject=["x", "x"], question=["q", "Q"], choices=[["a", "b", "c", "d"]]*2))
    frame = pd.DataFrame(dict(uid=["x/0", "x/1"], llA=[1., 1.], llB=[2., 2.], llC=[3., 3.], llD=[4., 5.]))
    audit = fetch.duplicate_audit(frame, canonical)
    assert audit == dict(duplicate_keys=1, duplicate_rows=2, duplicate_keys_with_different_likelihoods=1)


def test_rank_reversals_exclude_ties():
    # Model 0 ties model 1 before and moves below it: no strict reversal.
    first = np.array([[1, 0, 0], [0, 1, 0], [1, 1, 0]], dtype=bool)
    second = np.array([[0, 0, 0], [1, 1, 0], [1, 0, 0]], dtype=bool)
    out = rebuild.compare(first, second, np.ones(3, bool), np.ones(3, bool), ["a", "b", "c"])
    assert out["strict_rank_reversals"] == 1
    assert out["reversed_pairs"] == [["b", "c"]]


def test_rebuilt_counts_catch_score_cancelling_changes(tmp_path):
    # One key gain and one key loss cancel in accuracy but remain two flips.
    alignment = pd.DataFrame(dict(uid=["x/0", "x/1", "x/2", "x/3"], policy_group=["ok", "single_replacement", "single_replacement", "multiple"],
        lighteval_mask=["1000"]*4, evalscope_mask=["1000", "0100", "0100", "1100"],
        normalized_input_mismatch=[0]*4, empty_target_fallback=[0]*4))
    predictions = np.array([[0, 1, 0, 1]])
    scores, changes, counts, _ = rebuild.rescore(alignment, predictions, ["model"], ["digest"])
    assert changes.key_gains.item() == changes.key_losses.item() == changes.multi_gains.item() == 1
    assert counts.decision_flips.item() == 3
    for file, frame in [("runtime_model_scores.csv", scores), ("grading_changes.csv", changes), ("native_model_counts.csv", counts)]:
        frame.to_csv(tmp_path / file, index=False)
    rebuild.verify_ledgers(scores, changes, counts, tmp_path)
    corrupted = changes.copy()
    corrupted["key_gains"] = 2
    with pytest.raises(AssertionError):
        rebuild.verify_ledgers(scores, corrupted, counts, tmp_path)


def test_alignment_mismatch_flag_mutation_detected(tmp_path):
    path = ROOT / "study/redux_alignment.csv"
    alignment = rebuild.load_alignment(path)
    assert alignment.normalized_input_mismatch.sum() == 10
    alignment.loc[alignment.normalized_input_mismatch.eq(1), "normalized_input_mismatch"] = 0
    altered = tmp_path / "altered.csv"
    alignment.to_csv(altered, index=False)
    with pytest.raises(ValueError, match="ten mismatches"):
        rebuild.load_alignment(altered)


@pytest.mark.skipif(not os.environ.get("ERRATA_PREDICTIONS"), reason="Set ERRATA_PREDICTIONS to a complete 69-Parquet cache")
def test_all_69_saved_prediction_regeneration():
    sources = json.loads((ROOT / "study/model_sources.json").read_text())
    entries = [e for e in sources["models"] if e["included"]]
    alignment = rebuild.load_alignment(ROOT / "study/redux_alignment.csv")
    arrays, hashes = [], []
    for e in entries:
        path = Path(os.environ["ERRATA_PREDICTIONS"]) / (e["model"].replace("/", "__") + ".parquet")
        arrays.append(rebuild.likelihoods(path, e, alignment.uid.tolist()))
        hashes.append(fetch.digest(path))
    ll = np.stack(arrays)
    names = [e["model"] for e in entries]
    scores, changes, counts, report = rebuild.rescore(alignment, ll.argmax(2), names, hashes)
    sensitivity = rebuild.sensitivity(alignment, ll, names)
    assert sensitivity["tied_maxima"] == 12886
    for rule, swaps, mean in [("first", 8, .766618), ("last", 3, .757176), ("uniform", 4, .761769)]:
        assert sensitivity[rule]["answers"]["strict_rank_reversals"] == swaps
        assert sensitivity[rule]["answers"]["signed_mean_pp"] == pytest.approx(mean, abs=1e-6)
    assert sensitivity["published_on_fallback"]["strict_rank_reversals"] == 6
    assert sensitivity["published_on_fallback"]["signed_mean_pp"] == pytest.approx(.728593, abs=1e-6)
    rebuild.verify_ledgers(scores, changes, counts, ROOT / "study")
    assert report["saved_predictions"]["decision_flips"] == 5680
    assert report["saved_predictions"]["multi_gains"] == 621
    assert report["saved_predictions"]["fallback_gains"] == 149
    assert [report[k][v]["strict_rank_reversals"] for k in ["all", "matched_prompts"] for v in ["filter", "answers"]] == [13, 8, 12, 5]

def test_fractional_ties_and_published_fallback():
    a = pd.DataFrame(dict(policy_group=["ok", "multiple", "rewrite"],
                          lighteval_mask=["1000"] * 3, evalscope_mask=["1000", "1111", "0100"],
                          empty_target_fallback=[0, 1, 0]))
    ll = np.array([[[2, 1, 0, 0], [7, 7, 7, 1], [1, 2, 3, 4]]])
    r = rebuild.sensitivity(a, ll, ["m"])
    assert r["tied_maxima"] == 1
    assert r["first"]["answers"]["signed_mean_pp"] == 0
    assert r["last"]["answers"]["signed_mean_pp"] == 50
    assert r["uniform"]["answers"]["signed_mean_pp"] == pytest.approx(100/3)
    ll[0, 1, 1] += 1
    r = rebuild.sensitivity(a, ll, ["m"])
    assert r["first"]["answers"]["signed_mean_pp"] == 50
    assert r["published_on_fallback"]["signed_mean_pp"] == 0
