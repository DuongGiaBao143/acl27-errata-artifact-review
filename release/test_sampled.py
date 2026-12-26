"""Exercise the offline sampled-answer comparison and reject corrupted grades."""
import csv
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "reproduce"))
from verify_sampled import verify_sampled


def test_sampled_contrasts():
    result = verify_sampled()
    assert result["total"]["pp"] == pytest.approx(100 * 352 / 39753)
    assert result["first"]["pp"] == pytest.approx(100 * 332 / 39753)
    assert result["single_only"]["net"] == 287
    assert result["recovered_as_misses"]["net"] == 352
    assert result["suffix_as_misses"]["net"] == 351
    assert result["swaps"] == 0
    assert sum(v for k, v in result["routes"].items() if k.endswith("_suffix")) == 99


@pytest.mark.parametrize("error", ["duplicate", "rewrite", "impossible pair", "resolution counts"])
def test_reject_edit(tmp_path, error):
    src = ROOT / "study"
    shutil.copyfile(src / "redux_alignment.csv", tmp_path / "redux_alignment.csv")
    with (src / "sampled_grades.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    if error == "duplicate":
        rows[1] = rows[0].copy()
    elif error == "rewrite":
        next(r for r in rows if r["final"] == "-")["final"] = "00"
    elif error == "impossible pair":
        next(r for r in rows if r["final"] != "-")["final"] = "x"
    else:
        next(r for r in rows if r["stage"] == "followup")["route"] = "explain"
    with (tmp_path / "sampled_grades.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(ValueError, match=error):
        verify_sampled(tmp_path)
