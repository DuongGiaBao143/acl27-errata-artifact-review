import csv
import os
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import verify_full_evalscope as full


@pytest.mark.parametrize("model,native,invalid,fixed,single,remaining,omitted", [
    ("bonsai", 4975, 63, (5679, 4897, 4957, 77, 17), (70, 17),
     (4638, 4686, 48), (5484, 4778, 4805, 38, 11)),
    ("qwen", 5025, 228, (5679, 4952, 5010, 71, 13), (64, 13),
     (4689, 4735, 46), (5484, 4835, 4856, 32, 11)),
])
def test_offline_report(model, native, invalid, fixed, single, remaining, omitted):
    row = full.verify_full_evalscope(HERE / "study")[model]
    assert (row["n"], row["native_correct"], row["invalid"]) == (5700, native, invalid)
    for name, expected in [("fixed", fixed), ("omit_virology_college_chemistry", omitted)]:
        stats = row[name]
        assert tuple(stats[key] for key in ("n", "published", "revised", "gain", "loss")) == expected
        assert stats["delta_pp"] == round(100 * (stats["gain"] - stats["loss"]) / stats["n"], 6)
    singles = row["single_items"]
    multiples = row["multiple_items"]
    assert (singles["n"], singles["gain"], singles["loss"]) == (100, *single)
    assert (multiples["n"], multiples["gain"], multiples["loss"]) == (30, 7, 0)
    first = row["first_six_single_only"]
    rest = row["remaining_single_only"]
    assert (first["n"], first["single_replacements"], first["net"]) == (342, 5, 5)
    assert (rest["n"], rest["single_replacements"]) == (5358, 95)
    assert (rest["restored"], rest["native"], rest["net"]) == remaining
    assert first["native"] + rest["native"] == native


def test_rewrite_grades_are_blank():
    study = HERE / "study"
    items = full.alignment(study)
    with (study / full.LEDGER).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == full.FIELDS
        rows = list(reader)
    rewrite_ids = {r["uid"] for r in items.values() if r["policy_group"] == "rewrite"}
    for model in full.ARCHIVES:
        assert {row["uid"] for row in rows if row[f"{model}_published"] == ""} == rewrite_ids


@pytest.mark.parametrize("name", [full.LEDGER, "redux_alignment.csv"])
def test_offline_rejects_tampering(tmp_path, name):
    for source in [full.LEDGER, "redux_alignment.csv"]:
        shutil.copyfile(HERE / "study" / source, tmp_path / source)
    target = tmp_path / name
    data = target.read_bytes()
    tampered = data.replace(b"abstract_algebra/34,", b"abstract_algebra/35,", 1)
    assert tampered != data
    target.write_bytes(tampered)
    with pytest.raises(ValueError, match="SHA-256"):
        full.verify_full_evalscope(tmp_path)


def test_rebuild_rejects_unpinned_archive(tmp_path):
    name, digest = full.ARCHIVES["bonsai"]
    path = tmp_path / name
    path.write_bytes(b"altered")
    with pytest.raises(ValueError, match="SHA-256"):
        full.replay_archive(path, digest, {})


def test_private_rebuild():
    root = os.environ.get("ERRATA_FULL_EVALSCOPE_REBUILD_ROOT")
    if not root:
        pytest.skip("Set ERRATA_FULL_EVALSCOPE_REBUILD_ROOT to the private ZIP directory")
    study = HERE / "study"
    assert full.rebuild(Path(root), full.alignment(study)) == full.csv_bytes(study / full.LEDGER)
