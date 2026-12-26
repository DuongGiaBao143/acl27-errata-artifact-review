"""Regressions for the native probe boundary and portable execution evidence."""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("native_probe", HERE / "native_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
STUDY = HERE.parents[1] / "release/study"


@pytest.mark.parametrize("kind,correction,answer,expected,rewrite", [
    ("wrong_groundtruth", 0, 1, "A", False),
    ("wrong_groundtruth", "0", 1, "A", False),
    ("wrong_groundtruth", "B", 0, "B", False),
    ("multiple_correct_answers", "(0, 1)", 0, "AB", False),
    ("multiple_correct_answers", "2 and 3", 0, "CD", False),
    ("multiple_correct_answers", "1 or 2", 1, "BC", False),
    ("multiple_correct_answers", "0 1 2 3", 1, "ABCD", False),
    ("multiple_correct_answers", "A,D", 0, "AD", False),
    ("multiple_correct_answers", None, 2, "C", False),
    ("multiple_correct_answers", "depedns on interpretation", 2, "ABCD", False),
    ("multiple_correct_answers", "depends on interpretation (hearsay)", 2, "ABCD", False),
    ("no_correct_answer", "new option", 0, "A", True),
    ("no_correct_answer", "old option", 0, "A", False),
])
def test_reconstruction_edge_cases(kind, correction, answer, expected, rewrite):
    # Independent source parsing: specifically preserve numeric zero and
    # distinguish empty annotation, singleton annotation and all-four fallback.
    assert probe.reconstruct(dict(error_type=kind, correct_answer=correction, answer=answer,
                                  choices=["old option"] * 4)) == (expected, rewrite)


def test_ordered_options_hash_detects_permutation():
    assert probe.options_sha(["one", "two", "three", "four"]) != probe.options_sha(["two", "one", "three", "four"])


def tiny_case():
    source = dict(subject="test", redux_idx=0, question_sha256="q", ordered_options_sha256="o",
                  published_index=0, error_type="wrong_groundtruth", uid="test/7",
                  evalscope_expected="B", rewrite_expected=False)
    native = dict(subject="test", redux_idx=0, question_sha256="q", ordered_options_sha256="o",
                  published_index=0, error_type="wrong_groundtruth", included=1, rewritten_options=0,
                  grade_A=0, grade_B=1, grade_C=0, grade_D=0)
    return source, native


def test_detects_wrong_b_with_identical_constant_a_score():
    source, native = tiny_case()
    probe.verify_tables({"evalscope": {"rows": [native]}}, [source])
    native["grade_B"] = 0
    native["grade_C"] = 1
    with pytest.raises(AssertionError):
        probe.verify_tables({"evalscope": {"rows": [native]}}, [source])


def test_exclusion_is_never_zero_scoring():
    source, native = tiny_case()
    native.update(included=0, grade_A=None, grade_B=None, grade_C=None, grade_D=None)
    probe.verify_tables({"lm_eval": {"rows": [native]}}, [source])
    native.update(grade_A=0, grade_B=0, grade_C=0, grade_D=0)
    with pytest.raises(AssertionError):
        probe.verify_tables({"lm_eval": {"rows": [native]}}, [source])


def test_release_evidence_is_complete_and_has_no_prompt_text():
    with (STUDY / "native_acceptance_masks.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    summary = json.loads((STUDY / "native_grading_summary.json").read_text())
    assert len(rows) == 5700 * len(summary["grading"])
    assert {"question", "choices", "correct_answer", "response"}.isdisjoint(rows[0])
    for name, counts in summary["grading"].items():
        group = [r for r in rows if r["harness"] == name]
        assert len({r["uid"] for r in group}) == len({(r["subject"], r["redux_idx"]) for r in group}) == 5700
        assert sum(int(r["included"]) for r in group) == counts["included"]
        assert summary["functions"][name]["pinned_source_modules_verified"]
        for row in group:
            if row["included"] == "1":
                assert len(row["actual_mask"]) == 4
                assert row["actual_mask"] == row["expected_mask"] == "".join(row["grade_" + c] for c in "ABCD")
            else:
                assert all(row[k] == "" for k in ["actual_mask", "expected_mask", *["grade_" + c for c in "ABCD"]])
    scope = [r for r in rows if r["harness"] == "evalscope"]
    assert sum(r["actual_mask"].count("1") > 1 for r in scope) == 30
    assert sum(r["actual_mask"] == "1111" for r in scope) == 5
    for uid in summary["fallback_uids"]:
        assert next(r for r in scope if r["uid"] == uid)["actual_mask"] == "1111"


def test_saved_model_count_reconciliation():
    with (STUDY / "native_model_counts.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    summary = json.loads((STUDY / "native_grading_summary.json").read_text())["saved_predictions"]
    assert len(rows) == len({r["model"] for r in rows}) == 69
    for name in ["decision_flips", "key_gains", "key_losses", "multi_gains", "multi_losses", "all_four_gains", "fallback_gains"]:
        assert sum(int(r[name]) for r in rows) == summary[name]
    for row in rows:
        nums = {k: int(v) for k, v in row.items() if k not in ("model", "prediction_sha256")}
        assert nums["decision_flips"] == nums["key_gains"] + nums["key_losses"] + nums["multi_gains"]
        assert nums["native_common_hits"] - nums["old_common_hits"] == nums["key_gains"] - nums["key_losses"] + nums["multi_gains"]
        assert nums["native_ok_hits"] == nums["old_ok_hits"]
        assert 0 <= nums["fallback_gains"] <= nums["all_four_gains"] <= nums["multi_gains"]
