"""The MMMU checks use no network, framework packages or model outputs."""

import csv
from pathlib import Path
import shutil
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
from verify_mmmu import STUDY, verify_mmmu


def test_letter_table():
    result = verify_mmmu()
    assert (result["validation_ids"], result["multiple_choice"]) == (900, 847)
    assert (result["matching_official"], result["matching_bundled"]) == (847, 845)
    assert result["paired_probes_per_condition"] == {"amended": 8, "control": 8}
    assert result["disagreements"] == {
        "amended": {"earlier": 0, "revised": 4, "file_updated": 0},
        "control": {"earlier": 0, "revised": 0, "file_updated": 0},
    }
    keys = result["credited_internvl_sglang"]
    assert list(keys["validation_Design_15"].values()) == ["A/A", "A/B", "B/B"]
    assert list(keys["validation_Art_Theory_4"].values()) == ["B/B", "B/C", "C/C"]
    assert set(keys["validation_Design_1"].values()) == {"C/C"}
    assert set(keys["validation_Art_Theory_1"].values()) == {"B/B"}


@pytest.fixture
def ledger(tmp_path):
    for name in ("mmmu_probes.csv", "mmmu_snapshot.json"):
        shutil.copyfile(STUDY / name, tmp_path / name)
    return tmp_path / "mmmu_probes.csv"


def test_order_and_line_endings(ledger):
    rows = ledger.read_text().splitlines()
    ledger.write_bytes(("\r\n".join(rows[:1] + rows[:0:-1]) + "\r\n").encode())
    assert verify_mmmu(ledger.parent) == verify_mmmu()


@pytest.mark.parametrize(
    "fault", ["duplicate", "missing", "group", "letter", "verdict", "refresh", "schema"]
)
def test_bad_probe(ledger, fault):
    rows = list(csv.reader(ledger.read_text().splitlines()))
    if fault == "duplicate":
        rows[-1] = rows[-2]
    elif fault == "missing":
        rows.pop()
    elif fault == "group":
        rows[1][1] = "control"
    elif fault == "letter":
        rows[1][2] = "E"
    elif fault == "verdict":
        rows[2][5], rows[2][6] = rows[2][6], rows[2][5]
    elif fault == "refresh":
        rows[3][7] = "0"
    else:
        rows[0][5] = "after"
    with ledger.open("w", newline="") as f:
        csv.writer(f).writerows(rows)
    with pytest.raises(ValueError, match="MMMU"):
        verify_mmmu(ledger.parent)


def test_tampered_snapshot(ledger):
    p = ledger.with_name("mmmu_snapshot.json")
    p.write_text(p.read_text().replace("876ce5cb", "876ce5cc"))
    with pytest.raises(ValueError, match="snapshot"):
        verify_mmmu(ledger.parent)
