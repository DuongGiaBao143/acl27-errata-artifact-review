"""Explicit opt-in tests for the historical model-vote policy examples."""
import json
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
CODE = next(p for p in (HERE / "code", HERE.parent / "artifact" / "code") if (p / "errata_lint.py").is_file())
STUDY = HERE / "study"
REPRO = HERE / "reproduce"
sys.path.insert(0, str(CODE))
import errata_lint as mmlu_lint  # noqa: E402


def test_legacy_model_votes_are_opt_in():
    path = STUDY / "adjudication_votes.csv"
    if not path.is_file():
        pytest.skip("optional historical model votes are absent")
    votes = pd.read_csv(path)
    assert list(votes.columns) == ["uid", "published", "corrected", "haiku", "codex", "sonnet", "final"]
    assert len(mmlu_lint.joint_uids(str(path))) == 68
    run = subprocess.run([sys.executable, str(REPRO / "verify_study.py"), "--include-model-votes"],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    got = json.loads(run.stdout)
    assert got["adjudication"] == {
        "n_proposed_relabels": 100, "joint_consensus": 68, "upheld_after_tiebreak": 79, "both_rejected": 12,
    }
    assert round(got["full_mmlu"]["arithmetic_ceiling_pp"], 2) == 0.48
    assert round(got["full_mmlu"]["relabel_max_pp"], 2) == 0.36
    assert round(got["full_mmlu"]["clean_max_pp"], 2) == 0.76
    assert got["virology"] == {"n_items": 100, "n_relabel": 22, "n_drop": 28, "n_retained": 72,
                               "relabel_gain_pp": 14.0, "drop_gain_pp": 6.4, "total_gain_pp": 20.4}


@pytest.mark.parametrize("field", ["final", "published"])
def test_legacy_model_votes_reject_tampering(tmp_path, monkeypatch, field):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import verify_model_votes

    path = STUDY / "adjudication_votes.csv"
    if not path.is_file():
        pytest.skip("optional historical model votes are absent")
    votes = pd.read_csv(path, keep_default_na=False)
    if field == "final":
        votes.loc[votes.final.eq("corrected").idxmax(), "final"] = "original"
    else:
        votes.loc[0, "published"] = (votes.loc[0, "published"] + 1) % 4
    votes.to_csv(tmp_path / path.name, index=False)
    with pytest.raises(ValueError, match="Historical model-vote roster or counts disagree"):
        verify_model_votes(tmp_path, {})
