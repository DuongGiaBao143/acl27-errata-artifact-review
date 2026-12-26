import csv
import hashlib
import json
import sys
from pathlib import Path
from shutil import copyfile

import pytest

HERE = Path(__file__).resolve().parent
STUDY = HERE / "study"
sys.path.insert(0, str(HERE / "reproduce"))
sys.path.insert(0, str(HERE / "reproduce" / "hle"))
import graders  # noqa: E402
import replay  # noqa: E402
from verify_hle import compare_verdicts, rank_changes, verify_hle  # noqa: E402
from verify_subjects import verify_subjects  # noqa: E402


def test_extraction_coverage():
    report = verify_hle(STUDY)["keys"]
    coverage = report["extraction_coverage"]
    rows = list(coverage["by_configuration"].values())
    pooled = coverage["pooled"]
    assert len(rows) == 42
    assert (pooled["n"], pooled["both"], pooled["neither"]) == (3738, 1865, 61)
    for name, expected in [("evalchemy", (3672, 1882, 869, 1013, 76, 89)),
                           ("alphadiana", (1870, 877, 873, 4, 1, 85))]:
        row = pooled[name]
        valid = [r[name]["valid"] for r in rows]
        assert (row["valid"], row["net_hits"], row["shared_net"], row["exclusive_net"],
                min(valid), max(valid)) == expected
        for group in rows + [pooled]:
            part = group[name]
            assert part["coverage_pct"] * part["conditional_net_pct"] / 100 == pytest.approx(
                100 * part["net_hits"] / group["n"])
        assert 100 * row["net_hits"] / (42 * 2158) == pytest.approx(report["rankings"][name]["mean_pp"])


def test_hle():
    result = verify_hle(STUDY)
    assert result["loader"]["inspect_default"] == 668
    assert (result["configs"], result["models"], result["up"], result["down"]) == (42, 24, 40, 2)
    assert result["reversals"] == [50, 861]
    keys = ("all_pct", "gold_pct", "mean_pp", "median_pp", "equal_model_pp")
    assert [round(result[key], 2) for key in keys] == [6.26, 11.06, 4.80, 3.23, 5.14]
    assert [round(value, 2) for value in result["range_pp"]] == [-0.18, 21.20]
    replacements = result["keys"]
    fields = ("items", "pairs", "original_hits", "revised_hits", "unparsed", "net_hits")
    assert [replacements[field] for field in fields] == [89, 3738, 283, 2177, 72, 1894]
    assert round(replacements["mean_pp"], 2) == 2.09
    saved = replacements["against_saved"]
    assert saved["pairs"] == 3738 and saved["saved_yes"] == 285
    assert saved["original"] == dict(gains=0, losses=2, same=3736, mean_pp=-200/(42*2158))
    assert saved["revised"] == dict(gains=2177, losses=285, same=1276, mean_pp=189200/(42*2158))
    assert saved["saved_yes_other"] == saved["saved_yes_unparsed"] == 1
    assert [round(value, 2) for value in replacements["range_pp"]] == [1.20, 2.69]
    rankings = replacements["rankings"]
    expected = {"letters": (2.09, 43, 17, True, True), "evalchemy": (2.08, 48, 19, True, True),
                "alphadiana": (0.97, 59, 38, False, False)}
    for name, (shift, reversals, margin, order, members) in expected.items():
        values = rankings[name]
        assert round(values["mean_pp"], 2) == shift
        assert values["reversals"] == [reversals, 861]
        assert values["reversal_max_margin"] == margin
        assert (values["top_ten_order_kept"], values["top_ten_members_kept"]) == (order, members)
    assert [rankings[key] for key in ("verdict_hits", "reversed_under_all", "reversed_under_any")] == [285, 11, 96]
    fields = ("verdict_hits", "reversed_under_all", "reversed_under_any")
    methods = ("letters", "evalchemy", "alphadiana")
    # One extraction on all 483 items with a parsed option, then only answers valid under both graders.
    for name, counts, reversals, margins in (("consistent", [2020, 0, 79], [45, 39, 31], [16, 19, 31]),
                                             ("both_valid", [1279, 67, 69], [69, 67, 69], [41, 42, 41])):
        values = rankings[name]
        assert [values[key] for key in fields] == counts
        assert [values[key]["reversals"] for key in methods] == [[k, 861] for k in reversals]
        assert [values[key]["reversal_max_margin"] for key in methods] == margins
    assert rankings["both_valid"]["responses"] == {"replaced": 1865, "unchanged": 9022}
    graders = result["graders"]
    fields = ("shared_letter_disagreements", "replaced_grades", "unchanged_grades")
    assert [graders[field] for field in fields] == [2460, 3738, 16548]
    assert graders["shared_letters"]["unchanged_disagreements"] == 0


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"], ids=["lf", "crlf"])
def test_hle_checkout(tmp_path, newline):
    for name in ("hle.csv", "hle_loader.json", "hle_graders.json", "hle_verdicts.csv"):
        data = (STUDY / name).read_bytes().replace(b"\r\n", b"\n")
        (tmp_path / name).write_bytes(data.replace(b"\n", newline))
    assert verify_hle(tmp_path) == verify_hle(STUDY)
    ledger = tmp_path / "hle.csv"
    ledger.write_bytes(ledger.read_bytes().replace(b",73,575,24", b",74,575,24", 1))
    with pytest.raises(ValueError, match="Unexpected HLE ledger hash"):
        verify_hle(tmp_path)


def test_paired_verdicts_are_not_inferred_from_equal_totals():
    keys = {"x": ("A", "C"), "y": ("B", "D")}
    predictions = {"x": {"judge_response": {"correct": "no", "model_answer": "(A)"}},
                   "y": {"judge_response": {"correct": "yes", "model_answer": None}}}
    rows = list(replay.key_replay(predictions, keys, "model"))
    panels = {"model": (2, 1, 0, 1)}
    saved = {"model": {"verdicts": 1}}
    assert compare_verdicts(rows, panels, saved)["original"] == dict(
        gains=1, losses=1, same=0, mean_pp=0)
    with pytest.raises(ValueError, match="verdict record"):
        compare_verdicts([rows[0], rows[0]], panels, saved)
    with pytest.raises(ValueError, match="archived margins"):
        compare_verdicts(rows[:1], panels, saved)


@pytest.mark.parametrize("field", ["status", "preserved_counts", "retained_ordered_ids_sha256"])
def test_hle_loader_tampering(tmp_path, field):
    for name in ("hle.csv", "hle_loader.json"):
        copyfile(STUDY / name, tmp_path / name)
    path = tmp_path / "hle_loader.json"
    loader = json.loads(path.read_text(encoding="utf-8"))
    if field == "preserved_counts":
        loader[field]["answer_exact_with_whitespace"] -= 1
    else:
        loader[field] = "FAIL" if field == "status" else "0" * 64
    path.write_text(json.dumps(loader, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected HLE loader hash"):
        verify_hle(tmp_path)


def test_rank_changes_uses_one_extraction():
    # The saved verdict credits the first configuration, while its letter earns nothing under either key.
    # Adding the key difference to the verdict total would report a reversal where the letters start tied.
    totals = [10, 9, *range(8, 0, -1)]
    flipped, _ = rank_changes(totals, [1] + [0] * 9, [(0, 0), (0, 2)] + [(0, 0)] * 8)
    assert flipped == set()
    flipped, summary = rank_changes(totals, [0] * 10, [(0, 0), (0, 2)] + [(0, 0)] * 8)
    assert flipped == {(0, 1)} and summary["reversal_max_margin"] == 1
    assert summary["top_ten_members_kept"] and not summary["top_ten_order_kept"]


def test_hle_grader_tampering(tmp_path):
    for name in ("hle.csv", "hle_loader.json", "hle_graders.json"):
        copyfile(STUDY / name, tmp_path / name)
    path = tmp_path / "hle_graders.json"
    path.write_bytes(path.read_bytes().replace(b"2177", b"2176"))
    with pytest.raises(ValueError, match="Unexpected HLE graders hash"):
        verify_hle(tmp_path)


def test_grader_sources(tmp_path):
    sources = json.loads((HERE / "reproduce/hle/grader_sources.json").read_text(encoding="utf-8"))
    recorded = json.loads((STUDY / "hle_graders.json").read_text(encoding="utf-8"))["sources"]
    assert {name: source["revision"] for name, source in sources.items()} == {
        name: recorded[name] for name in ("evalchemy", "alphadiana")}
    for source in sources.values():
        for name in source["files"]:
            path = tmp_path / source["directory"] / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Pinned source changed"):
        graders.fetch(tmp_path)


@pytest.mark.parametrize("value, expected", [("B", "B"), ("(C) text", "C"), ("", "None"), (None, "None")])
def test_shared_letter(value, expected):
    assert graders.shared_letter({"judge_response": {"model_answer": value}}) == "Answer: " + expected


def test_subjects():
    result = verify_subjects(STUDY)
    assert result["single_replacements"] == {"virology": 33, "college_chemistry": 21}
    expected = {
        "original": (69, [1.372, 1.046, 0.889], [0.767, 0.417, 0.375], 0.247),
        "extension": (100, [1.031, 0.797, 0.672], [0.655, 0.376, 0.345], 0.203),
    }
    ranges = {
        "original": {"filter_pp": [0.73, 2.28], "target_pp": [0.27, 1.59]},
        "extension": {"filter_pp": [0.55, 1.70], "target_pp": [0.24, 1.33]},
    }
    for panel, (size, filters, targets, key_only) in expected.items():
        values = result[panel]
        scopes = values["scopes"]
        assert values["models"] == size
        assert [round(s["filter_pp"], 3) for s in scopes.values()] == filters
        assert [round(s["target_pp"], 3) for s in scopes.values()] == targets
        assert [s["common"] for s in scopes.values()] == [5679, 5582, 5484]
        assert round(scopes["omit_virology_college_chemistry"]["key_only_pp"], 3) == key_only
        for contrast in ("filter_pp", "target_pp"):
            low, high = values["resampling"][contrast]
            assert low < scopes["full"][contrast] < high
            assert [round(low, 2), round(high, 2)] == ranges[panel][contrast]


def test_subject_tampering(tmp_path):
    path = tmp_path / "redux_alignment.csv"
    with (STUDY / path.name).open(encoding="utf-8", newline="") as source:
        header = source.readline()
        first = source.readline()
        with path.open("w", encoding="utf-8", newline="") as target:
            target.write(header + first + first + source.read())
    with pytest.raises(AssertionError, match="Duplicate subject alignment item"):
        verify_subjects(tmp_path)


@pytest.mark.parametrize("change", ["none", "image", "free-form", "question", "original-question",
                                   "original-answer", "missing-original", "same-key", "lowercase",
                                   "multi-letter", "gold"])
def test_membership_replacement_filters(change):
    base = [False, "A", "multipleChoice", "Question (A) first (B) second"]
    row = dict(Verified_Classes="Revision subset", answer="B", question=base[3])
    meta = dict(original_answer="A", original_question=base[3])
    if change == "image":
        base[0] = True
    elif change == "free-form":
        base[2] = "exactMatch"
    elif change == "question":
        row["question"] = "Question (B) second (A) first"
    elif change == "original-question":
        meta["original_question"] = "Rewritten question"
    elif change == "original-answer":
        meta["original_answer"] = "C"
    elif change == "missing-original":
        del meta["original_answer"]
    elif change in ("same-key", "lowercase", "multi-letter"):
        row["answer"] = {"same-key": "A", "lowercase": "b", "multi-letter": "BC"}[change]
    elif change == "gold":
        row["Verified_Classes"] = "Gold subset"
    assert replay.eligible_replacement(base, row, meta) == (change == "none")


def test_membership_export_only(tmp_path, monkeypatch, capsys):
    # Only ID/indicator columns may leave alignment, even if input data contains other fields.
    rows = [dict(id="public-b", gold=0, is_image=0, revised_text_mcq=1),
            dict(id="public-a", gold=1, is_image=1, revised_text_mcq=0)]
    cache = tmp_path / "cache"

    def align(cache_dir):
        assert cache_dir == cache
        return {}, set(), {}, rows

    monkeypatch.setattr(replay, "aligned_membership", align)
    monkeypatch.setattr(sys, "argv", ["replay.py", "--membership-only", "--cache-dir", str(cache),
                                     "--out", str(tmp_path)])
    replay.main()
    summary = json.loads(capsys.readouterr().out)
    assert summary["gold_image"]["n"] == summary["revised_text_mcq"]["n"] == 1
    output = tmp_path / "hle_membership.csv"
    expected = b"id,gold,is_image,revised_text_mcq\npublic-a,1,1,0\npublic-b,0,0,1\n"
    assert output.read_bytes() == expected
    replay.write_membership(output, list(reversed(rows)))
    assert output.read_bytes() == expected
    with output.open(newline="", encoding="utf-8") as stream:
        assert tuple(csv.DictReader(stream).fieldnames) == replay.MEMBERSHIP_FIELDS
    with pytest.raises(ValueError):
        replay.write_membership(output, [{**rows[0], "question": "Must not be exported"}])


def test_membership_local_parquet_validation(tmp_path, monkeypatch):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    dataset = ("test/public", "pinned-revision")
    directory = tmp_path / "datasets--test--public/snapshots/pinned-revision/data"
    directory.mkdir(parents=True)
    path = directory / "fixture.parquet"
    pq.write_table(pa.table({"id": ["public-id"], "indicator": [1]}), path)
    monkeypatch.setattr(replay, "PARQUET_SHA256", {path.name: hashlib.sha256(path.read_bytes()).hexdigest()})
    # A hub import would fail: explicit cache mode must remain usable without that dependency.
    monkeypatch.setitem(sys.modules, "huggingface_hub", None)
    assert list(replay.read_dataset(dataset, {path.name}, ["id", "indicator"], tmp_path)) == [
        {"id": "public-id", "indicator": 1}]
    with pytest.raises(ValueError, match="Unexpected dataset files"):
        list(replay.read_dataset((dataset[0], "missing-revision"), {path.name}, ["id"], tmp_path))
    path.write_bytes(path.read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="Dataset hash mismatch"):
        list(replay.read_dataset(dataset, {path.name}, ["id"], tmp_path))
    pq.write_table(pa.table({"id": ["duplicate", "duplicate"]}), path)
    monkeypatch.setitem(replay.PARQUET_SHA256, path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="Invalid or duplicate dataset ID"):
        list(replay.read_dataset(dataset, {path.name}, ["id"], tmp_path))
