"""Tests for the paired MBPP+ replay. These tests do not execute model programs."""
import csv
import json
from pathlib import Path
import shutil
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import verify_mbpp as mbpp
import verify_mbpp_extra as extra
import mbpp_sources
import verify_plus as plus
sys.path.insert(0, str(HERE / "reproduce/mbpp_exec"))
import run


@pytest.fixture(scope="module")
def result():
    return mbpp.verify_mbpp(HERE / "study")


def test_main_contrasts(result):
    m = result["full"]
    assert (m["n"], m["lm"], m["first3"], m["basic"], m["scope"]) == (1134, 948, 948, 950, 796)
    assert (m["lost"], m["gained"], m["changed_tasks"], m["delta_pp"]) == (153, 1, 80, -13.4039)
    assert m["first_three_disagreements"] == 0
    assert m["traces"] == {"0000": 182, "0010": 3, "0011": 1, "1100": 2, "1110": 151, "1111": 795}
    assert m["augmented_losses"] == 154 and m["assertion_tasks"] == 58
    assert m["reasons_for_1110"]["AssertionError"] == 111 and m["timeout_rows"] == 2
    assert set(result["examples"]["118"].values()) == {"1110", "1111"}
    assert result["examples"]["118"]["reference"] == "1111"
    assert result["examples"]["98"]["q4"] == "0011"
    assert result["examples"]["787"]["q3"] == result["examples"]["787"]["q17"] == "1100"


@pytest.mark.parametrize("tag,lm,scope,lost,gained", [
    ("q3", 315, 264, 51, 0), ("q17", 285, 237, 48, 0), ("q4", 348, 295, 54, 1),
    ("q3_stored", 169, 153, 16, 0), ("q17_stored", 280, 234, 46, 0), ("q4_stored", 296, 263, 34, 1),
])
def test_table(result, tag, lm, scope, lost, gained):
    row = result["panels"][tag]
    assert (row["n"], row["lm"], row["scope"], row["lost"], row["gained"]) == (378, lm, scope, lost, gained)


def test_sensitivity(result):
    stored, transfer = result["stored"], result["transfer"]
    assert (stored["n"], stored["lm"], stored["scope"], stored["delta_pp"]) == (1134, 745, 650, -8.3774)
    assert (transfer["n"], transfer["lm"], transfer["scope"], transfer["delta_pp"]) == (498, 359, 326, -6.6265)
    for key, n, shifts in (("no_examples", 375, [-13.60, -12.80, -14.13]),
                           ("reference_passes_all", 373, [-13.40, -12.60, -13.94])):
        rows = [result["sensitivity"][k][key] for k in mbpp.FULL]
        assert all(r["n"] == n for r in rows)
        assert [round(r["delta_pp"], 2) for r in rows] == shifts


def test_common_extraction():
    fence = chr(96) * 3
    code = "def f(x): return x\n"
    sample = f"prior text</think>\n{fence}python\nassert f(1)\n{fence}\n{fence}py\n{code}{fence}"
    assert mbpp.extract(sample) == (code, "first_function_block")
    assert mbpp.extract("malformed") == ("malformed", "unfenced")


@pytest.mark.parametrize("file", ["mbpp_paired.csv", "mbpp_sources.json"])
def test_changed_files_rejected(tmp_path, file):
    for name in ["mbpp_paired.csv", "mbpp_sources.json"]:
        shutil.copyfile(HERE / "study" / name, tmp_path / name)
    mbpp.verify_mbpp(tmp_path)
    with (tmp_path / file).open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="SHA-256"):
        mbpp.verify_mbpp(tmp_path)


def test_missing_or_duplicate():
    with (HERE / "study/mbpp_paired.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with pytest.raises(ValueError, match="Duplicate pair"):
        mbpp.index(rows + [rows[-1]])
    with pytest.raises(ValueError, match="Unpaired archive"):
        mbpp.index([r for r in rows if (r["panel"], r["task"]) != ("q3", "118")])
    with pytest.raises(ValueError, match="Wrong MBPP"):
        mbpp.index(rows[:-1])


@pytest.fixture(scope="module")
def extension():
    return extra.verify_mbpp_extra(HERE / "study")


def test_distinct_programs(result, extension):
    for report, expected in [(result, (949, 137, 1, -14.3309, 79, 30)),
                             (extension, (2187, 292, 0, -13.3516, 100, 60))]:
        counts = report["distinct_programs"]
        fields = ("n", "lost", "gained", "delta_pp", "loss_tasks", "top_ten_losses")
        assert tuple(counts[k] for k in fields) == expected
        assert sum(counts["losses_per_task"].values()) == counts["lost"]


def test_six_archives(extension):
    m = extension["full"]
    assert (m["n"], m["lm"], m["first3"], m["basic"], m["scope"]) == (2268, 1928, 1928, 1929, 1632)
    assert (m["lost"], m["gained"], m["delta_pp"], m["changed_tasks"]) == (296, 0, -13.0511, 100)
    assert (m["augmented_losses"], m["augmented_gains"], m["basic_to_full_pp"]) == (297, 0, -13.0952)
    assert m["traces"] == {"0000": 339, "0010": 1, "1110": 296, "1111": 1632}
    assert (m["reasons_for_1110"]["AssertionError"], m["assertion_tasks"]) == (203, 68)
    assert m["reasons_for_1110"]["timed out"] == 13 and m["timeout_rows"] == 15
    assert m["first_three_disagreements"] == 0
    assert extension["changed_in_k_of_six"][6] == 15
    assert [x[:3] for x in extension["control_differences"]] == [
        ["deepseek-v3.1", 300, "0010"]]
    g = extension["greedy"]
    assert (g["n"], g["lost"], g["gained"], g["delta_pp"]) == (1134, 147, 0, -12.963)


@pytest.mark.parametrize("name,lm,scope,pp", [
    ("claude-haiku-4.5", 346, 294, -13.76), ("gemini-2.5-flash-lite", 344, 297, -12.43),
    ("gpt-4o-mini", 325, 277, -12.70), ("kimi-k2", 342, 283, -15.61),
    ("deepseek-v3.1", 334, 276, -15.34), ("llama3b-sft-step13", 237, 205, -8.47),
])
def test_six_table_rows(extension, name, lm, scope, pp):
    r = extension["panels"][name]
    assert (r["n"], r["lm"], r["scope"], r["lost"], r["gained"]) == (378, lm, scope, lm - scope, 0)
    assert round(r["delta_pp"], 2) == pp


def test_common_ids_and_row_masks(extension):
    s = extension["sensitivity"]
    for k, n, pp in (("reference_passes_all", 2238, -12.7346), ("literal_tasks", 2160, -12.5463),
                     ("without_timeouts_or_dependencies", 2252, -12.5666)):
        assert (s[k]["n"], s[k]["delta_pp"]) == (n, pp)
    order = extension["order"]
    assert order["full"]["strict_reversals"] == [
        ["claude-haiku-4.5", "gemini-2.5-flash-lite", [2, 2, 2, -3]],
        ["gpt-4o-mini", "deepseek-v3.1", [-9, -9, -10, 1]]]
    assert order["common_clean"]["n_per_archive"] == 368
    assert len(order["common_clean"]["strict_reversals"]) == 2
    subset = order["reference_pass"]
    assert subset["n_per_archive"] == 373 and len(subset["strict_reversals"]) == 1
    assert subset["counts"]["gpt-4o-mini"]["scope"] == subset["counts"]["deepseek-v3.1"]["scope"] == 275


def test_diagnostics_stay_separate(extension):
    p = extension["panels"]
    assert sum(r["n"] for r in p.values()) == 3909
    assert p["deepseek-v3.1-thinking"]["gained"] == 1
    assert p[extra.BASE]["lm"] == p[extra.BASE]["scope"] == 2
    assert sum(p[k]["n"] for k in extra.PPE) == 507
    assert extension["function_block"][extra.LLAMA]["n"] == 377
    assert set(extra.MAIN).isdisjoint(extra.PPE) and set(extra.MAIN).isdisjoint(extra.DIAGNOSTICS)


@pytest.mark.parametrize("file", ["mbpp_extra.csv", "mbpp_extra_sources.json"])
def test_extra_digest_before_fetch(tmp_path, file):
    for name in ["mbpp_extra.csv", "mbpp_extra_sources.json"]:
        shutil.copyfile(HERE / "study" / name, tmp_path / name)
    with (tmp_path / file).open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="SHA-256"):
        extra.verify_mbpp_extra(tmp_path, check_sources=True)


def test_wrong_archive_or_sign():
    with (HERE / "study/mbpp_extra.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with pytest.raises(ValueError, match="Unpaired archive"):
        extra.index([r for r in rows if (r["panel"], r["task"]) != ("gpt-4o-mini", "721")])
    loss = next(r for r in rows if r["panel"] in extra.MAIN and r["changed"] == "-1")
    loss["changed"] = "1"
    with pytest.raises(ValueError, match="Wrong signed change"):
        extra.index(rows)


def test_source_checks_detect_tampering(monkeypatch):
    import io
    with pytest.raises(ValueError, match="Duplicate source ID"):
        mbpp_sources.by_task([{"task_id": 7}, {"task_id": "Mbpp/7"}])
    monkeypatch.setattr(mbpp_sources, "urlopen", lambda *a, **kw: io.BytesIO(b"b"))
    with pytest.raises(ValueError, match="Wrong source bytes"):
        mbpp_sources.public_bytes({"url": "dummy", "sha256": mbpp.digest("a"), "bytes": 1})
    doc = {"test_list": ["a", "b", "c"], "test_imports": [], "test": "d"}
    row = {"response_sha256": mbpp.digest("x"), "solution_sha256": mbpp.digest("x"),
           "extraction": "as_archived", "lm_program": mbpp.digest("y")}
    with pytest.raises(ValueError, match="Mismatch for"):
        mbpp.check_source_row({"tag": {7: row}}, {7: doc}, "tag", 7, "x", "x", "as_archived")


@pytest.fixture(scope="module")
def ledgers():
    return run.released()


def replayed(ledgers):
    """Pretend that a repeat returned exactly the released verdicts."""
    fields = [arm + suffix for arm in mbpp.ARMS for suffix in ("", "_reason", "_program")]
    return {(int(r["task"]), r["solution_sha256"]): {f: int(r[f]) if f in mbpp.ARMS else r[f] for f in fields}
            for rows in ledgers.values() for r in rows}


def test_repeat_comparison_lists_changes(ledgers):
    observed = replayed(ledgers)
    same = run.compare_repeat(ledgers, observed)
    assert same["verdict_differences"] == same["reason_differences"] == [] and same["rows"] == 7059
    assert (same["three_qwen"]["lost"], same["three_qwen"]["gained"], same["six_other"]["lost"]) == (153, 1, 296)
    row = next(r for r in ledgers["mbpp_extra.csv"] if r["panel"] == "gpt-4o-mini" and r["changed"] == "-1")
    key = int(row["task"]), row["solution_sha256"]
    shared = sum(r["panel"] in extra.MAIN and (int(r["task"]), r["solution_sha256"]) == key
                 for r in ledgers["mbpp_extra.csv"])
    observed[key].update(scope=1, scope_reason="passed")
    changed = run.compare_repeat(ledgers, observed)
    assert ["gpt-4o-mini", key[0], "scope", row["scope_reason"], "passed"] in changed["verdict_differences"]
    assert changed["six_other"]["lost"] == 296 - shared
    observed[key]["scope_program"] = "0" * 64
    with pytest.raises(ValueError, match="Different test program"):
        run.compare_repeat(ledgers, observed)


def test_released_repeats(ledgers):
    report = json.loads((HERE / "study/mbpp_repeats.json").read_text(encoding="utf-8"))
    assert report["distinct_programs"] == len(run.wanted(ledgers)) == 5376
    assert len(report["repeats"]) == 3
    assert report["programs_changing_between_repeats"] == 0
    released = run.compare_repeat(ledgers, replayed(ledgers))
    for repeat in report["repeats"]:
        assert [part["programs"] for part in repeat["runs"]] == [5376, 5376]
        assert {key: repeat[key] for key in released} == released


def test_plus_pairs():
    data = plus.verify_plus(HERE / "study")
    mb, he = data["mb"], data["he"]
    for result, expected in ((mb, [(147, 0, 70), (168, 11, 84), (21, 11, 16)]),
                             (he, [(0, 12, 5), (3, 9, 5), (6, 0, 2)])):
        assert [(x["lost"], x["gained"], x["distinct"]) for x in result["pairs"].values()] == expected
        for pair, totals in result["pairs"].items():
            for k in ("n", "lost", "gained", "disagree", "first", "second"):
                assert totals[k] == sum(p[pair][k] for p in result["by_archive"].values())
    assert (mb["joint"], mb["oc_vs_joint"], mb["extra_only_ids"], mb["scope_extra_only"]) == (851, 7, 6, 2)
    assert mb["extract_changes"] == 4 and mb["outside_timeouts"]["disagree"] == 139
    assert (he["same_scripts"], he["joint"], he["oc_vs_joint"], he["lm_timeouts"]) == (492, 423, 0, 14)
    assert he["outside_timeouts"]["n"] == 478 and not he["outside_timeouts"]["disagree"]
    assert he["scope_oc_ids"] == ["HumanEval/21", "HumanEval/39"]


@pytest.mark.parametrize("bad", ["plus_sources.json", "plus_pairs.csv", "mbpp_repeats.json"])
def test_plus_corruption(tmp_path, bad):
    for name in ["plus_sources.json", "plus_pairs.csv", "mbpp_repeats.json", "mbpp_extra.csv"]:
        shutil.copyfile(HERE / "study" / name, tmp_path / name)
    with (tmp_path / bad).open("ab") as f:
        f.write(b"x")
    with pytest.raises(ValueError, match="Unexpected SHA-256"):
        plus.verify_plus(tmp_path)


def test_preload_control():
    provenance = json.loads((HERE / "study/mbpp_repeats.json").read_text())["provenance"]
    assert len(provenance["import_probe"]) == 6
    checks = provenance["preload_check"]["repeats"]
    assert len(checks) == 3
    for check in checks:
        assert check["changes"] == [["gpt-4o-mini", 721, 0, 1, "failed", "passed"]]
        assert not check["reasons"]
