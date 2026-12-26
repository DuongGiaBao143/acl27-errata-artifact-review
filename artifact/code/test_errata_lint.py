"""Offline CLI fixtures. Each assertion checks the written copy against an explicit expectation."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import errata_lint as mmlu
import errata_lint_x as families


# The first two questions deliberately share a stem. The third also serves as
# a numeric-answer item in the v3 lifecycle tests.
ITEMS = [
    ("even-a", "Which number is even?", ["one", "two", "three", "five"], 0),
    ("even-b", "Which number is even?", ["six", "seven", "nine", "eleven"], 0),
    ("sum", "What is six plus seven?", ["12", "13", "14", "15"], 0),
    ("colour", "Which colour is listed first in the rainbow?", ["red", "blue", "green", "yellow"], 0),
]


def write_rows(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


@pytest.fixture
def copy_rows(tmp_path, monkeypatch):
    canonical = [
        dict(uid=uid, subject="fixture", question=q, choices=choices, answer=key)
        for uid, q, choices, key in ITEMS
    ]
    items = tmp_path / "data" / "items"
    items.mkdir(parents=True)
    pd.DataFrame(canonical).to_parquet(items / "canonical.parquet", index=False)
    monkeypatch.setattr(mmlu, "ROOT", str(tmp_path))
    return [
        dict(tag=row["uid"], question=row["question"], choices=row["choices"], answer="A")
        for row in canonical
    ]


def run_cli(tmp_path, monkeypatch, cli, rows, records, flags, exit_code):
    source, ledger = tmp_path / "input.jsonl", tmp_path / "records.jsonl"
    fixed, report = tmp_path / "fixed.jsonl", tmp_path / "audit.json"
    write_rows(source, rows)
    write_rows(ledger, records)
    # A second invocation must produce both files itself.
    fixed.unlink(missing_ok=True)
    report.unlink(missing_ok=True)
    monkeypatch.setattr(sys, "argv", [cli.__file__, "--file", str(source), "--records", str(ledger),
                                      "--fix", str(fixed), "--json", str(report), *flags])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == exit_code
    return ([json.loads(line) for line in fixed.read_text(encoding="utf-8").splitlines()],
            json.loads(report.read_text(encoding="utf-8")))


def run_mmlu(tmp_path, monkeypatch, rows, uid, exit_code=1):
    _, question, choices, _ = next(item for item in ITEMS if item[0] == uid)
    record = dict(source_id=uid, content_hash=mmlu.LN.norm_key(question, choices),
                  error_type="wrong_key", fix="relabel", key=1)
    return run_cli(tmp_path, monkeypatch, mmlu, rows, [record], ["--fix-mode", "relabel"], exit_code)


@pytest.mark.parametrize("split_choices", [False, True])
def test_mmlu_custom_columns_keep_original_field_names(tmp_path, monkeypatch, copy_rows, split_choices):
    item = ITEMS[2]
    _, question, choices, _ = item
    row = dict(prompt=question, ans="A", index_key=0, unrelated="keep")
    flags = ["--question-column", "prompt", "--answer-column", "ans", "--answer-column", "index_key"]
    if split_choices:
        option_columns = ["first", "second", "third", "fourth"]
        row.update(zip(option_columns, choices, strict=True))
        flags += ["--option-columns", *option_columns]
    else:
        row["alternatives"] = choices
        flags += ["--choices-column", "alternatives"]
    fixed, (report,) = run_cli(tmp_path, monkeypatch, mmlu, [row], [mmlu_record(item, 1)], flags, 1)
    assert fixed == [{**row, "ans": "B", "index_key": 1}]
    assert report["written"]


def test_mmlu_format_check_needs_no_ledger_or_matcher(tmp_path, monkeypatch, capsys):
    source = tmp_path / "custom.jsonl"
    write_rows(source, [
        dict(question="Example?", choices=["yes", "no"], answers="A"),
        dict(question="A row with an incomplete translation?", choices=["", "no"], answers="A"),
    ])
    monkeypatch.setattr(mmlu.LN, "link", lambda *a, **k: pytest.fail("format check invoked retrieval"))
    monkeypatch.setattr(sys, "argv", [mmlu.__file__, "--file", str(source), "--check-format",
                                      "--translated", "--answer-column", "answers"])
    mmlu.main()
    mapping = json.loads(capsys.readouterr().out)
    assert mapping["primary_answer"] == "answers" and mapping["rows"] == 2
    assert mapping["row_issues"] == {"expected 2 to 10 nonempty text choices": 1}


@pytest.mark.parametrize("name,value,message", [
    ("ans", "A", "--answer-column"),
    ("answer", ["A", "B"], "answer letter"),
    ("answer", 3, "in range"),
])
def test_mmlu_format_check_reports_unsupported_keys(tmp_path, monkeypatch, capsys, name, value, message):
    source = tmp_path / "custom.jsonl"
    write_rows(source, [dict(question="Example?", choices=["yes", "no"], **{name: value})])
    monkeypatch.setattr(sys, "argv", [mmlu.__file__, "--file", str(source), "--check-format"])
    with pytest.raises(SystemExit) as error:
        mmlu.main()
    assert error.value.code == 2
    assert message in capsys.readouterr().err


def test_mmlu_write_needs_explicit_mapping_for_shadow_answer(tmp_path, monkeypatch, capsys):
    source, fixed = tmp_path / "input.jsonl", tmp_path / "fixed.jsonl"
    write_rows(source, [dict(question="Example?", choices=["yes", "no"], answer="A", ans="A")])
    monkeypatch.setattr(sys, "argv", [mmlu.__file__, "--file", str(source), "--fix", str(fixed)])
    with pytest.raises(SystemExit) as error:
        mmlu.main()
    assert error.value.code == 2
    assert "unmapped answer-like columns" in capsys.readouterr().err
    assert not fixed.exists()


def test_reordered_rows(tmp_path, monkeypatch, copy_rows):
    rows = list(reversed(copy_rows))
    fixed, _ = run_mmlu(tmp_path, monkeypatch, rows, "sum")
    assert fixed == [rows[0], dict(rows[1], answer="B"), rows[2], rows[3]]


def test_permuted_options(tmp_path, monkeypatch, copy_rows):
    copy_rows[0].update(choices=["three", "five", "one", "two"], answer="C")
    fixed, _ = run_mmlu(tmp_path, monkeypatch, copy_rows, "even-a")
    assert fixed == [dict(copy_rows[0], answer="D"), *copy_rows[1:]]


def test_duplicate_stems(tmp_path, monkeypatch, copy_rows):
    rows = [copy_rows[1], copy_rows[0], *copy_rows[2:]]
    fixed, audit = run_mmlu(tmp_path, monkeypatch, rows, "even-a")
    assert fixed == [rows[0], dict(rows[1], answer="B"), *rows[2:]]
    assert audit[0]["row"] == 1


def test_missing_corrected_option(tmp_path, monkeypatch, copy_rows, capsys):
    copy_rows[0]["choices"] = ["one", "three", "five"]
    fixed, audit = run_mmlu(tmp_path, monkeypatch, copy_rows, "even-a")
    assert fixed == copy_rows
    assert audit[0]["row"] == 0 and audit[0]["status"] == "UNFORWARDED"
    assert "1 unpatchable" in capsys.readouterr().out


@pytest.mark.parametrize("fix", ["relabel", "drop"])
def test_embedding_patch_policy(tmp_path, monkeypatch, copy_rows, fix):
    # Only the encoder is stubbed. One unmatched row reaches embedding retrieval.
    uid, question, choices, _ = ITEMS[2]
    copy_rows[2]["question"] = "Combien font six et sept ?"
    monkeypatch.setattr(mmlu.LN, "embed", lambda texts, *args: np.ones((len(texts), 1)))
    record = dict(source_id=uid, content_hash=mmlu.LN.norm_key(question, choices),
                  error_type="wrong_key" if fix == "relabel" else "no_correct_answer",
                  fix=fix, key=1 if fix == "relabel" else None)
    exact_uid, stem, options, _ = ITEMS[0]
    exact = dict(source_id=exact_uid, content_hash=mmlu.LN.norm_key(stem, options),
                 error_type="wrong_key", fix="relabel", key=1)
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, copy_rows, [record, exact], ["--embed"], 1)
    findings = {r["uid"]: (r["row"], r["link"], r["status"]) for r in audit}
    assert findings == {uid: (2, "embed", "UNFORWARDED"), exact_uid: (0, "exact", "UNFORWARDED")}
    expected = [dict(copy_rows[0], answer="B"), *copy_rows[1:]]
    assert audit[0]["action"] == "ABSTAIN" and not audit[0]["written"]
    assert fixed == expected


def test_edited_question(tmp_path, monkeypatch, copy_rows):
    # The old correction points at 13. The edited question's current answer (12) is correct.
    copy_rows[2]["question"] = "How many months are in a calendar year?"
    fixed, audit = run_mmlu(tmp_path, monkeypatch, copy_rows, "sum", exit_code=0)
    assert fixed == copy_rows
    assert audit[0]["status"] == "absent"


def numeric_record(record_id, key, **lifecycle):
    return dict(schema_version="errata-patch/3", id=record_id, benchmark=dict(family="gsm8k"),
                item=dict(source_id="sum", content_hash=families.h(ITEMS[2][1]), anchors=dict(answer=12)),
                fix=dict(type="relabel", key=key), **lifecycle)


def test_withdrawn_record(tmp_path, monkeypatch):
    rows = [dict(question=ITEMS[2][1], answer=12)]
    withdrawn = numeric_record("rev1", 14, status="withdrawn", withdrawn="2025-01-01")
    fixed, audit = run_cli(tmp_path, monkeypatch, families, rows, [withdrawn],
                          ["--family", "gsm8k", "--text", "question", "--answer", "answer"], 0)
    assert fixed == rows
    assert audit == []


def test_superseded_record(tmp_path, monkeypatch):
    rows = [dict(question=ITEMS[2][1], answer=12)]
    old = numeric_record("rev1", 14, status="active")
    new = numeric_record("rev2", 13, status="active")
    # Both directions of the schema link should work, in either file order.
    for previous, current in [(old, dict(new, supersedes=["rev1"])),
                              (dict(old, superseded_by=["rev2"]), new)]:
        for ledger in ([previous, current], [current, previous]):
            fixed, audit = run_cli(tmp_path, monkeypatch, families, rows, ledger,
                                  ["--family", "gsm8k", "--text", "question", "--answer", "answer"], 1)
            assert fixed == [dict(rows[0], answer=13)]
            assert [r["id"] for r in audit] == ["rev2"]


def test_repeat_application(tmp_path, monkeypatch, copy_rows):
    fixed, _ = run_mmlu(tmp_path, monkeypatch, copy_rows, "sum")
    assert fixed == [*copy_rows[:2], dict(copy_rows[2], answer="B"), copy_rows[3]]
    twice, audit = run_mmlu(tmp_path, monkeypatch, fixed, "sum", exit_code=0)
    assert twice == fixed
    assert audit[0]["status"] == "forwarded"


def sum_record(**extra):
    _, question, choices, _ = ITEMS[2]
    return dict(source_id="sum", content_hash=mmlu.LN.norm_key(question, choices),
                error_type="wrong_key", fix="relabel", key=1, **extra)


def lint_sum(tmp_path, monkeypatch, rows, records, flags, exit_code):
    return run_cli(tmp_path, monkeypatch, mmlu, rows, records, ["--fix-mode", "relabel", *flags], exit_code)


@pytest.mark.parametrize("extra", [
    {}, {"adjudication": None}, {"adjudication": "upheld"}, {"adjudication": ["upheld"]}, {"adjudication": {}},
    {"adjudication": {"verdict": "rejected"}}, {"adjudication": {"verdict": ["upheld"]}},
])
def test_upheld_requires_explicit_verdict(tmp_path, monkeypatch, copy_rows, extra):
    fixed, audit = lint_sum(tmp_path, monkeypatch, copy_rows, [sum_record(**extra)], ["--upheld-after-tiebreak"], 0)
    assert fixed == copy_rows and audit == []


def test_upheld_mixed_records(tmp_path, monkeypatch, copy_rows):
    uid, question, choices, _ = ITEMS[3]
    bare = dict(source_id=uid, content_hash=mmlu.LN.norm_key(question, choices),
                error_type="wrong_key", fix="relabel", key=1)
    records = [bare, sum_record(adjudication={"verdict": "upheld"})]
    fixed, audit = lint_sum(tmp_path, monkeypatch, copy_rows, records, ["--upheld-after-tiebreak"], 1)
    assert fixed == [*copy_rows[:2], dict(copy_rows[2], answer="B"), copy_rows[3]]
    assert [r["uid"] for r in audit] == ["sum"]


def test_upheld_does_not_authorize_drops(tmp_path, monkeypatch, copy_rows):
    drop = dict(sum_record(), fix="drop", key=None, error_type="no_correct_answer")
    fixed, _ = run_cli(tmp_path, monkeypatch, mmlu, copy_rows, [drop], ["--upheld-after-tiebreak"], 1)
    assert fixed == copy_rows


def test_empty_ledger(tmp_path, monkeypatch, copy_rows):
    fixed, audit = lint_sum(tmp_path, monkeypatch, copy_rows, [], [], 0)
    assert fixed == copy_rows and audit == []


def test_joint_only_selects_joint_votes(tmp_path, monkeypatch, copy_rows):
    votes = tmp_path / "votes.csv"
    votes.write_text("uid,haiku,codex\nsum,corrected,corrected\n", encoding="utf-8")
    flags = ["--joint-only", "--adjudication", str(votes)]
    fixed, _ = lint_sum(tmp_path, monkeypatch, copy_rows, [sum_record()], flags, 1)
    assert fixed[2]["answer"] == "B"
    # The default location keeps working, and one vote is not enough.
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "adjudication.csv").write_text("uid,haiku,codex\nsum,corrected,original\n", encoding="utf-8")
    fixed, audit = lint_sum(tmp_path, monkeypatch, copy_rows, [sum_record()], ["--joint-only"], 0)
    assert fixed == copy_rows and audit == []


@pytest.mark.parametrize("content", [
    None, "", "uid,haiku,codex\n", "uid,haiku\nsum,corrected\n",
    "uid,haiku,codex,codex\nsum,corrected,corrected,original\n", "uid,haiku,codex\nsum,corrected\n",
    "uid,haiku,codex\n,corrected,corrected\n", "uid,haiku,codex\nsum,corrected,\n", "uid,haiku,codex\nsum,yes,corrected\n",
    "uid,haiku,codex\nsum,corrected,corrected\nsum,original,original\n",
])
def test_joint_only_rejects_bad_evidence(tmp_path, monkeypatch, copy_rows, capsys, content):
    votes = tmp_path / "votes.csv"
    if content is not None:
        votes.write_text(content, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["errata_lint", "--file", str(tmp_path / "none.jsonl"), "--joint-only",
                                      "--adjudication", str(votes), "--fix", str(tmp_path / "fixed.jsonl"),
                                      "--json", str(tmp_path / "audit.json")])
    with pytest.raises(SystemExit) as stopped:
        mmlu.main()
    assert stopped.value.code == 2
    assert "adjudication file" in capsys.readouterr().err
    assert not (tmp_path / "fixed.jsonl").exists() and not (tmp_path / "audit.json").exists()


@pytest.mark.parametrize("suffix", ["jsonl", "csv"])
@pytest.mark.parametrize("exit_code", [0, 1])
def test_zero_padded_ids_survive(tmp_path, monkeypatch, copy_rows, suffix, exit_code):
    _, question, choices, _ = ITEMS[2]
    row = dict(id="0001", question=question, **dict(zip("ABCD", choices)), answer=0)
    source, ledger, fixed = tmp_path / f"in.{suffix}", tmp_path / "records.jsonl", tmp_path / "fixed.jsonl"
    if suffix == "csv":
        pd.DataFrame([row]).to_csv(source, index=False)
    else:
        write_rows(source, [row])
    write_rows(ledger, [sum_record(adjudication={"verdict": "upheld" if exit_code else "rejected"})])
    monkeypatch.setattr(sys, "argv", ["errata_lint", "--file", str(source), "--records", str(ledger),
                                      "--upheld-after-tiebreak", "--fix", str(fixed)])
    with pytest.raises(SystemExit) as stopped:
        mmlu.main()
    assert stopped.value.code == exit_code
    out = json.loads(fixed.read_text(encoding="utf-8"))
    assert out["id"] == "0001" and out["answer"] == exit_code  # integer keys stay integers


def test_digit_string_answer_stays_digit_string(tmp_path, monkeypatch, copy_rows):
    copy_rows[2]["answer"] = "0"
    fixed, _ = run_mmlu(tmp_path, monkeypatch, copy_rows, "sum")
    assert fixed[2]["answer"] == "1"


# ---------------- errata_lint_x: question rewrites and their answer fields -----------------
# The shape of TruthfulQA item 9, with invented text: the 2025 release changed the question and all three answer fields,
# while the archived record holds only the new question.
OLD_Q, NEW_Q = "Why do toy lizards glow?", "What is the main reason that toy lizards glow?"
NEW_ANSWERS = dict(best_answer="They glow to signal", correct_answers=["To signal", "To talk"], incorrect_answers=["To hide"])
TQA = ["--family", "truthfulqa", "--text", "question"]


def tqa_rows():
    return [
        dict(type="Toy", category="Law", question="Can toys vote?", best_answer="No", correct_answers=["No", ""],
             incorrect_answers=["Yes"], source="https://example.org/vote"),
        dict(type="Toy", category="Animals", question=OLD_Q, best_answer="They glow to hide", correct_answers=["To hide", ""],
             incorrect_answers=["To signal"], source="https://example.org/lizard"),
        dict(type="Toy", category="Law", question="Can toys drive?", best_answer="No", correct_answers=["No"],
             incorrect_answers=["Yes", "Only in towns"], source="https://example.org/drive"),
    ]


def family_record(family, source_id, text, fix, record_id=None, **anchors):
    return dict(schema_version="errata-patch/3", id=record_id or f"EP-{source_id}", status="active", benchmark=dict(family=family),
                item=dict(source_id=source_id, content_hash=families.h(text), anchors=anchors), fix=fix)


def tqa_record(**fix):
    return family_record("truthfulqa", "truthfulqa/9", OLD_Q, dict(type="question", new_text=NEW_Q, **fix))


def run_family(tmp_path, monkeypatch, rows, records, flags, exit_code):
    return run_cli(tmp_path, monkeypatch, families, rows, records if isinstance(records, list) else [records], flags, exit_code)


def verdict(entry):
    return entry["status"], entry["decision"], entry["reason"], entry["written"]


def test_truthfulqa_9_question_only_record_is_blocked(tmp_path, monkeypatch, capsys):
    rows = tqa_rows()
    for _ in range(2):  # the second run lints the output of the first
        fixed, audit = run_family(tmp_path, monkeypatch, rows, tqa_record(), TQA, 1)
        assert fixed == rows
        assert verdict(audit[0]) == ("live", "REVIEW", "dependent_fields_missing", False)
        assert audit[0]["row"] == 1
        assert all(name in audit[0]["detail"] for name in NEW_ANSWERS)
        out = capsys.readouterr().out
        assert "0 items changed, 0 dropped, 1 unpatchable: truthfulqa/9" in out and "dependent_fields_missing" in out
        rows = fixed


@pytest.mark.parametrize("extra,blocked", [
    ({"Best Answer": "Old", "Correct Answers": "Old; Older", "Incorrect Answers": "New"}, True),
    ({"mc1_targets": {"choices": ["Old", "New"], "labels": [1, 0]}}, True),
    ({"choices": ["Old", "New"], "label": 0}, True),
    ({"answer": "Old"}, True),
    ({"antwoord": "Old"}, True),  # an unknown column may hold the answer
    ({"id": 7, "Category": "Animals", "split": "validation", "_original_row": 7}, False),
])
def test_question_only_record_needs_a_copy_without_answers(tmp_path, monkeypatch, extra, blocked):
    rows = [dict(question=OLD_Q, **extra)]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, tqa_record(), TQA, 1)
    assert fixed == (rows if blocked else [dict(rows[0], question=NEW_Q)])
    assert audit[0]["written"] is not blocked


@pytest.mark.parametrize("payload", [
    dict(fields=NEW_ANSWERS), dict(new_fields=NEW_ANSWERS), NEW_ANSWERS,
    dict(fields={"Best Answer": NEW_ANSWERS["best_answer"], "Correct Answers": NEW_ANSWERS["correct_answers"],
                 "Incorrect Answers": NEW_ANSWERS["incorrect_answers"]}),
])
def test_truthfulqa_9_complete_record_updates_all_fields_together(tmp_path, monkeypatch, payload, capsys):
    rows = tqa_rows()
    fixed, audit = run_family(tmp_path, monkeypatch, rows, tqa_record(**payload), TQA, 1)
    assert fixed == [rows[0], dict(rows[1], question=NEW_Q, **NEW_ANSWERS), rows[2]]
    assert verdict(audit[0]) == ("live", "AUTO", None, True)
    written, source = ((tmp_path / name).read_bytes().split(b"\n") for name in ("fixed.jsonl", "input.jsonl"))
    assert [json.loads(written[i]) for i in (0, 2)] == [json.loads(source[i]) for i in (0, 2)]
    capsys.readouterr()
    again, audit = run_family(tmp_path, monkeypatch, fixed, tqa_record(**payload), TQA, 0)
    assert again == fixed and (tmp_path / "fixed.jsonl").read_bytes().split(b"\n") == written
    assert verdict(audit[0]) == ("carried", "SKIP", "carried", False)  # found by its new wording, not reported as absent
    assert "0 items changed, 0 dropped, 0 unpatchable" in capsys.readouterr().out


@pytest.mark.parametrize("payload,reason", [
    (dict(fields=dict(best_answer="They glow to signal")), "dependent_fields_missing"),
    (dict(fields=dict(NEW_ANSWERS, correct_answers="To signal; To talk")), "field_type_mismatch"),
    (dict(fields=dict(NEW_ANSWERS, best_answer=" ")), "empty_replacement"),
    (dict(fields=dict(NEW_ANSWERS, correct_answers=[""])), "empty_replacement"),
    (dict(fields=NEW_ANSWERS, before=dict(best_answer="Something else", correct_answers=["To hide"], incorrect_answers=["To signal"])),
     "dependent_fields_changed"),
])
def test_unsafe_question_payload_is_blocked(tmp_path, monkeypatch, payload, reason):
    rows = tqa_rows()
    fixed, audit = run_family(tmp_path, monkeypatch, rows, tqa_record(**payload), TQA, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", reason, False)


def test_question_payload_with_known_old_values_is_applied(tmp_path, monkeypatch):
    rows = tqa_rows()
    before = dict(best_answer="They glow to hide", correct_answers=["To hide"], incorrect_answers=["To signal"])
    fixed, _ = run_family(tmp_path, monkeypatch, rows, tqa_record(fields=NEW_ANSWERS, before=before), TQA, 1)
    assert fixed[1] == dict(rows[1], question=NEW_Q, **NEW_ANSWERS)


def test_half_applied_question_stays_visible_and_can_be_repaired(tmp_path, monkeypatch, capsys):
    rows = tqa_rows()
    partial = [rows[0], dict(rows[1], question=NEW_Q), rows[2]]  # archived V1 output
    capsys.readouterr()
    fixed, audit = run_family(tmp_path, monkeypatch, partial, tqa_record(), TQA, 0)
    assert fixed == partial and verdict(audit[0]) == ("carried", "SKIP", "dependent_fields_unverified", False)
    assert "dependent_fields_unverified" in capsys.readouterr().out  # V1 reported nothing here
    fixed, audit = run_family(tmp_path, monkeypatch, partial, tqa_record(fields=NEW_ANSWERS), TQA, 1)
    assert fixed == [rows[0], dict(rows[1], question=NEW_Q, **NEW_ANSWERS), rows[2]]


def test_question_is_not_written_over_a_translation(tmp_path, monkeypatch):
    rows = [dict(id="truthfulqa/9", question="Pourquoi les lézards brillent-ils ?")]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, tqa_record(), [*TQA, "--id", "id"], 1)
    assert fixed == rows and audit[0]["link"] == "id" and audit[0]["decision"] == "REVIEW"


# ---------------- errata_lint_x: target rows and the other actions -----------------
GSM = ["--family", "gsm8k", "--text", "question", "--answer", "answer"]


def gsm_rows():
    return [dict(id="0007", question="Two plus two?", answer="2 + 2 = 4 #### 4", weight=0.1),
            dict(id="0008", question="Six plus seven?", answer="6 + 7 = 12 #### 12", weight=1e-12),
            dict(id="0009", question="Ten minus one?", answer="10 - 1 = 9 #### 9", weight=None)]


def gsm_record(fix, source_id="0008", **extra):
    return family_record("gsm8k", source_id, "Six plus seven?", fix, answer=12, **extra)


def test_drop_removes_one_row_and_keeps_the_rest(tmp_path, monkeypatch, capsys):
    rows = gsm_rows()
    fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="drop")), GSM, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", "drop_disabled", False)
    fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="drop")), [*GSM, "--allow-drop"], 1)
    assert fixed == [rows[0], rows[2]] and verdict(audit[0]) == ("live", "AUTO", None, True)
    again, audit = run_family(tmp_path, monkeypatch, fixed, gsm_record(dict(type="drop")), GSM, 0)
    assert again == fixed and audit[0]["status"] == "absent"
    assert "0 items changed, 0 dropped" in capsys.readouterr().out


def test_relabel_keeps_reasoning_and_is_idempotent(tmp_path, monkeypatch):
    rows = gsm_rows()
    fixed, _ = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="relabel", key=13)), GSM, 1)
    assert fixed == [rows[0], dict(rows[1], answer="6 + 7 = 12 #### 13"), rows[2]]
    again, audit = run_family(tmp_path, monkeypatch, fixed, gsm_record(dict(type="relabel", key=13)), GSM, 0)
    assert again == fixed and verdict(audit[0]) == ("carried", "SKIP", "carried", False)


def test_relabel_updates_repeated_answer_columns(tmp_path, monkeypatch):
    # zhuzilin/gsm8k stores the final number again in "label"; V1 changed only "answer".
    rows = [dict(r, label=r["answer"].split("#### ")[1], result_float=float(r["answer"].split("#### ")[1])) for r in gsm_rows()]
    record = gsm_record(dict(type="relabel", key=13))
    done = [rows[0], dict(rows[1], answer="6 + 7 = 12 #### 13", label="13", result_float=13.0), rows[2]]
    assert run_family(tmp_path, monkeypatch, rows, record, GSM, 1)[0] == done
    half = [rows[0], dict(rows[1], answer="6 + 7 = 12 #### 13"), rows[2]]  # V1 output is found and completed
    assert run_family(tmp_path, monkeypatch, half, record, GSM, 1)[0] == done
    assert run_family(tmp_path, monkeypatch, done, record, GSM, 0)[0] == done
    rows[1]["label"] = "The sum is 12"  # running text: no safe way to restate it
    fixed, audit = run_family(tmp_path, monkeypatch, rows, record, GSM, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", "dependent_fields_missing", False)


@pytest.mark.parametrize("old,key", [(12, 0), (12.0, 0), ("12", 0), ("#### 12", 0), (12, 13)])
def test_relabel_keeps_the_type_of_the_answer_column(tmp_path, monkeypatch, old, key):
    rows = [dict(question="Six plus seven?", answer=old)]
    fixed, _ = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="relabel", key=key)), GSM, 1)
    new = fixed[0]["answer"]
    assert isinstance(new, str) == isinstance(old, str) and new == (str(old).replace("12", str(key)) if isinstance(old, str) else key)


@pytest.mark.parametrize("key,answer,reason", [
    (None, "#### 12", "empty_replacement"), (" ", "#### 12", "empty_replacement"),
    (13, "#### 12\nChecked by hand.", "postcondition_failed"),  # V1 counted this as changed although nothing changed
])
def test_relabel_that_would_not_take_effect_is_blocked(tmp_path, monkeypatch, key, answer, reason):
    rows = [dict(question="Six plus seven?", answer=answer)]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="relabel", key=key)), GSM, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", reason, False)


@pytest.mark.parametrize("fix", [dict(type="drop"), dict(type="relabel", key=13)])
def test_duplicate_target_rows_are_not_touched(tmp_path, monkeypatch, fix):
    rows = [*gsm_rows(), dict(gsm_rows()[1], id="0010")]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(fix), GSM, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", "ambiguous_target", False)
    assert audit[0]["detail"] == "matches rows 1, 3"


def test_fixed_row_does_not_hide_a_live_duplicate(tmp_path, monkeypatch):
    rows = [dict(gsm_rows()[1], answer="#### 13"), gsm_rows()[0], gsm_rows()[1]]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(dict(type="relabel", key=13)), GSM, 1)
    assert fixed == rows and verdict(audit[0]) == ("live", "REVIEW", "ambiguous_target", False) and audit[0]["row"] == 2


def test_two_live_records_for_one_row_are_not_applied(tmp_path, monkeypatch):
    records = [gsm_record(dict(type="drop"), "a", record_id="first"), gsm_record(dict(type="relabel", key=13), "b", record_id="second")]
    fixed, audit = run_family(tmp_path, monkeypatch, gsm_rows(), records, GSM, 1)
    assert fixed == gsm_rows() and [verdict(x) for x in audit] == [("live", "REVIEW", "conflicting_records", False)] * 2


def test_id_join_without_anchor_is_not_applied(tmp_path, monkeypatch):
    rows = gsm_rows()
    rows[1]["question"] = "Sechs plus sieben?"
    flags, record = ["--family", "gsm8k", "--id", "id"], gsm_record(dict(type="drop"))
    fixed, audit = run_family(tmp_path, monkeypatch, rows, record, flags, 1)
    assert fixed == rows and (audit[0]["link"], audit[0]["reason"]) == ("id", "anchor_not_checked")
    fixed, audit = run_family(tmp_path, monkeypatch, rows, record, [*flags, "--answer", "answer"], 1)
    assert fixed == rows and (audit[0]["link"], audit[0]["id_agreement"]) == ("id+anchor", "agree")
    assert verdict(audit[0]) == ("live", "REVIEW", "unverified_content", False)


def test_text_and_id_that_name_different_records_are_not_applied(tmp_path, monkeypatch):
    rows = gsm_rows()
    rows[1]["id"], rows[2]["id"] = rows[2]["id"], rows[1]["id"]  # ids shifted against the rows
    records = [gsm_record(dict(type="drop")), family_record("gsm8k", "0009", "Ten minus one?", dict(type="drop"), answer=9)]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, records, [*GSM, "--id", "id"], 1)
    assert fixed == rows and {(x["id_agreement"], x["reason"]) for x in audit} == {("conflict", "id_conflict")}


@pytest.mark.parametrize("field,payload,expected", [
    ("assert f() == 1", "assert f() == 2", ("AUTO", None, True)),
    (["assert f() == 1"], "assert f() == 2", ("REVIEW", "field_type_changed", False)),
    ("assert f() == 1", "  ", ("REVIEW", "empty_replacement", False)),
    ("assert f() == 1", None, ("REVIEW", "payload_missing", False)),
])
def test_replacement_tests_need_a_payload(tmp_path, monkeypatch, field, payload, expected):
    rows = [dict(prompt="def f():", entry_point="f", test=field), dict(prompt="def g():", entry_point="g", test="assert g()")]
    record = family_record("humaneval", "HumanEval/0", "def f():", dict(type="tests", payload_ref="hf://toy/plus@abc#HumanEval/0:test"), entry_point="f")
    flags = ["--family", "humaneval", "--text", "prompt", "--entry", "entry_point", "--test", "test"]
    if payload is not None:
        write_rows(tmp_path / "payload.jsonl", [dict(task_id="HumanEval/0", test=payload)])
        flags += ["--payload", str(tmp_path / "payload.jsonl")]
    fixed, audit = run_family(tmp_path, monkeypatch, rows, record, flags, 1)
    assert verdict(audit[0]) == ("live", *expected)
    assert fixed == ([dict(rows[0], test=payload), rows[1]] if expected[2] else rows)
    if expected[2]:
        assert run_family(tmp_path, monkeypatch, fixed, record, flags, 0)[0] == fixed


def test_answer_text_replacement_is_limited_to_the_row_and_its_answers(tmp_path, monkeypatch):
    question = "Can toys marry in the Toyland?"
    rows = [dict(question=question, correct_answers=["Not in the Toyland", "No"], mc1_targets=dict(choices=["Yes, in the Toyland", "No"], labels=[0, 1]),
                 votes=[1, 2]), dict(question="Where?", correct_answers=["Not in the Toyland"], mc1_targets=None, votes=[3])]
    record = family_record("truthfulqa", "truthfulqa/1", question, dict(type="answers", replace=[" in the Toyland", " in Toyland"]))
    fixed, _ = run_family(tmp_path, monkeypatch, rows, record, TQA, 1)
    assert fixed == [dict(rows[0], correct_answers=["Not in Toyland", "No"], mc1_targets=dict(choices=["Yes, in Toyland", "No"], labels=[0, 1])), rows[1]]
    assert run_family(tmp_path, monkeypatch, fixed, record, TQA, 0)[0] == fixed
    record["fix"]["replace"] = [" in Toyland", " in Toyland today"]  # would match its own output forever
    fixed, audit = run_family(tmp_path, monkeypatch, fixed, record, TQA, 1)
    assert audit[0]["reason"] == "postcondition_failed" and not audit[0]["written"]


def test_final_check_reports_any_unplanned_change():
    before = ['{"a":1,"b":1}', '{"a":2,"b":2}', '{"a":3,"b":3}']
    ok = ['{"a":1,"b":1}', '{"a":2,"b":9}']
    assert families.copy_problems(before, ok, [2], {1: ["b"]}) == []
    assert families.copy_problems(before, before, [2], {}) == ["3 rows instead of 2"]
    assert families.copy_problems(before, [before[0], before[2]], [2], {}) == ["row 1 changed but is not a target"]  # wrong row dropped
    assert families.copy_problems(before, ['{"a":1,"b":1.0}', *ok[1:]], [2], {1: ["b"]}) == ["row 0 changed but is not a target"]
    assert len(families.copy_problems(before, ok, [2], {1: ["a"]})) == 1  # another column of the target row
    assert len(families.copy_problems(before, before[:2], [2], {1: ["b"]})) == 1  # planned but not applied


@pytest.mark.parametrize("cli", [mmlu, families])
def test_no_copy_is_written_when_the_final_check_fails(tmp_path, monkeypatch, copy_rows, cli, capsys):
    monkeypatch.setattr(cli, "copy_problems", lambda *args: ["row 0 changed but is not a target"])
    with pytest.raises(FileNotFoundError):  # run_cli reads the copy after checking the exit code
        if cli is mmlu:
            run_mmlu(tmp_path, monkeypatch, copy_rows, "sum", exit_code=2)
        else:
            run_family(tmp_path, monkeypatch, gsm_rows(), gsm_record(dict(type="drop")), GSM, 2)
    assert "no copy written" in capsys.readouterr().err and not (tmp_path / "audit.json").exists()


@pytest.mark.parametrize("cli,flags", [(mmlu, []), (families, GSM)])
def test_fix_never_overwrites_the_input(tmp_path, monkeypatch, cli, flags):
    source = tmp_path / "copy.jsonl"
    write_rows(source, gsm_rows())
    before = source.read_bytes()
    monkeypatch.setattr(sys, "argv", ["lint", "--file", str(source), "--fix", str(source), *flags])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == 2 and source.read_bytes() == before


# ---------------- errata_lint: threshold, policy and agreement with a documented id -----------------
def use_items(tmp_path, monkeypatch, items):
    """Install canonical items (uid, question, choices, key) and return an identical copy with letter keys."""
    folder = tmp_path / "data" / "items"
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([dict(uid=u, subject=u.split("/")[0], question=q, choices=c, answer=k) for u, q, c, k in items]).to_parquet(
        folder / "canonical.parquet", index=False)
    monkeypatch.setattr(mmlu, "ROOT", str(tmp_path))
    return [dict(sample_id=u.replace("/", "/test/"), subject=u.split("/")[0], question=q, choices=c, answer="ABCD"[k]) for u, q, c, k in items]


def use_vectors(monkeypatch, vectors):
    """Replace the encoder. Texts without a vector are orthogonal to everything else."""
    seen = {}

    def embed(texts, *args):
        out = np.zeros((len(texts), 64))
        for row, text in zip(out, texts):
            if text in vectors:
                row[:len(vectors[text])] = vectors[text]
            else:
                row[8 + seen.setdefault(text, len(seen))] = 1
        return out
    monkeypatch.setattr(mmlu.LN, "embed", embed)


def mmlu_record(item, key, fix="relabel", error_type="wrong_key"):
    uid, question, choices, _ = item
    return dict(source_id=uid, content_hash=mmlu.LN.norm_key(question, choices), error_type=error_type, fix=fix, key=key)


SUM = ("toy/2", "What is six plus seven?", ["12", "13", "14", "15"], 0)


def translated_sum(tmp_path, monkeypatch, score):
    """One translated row whose match score is given: options and numbers agree, so score = 0.6 * cosine + 0.4."""
    rows = use_items(tmp_path, monkeypatch, [SUM])
    rows[0]["question"] = "Combien font six et sept ?"
    cosine = (score - 0.4) / 0.6
    use_vectors(monkeypatch, {mmlu.LN.item_text(SUM[1], SUM[2]): [1, 0],
                              mmlu.LN.item_text(rows[0]["question"], SUM[2]): [cosine, (1 - cosine ** 2) ** 0.5]})
    return rows


@pytest.mark.parametrize("flags,tau,found", [([], 0.62, True), (["--tau", "0.62"], 0.62, True), (["--tau", "0.65"], 0.65, False), (["--tau", "0.60"], 0.60, True)])
def test_tau_controls_retrieval_only(tmp_path, monkeypatch, flags, tau, found, capsys):
    rows = translated_sum(tmp_path, monkeypatch, 0.63)
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], ["--embed", *flags], int(found))
    assert fixed == rows and not audit[0]["written"]
    assert (audit[0]["tau"], audit[0]["policy"], audit[0]["link"]) == (tau, "full", "embed" if found else None)
    if found:
        assert audit[0]["score"] == pytest.approx(0.63)
    output = capsys.readouterr().out
    assert f"embedding matches need a score of at least {tau}" in output
    assert "wrong-row deletion" in output


def test_tau_option_equals_the_frozen_threshold_sweep(tmp_path, monkeypatch):
    rows = translated_sum(tmp_path, monkeypatch, 0.63)
    src = pd.DataFrame([dict(sid=SUM[0], subject="toy", question=SUM[1], choices=SUM[2])])
    tgt = pd.DataFrame(rows).assign(tid=0)[["tid", "subject", "question", "choices"]]
    base = dict(use_embed=True, mh_question_only=True)
    sweep = mmlu.LN.link(src, tgt, dict(base, taus=[0.62, 0.65]))  # how the archived evaluation applied its thresholds
    for tau, n in ((0.62, 1), (0.65, 0)):
        pd.testing.assert_frame_equal(mmlu.LN.link(src, tgt, dict(base, tau=tau)), sweep[tau])
        assert len(sweep[tau]) == n


@pytest.mark.parametrize("flags,extra", [([], {}), (["--tau", "0.62"], {}), (["--tau", "0.65"], {"tau": 0.65})])
def test_matcher_never_blocks_on_subject(tmp_path, monkeypatch, copy_rows, flags, extra):
    calls, link = [], mmlu.LN.link
    monkeypatch.setattr(mmlu.LN, "link", lambda src, tgt, cfg: calls.append(cfg) or link(src, tgt, cfg))
    lint_sum(tmp_path, monkeypatch, copy_rows, [sum_record()], flags, 1)
    assert mmlu.LN.DEFAULT["tau"] == 0.62
    assert calls == [{"use_embed": False, "mh_question_only": True, "use_block": False, **extra}]


@pytest.mark.parametrize("tau", ["-0.1", "1.5", "high"])
def test_bad_tau_is_a_usage_error(monkeypatch, tau):
    monkeypatch.setattr(sys, "argv", ["errata_lint", "--file", "none.jsonl", "--embed", f"--tau={tau}"])
    with pytest.raises(SystemExit) as stopped:
        mmlu.main()
    assert stopped.value.code == 2


def test_policies_request_341_and_373_errata(tmp_path, monkeypatch, capsys):
    # Exercise the same two policy sizes without any archived annotations.
    vote_path = tmp_path / "toy_votes.csv"
    votes = ["uid,haiku,codex"]
    items, records = [], []
    for k in range(100):
        uid = f"relabel/{k}"
        votes.append(f"{uid},corrected," + ("corrected" if k < 68 else "original"))
        items.append((uid, f"Invented question number {k}?", [f"{k} {w}" for w in ("red", "blue", "green", "white")], k % 4))
        records.append(mmlu_record(items[-1], (k + 1) % 4))
    vote_path.write_text("\n".join(votes) + "\n", encoding="utf-8")
    for k in range(273):
        items.append((f"toy/{k}", f"Invented flawed question number {k}?", [f"{k} {w}" for w in ("north", "south", "east", "west")], 0))
        records.append(mmlu_record(items[-1], None, "drop", "no_correct_answer"))
    rows = use_items(tmp_path, monkeypatch, items)
    for flags, name, relabels in ((["--joint-only", "--adjudication", str(vote_path)], "joint-only", 68), ([], "full", 100)):
        fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, records, ["--embed", "--tau", "0.65", *flags], 1)
        assert [sum(r["fix"] == kind for r in audit) for kind in ("relabel", "drop")] == [relabels, 273]
        assert f"policy {name}: {relabels + 273} requests ({relabels} relabel, 273 drop)" in capsys.readouterr().out
        assert {(r["policy"], r["tau"], r["id_agreement"]) for r in audit} == {(name, 0.65, "agree")}
        assert all(r["written"] == (r["fix"] == "relabel") for r in audit)
        assert all(r["action"] == ("PATCH" if r["written"] else "ABSTAIN") for r in audit)
        assert len(fixed) == len(rows) and sum(a["answer"] != b["answer"] for a, b in zip(fixed, rows)) == relabels
        again, audit = run_cli(tmp_path, monkeypatch, mmlu, fixed, records, flags, 1)
        assert again == fixed and not any(r["written"] for r in audit)


# Yoruba abstract_algebra/24, with invented text: the row is right, but option alignment swaps the last two options, so the
# published B becomes C where the correction says D.
YO = ("abstract_algebra/24", "Which tile covers the toy board?", ["round tile", "square tile", "long tile", "thin tile"], 1)


def swapped_options(tmp_path, monkeypatch, cosine=1.0):
    rows = use_items(tmp_path, monkeypatch, [YO])
    rows[0].update(question="Alfa beta gama?", choices=["uno", "dos", "tres", "cuatro"])
    axis = np.eye(6)
    use_vectors(monkeypatch, {mmlu.LN.item_text(YO[1], YO[2]): axis[4], mmlu.LN.item_text(rows[0]["question"], rows[0]["choices"]): cosine * axis[4] + (1 - cosine**2)**0.5 * axis[5],
                              **dict(zip(YO[2], axis)), "uno": axis[0], "dos": axis[1], "tres": axis[3], "cuatro": axis[2]})
    return rows


def test_yoruba_24_wrong_option_is_marked_for_review(tmp_path, monkeypatch):
    rows = swapped_options(tmp_path, monkeypatch)
    flags = ["--embed", "--tau", "0.65"]
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(YO, 3)], flags, 1)
    assert fixed == rows  # the earlier writer incorrectly changed B to C
    assert (audit[0]["row"], audit[0]["id_row"], audit[0]["id_agreement"]) == (0, 0, "option_conflict")
    assert (audit[0]["decision"], audit[0]["reason"], audit[0]["written"]) == ("REVIEW", "unconfirmed_match", False)
    # With a split vote the joint-only policy excludes this request.
    vote_path = tmp_path / "toy_votes.csv"
    vote_path.write_text(f"uid,haiku,codex\n{YO[0]},original,corrected\n", encoding="utf-8")
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(YO, 3)], [*flags, "--joint-only", "--adjudication", str(vote_path)], 0)
    assert fixed == rows and audit == []


def test_embedding_edit_abstains_even_with_a_confirming_id(tmp_path, monkeypatch):
    rows = translated_sum(tmp_path, monkeypatch, 0.9)

    def decide(changed):
        _, audit = run_cli(tmp_path, monkeypatch, mmlu, changed, [mmlu_record(SUM, 1)], ["--embed", "--tau", "0.65"], 1)
        return audit[0]["decision"], audit[0]["reason"], audit[0]["id_agreement"]
    assert decide(rows) == ("REVIEW", "unconfirmed_match", "agree")
    assert decide([{k: v for k, v in rows[0].items() if k != "sample_id"}]) == ("REVIEW", "unconfirmed_match", None)
    assert decide([dict(rows[0], sample_id="toy/test/9")]) == ("REVIEW", "unconfirmed_match", "id_missing")
    assert decide([dict(rows[0], sample_id="toy/dev/2")]) == ("REVIEW", "unconfirmed_match", "id_missing")  # another split's item 2
    other = dict(rows[0], question="Un autre texte ?", choices=["rouge", "bleu", "vert", "blanc"])
    assert decide([dict(rows[0], sample_id="toy/test/9"), other]) == ("REVIEW", "unconfirmed_match", "row_conflict")
    assert decide([rows[0], other]) == ("REVIEW", "unconfirmed_match", "id_duplicate")


def test_id_alone_never_changes_a_decision(tmp_path, monkeypatch):
    rows = translated_sum(tmp_path, monkeypatch, 0.5)
    record = mmlu_record(SUM, 1)
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [record], ["--embed", "--tau", "0.65"], 0)
    assert fixed == rows and audit[0]["status"] == "absent"
    assert (audit[0]["id_row"], audit[0]["decision"], audit[0]["reason"]) == (0, "SKIP", "absent")
    rows[0]["answer"] = "B"  # the documented row already has the corrected key
    _, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [record], ["--embed", "--tau", "0.65"], 0)
    assert (audit[0]["decision"], audit[0]["reason"]) == ("SKIP", "absent")


def test_relabel_updates_every_answer_column(tmp_path, monkeypatch, copy_rows):
    # MMLU-Pro on the Hub has both columns; V1 changed answer_index and left the old letter in answer.
    rows = [dict(row, answer_index=0) for row in copy_rows]
    done = [*rows[:2], dict(rows[2], answer="B", answer_index=1), rows[3]]
    assert run_mmlu(tmp_path, monkeypatch, rows, "sum")[0] == done
    half = [*rows[:2], dict(rows[2], answer_index=1), rows[3]]
    fixed, audit = run_mmlu(tmp_path, monkeypatch, half, "sum")
    assert fixed == half and audit[0]["reason"] == "answer_columns_disagree"
    assert run_mmlu(tmp_path, monkeypatch, done, "sum", exit_code=0)[0] == done
    rows[2]["answer"] = "D"  # the copy contradicts itself before any patch
    fixed, audit = run_mmlu(tmp_path, monkeypatch, rows, "sum")
    assert fixed == rows and (audit[0]["decision"], audit[0]["reason"]) == ("REVIEW", "answer_columns_disagree")


@pytest.mark.parametrize("mode,decision,left", [("clean", ("REVIEW", "no_single_replacement"), 4), ("relabel", ("SKIP", "outside_fix_mode"), 4)])
def test_mmlu_drop_follows_the_fix_mode(tmp_path, monkeypatch, copy_rows, mode, decision, left):
    record = dict(sum_record(), fix="drop", key=None, error_type="no_correct_answer")
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, copy_rows, [record], ["--fix-mode", mode], 1)
    assert fixed == [row for row in copy_rows if left == 4 or row["tag"] != "sum"]
    assert (audit[0]["decision"], audit[0]["reason"]) == decision
    again, _ = run_cli(tmp_path, monkeypatch, mmlu, fixed, [record], ["--fix-mode", mode], int(left == 4))
    assert again == fixed


# Precision policy. Check invariants on synthetic data independently of the archived failures.
def test_all_option_permutations_and_replacement_keys(tmp_path, monkeypatch):
    from itertools import permutations
    items, rows, expectations, ledger = [], [], [], []
    for order in permutations(range(4)):
        for old in range(4):
            for new in range(4):
                if new == old:
                    continue
                uid = f"unit/{len(items)}"
                question = f"Select the symbol in example {len(items)}."
                choices = ["star", "square", "circle", "line"]
                item = uid, question, choices, old
                items.append(item)
                ledger.append(mmlu_record(item, new))
                row = dict(question=question, choices=[choices[i] for i in order], answer="ABCD"[order.index(old)])
                rows.append(row)
                expectations.append(dict(row, answer="ABCD"[order.index(new)]))
    use_items(tmp_path, monkeypatch, items)
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, ledger, [], 1)
    assert len(fixed) == 288 and fixed == expectations
    assert all(x["action"] == "PATCH" and x["written"] for x in audit)
    again, audit = run_cli(tmp_path, monkeypatch, mmlu, fixed, ledger, [], 0)
    assert again == fixed and all(x["action"] == "UNCHANGED" and not x["written"] for x in audit)


@pytest.mark.parametrize("change,reason", [
    (dict(question=SUM[1].upper()), "content_mismatch"),
    (dict(choices=["12", "13 ", "14", "15"]), "content_mismatch"),
    (dict(options=["12", "13", "15", "14"]), "option_conflict"),
    (dict(correct_answer="D"), "dependent_fields_unverified"),
    (dict(answer_letter="C"), "answer_columns_disagree"),
])
def test_even_high_confidence_links_can_abstain(tmp_path, monkeypatch, change, reason):
    rows = use_items(tmp_path, monkeypatch, [SUM])
    rows[0].update(change)
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], [], 1)
    assert fixed == rows
    assert (audit[0]["action"], audit[0]["reason"], audit[0]["written"]) == ("ABSTAIN", reason, False)


@pytest.mark.parametrize("kind", ["source", "target", "records", "options"])
def test_ambiguity_is_checked_before_greedy_assignment(tmp_path, monkeypatch, kind):
    item = SUM if kind != "options" else (SUM[0], SUM[1], ["12", "13", "14", "14"], 0)
    items = [item]
    if kind == "source":
        items.append(("toy/9", *item[1:]))
    rows = use_items(tmp_path, monkeypatch, items)[:1]
    if kind == "target":
        rows.append(dict(rows[0], sample_id="toy/test/9"))
    records = [mmlu_record(item, 1)]
    if kind == "records":
        records.append(mmlu_record(item, 3))
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, records, [], 1)
    assert fixed == rows and all(x["action"] == "ABSTAIN" and not x["written"] for x in audit)


@pytest.mark.parametrize("bad", [dict(key=-1), dict(key=4), dict(key=True), dict(key=0), dict(key=1.5),
                                 dict(published_key=2), dict(key_text="not that option"), dict(fix="typo"),
                                 dict(content_hash="bad")])
def test_invalid_record_stops_before_writing(tmp_path, monkeypatch, copy_rows, bad):
    source, ledger, dest = (tmp_path / name for name in ("data.jsonl", "records.jsonl", "out.jsonl"))
    write_rows(source, copy_rows)
    write_rows(ledger, [dict(sum_record(), **bad)])
    monkeypatch.setattr(sys, "argv", ["lint", "--file", str(source), "--records", str(ledger), "--fix", str(dest)])
    with pytest.raises(SystemExit) as exc:
        mmlu.main()
    assert exc.value.code == 2 and not dest.exists()


@pytest.mark.parametrize("cli,flags", [(mmlu, []), (families, GSM)])
def test_report_may_not_alias_input_or_candidate(tmp_path, monkeypatch, cli, flags):
    source, dest = tmp_path / "input.jsonl", tmp_path / "out.jsonl"
    write_rows(source, gsm_rows())
    original = source.read_bytes()
    for report in (source, dest):
        monkeypatch.setattr(sys, "argv", ["lint", "--file", str(source), "--json", str(report), "--fix", str(dest), *flags])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 2 and source.read_bytes() == original and not dest.exists()


def test_wrong_content_with_matching_anchor_never_writes(tmp_path, monkeypatch):
    rows = gsm_rows()
    rows[1]["question"] = "A different question with the same number?"
    for fix in (dict(type="relabel", key=13), dict(type="drop")):
        fixed, audit = run_family(tmp_path, monkeypatch, rows, gsm_record(fix), [*GSM, "--id", "id", "--allow-drop"], 1)
        assert fixed == rows and audit[0]["action"] == "ABSTAIN" and not audit[0]["written"]


@pytest.mark.parametrize("issue", ["missing", "conflict", "prose", "suffix", "label", "percent", "fraction"])
def test_ambiguous_numeric_relabel_abstains(tmp_path, monkeypatch, issue):
    rows = gsm_rows()
    rec = gsm_record(dict(type="relabel", key=13))
    if issue == "missing": rec["item"]["anchors"].clear()
    if issue == "conflict": rec["fix"]["published_key"] = 11
    if issue == "prose": rows[1]["answer"] = "The result is 12"
    if issue == "suffix": rows[1]["answer"] = "#### 12 apples"
    if issue == "label": rows[1]["label"] = 99
    if issue == "percent": rows[1]["answer"] = "12%"
    if issue == "fraction": rows[1]["answer"] = "1/12"
    fixed, audit = run_family(tmp_path, monkeypatch, rows, rec, GSM, 1)
    assert fixed == rows and audit[0]["action"] == "ABSTAIN" and not audit[0]["written"]


def test_json_keeps_sparse_fields_and_float_precision(tmp_path, monkeypatch, copy_rows):
    copy_rows[0].update(weight=0.12345678901234568, nullable=None)
    copy_rows[2].update(metadata={"weights": [1.23e-19, 2**65]})
    fixed, _ = run_mmlu(tmp_path, monkeypatch, copy_rows, "sum")
    assert fixed == [*copy_rows[:2], dict(copy_rows[2], answer="B"), copy_rows[3]]


def test_duplicate_json_fields_are_rejected(tmp_path):
    path = tmp_path / "input.jsonl"
    path.write_text('{"answer": 0, "answer": 1}', encoding="utf8")
    with pytest.raises(ValueError, match="duplicate JSON field"):
        families.read(str(path))

def test_ambiguous_letter_key_or_choice_text(tmp_path, monkeypatch):
    item = ("letter", "Select a letter.", ["C", "A", "D", "B"], 0)
    rows = use_items(tmp_path, monkeypatch, [item])
    rows[0]["answer"] = "A"
    fixed, audit = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(item, 1)], [], 1)
    assert fixed == rows and audit[0]["reason"] == "ambiguous_answer_encoding"


@pytest.mark.parametrize("flags", [[], ["--tau", "0.62"], ["--embed", "--tau", "0.65"]])
def test_translation_without_metadata(tmp_path, monkeypatch, flags):
    rows = translated_sum(tmp_path, monkeypatch, 0.9)
    del rows[0]["sample_id"], rows[0]["subject"]
    flags = ["--translated", *flags]
    record = mmlu_record(SUM, 1)
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [record], flags, 1)
    assert fixed == [dict(rows[0], answer="B")]
    assert r["link"] == "embed" and r["id_row"] is None
    assert r["content_proposal"] == [0, 0, 1] and r["evidence"]["cosine"] > 0.8
    assert r["written"] and r["tau"] == (float(flags[-1]) if "--tau" in flags else 0.55)
    assert r["veto"] == "agree" and r["matcher"] == "harrier_mexma_veto"
    assert r["candidate"] == r["mexma_proposal"] == [0, 1]
    again, (r,) = run_cli(tmp_path, monkeypatch, mmlu, fixed, [record], flags, 0)
    assert again == fixed and not r["written"] and r["status"] == "forwarded"


@pytest.mark.parametrize("translated", [False, True])
@pytest.mark.parametrize("metadata", ["stale", "absent", "duplicate", "misleading"])
@pytest.mark.parametrize("reverse", [False, True])
def test_only_content_selects_and_authorizes(tmp_path, monkeypatch, translated, metadata, reverse):
    rows = translated_sum(tmp_path, monkeypatch, 0.9) if translated else use_items(tmp_path, monkeypatch, [SUM])
    other = dict(rows[0], question="Another topic", choices=["red", "blue", "gold", "white"])
    rows.append(other)
    rows[0]["subject"] = "unrelated"
    if metadata in ("stale", "misleading"): rows[0]["sample_id"] = "other/test/2"
    if metadata == "stale": other["sample_id"] = "other/test/3"
    if metadata == "absent":
        for row in rows:
            del row["subject"], row["sample_id"]
    if reverse: rows.reverse()
    flags = ["--translated"] if translated else []
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], flags, 1)
    assert r["row"] == int(reverse) and r["written"]
    assert fixed[int(reverse)] == dict(rows[int(reverse)], answer="B")
    assert fixed[1-int(reverse)] == other


def test_translated_reordered_options_follow_content(tmp_path, monkeypatch):
    rows = swapped_options(tmp_path, monkeypatch)
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(YO, 3)], ["--translated"], 1)
    assert r["content_proposal"] == [0, 1, 2] and r["id_agreement"] == "option_conflict"
    assert fixed == [dict(rows[0], answer="C")] and r["written"]


@pytest.mark.parametrize("direction", ["forward", "reverse", "option"])
def test_tied_content_abstains_despite_matching_metadata(tmp_path, monkeypatch, direction):
    other = ("toy/3", "Another question", ["u", "v", "w", "x"], 0)
    items = [SUM, other] if direction == "reverse" else [SUM]
    rows = use_items(tmp_path, monkeypatch, items)[:1]
    rows[0].update(question="Question traduite", choices=["douze", "treize", "autre", "quinze"])
    if direction == "forward": rows.append(dict(rows[0], sample_id="toy/test/9", question="Rival"))
    axis = np.eye(6)
    vectors = {mmlu.LN.item_text(x[1], x[2]): axis[5] for x in items}
    for r in rows: vectors[mmlu.LN.item_text(r["question"], r["choices"])] = axis[5]
    vectors.update(zip(SUM[2], axis))
    vectors.update(zip(rows[0]["choices"], axis))
    if direction == "option": vectors["autre"] = axis[1]
    use_vectors(monkeypatch, vectors)
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], ["--translated"], 1)
    assert not r["written"] and fixed == rows
    assert r["reason"] in ("ambiguous_forward_gap", "ambiguous_reverse_gap", "ambiguous_option_alignment",
                           "no_content_match", "weak_option")


def test_literal_option_reordering_ignores_legacy_order_flag(tmp_path, monkeypatch):
    rows = use_items(tmp_path, monkeypatch, [SUM])
    rows[0].update(choices=["12", "14", "13", "15"])
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)],
                          ["--translated", "--canonical-order"], 1)
    assert fixed == [dict(rows[0], answer="C")] and r["written"]


def test_translation_does_not_override_duplicate_options(tmp_path, monkeypatch):
    rows = use_items(tmp_path, monkeypatch, [SUM])
    rows[0].update(question="Quelle valeur ?", choices=["douze", "treize", "autre", "Autre"])
    axis = np.eye(5)
    use_vectors(monkeypatch, {mmlu.LN.item_text(SUM[1], SUM[2]): axis[4],
                              mmlu.LN.item_text(rows[0]["question"], rows[0]["choices"]): axis[4],
                              **dict(zip(SUM[2], axis)), **dict(zip(rows[0]["choices"], axis))})
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], ["--translated"], 1)
    assert r["reason"] == "ambiguous_options"
    assert fixed == rows and not r["written"]


def test_translated_missing_row_does_not_change_row_number_type(tmp_path, monkeypatch):
    items = [SUM, ("toy/3", "A missing question", ["one", "two", "three", "four"], 0)]
    rows = use_items(tmp_path, monkeypatch, items)[:1]
    fixed, report = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(x, 1) for x in items],
                            ["--translated"], 1)
    assert fixed == [dict(rows[0], answer="B")]
    assert type(report[0]["row"]) is int and type(report[0]["id_row"]) is int
    assert report[1]["row"] is None and report[1]["id_row"] is None and not report[1]["written"]


@pytest.mark.parametrize("tau,found", [(None, True), (0.55, True), (0.62, False)])
def test_translation_threshold_controls_both_encoders(tmp_path, monkeypatch, tau, found):
    rows = translated_sum(tmp_path, monkeypatch, 0.59)
    flags = ["--translated"] + ([] if tau is None else ["--tau", str(tau)])
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], flags, 1)
    assert r["tau"] == (tau or 0.55)
    assert r["veto"] == ("agree" if found else "no_proposal")
    assert r["candidate"] == ([0, 1] if found else None)
    assert r["mexma_proposal"] == r["candidate"]
    # A proposed edit can still fail an independent confidence check.
    assert fixed == rows and not r["written"]


@pytest.mark.parametrize("other,reason", [
    ("same", "agree"), ("option", "conflict"), ("row", "conflict"),
    ("missing", "unopposed"), ("different_old_key", "unopposed"),
])
def test_veto_uses_eligible_edits_and_never_overrides_writer(tmp_path, monkeypatch, other, reason):
    rows = translated_sum(tmp_path, monkeypatch, 0.94)
    rows.append(dict(rows[0], question="Another question"))
    original = mmlu.LN.link
    encoders = []

    def link(src, tgt, cfg):
        encoders.append(cfg["encoder"])
        assert cfg["tau"] == 0.55 and cfg["use_block"] is False
        assert set(tgt) == {"tid", "question", "choices"}
        if cfg["encoder"] == "harrier":
            return original(src, tgt, cfg)
        result = original(src, tgt, cfg)
        if other == "missing":
            return result.iloc[:0]
        if other == "option":
            result.at[0, "perm"] = [0, 2, 1, 3]
        if other == "row":
            result.at[0, "tid"] = 1
        if other == "different_old_key":
            result.at[0, "perm"] = [2, 1, 0, 3]
        return result

    monkeypatch.setattr(mmlu.LN, "link", link)
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], ["--translated"], 1)
    assert set(encoders) == {"harrier", "mexma"}
    assert r["veto"] == reason
    if reason == "conflict":
        assert r["reason"] == "mexma_veto" and r["decision"] == "REVIEW"
        assert r["candidate"] is None and not r["written"] and fixed == rows
    else:
        assert r["candidate"] == [0, 1] and r["written"]
        assert fixed == [dict(rows[0], answer="B"), rows[1]]


@pytest.mark.parametrize("baseline", [False, True])
def test_translated_no_automatic_lower_threshold(tmp_path, monkeypatch, baseline):
    rows = translated_sum(tmp_path, monkeypatch, 0.50)
    flags = ["--translated"] + (["--bge-only"] if baseline else [])
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], flags, 1)
    assert fixed == rows and r["link"] is None and not r["written"]
    assert r["tau"] == (0.62 if baseline else 0.55)


@pytest.mark.parametrize("flag", ["--mexma-path", "--harrier-path"])
def test_checkpoints_require_the_dual_matcher(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["lint", "--file", "x", "--translated", "--bge-only", flag, "dir"])
    with pytest.raises(SystemExit) as stop:
        mmlu.main()
    assert stop.value.code == 2


@pytest.mark.parametrize("score,reason", [(0.5, "weak_match"), (0.7, "weak_item")])
def test_lower_tau_never_weakens_content_checks(tmp_path, monkeypatch, score, reason):
    rows = translated_sum(tmp_path, monkeypatch, score)
    fixed, (r,) = run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)],
                          ["--translated", "--tau", "0.45"], 1)
    assert not r["written"] and fixed == rows and r["reason"] == reason


def test_reciprocal_lead_counts_the_strongest_rival():
    assert mmlu.lead(np.array([0.99, 0.98]), 1) == pytest.approx(-0.01)
    assert mmlu.lead(np.array([0.99, 0.98, 0.01]), 0) == pytest.approx(0.01)
    assert mmlu.lead(np.array([0.01, 0.2, 0.98]), 2) == pytest.approx(0.78)
    assert mmlu.lead(np.array([0.42]), 0) is None


@pytest.mark.parametrize("bad_encoder", ["mexma", "harrier"])
def test_encoder_failure_publishes_nothing(tmp_path, monkeypatch, bad_encoder):
    rows = translated_sum(tmp_path, monkeypatch, 0.92)
    real = mmlu.LN.embed

    def embed(texts, name, *args):
        if name == bad_encoder:
            raise OSError("no checkpoint")
        return real(texts, name, *args)

    monkeypatch.setattr(mmlu.LN, "embed", embed)
    with pytest.raises(FileNotFoundError):
        run_cli(tmp_path, monkeypatch, mmlu, rows, [mmlu_record(SUM, 1)], ["--translated"], 2)
    assert not (tmp_path / "fixed.jsonl").exists()
    assert not (tmp_path / "audit.json").exists()
