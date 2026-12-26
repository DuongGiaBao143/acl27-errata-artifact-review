"""Checks shared by the checkout and the unpacked anonymous release."""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import gsm8k as gsm  # noqa: E402


def test_two_checkpoints_and_two_extraction_rules():
    scores = gsm.verify_gsm8k(HERE / "study")
    assert len(scores) == 4
    for rule, gap in [("strict-match", [5, 2, 0]), ("flexible-extract", [-9] * 3)]:
        a, b = [scores[step + "/" + rule] for step in ("120", "135")]
        assert [a[k] - b[k] for k in ("original_hits", "kept_hits", "revised_hits")] == gap
        assert a["original_n"] == b["original_n"] == 1319
        assert a["kept_n"] == b["kept_n"] == 1209


def test_extract():
    raw = "#### 42 and 7"
    strict = {"regex_pattern": r"#### (\d+)"}
    assert gsm.extract(raw, strict) == "42"
    assert gsm.extract("42", strict) == "[invalid]"
    assert gsm.extract(raw, {"regex_pattern": r"(\d+)|(-\d+)", "group_select": -1}) == "7"


@pytest.mark.parametrize("error", ["duplicate", "missing", "mask", "grades"])
def test_reject_broken_ledger(error):
    rows = gsm.read_ledger(HERE / "study")
    if error == "duplicate":
        rows.append(rows[0])
    elif error == "missing":
        rows.pop()
    elif error == "mask":
        next(r for r in rows if r[3] == "unchanged")[3] = "revised"
    else:
        # Two flips on unchanged keys preserve the score but violate the intervention.
        for grade in ("0", "1"):
            row = next(r for r in rows if r[3] == "unchanged" and r[4] == grade)
            row[5] = str(1 - int(grade))
    with pytest.raises(AssertionError):
        gsm.summarize(rows)


def test_pinned_inputs():
    sources = json.loads((HERE / "reproduce/gsm8k_sources.json").read_bytes())
    assert len(sources) == 12
    for src in sources.values():
        assert src["url"].startswith("https://") and len(src["sha256"]) == 64
    for name in ("metrics.py", "extraction.py", "gsm8k.yaml"):
        assert sources["official_" + name]["sha256"] == sources["snapshot_" + name]["sha256"]
