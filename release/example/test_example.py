"""Synthetic end-to-end check of errata-lint (errata_lint_x.py). All data in this folder is invented.

Run from the unpacked release:  python -m pytest example
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
# Release layout: code/ is next to example/. Repository layout: artifact/code/.
CODE = next(p for p in (HERE.parent / "code", HERE.parents[1] / "artifact" / "code") if (p / "errata_lint_x.py").is_file())


def lint(copy, *extra):
    cmd = [sys.executable, str(CODE / "errata_lint_x.py"), "--family", "toy", "--file", str(copy),
           "--records", str(HERE / "records.jsonl"), "--text", "question", "--answer", "answer", "--id", "id",
           "--id-format", "toy/{}", *extra]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_live_key_is_reported_fixed_and_clean(tmp_path):
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    first = lint(HERE / "copy.jsonl", "--json", str(before), "--fix", str(tmp_path / "patched.jsonl"))
    assert first.returncode == 1, first.stdout + first.stderr  # the toy copy still carries the wrong key
    assert "errata-lint[toy]" in first.stdout and "Traceback" not in first.stderr, first.stderr
    assert [r["status"] for r in json.loads(before.read_text(encoding="utf-8"))] == ["live"]
    rows = [json.loads(x) for x in (tmp_path / "patched.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows[0]["answer"].endswith("#### 9")
    assert rows[1]["answer"].endswith("#### 4")  # unrelated row untouched
    second = lint(tmp_path / "patched.jsonl", "--json", str(after))
    assert second.returncode == 0, second.stdout + second.stderr
    assert [r["status"] for r in json.loads(after.read_text(encoding="utf-8"))] == ["carried"]


def toy_rows():
    return [json.loads(x) for x in (HERE / "copy.jsonl").read_text(encoding="utf-8").splitlines()]


def write_copy(path, rows):
    if path.suffix == ".jsonl":
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    elif path.suffix == ".json":
        path.write_text(json.dumps(rows), encoding="utf-8")
    elif path.suffix == ".csv":
        pd.DataFrame(rows).to_csv(path, index=False)
    else:
        pd.DataFrame(rows).to_parquet(path, index=False)


def patch(tmp_path, rows, suffix):
    copy, fixed, report = tmp_path / ("copy" + suffix), tmp_path / "fixed.jsonl", tmp_path / "report.json"
    write_copy(copy, rows)
    run = lint(copy, "--fix", str(fixed), "--json", str(report))
    assert "Traceback" not in run.stderr, run.stderr
    out = [json.loads(x) for x in fixed.read_text(encoding="utf-8").splitlines()]
    return run, out, json.loads(report.read_text(encoding="utf-8"))[0]


@pytest.mark.parametrize("suffix", [".jsonl", ".json", ".csv", ".parquet"])
def test_id_join_after_wording_change_keeps_ids_and_other_values(tmp_path, suffix):
    rows = toy_rows()
    rows[0]["question"] = rows[0]["question"].replace("three tripods", "3 tripods")  # only the id join can find it
    for row, code in zip(rows, ["007", "010"]):
        row["code"] = code  # an unrelated field that looks numeric
    run, out, report = patch(tmp_path, rows, suffix)
    assert run.returncode == 1, run.stdout + run.stderr
    assert (report["status"], report["link"], report["row"]) == ("live", "id+anchor", 0)
    assert [r["id"] for r in out] == ["0001", "0002"]
    assert out == rows
    assert report["action"] == "ABSTAIN" and report["reason"] == "unverified_content"
    assert out[1] == rows[1]  # untouched row


def test_id_join_is_refused_when_the_anchor_disagrees(tmp_path):
    rows = toy_rows()
    rows[0].update(question="A different question.", answer="#### 5")
    run, out, report = patch(tmp_path, rows, ".jsonl")
    assert run.returncode == 0, run.stdout + run.stderr
    assert report["status"] == "absent" and "1 id joins" in run.stdout
    assert out == rows


@pytest.mark.parametrize("suffix", [".jsonl", ".json", ".csv", ".parquet"])
def test_numeric_ids_stay_numeric(tmp_path, suffix):
    rows = toy_rows()
    for number, row in enumerate(rows, 1):
        row["id"] = number
    records = json.loads((HERE / "records.jsonl").read_text(encoding="utf-8"))
    records["item"]["source_id"] = "toy/1"
    rows[0]["question"] = "Reworded item."
    copy, ledger, fixed = tmp_path / ("copy" + suffix), tmp_path / "records.jsonl", tmp_path / "fixed.jsonl"
    write_copy(copy, rows)
    ledger.write_text(json.dumps(records) + "\n", encoding="utf-8")
    run = lint(copy, "--records", str(ledger), "--fix", str(fixed))  # the later --records wins
    assert run.returncode == 1 and "Traceback" not in run.stderr, run.stdout + run.stderr
    out = [json.loads(x) for x in fixed.read_text(encoding="utf-8").splitlines()]
    assert [(type(r["id"]), r["id"]) for r in out] == [(int, 1), (int, 2)]
    assert out == rows  # changed wording, even with a matching numeric anchor


def test_csv_keeps_booleans_and_floats_but_not_id_like_strings(tmp_path):
    rows = toy_rows()
    extra = [dict(enabled=True, weight=0.5, code="007", version="1.10"),
             dict(enabled=False, weight=1.5, code="010", version="2.0")]
    for row, values in zip(rows, extra):
        row.update(values)
    run, out, _ = patch(tmp_path, rows, ".csv")
    assert run.returncode == 1, run.stdout + run.stderr
    assert out[1] == {**rows[1], "version": 2.0}  # a non-id decimal column is numeric, as pandas typed it
    assert out[1]["enabled"] is False and type(out[1]["weight"]) is float
    assert [(r["id"], r["code"]) for r in out] == [("0001", "007"), ("0002", "010")]
    # the same decimal-looking values stay exact strings when they are the id column
    for row, code in zip(rows, ["1.10", "2.0"]):
        row["id"] = code
    _, out, _ = patch(tmp_path, rows, ".csv")
    assert [r["id"] for r in out] == ["1.10", "2.0"]
