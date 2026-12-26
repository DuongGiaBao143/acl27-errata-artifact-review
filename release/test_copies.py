import csv
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import verify_copies as copies

STUDY = HERE / "study"


def row(**values):
    base = dict(known="True", ref_row="3", ref_key="2", position_row="", position_after="",
                harrier_row="3", harrier_after="2", harrier_score="0.58", harrier_stage="embed",
                mexma_row="3", mexma_after="2", mexma_score="0.58", mexma_stage="embed")
    return base | values


def test_veto_blocks_only_a_conflicting_proposal():
    rule = "harrier_mexma_veto_055"
    assert copies.write(row(), rule) == (3, 2)
    assert copies.write(row(mexma_row="4"), rule) is None
    assert copies.write(row(mexma_after="1"), rule) is None
    assert copies.write(row(mexma_score="0.54", mexma_row="4"), rule) == (3, 2)
    assert copies.write(row(harrier_score="0.54"), rule) is None


@pytest.mark.parametrize("cutoff,tag", [(0.55, "055"), (0.62, "062")])
def test_same_cutoff_applies_to_both_encoders(cutoff, tag):
    conflict = row(harrier_score=str(cutoff), mexma_score=str(cutoff), mexma_after="1")
    assert copies.write(conflict, f"v1_harrier_{tag}") == (3, 2)
    assert copies.write(conflict, f"v1_mexma_{tag}") == (3, 1)
    assert copies.write(conflict, f"harrier_mexma_veto_{tag}") is None
    below = str(cutoff - 0.01)
    assert copies.write(dict(conflict, mexma_score=below), f"harrier_mexma_veto_{tag}") == (3, 2)
    assert copies.write(dict(conflict, harrier_score=below), f"harrier_mexma_veto_{tag}") is None


def test_exact_stage_ignores_the_threshold_and_absent_rows_are_scored():
    assert copies.write(row(harrier_stage="exact", harrier_score="0.1"), "v1_harrier_062") == (3, 2)
    absent = row(ref_row="")
    assert copies.outcome(absent, None) == "absent_ok"
    assert copies.outcome(absent, (3, 2)) == "wrong_question"
    assert copies.outcome(row(known="False"), (3, 2)) == "unresolved"


def test_shipped_decisions_reproduce_the_reported_counts():
    result = copies.verify(STUDY)
    assert result["selected_on_development"] == "veto@0.55"
    assert result["with_item_ids"]["harrier_mexma_veto_055"]["correct"] == 3181
    assert result["judged_without_ids"]["harrier_mexma_veto_055"]["match"] == 561
    assert set(result["judged_without_ids"]) == {"v1_mexma_062", "harrier_mexma_veto_055"}
    assert all(sum(arm.values()) == 4700 for arm in result["with_item_ids"].values())
    assert result["post_hoc_with_item_ids"] == {
        "add_veto_062": {"added": {}, "withheld": {"correct": 3, "wrong_option": 6}},
        "add_veto_055": {"added": {}, "withheld": {"correct": 4, "wrong_question": 1, "wrong_option": 7}},
        "lower_veto_threshold": {
            "added": {"correct": 65, "wrong_option": 2},
            "withheld": {"correct": 1, "wrong_option": 1},
        },
    }


def test_a_changed_decision_is_rejected(tmp_path):
    for name in ("third_party_links.csv", "third_party_judged.csv", "veto_development.csv"):
        shutil.copy(STUDY / name, tmp_path / name)
    path = tmp_path / "third_party_links.csv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    path.write_text("".join(lines[:-1]), encoding="utf-8")
    with pytest.raises(ValueError):
        copies.verify(tmp_path)


def test_duplicate_source_id_with_unchanged_copy_size_is_rejected(tmp_path):
    name = "third_party_links.csv"
    rows = copies.read(STUDY / name)
    first = rows[0]
    other = next(r for r in rows[1:] if (r["suite"], r["language"]) == (first["suite"], first["language"]))
    other["uid"] = first["uid"]
    with (tmp_path / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=first.keys())
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError, match="distinct source IDs"):
        copies.verify(tmp_path)


def test_cli_veto_matches_independent_replay_on_all_frozen_proposals():
    code = HERE / "code" if (HERE / "code").is_dir() else HERE.parent / "artifact" / "code"
    sys.path.insert(0, str(code))
    try:
        import errata_veto
    finally:
        sys.path.pop(0)
    rows = copies.read(STUDY / "third_party_links.csv")
    assert len({(r["suite"], r["language"], r["uid"]) for r in rows}) == len(rows) == 5300
    assert errata_veto.DEFAULT_TAU == 0.55
    for r in rows:
        tags = ("055", "062") if r["suite"] in copies.EXACT else ("055",)
        for tag in tags:
            writer = copies.write(r, f"v1_harrier_{tag}")
            other = copies.write(r, f"v1_mexma_{tag}")
            result, _ = errata_veto.decide(writer, other)
            assert result == copies.write(r, f"harrier_mexma_veto_{tag}")
