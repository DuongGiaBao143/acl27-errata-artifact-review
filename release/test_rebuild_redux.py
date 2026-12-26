"""Public Redux identity/policy tests; no network or private inputs required."""
import copy
import csv
import importlib.util
import json
from pathlib import Path
import sys

import pyarrow as pa
import pyarrow.ipc as ipc
import pytest

ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("rebuild_redux", ROOT / "reproduce/rebuild_redux.py")
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)

MISMATCHES = {
    "global_facts/64": ("published_flagged", 1, 0),
    "global_facts/79": ("ok", 1, 0),
    "global_facts/51": ("ok", 1, 0),
    "global_facts/22": ("ok", 1, 0),
    "high_school_microeconomics/237": ("ok", 1, 0),
    "high_school_statistics/89": ("ok", 1, 0),
    "moral_scenarios/285": ("ok", 1, 0),
    "professional_law/299": ("ok", 1, 1),
    "professional_law/364": ("ok", 0, 1),
    "public_relations/99": ("ok", 1, 0),
}


def record(**kwargs):
    return dict(question="question", choices=["a", "b", "c", "d"], answer=1,
                error_type="ok", correct_answer=None, **kwargs)


def canonical(index, **overrides):
    return {**record(), "subject": "s", "canonical_idx": index, "uid": f"s/{index}", **overrides}


def test_question_hash_is_not_an_identity():
    first = canonical(0)
    second = canonical(1, choices=["b", "a", "c", "d"])
    linked = R.link_records([first, second], {"s": [dict(second), dict(first)]})
    assert [x["canonical"]["uid"] for x in linked] == ["s/1", "s/0"]
    assert R.identity(first) != R.identity(second)
    assert R.json_sha(first["choices"]) != R.json_sha(second["choices"])


def test_identical_records_keep_multiplicities():
    linked = R.link_records([canonical(0), canonical(1)], {"s": [record(), record()]})
    assert [x["canonical"]["uid"] for x in linked] == ["s/0", "s/1"]
    with pytest.raises(ValueError, match="one-to-one"):
        R.link_records([canonical(0)], {"s": [record(), record()]})


def test_normalization_is_case_sensitive_and_preserves_order():
    assert R.norm("Ａ\n B") == "A B"
    assert R.norm("A") != R.norm("a")
    assert R.input_parts(record()) != R.input_parts({**record(), "choices": ["b", "a", "c", "d"]})


def test_loader_cast_of_numeric_zero_is_required(tmp_path):
    table = pa.table({"correct_answer": [0.0, 2.0, None]})
    path = tmp_path / "mixed.arrow"
    with path.open("wb") as stream:
        with ipc.new_stream(stream, table.schema) as writer:
            writer.write_table(table)
    assert R.arrow_records(path, cast_correction=True) == [
        {"correct_answer": "0"}, {"correct_answer": "2"}, {"correct_answer": None}]
    raw = R.arrow_records(path)
    assert raw[0]["correct_answer"] == 0.0
    with pytest.raises(ValueError, match="string cast"):
        R.scope_policy({**record(), "error_type": "wrong_groundtruth", "correct_answer": 0.0})
    fixed = {**record(), "error_type": "wrong_groundtruth", "correct_answer": "0"}
    assert R.scope_policy(fixed)[0] == "1000"


@pytest.mark.parametrize("annotation,expected", [("0 1 3", "1101"), ("(1, 3)", "0101"),
                                                  ("B,D", "0101"), ("1 and 2", "0110"),
                                                  ("Depends on the interpretation", "1111")])
def test_multiple_target_replay(annotation, expected):
    row = {**record(), "error_type": "multiple_correct_answers", "correct_answer": annotation}
    result = R.scope_policy(row)
    assert result[0] == expected
    assert result[3] == ("interpretation" in annotation)


def test_rewrite_changes_only_selected_slot():
    row = {**record(), "error_type": "no_correct_answer", "correct_answer": "replacement"}
    result = R.scope_policy(row)
    assert result == ("0100", ["a", "replacement", "c", "d"], True, False)
    assert row["choices"] == ["a", "b", "c", "d"]  # Replay must not mutate raw inputs.


def test_cache_bytes_verified_even_offline(tmp_path):
    path = tmp_path / "data.arrow"
    path.write_bytes(b"source")
    entry = dict(sha256=R.sha(b"source"), url="https://example.invalid/unused")
    assert R.verified_file(entry, path, offline=True) == path
    path.write_bytes(b"corruption")
    with pytest.raises(ValueError, match="SHA256 mismatch"):
        R.verified_file(entry, path, offline=True)
    with pytest.raises(ValueError, match="Missing pinned"):
        R.verified_file(entry, tmp_path / "absent", offline=True)


def test_atomic_replacement_failure_preserves_valid_file(tmp_path, monkeypatch):
    path = tmp_path / "valid.csv"
    path.write_bytes(b"previous valid file")

    def fail_replace(*args):
        raise PermissionError("simulated interruption")

    monkeypatch.setattr(R.os, "replace", fail_replace)
    with pytest.raises(PermissionError):
        R.atomic_write(path, b"new bytes")
    assert path.read_bytes() == b"previous valid file"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["valid.csv"]


def test_reference_is_checked_before_same_path_output(tmp_path, monkeypatch):
    sources = tmp_path / "sources.json"
    sources.write_text("{}", encoding="utf-8")
    reference = tmp_path / "redux_alignment.csv"
    reference.write_bytes(b"reference which must survive a failed comparison")
    monkeypatch.setattr(R, "materialize", lambda *args: {})
    monkeypatch.setattr(R, "read_inputs", lambda *args: ([], {}, {}))
    monkeypatch.setattr(R, "reconstruct", lambda *args: [{"uid": "s/0"}])
    monkeypatch.setattr(R, "summarize", lambda *args: {})
    monkeypatch.setattr(R, "compare_native", lambda *args: 0)
    monkeypatch.setattr(sys, "argv", ["rebuild_redux.py", "--sources", str(sources),
                                     "--cache-dir", str(tmp_path), "--out", str(reference),
                                     "--check-study", str(tmp_path)])
    with pytest.raises(ValueError, match="Released alignment CSV differs"):
        R.main()
    assert reference.read_bytes() == b"reference which must survive a failed comparison"
    monkeypatch.setattr(sys, "argv", ["rebuild_redux.py", "--sources", str(sources),
                                     "--cache-dir", str(tmp_path), "--out", str(tmp_path / "native_acceptance_masks.csv"),
                                     "--check-study", str(tmp_path)])
    with pytest.raises(ValueError, match="replace a source/reference"):
        R.main()


def alignment_rows():
    with (ROOT / "study/redux_alignment.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_complete_released_identity_bridge_and_all_ten_mismatches():
    rows = alignment_rows()
    assert len(rows) == len({r["uid"] for r in rows}) == len({(r["subject"], r["redux_idx"]) for r in rows}) == 5700
    found = {r["uid"]: (r["policy_group"], int(r["question_mismatch"]), int(r["ordered_options_mismatch"]))
             for r in rows if r["normalized_input_mismatch"] == "1"}
    assert found == MISMATCHES
    assert sum(r["policy_group"] == "ok" and r["normalized_input_mismatch"] == "1" for r in rows) == 9
    assert sum(r["policy_group"] == "published_flagged" and r["normalized_input_mismatch"] == "1" for r in rows) == 1
    for row in rows:
        assert row["normalized_input_mismatch"] == str(int(row["canonical_normalized_input_sha256"] != row["redux_normalized_input_sha256"]))
        assert int(row["normalized_input_mismatch"]) == int(bool(int(row["question_mismatch"]) or int(row["ordered_options_mismatch"])))
        if row["lm_eval_included"] == "0":
            assert row["lm_eval_mask"] == row["fxmarty_idx"] == row["fxmarty_question_sha256"] == row["fxmarty_ordered_options_sha256"] == ""
        else:
            assert row["fxmarty_question_sha256"] == row["question_sha256"]
            assert row["fxmarty_ordered_options_sha256"] == row["ordered_options_sha256"]
            assert row["lm_eval_mask"] == row["lighteval_mask"]
    assert {r["uid"] for r in rows if r["empty_target_fallback"] == "1"} == {
        "professional_law/1201", "professional_law/625", "professional_law/960", "professional_law/562"}


def test_all_native_rows_and_ordered_rewritten_choices():
    rows = alignment_rows()
    path = ROOT / "study/native_acceptance_masks.csv"
    assert R.compare_native(rows, path) == 17100
    converted = [{**r, **{c: int(r[c]) for c in ["rewritten_options"]}} for r in rows]
    # B->C can be invisible to a constant-A check, but must fail the full mask.
    corrupted = copy.deepcopy(converted)
    selected = next(r for r in corrupted if r["evalscope_mask"] == "0100")
    selected["evalscope_mask"] = "0010"
    with pytest.raises(ValueError, match="Native actual_mask mismatch"):
        R.compare_native(corrupted, path)
    corrupted = copy.deepcopy(converted)
    selected = next(r for r in corrupted if r["rewritten_options"] == 1)
    selected["evalscope_options_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Native native_options_sha256 mismatch"):
        R.compare_native(corrupted, path)


def test_public_source_manifest_is_exactly_pinned():
    sources = json.loads((ROOT / "reproduce/redux_sources.json").read_text(encoding="utf-8"))
    assert len(sources["datasets"]) == len(sources["harness_sources"]) == 3
    assert sum(len(x["files"]) for x in sources["datasets"]) == 117
    for dataset in sources["datasets"]:
        assert len(dataset["revision"]) == 40
        assert len({f["path"] for f in dataset["files"]}) == len(dataset["files"])
        assert all(len(f["sha256"]) == 64 and f["size"] > 0 for f in dataset["files"])
    for source in sources["harness_sources"]:
        assert source["revision"] in source["url"] and len(source["sha256"]) == 64
