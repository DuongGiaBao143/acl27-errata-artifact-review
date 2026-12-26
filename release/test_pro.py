"""Independent checks for the public MMLU-Pro archive and same-input comparison."""
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import rebuild_pro as pro


def ledger():
    return json.loads((HERE / "study/pro_grades.json").read_text())


def test_cross_revision_pairs():
    r = pro.verify_pro()
    assert r["items"] == 14 and r["options"] == 138 and r["unique"] == 7
    assert r["redux_overlap"] == {"ok": 6}
    c = r["changes"]
    assert c["linked"] == 47 * 14 and c["null"] == 27
    assert (c["gain"], c["loss"], c["unchanged"]) == (391, 64, 176)
    assert (c["unique_gain"], c["unique_loss"], c["unique_unchanged"]) == (173, 43, 103)
    p = r["paired_with_gemini"]
    assert (p["same"], p["gain"], p["loss"], p["unique_flips"]) == (187, 152, 28, 123)
    assert (p["items"], p["old_files"], p["genetics_flips"], p["gpt4o_flips"]) == (10, 45, 43, 7)
    d = ledger()["outputs"]
    assert d[pro.EXAMPLE]["3011"] == ["old", 1, True]
    assert d[pro.RECENT]["3011"] == ["new", 1, False]
    assert d[pro.EXAMPLE]["6308"] == ["old", -1, True]
    assert d[pro.RECENT]["6308"] == ["new", -1, False]


@pytest.mark.parametrize("engine,tag", [("evalscope", "warm"), ("lighteval", pro.OLD),
                                        ("evalscope", pro.NEW), ("lighteval", pro.NEW)])
def test_mutated_grade(engine, tag):
    d = ledger()
    d["native"][engine]["masks"][tag]["3011"][8] ^= 1
    with pytest.raises(ValueError, match="3011"):
        pro.summarize(d)


def test_swapped_key():
    d = ledger()
    d["outputs"][pro.EXAMPLE]["3011"][0] = "new"
    with pytest.raises(ValueError, match="Archived key"):
        pro.summarize(d)


def test_extraction_requires_unique_id_and_exact_options():
    r = dict(question_id=1, question="q", options=["a", "b"], answer_index=0, answer="A", pred=None)
    def extract(rows):
        return pro.extract(rows, {1: r}, {"1": dict(old="A", new="B", choices=2)})["1"]
    assert extract([r]) == ["A", None]
    assert extract([r, r]) == "duplicate"
    assert extract([{**r, "options": ["b", "a"]}]) == "different_input"
    assert extract([{**r, "question_id": 2}]) == "absent"


def test_offline_corruption(tmp_path):
    name = next(iter(pro.SOURCES))
    (tmp_path / name).write_bytes(b"broken")
    with pytest.raises(ValueError, match=name):
        pro.obtain(tmp_path, name, True)


def test_published_scores_and_controlled_key_switch():
    d = ledger()
    gem = d["leaderboard"][pro.MODELS[pro.RECENT]]
    gpt = d["leaderboard"][pro.MODELS[pro.EXAMPLE]]
    assert gem["counts"]["total"] == [10957, 12020]
    assert gem["missing_by_subject"] == {"engineering": 6, "physics": 5, "law": 1}
    assert not set(map(int, d["items"])).intersection(gem["missing_ids"])
    assert gem["nulls"] == 17 and gem["fallback_hits"] == [1966]
    assert (gem["old_correct"], gem["new_correct"]) == (10958, 10957)
    assert gpt["counts"]["total"] == [8985, 12032]
    assert gpt["nulls"] == 66 and not gpt["fallback_hits"] and not gpt["missing_ids"]
    assert (gpt["old_correct"], gpt["new_correct"]) == (8985, 8992)
    gem["old_correct"] -= 1
    with pytest.raises(ValueError, match="Leaderboard delta"):
        pro.summarize(d)


@pytest.mark.parametrize("gemini", [True, False])
def test_parser_precedence(gemini):
    assert pro.parse_letter("Answer: C. The answer is (D). A", gemini) == "D"
    assert pro.parse_letter("Answer: C. Answer: B.", gemini) == ("C" if gemini else "B")
    assert pro.parse_letter("B\nC", gemini) == "C"
    assert pro.parse_letter("abstain", gemini) is None


def test_replay_checks_subject_scores_and_missing_predictions():
    rows = [dict(question_id=i, category=f"s{i}", question="q", options=["a", "b"],
                 answer="B", answer_index=1, pred="B", model_outputs="answer is B")
            for i in range(14)]
    rows[0].update(pred=None, model_outputs="unknown")
    table = {r["question_id"]: r for r in rows}
    board = {f"S{i}": 1 for i in range(14)}
    board.update(Overall=1)
    summary = {r["category"]: dict(corr=1, wrong=0, acc=1) for r in rows}
    summary["total"] = dict(corr=14, wrong=0, acc=1)
    gem_table = {**table, **{i: dict(category="s0") for i in range(14, 26)}}
    assert pro.replay(pro.RECENT, rows, gem_table, {}, board, summary)["fallback_hits"] == [0]
    with pytest.raises(ValueError, match="Leaderboard S0"):
        pro.replay(pro.EXAMPLE, rows, table, {}, board, None)
    with pytest.raises(ValueError, match="Leaderboard S2"):
        pro.replay(pro.RECENT, rows, gem_table, {}, dict(board, S2=0), summary)
    with pytest.raises(ValueError, match="Summary total"):
        pro.replay(pro.RECENT, rows, gem_table, {}, board, dict(summary, total={}))
    with pytest.raises(ValueError, match="Missing correction"):
        pro.replay(pro.RECENT, rows, gem_table, {"14": {}}, board, summary)
