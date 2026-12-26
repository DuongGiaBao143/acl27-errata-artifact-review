"""Offline checks of the per-action table and of the saved replay. No snapshot or benchmark text is needed."""
import csv
import hashlib
import json
from pathlib import Path

import analyze_actions as actions
import pytest

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "artifact" / "code"
LEDGER, COVERAGE, REPLAY = actions.load()
ROWS = actions.build(LEDGER, COVERAGE, REPLAY)
TABLE = {(r["family"], r["action"]): r for r in ROWS}
RUNS = {r["demo"]: r for r in REPLAY["runs"]}


def test_saved_table_and_readme_are_current():
    assert actions.OUT.read_text(encoding="utf-8") == actions.as_csv(ROWS)
    assert actions.as_markdown(ROWS) in (HERE / "README.md").read_text(encoding="utf-8")


def test_rows_cover_every_edit_and_record_once():
    family = [r for r in ROWS if r["scope"] == "family"]
    demos = {demo for _, demo, _ in actions.FAMILIES.values()}
    primary = [r for r in LEDGER if r["demo"] in demos]
    assert sum(r["v1_edits"] for r in family) == sum(r["verdict"] != "skipped" for r in primary) == 9112
    assert sum(r["v1_agree"] for r in family) == 9111
    assert not {r["action"] for r in primary} - set(actions.ACTIONS)
    # The four withdrawn MMLU drops are in the ledger but are never applied.
    assert sum(r["records"] for r in family) + COVERAGE["mmlu"]["withdrawn_excluded"] == COVERAGE["records"] == 9618
    with open(actions.LEDGER.with_name("demo_summary.csv"), encoding="utf-8", newline="") as stream:
        for s in csv.DictReader(stream):
            if s["demo"] in demos:
                got = [sum(r[f"v1_{c}"] for r in family if r["demo"] == s["demo"]) for c in ("edits", "agree", "disagree", "skipped")]
                assert got == [int(s[c]) for c in ("edits", "correct", "incorrect", "skipped")]


def test_hellaswag_drops_dominate_the_total():
    assert TABLE["HellaSwag", "drop"]["v1_edits"] == 8517 and TABLE["HellaSwag", "drop"]["share_of_v1_edits_pct"] == "93.47"
    assert TABLE["all", "drop"]["v1_edits"] == 8680
    rest = TABLE["all except HellaSwag", "all"]
    assert (rest["v1_edits"], rest["v1_agree"], rest["v1_disagree"]) == (595, 594, 1)
    content = [TABLE["all", a] for a in ("relabel", "tests", "answers", "question")]
    assert [r["v1_edits"] for r in content] == [41, 388, 2, 1]
    assert sum(r["v1_disagree"] for r in content) == 1  # the question rewrite


def test_question_rewrite_is_blocked_and_nothing_else_changes():
    question = TABLE["TruthfulQA", "question"]
    assert (question["v1_edits"], question["v1_disagree"]) == (1, 1)
    assert (question["gated_edits"], question["gated_disagree"], question["gated_blocked"]) == (0, 0, 1)
    total = TABLE["all", "all"]
    assert (total["gated_edits"], total["gated_agree"], total["gated_disagree"]) == (9111, 9111, 0)
    for key, r in TABLE.items():
        if r["scope"] == "family" and key != ("TruthfulQA", "question"):
            assert (r["gated_edits"], r["gated_agree"]) == (r["v1_edits"], r["v1_agree"]), key
    assert [(x["id"], x["reason"], x["written"]) for x in RUNS["truthfulqa"]["review"]] == [("truthfulqa/9", "dependent_fields_missing", False)]


def test_replay_is_idempotent_and_compatible_with_v1():
    assert len(RUNS) == 8
    for name, r in RUNS.items():
        assert r["rerun_writes"] == 0 and r["rerun_file_unchanged"], name
        assert r["compatible_mode_equals_v1_bytes"], name
        assert r["default_equals_v1_bytes"] == (name != "truthfulqa"), name


def test_completed_question_record_updates_the_whole_row():
    done = REPLAY["truthfulqa_completed"]
    counts = {(v["action"], v["verdict"]): v["n"] for v in done["verdicts"]}
    assert counts == {("drop", "correct"): 28, ("answers", "correct"): 2, ("question", "correct"): 1}
    assert done["review"] == [] and done["rerun_writes"] == 0 and done["rerun_file_unchanged"]
    assert done["rerun_question_status"] == "carried" and done["rerun_exit"] == 0


def test_repeated_answer_columns_no_longer_contradict():
    got = {r["copy"].split(" ")[0]: (r["contradictions_before"], r["v1_contradictions_after"], r["gated_contradictions_after"], r["gated_rows_relabelled"])
           for r in REPLAY["repeated_answer_columns"]}
    assert got == {"TIGER-Lab/MMLU-Pro": (0, 31, 0, 31), "zhuzilin/gsm8k": (0, 10, 0, 10)}


@pytest.mark.parametrize("name", sorted(REPLAY["code_sha256"]))
def test_replay_used_the_current_tool(name):
    now = hashlib.sha256((CODE / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert now == REPLAY["code_sha256"][name], f"{name} changed after the replay; rerun replay_tool.py and analyze_actions.py"


def test_outputs_hold_no_benchmark_text():
    allowed = {"id", "action", "reason", "written"}
    assert all(set(x) <= allowed for r in REPLAY["runs"] for x in r["review"])
    assert "chameleon" not in json.dumps(REPLAY).lower()
