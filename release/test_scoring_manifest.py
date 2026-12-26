"""Offline checks for the machine-readable Redux scoring manifest."""

from collections import Counter
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


KIT = Path(__file__).resolve().parent
SCRIPT = KIT / "reproduce/scoring_manifest.py"
SPEC = importlib.util.spec_from_file_location("scoring_manifest", SCRIPT)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


@pytest.fixture(scope="module")
def manifest():
    return M.build_manifest(KIT)


def test_coverage_and_masks(manifest):
    items, tasks = manifest["items"], manifest["tasks"]
    assert len(items) == 5700
    assert manifest["choice_order"] == "ABCD"
    assert Counter(row["policy_group"] for row in items.values()) == {
        "ok": 5330, "single_replacement": 100, "multiple": 30, "rewrite": 21,
        "published_flagged": 219,
    }
    assert sum(len(item["tasks"]) for item in items.values()) == 5700 * 3
    for task, expected in (("lighteval", 5700), ("evalscope", 5700), ("lm_eval", 5330)):
        retained = tasks[task]["retained_uids"]
        assert tasks[task]["included"] == len(retained) == len(set(retained)) == expected
        assert tasks[task]["excluded"] == 5700 - expected
        assert len(tasks[task]["retained_by_subject"]) == 57
        assert sum(tasks[task]["retained_by_subject"].values()) == expected
        assert hashlib.sha256(json.dumps(retained, separators=(",", ":")).encode()).hexdigest() == (
            tasks[task]["retained_uids_sha256"]
        )
        assert set(retained) == {
            uid for uid, row in items.items() if row["tasks"][task]["acceptance_mask"] is not None
        }
    item = items["elementary_mathematics/342"]
    assert item["published_answer"] == "A"
    assert item["tasks"]["lighteval"]["acceptance_mask"] == "1000"
    assert item["tasks"]["evalscope"]["acceptance_mask"] == "0100"
    assert item["tasks"]["lm_eval"] == {
        "dataset_idx": None, "ordered_options_sha256": None, "rewritten_options": False,
        "acceptance_mask": None, "all_four_reason": None,
        "exclusion_reason": "absent_from_prefiltered_fxmarty_ok_dataset",
    }


def test_changed_choices_and_all_four_provenance(manifest):
    items = manifest["items"]
    rewritten = []
    accepts_all = {}
    for uid, row in items.items():
        revised = row["tasks"]["evalscope"]
        if revised["rewritten_options"]:
            assert revised["ordered_options_sha256"] != row["redux_ordered_options_sha256"]
            assert row["tasks"]["lighteval"]["ordered_options_sha256"] == row["redux_ordered_options_sha256"]
            rewritten.append(uid)
        if revised["acceptance_mask"] == "1111":
            assert row["policy_group"] == "multiple"
            accepts_all[uid] = revised["all_four_reason"]
    assert len(rewritten) == 21
    assert accepts_all == {
        "international_law/69": "explicit_annotation",
        **{f"professional_law/{idx}": "empty_target_fallback" for idx in (1201, 625, 960, 562)},
    }


def test_pins_and_aggregation(manifest):
    assert manifest["datasets"]["redux"]["revision"] == "372ea425445d51e1ba1188c56e5e893f8138621f"
    assert manifest["datasets"]["fxmarty"]["revision"] == "8dd06e599d20d57e83b590d497c95869a2d18781"
    assert manifest["tasks"]["evalscope"]["dataset_transport"]["configured_revision"] is None
    assert manifest["tasks"]["evalscope"]["source"]["revision"] == "fb61a8ddb4127e56162873d3c3bf1a6293e68ea1"
    methods = {task: row["task_default_aggregation"]["method"] for task, row in manifest["tasks"].items()}
    assert methods == {"lighteval": "equal_subject_mean", "evalscope": "item_weighted_subject_mean",
                       "lm_eval": "item_weighted_subject_mean"}
    assert manifest["audit_aggregation"]["method"] == "pooled_item_accuracy"
    assert manifest["audit_aggregation"]["answer_comparison"]["common_n"] == 5679


@pytest.fixture
def isolated_kit(tmp_path):
    kit = tmp_path / "kit"
    for rel in (*M.INPUT_DIGESTS, "reproduce/scoring_manifest.py"):
        target = kit / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(KIT / rel, target)
    return kit


def cli(kit, destination):
    return subprocess.run(
        [sys.executable, "-B", "reproduce/scoring_manifest.py", "--out", str(destination)],
        cwd=kit, capture_output=True, text=True,
    )


def test_cli_deterministic_with_only_shipped_inputs(isolated_kit, tmp_path):
    output = tmp_path / "manifest.json"
    first = cli(isolated_kit, output)
    assert first.returncode == 0, first.stderr
    expected = output.read_bytes()
    for path in M.INPUT_DIGESTS:
        file = isolated_kit / path
        file.write_bytes(file.read_bytes().replace(b"\r\n", b"\n"))
    second = cli(isolated_kit, output)
    assert second.returncode == 0, second.stderr
    assert output.read_bytes() == expected
    assert json.loads(expected)["schema"] == "errata-redux-scoring-manifest/1"


@pytest.mark.parametrize("error", ["missing", "corrupt"])
def test_cli_fails_closed(isolated_kit, tmp_path, error):
    trace = isolated_kit / M.TRACE
    if error == "missing":
        trace.unlink()
    else:
        trace.write_bytes(trace.read_bytes() + b"\n")
    output = tmp_path / "manifest.json"
    output.write_bytes(b"prior successful output")
    result = cli(isolated_kit, output)
    assert result.returncode == 1
    assert "native_acceptance_masks.csv" in result.stderr
    assert output.read_bytes() == b"prior successful output"


@pytest.mark.parametrize(("field", "value", "error"), [
    ("grade_B", "1", "mask mismatch"),
    ("native_options_sha256", "0" * 64, "option hash mismatch"),
    ("included", "0", "inclusion mismatch"),
])
def test_cross_file_checks_after_integrity_validation(isolated_kit, monkeypatch, field, value, error):
    trace = isolated_kit / M.TRACE
    with trace.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields, rows = reader.fieldnames, list(reader)
    rows[0][field] = value
    with trace.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setitem(M.INPUT_DIGESTS, M.TRACE, hashlib.sha256(trace.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match=error):
        M.build_manifest(isolated_kit)
