"""The readback check is independent of the CLI's own change count."""
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import write_copies as wc
import verify_writes as vw


def dump(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


@pytest.mark.parametrize("before,after", [("B", "C"), (1, 2), ("1", "2")])
def test_typed_key_only(tmp_path, before, after):
    row = {"answer": before, "id": "001", "choices": ["x", "y", "z", "w"]}
    path = dump(tmp_path / "result", [row | {"answer": after}])
    assert wc.readback([row], path, "answer", {0: (1, 2)}) == {0}


@pytest.mark.parametrize("after", [
    [], [{"answer": "C"}, {"answer": "C"}], [{"answer": "A"}],
    [{"answer": 2}], [{"answer": "B"}], [{"answer": "C", "extra": 1}],
])
def test_refuses_bad_patch(tmp_path, after):
    with pytest.raises(ValueError):
        wc.readback([{"answer": "B"}], dump(tmp_path / "result", after), "answer", {0: (1, 2)})


def test_only_exact_judgment_is_used():
    ref = dict(suite="freedom", uid="u", language="Hindi")
    marks = {("Hindi", "u", 4, 1): (True, False)}
    assert wc.assess(ref, (4, 1), marks) == "wrong_option"
    assert wc.assess(ref, (4, 0), marks) == "unjudged"
    assert wc.assess(ref, (5, 1), marks) == "unjudged"
    assert wc.assess(ref, None, marks) == "skipped"


def test_report_and_file_must_agree(tmp_path):
    refs, marks = wc.references(HERE / "study")
    key = "freedom", "Hindi"
    base = dict(matcher="harrier_mexma_veto", tau=0.55, policy="full", decision="REVIEW",
                written=False, candidate=None, reason="example", veto=None, orig_label=0)
    report = [dict(base, uid=u, fix="relabel", fixed_label=int(ref["ref_key"]))
              for u, ref in refs[key].items()]
    report.extend(dict(base, uid=f"unused/{i}", fix="drop") for i in range(273))
    report[0].update(row=0, candidate=[0, 1], content_proposal=[0, 0, 1],
                     decision="AUTO", written=True, reason=None)
    report[1].update(row=1, candidate=[1, 1], content_proposal=[1, 0, 1])
    source = [{"answer": "A"}, {"answer": "A"}]
    path = dump(tmp_path / "result", [{"answer": "B"}, source[1]])
    def check():
        return wc.audit(key, source, report, path, refs[key], marks)
    summary = wc.summarize(check())
    assert (summary["proposed"], summary["written"], summary["withheld"]) == (2, 1, {"example": 1})
    report[1].update(written=True)
    with pytest.raises(ValueError):
        check()
    report[1].update(written=False)
    dump(path, [{"answer": "B"}, {"answer": "B"}])
    with pytest.raises(ValueError):
        check()


def test_order_must_match_reference():
    row = dict(id="subject/test/5", answer="A")
    ref = {"subject/5": dict(ref_row="0", known="True")}
    wc.check_order("okapi", [row], ref, {"subject/5": 0})
    with pytest.raises(ValueError):
        wc.check_order("okapi", [row, row], ref, {"subject/5": 0})


def test_recorded_writer_results():
    result = vw.verify()
    ids, model = result["structural"], result["model"]
    assert (ids["requests"], ids["proposed"], ids["written"], ids["changed_proposals"]) == (
        4700, 3179, 1980, 17)
    assert ids["written_outcomes"]["correct"] == 1979
    assert ids["written_outcomes"]["wrong_question"] == 1
    assert ids["withheld_outcomes"] == {"correct": 1189, "wrong_option": 9, "unresolved": 1}
    assert (model["requests"], model["proposed"], model["written"],
            model["changed_proposals"]) == (600, 565, 374, 4)
    assert model["written_outcomes"]["correct"] == 374
    assert model["withheld_outcomes"] == {"correct": 187, "wrong_question": 3, "wrong_option": 1}
    assert ids["source_items"]["proposed"]["distinct_disagreements"] == 8
    assert model["source_items"]["proposed"]["distinct_disagreements"] == 4
    union = result["source_union"]
    assert union["requests"] == union["proposed"]["covered"] == 100
    assert union["proposed"]["distinct_disagreements"] == 11
    assert union["proposed"]["repeated"] == {"high_school_biology/114": 3, "virology/62": 2}
    assert union["written"] == dict(covered=88, disagreements=1, distinct_disagreements=1,
                                    repeated={})


def test_writer_ledger_rejects_missing_repeated_and_inconsistent_edits():
    study = HERE / "study"
    refs, marks = wc.references(study)
    rows = json.loads((study / "third_party_writes.json").read_text(encoding="utf-8"))
    row = next(r for r in rows if r["written"] is not None)
    for subset, error in [([row], "Incomplete"), ([row, row], "repeated"),
                          ([row | {"decision": "REVIEW"}], "decision"),
                          ([row | {"written_outcome": "skipped"}], "outcome")]:
        with pytest.raises(ValueError, match=error):
            vw.check_rows(subset, refs, marks)
