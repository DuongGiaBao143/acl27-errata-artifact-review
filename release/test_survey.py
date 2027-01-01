"""Offline tests of the Redux survey and the twelve-model replay."""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import redux_survey as rs  # noqa: E402
import readbench_pool as rb  # noqa: E402

FILES = ("redux_survey.csv", "redux_survey_screen.csv", "redux_survey_replay.csv")


def test_survey_counts():
    s = rs.survey()
    assert s["original_basis"] == {"open": 17, "linked code": 4, "text": 2, "replayed": 1}
    assert s["main_n"] == 23
    assert s["basis"] == {"open": 16, "linked code": 4, "text": 2, "replayed": 1}
    assert s["screened"] == {"included": 24, "excluded": 27, "no full text": 2}
    assert s["without_borderline"] == {"open": 15, "linked code": 3, "text": 2, "replayed": 1}
    assert s["count_basis"] == {"NR": 12, "stated": 8, "derived": 1, "dataset": 1, "code": 1}
    assert (s["names_release_2"], s["linked_code_inspected"]) == (8, 8)


def test_main_sample_only_excludes_english_control():
    rows = rs.read(rs.STUDY, "redux_survey.csv")
    assert [r["rank"] for r in rs.main_sample(rows)] == [r["rank"] for r in rows if r["rank"] != "48"]
    assert len(rows) == 24
    rows[0]["scope"] = "English control"
    with pytest.raises(ValueError, match="English control"):
        rs.main_sample(rows)


def test_readbench_rule_is_code_supported_but_figure_is_not_replayed():
    rows = rs.main_sample(rs.read(rs.STUDY, "redux_survey.csv"))
    r, = (r for r in rows if r["rank"] == "43")
    assert (r["support"], r["grade"], r["score"]) == ("code", "B", "−0.85")
    assert r["metric"] == "reported image versus text change"
    assert not r["n"] and r["count_basis"] == "NR"
    for path in ("datagen.py", "data_prep.py", "run_eval.py"):
        assert f"/{path}#L" in r["source_checks"]


def test_readbench_pool_checks_order_keys_and_coverage(tmp_path):
    def sha(s):
        return hashlib.sha256(s.encode()).hexdigest()

    ledger = tmp_path / "ledger.csv"
    options = sha('["a","b","c","d"]')
    ledger.write_text("subject,redux_idx,question_sha256,ordered_options_sha256,published_index,policy_group\n"
                      f"test,0,{sha('Q')},{options},0,single_replacement\n")
    rec = dict(id="mmlu_redux_test_0", category="test", dataset="mmlu_redux", split="test",
               prompt_text="Q", choices=list("abcd"), ground_truth="A")

    def check(records):
        path = tmp_path / "pool.zip"
        with rb.ZipFile(path, "w") as z:
            z.writestr("rendered_images_ft12/mmlu_redux_test/metadata.json", json.dumps(records))
        with rb.ZipFile(path) as z:
            return rb.check_pool(z, ledger)

    assert check([rec]) == {"subjects": 1, "matched_inputs_and_keys": 1,
                            "single_replacements_with_published_key": 1}
    for records in ([], [rec, rec], [dict(rec, ground_truth="B")],
                    [dict(rec, choices=list("bacd"))], [dict(rec, prompt_text="R")]):
        with pytest.raises(ValueError):
            check(records)


def test_twelve_models():
    r = rs.replay_summary()
    assert (r["gains"], r["losses"], r["net"], r["decisions"], r["matched_cells"]) == (737, 190, 547, 64872, 24)
    assert round(r["replace_keys_pp"]["mean"], 4) == 0.8432
    assert round(r["omit_items_pp"]["mean"], 4) == 1.2017
    assert r["reversed_by_keys"] == [["Gemini 4 Carbon", "Gemini 4 Argon"]]
    assert r["reversed_by_omission"] == []


def test_two_published_rules_differ_on_37_rows():
    m = rs.membership()
    assert m["both"] + m["draft_kv_only"] == 5632
    assert m["both"] + m["latentcommbench_only"] == 5659
    assert m["draft_kv_only"] + m["latentcommbench_only"] == 37


@pytest.mark.parametrize("text,letter", [("The answer is B.", 1), ("A or C", 2), ("abcd", -1), (None, -1)])
def test_parser(text, letter):
    assert rs.parse(text) == letter


@pytest.mark.parametrize("name,field,call", [
    ("redux_survey_replay.csv", "gains", rs.replay_summary),
    ("redux_survey.csv", "id", rs.survey),
])
def test_changed_ledger_is_rejected(tmp_path, name, field, call):
    for f in FILES:
        shutil.copy(rs.STUDY / f, tmp_path)
    rows = rs.read(tmp_path, name)
    rows[0][field] = "7"
    with (tmp_path / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(ValueError):
        call(tmp_path)
