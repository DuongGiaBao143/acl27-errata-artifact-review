"""Offline checks for the paired translation audit."""
import csv
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import verify_translations as vt


def test_translation_counts():
    result = vt.verify()
    assert result["written_by_number_of_flags"] == {0: 2333, 1: 16, 2: 3, 3: 2}
    assert result["written_flagged"] == result["flagged_reference_matches"] == 21
    assert result["flagged_source_items"] == 15
    assert result["flagged_by_all"] == [
        ("okapi", "es", "virology/130"), ("okapi", "kn", "virology/64")]
    for name, values in (("cli", (12, 58, 0, 1)), ("api", (6, 41, 0, 0)), ("gpt", (10, 56, 12, 1))):
        row = result["table"][name]
        assert (row["written_flags"], row["withheld_flags"],
                row["missed_option"], row["missed_row"]) == values


def test_decision_and_control_rules():
    assert vt.panel("11", "11", "00")
    assert not vt.panel("10", "01", "11")
    assert vt.panel("10", "11", "11")
    assert not vt.panel("11", "01", "10")
    with pytest.raises(ValueError, match="deciding vote"):
        vt.panel("11", "01", "")
    with pytest.raises(ValueError, match="binary"):
        vt.panel("1", "11", "11")


def test_proposal_join():
    with (vt.STUDY / "translation_checks.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    writes = json.loads((vt.STUDY / "third_party_writes.json").read_text(encoding="utf-8"))
    real = next(r for r in rows if r["kind"] == "real")
    with pytest.raises(ValueError, match="repeated pair"):
        vt.summarize(rows + [real], writes)
    with pytest.raises(ValueError, match="Missing real"):
        vt.summarize(rows[:1], writes)
    real["option"] = str((int(real["option"]) + 1) % 4)
    with pytest.raises(ValueError, match="Invalid row"):
        vt.summarize(rows, writes)
