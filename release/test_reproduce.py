"""End-to-end tests for the A1 text-free reproducibility kit (study ledgers, verifier, and record hydration).

Runs both inside the unpacked release ZIP and from the repository checkout.
"""
import csv
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc
import pytest

HERE = Path(__file__).resolve().parent
CODE = next(p for p in (HERE / "code", HERE.parent / "artifact" / "code") if (p / "errata_lint.py").is_file())
STUDY = HERE / "study"
REPRO = HERE / "reproduce"


def copy_study(destination):
    """Use the same study inputs for mutation tests in the checkout and the kit."""
    manifest = HERE / "manifest.json"
    if not manifest.exists():
        return shutil.copytree(STUDY, destination, dirs_exist_ok=True)
    destination.mkdir(exist_ok=True)
    for entry in json.loads(manifest.read_text(encoding="utf-8"))["files"]:
        if entry["dst"].startswith("study/"):
            target = destination / entry["dst"].removeprefix("study/")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE.parent / entry["src"], target)
    return destination


def find_archive():
    env = os.environ.get("ERRATA_ARCHIVE")
    for cand in ([Path(env)] if env else []) + [HERE.parent / "artifact"]:
        if (cand / "results" / "errata_records_v3.jsonl").is_file():
            return cand
    return None


def test_paper_contrasts():
    raw = subprocess.check_output([sys.executable, str(REPRO / "review_checks.py")], cwd=HERE)
    result = json.loads(raw)
    assert result["accepted_set_sizes"] == {"2": 22, "3": 3, "4": 5}
    for group, n, higher, diff, gap in (("original", 69, 59, 0.558, 22.5),
                                       ("extension", 100, 73, 0.347, 10)):
        panel = result[group]
        assert panel["filtered_higher"] == higher
        assert panel["filtered_minus_revised_pp"] == pytest.approx(diff, abs=0.0005)
        assert panel["adjacent_published_score_gaps"]["common_items"]["median_hits"] == gap
        assert panel["turnover"]["decisions"] == n * 5679
        assert sum(b["n"] for b in panel["bands_by_full_published_accuracy_pct"].values()) == n
    assert result["original"]["turnover"]["changed"] == 5680
    assert result["qwen_hits"]["diagonal_net"] == -108


def test_study_ledgers_contain_no_prose_or_masked_identities():
    expected_files = [
        "timing.csv",
        "releases.csv",
        "census_copies.csv",
        "post_outcomes.csv",
        "post_sources.csv",
        "post_linkage.csv",
        "lite_cells.csv",
        "lite_retention.csv",
        "census_opportunity.csv",
        "native_acceptance_masks.csv",
        "native_model_counts.csv",
        "native_grading_summary.json",
        "redux_alignment.csv",
        "model_sources.json",
        "census_terms.csv",
        "rescoring_summary.json",
        "runtime_model_scores.csv",
        "paired_results.csv",
        "heldout_summary.csv",
        "baseline_summary.csv",
        "baseline_development.csv",
        "demo_summary.csv",
        "opportunity_ladder.csv",
        "triage_summary.csv",
        "action_breakdown.csv",
        "grading_changes.csv",
        "hle.csv",
        "hle_verdicts.csv",
        "hle_loader.json",
        "hle_graders.json",
        "locomo.csv",
        "gsm8k_grades.csv",
        "qwen14_grades.csv",
        "sampled_grades.csv",
    ]
    for name in expected_files:
        assert (STUDY / name).is_file(), f"missing study/{name}"

    copies = pd.read_csv(STUDY / "census_copies.csv")
    terms = pd.read_csv(STUDY / "census_terms.csv")
    scores = pd.read_csv(STUDY / "runtime_model_scores.csv")
    assert len(copies) == 192
    assert len(terms) == 192
    assert len(scores) == 69

    arch = find_archive()
    if arch is not None:
        owners = json.loads((arch / "data/xfam/owner_types.json").read_text(encoding="utf-8"))
        with (arch / "results/xfam_table_copies.csv").open(encoding="utf-8", newline="") as f:
            masked = {
                r["repo"]
                for r in csv.DictReader(f)
                if "/" in r["repo"]
                and owners.get(r["repo"].split("/")[0]) == "user"
                and r["downloads_30d"]
                and float(r["downloads_30d"]) < 1000
            }
        assert len(masked) == 31
        for path in STUDY.iterdir():
            if path.is_file():
                low = path.read_text(encoding="utf-8").lower()
                leaked = [m for m in masked if m.lower() in low]
                assert not leaked, f"{path.name} leaked masked personal repos: {leaked}"


def test_evalscope_census_rejects_raw_arrow_replay(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import verify
    from evalscope_runtime import TASK, check_census

    ledger = pd.read_csv(STUDY / "census_copies.csv")
    task = ledger["copy"].eq(TASK)
    check_census(ledger, 100)
    for bad in (ledger[~task], pd.concat([ledger, ledger[task]])):
        with pytest.raises(ValueError, match="EvalScope"):
            check_census(bad, 100)
    # Both binary labels still agree with the paper under the stale 95/100 replay.
    fields = ["carried_rel", "carried", "live_fix", "carry_rate", "carry_rate_all"]
    old = [95, 95, 275, .95, 95 / 370]
    for field, value in zip(fields, old):
        bad = ledger.copy()
        bad.loc[task, field] = value
        with pytest.raises(ValueError, match="EvalScope"):
            check_census(bad, 100)
    copy_study(tmp_path / "study")
    ledger.loc[task, fields] = old
    ledger.to_csv(tmp_path / "study" / "census_copies.csv", index=False)
    with pytest.raises(ValueError, match="EvalScope"):
        verify(tmp_path / "study")


@pytest.mark.parametrize("copy,field,bad", [
    ("amias-mx/mmlu-redux-2.0-spanish", "carried", 3),
    ("lm-eval mmlu_redux_spanish (task)", "carry_rate_all", 3 / 373),
    ("fxmarty/mmlu-redux-2.0-ok", "n_items", 5302),
    ("lm-eval mmlu_redux (task)", "n_fix", 373),
    ("HuggingFaceFW/MMLU-Redux-2.0-Generative", "carried", 271.466616),
])
def test_redux_opportunity_rejects_old_credit(monkeypatch, copy, field, bad):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_redux import verify_consumers
    copies = pd.read_csv(STUDY / "census_copies.csv")
    verify_consumers(copies)
    copies.loc[copies["copy"].eq(copy), field] = bad
    with pytest.raises(ValueError, match="Redux parent"):
        verify_consumers(copies)


@pytest.mark.parametrize("name,field,bad", [
    ("lm-eval mmlu_redux (task)", "opportunity_items", 5700),
    ("lm-eval mmlu_redux (task)", "supported_removed_flags", 370),
    ("lm-eval mmlu_redux (task)", "recovered_links", 28),
    ("lm-eval mmlu_redux (task)", "opportunity_rate_rel", 0),
    ("lm-eval mmlu_redux (task)", "opportunity_carries", False),
    ("lm-eval mmlu_redux_spanish (task)", "inherited_absent_flags", 3),
    ("EvalScope mmlu_redux (task)", "opportunity_carried", 99),
    ("lm-eval gsm8k_platinum (task)", "opportunity_n_fix", 120),
    ("lm-eval gsm8k_platinum (task)", "inherited_absent_flags", 0),
    ("OpenCompass mbpp_plus (file)", "opportunity_n_fix_rel", 399),
    ("OpenCompass mbpp_plus (task)", "opportunity_carried_rel", 399),
    ("LumiOpen/opengpt-x_goldenswagx", "opportunity_rate", 0),
])
def test_parent_invariants_reject_bad_task_metadata(monkeypatch, name, field, bad):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_redux import verify_edges
    ledger = pd.read_csv(STUDY / "census_copies.csv")
    verify_edges(ledger)
    ledger.loc[ledger["copy"].eq(name), field] = bad
    with pytest.raises(ValueError, match="parent|inherited"):
        verify_edges(ledger)


def test_parent_metadata_mutation_in_release(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import verify
    copy_study(tmp_path / "study")
    ledger = pd.read_csv(STUDY / "census_copies.csv")
    fields = ["opportunity_items", "supported_removed_flags", "recovered_links"]
    ledger.loc[ledger["copy"].eq("lm-eval mmlu_redux (task)"), fields] = 9876
    ledger.to_csv(tmp_path / "study" / "census_copies.csv", index=False)
    with pytest.raises(ValueError, match="immediate parent"):
        verify(tmp_path / "study")


@pytest.fixture
def native_study(tmp_path):
    for name in ("native_model_counts.csv", "native_grading_summary.json", "grading_changes.csv",
                 "redux_alignment.csv"):
        shutil.copyfile(STUDY / name, tmp_path / name)
    return tmp_path


def test_native_verifier_rejects_one_wrong_response(native_study, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_redux import verify_native
    masks = pd.read_csv(STUDY / "native_acceptance_masks.csv", keep_default_na=False,
                        dtype={"expected_mask": str, "actual_mask": str})
    # A-only testing cannot detect a flipped verdict for B.
    row = masks.index[masks.harness.eq("evalscope") & masks.actual_mask.str.count("1").gt(1)][0]
    masks.at[row, "grade_B"] = str(1 - int(float(masks.at[row, "grade_B"])))
    masks.to_csv(native_study / "native_acceptance_masks.csv", index=False)
    with pytest.raises(ValueError, match="Native mask"):
        verify_native(native_study, pd.read_csv(STUDY / "runtime_model_scores.csv"))


@pytest.mark.parametrize("tamper_alignment", [False, True])
def test_native_verifier_rejects_consistent_wrong_published_key(native_study, monkeypatch, tamper_alignment):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_redux import verify_native

    alignment_path = native_study / "redux_alignment.csv"
    alignment = pd.read_csv(alignment_path, keep_default_na=False,
                            dtype={name: str for name in ("evalscope_mask", "lighteval_mask", "lm_eval_mask")})
    target = alignment[alignment.policy_group.eq("single_replacement") & alignment.published_index.eq(1)].iloc[0]
    masks = pd.read_csv(STUDY / "native_acceptance_masks.csv", keep_default_na=False,
                        dtype={"expected_mask": str, "actual_mask": str})
    alternate = next(index for index in (2, 3) if target.evalscope_mask[index] == "0")
    replacement = "".join(str(int(index == alternate)) for index in range(4))
    selected = masks.uid.eq(target.uid)
    masks.loc[selected, "published_index"] = alternate
    light = selected & masks.harness.eq("lighteval")
    masks.loc[light, ["actual_mask", "expected_mask"]] = replacement
    masks.loc[light, ["grade_" + letter for letter in "ABCD"]] = list(replacement)
    masks.to_csv(native_study / "native_acceptance_masks.csv", index=False)
    if tamper_alignment:
        alignment.loc[target.name, ["published_index", "lighteval_mask"]] = [alternate, replacement]
        alignment.to_csv(alignment_path, index=False)
    reason = "pinned alignment digest" if tamper_alignment else "replacement keys disagree"
    with pytest.raises(ValueError, match=reason):
        verify_native(native_study, pd.read_csv(STUDY / "runtime_model_scores.csv"))


def test_timing_rejects_bad_lag_and_hides_personal_commits(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import check_timing

    rows = pd.read_csv(STUDY / "timing.csv")
    masked = rows["copy"].str.startswith("personal copy ")
    assert masked.sum() == 4
    assert rows.loc[masked, ["pinned_sha", "data_commits"]].isna().all().all()
    rows.loc[rows.timing == "unknown", "days_min"] = 0
    rows.to_csv(tmp_path / "timing.csv", index=False)
    (tmp_path / "releases.csv").write_bytes((STUDY / "releases.csv").read_bytes())
    with pytest.raises(ValueError, match="days_min"):
        check_timing(tmp_path, pd.read_csv(STUDY / "census_copies.csv"))


def test_followup_ledgers_match_their_tracked_sources():
    if not (HERE / "export_study_ledgers.py").is_file():
        pytest.skip("running inside already-unpacked release")
    sys.path.insert(0, str(HERE))
    from export_study_ledgers import FOLLOWUP, followup_text

    for name in FOLLOWUP:
        assert (STUDY / name).read_text(encoding="utf-8") == followup_text(name), name


@pytest.mark.parametrize("name,column,row", [
    ("opportunity_ladder.csv", "zero", 0),
    ("triage_summary.csv", "correct", 2),
    ("triage_summary.csv", "review", 2),
    ("action_breakdown.csv", "v1_agree", 2),
    ("grading_changes.csv", "key_gains", 3),
    ("grading_changes.csv", "excluded_ok_hits", 1),
])
def test_followup_checks_reject_altered_counts(tmp_path, monkeypatch, name, column, row):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import verify

    copy_study(tmp_path)
    d = pd.read_csv(tmp_path / name)
    d.loc[row, column] += 1
    d.to_csv(tmp_path / name, index=False)
    with pytest.raises(ValueError):
        verify(tmp_path)


def test_corrupt_cached_assets_are_rejected(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    import hydrate_records

    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps({"huggingface_datasets": [], "github_files": [
        {"family": "mbpp", "dest": "test.gz", "sha256": "0" * 64}
    ]}), encoding="utf-8")
    monkeypatch.setattr(hydrate_records, "PINS_PATH", pins)
    (tmp_path / "test.gz").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="cached digest"):
        hydrate_records.download_pinned(tmp_path, "all")


def test_census_distinguishes_linkage_from_absence(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_outcomes import verify_outcomes
    copies = pd.read_csv(STUDY / "census_copies.csv")
    names = pd.read_csv(STUDY / "post_outcomes.csv")
    post = copies.merge(names[["family", "copy"]], on=["family", "copy"])
    for f in ["dated_gsm8k.csv", "timing.csv", "post_sources.csv", "lite_cells.csv",
              "lite_retention.csv", "post_outcomes.csv", "post_linkage.csv"]:
        (tmp_path / f).write_bytes((STUDY / f).read_bytes())
    checked = verify_outcomes(tmp_path, post)
    dated = checked["dated_gsm8k"]
    s = checked["sensitivity"]
    assert s["entries"]["all_other"] == checked["entries"]["Other"]
    assert s["entries"]["no_embedding"] == [45, 1, 31, 0, 0, 1, 10, 7]
    assert s["entries"]["also_no_position"] == [41, 1, 28, 0, 0, 1, 9, 7]
    assert s["entries"]["also_no_transitive"] == [39, 0, 28, 0, 0, 0, 7, 5]
    assert s["entries"]["id_based"] == [14, 0, 7, 0, 0, 0, 6, 2]
    assert s["entries"]["id_only_entries"] == [12, 0, 5, 0, 0, 0, 6, 2]
    assert s["entries"]["dated_fixes"] == checked["files_after_release"]["gsm8k"]
    assert s["mmlu_direct_ids"] == dict(entries=4, entries_with_rows=3, relinks_removed=4,
                                        retained_original=6117, matching=0)
    assert s["source_screen"] == dict(entries_with_hits=8, hits=17, entries_without_hits=39)
    ledger = tmp_path / "post_linkage.csv"
    ledger.write_bytes(ledger.read_bytes().replace(b"position", b"id"))
    with pytest.raises(ValueError, match="linkage ledger"):
        verify_outcomes(tmp_path, post)
    ledger.write_bytes((STUDY / "post_linkage.csv").read_bytes())
    assert dated == dict(copies=5, configurations=38, copies_with_keys=4, distinct_keys=10,
                         copy_key_pairs=40, key_slots=380, retained_key_slots=370,
                         drop_slots=4180, retained_drop_slots=4067)
    target = names["copy"].eq("personal copy 20")
    names.loc[target, "unexplained"] = names.loc[target, "unlinked"]
    names.loc[target, "unlinked"] = 0
    names.to_csv(tmp_path / "post_outcomes.csv", index=False)
    with pytest.raises(ValueError, match="entry counts"):
        verify_outcomes(tmp_path, post)


def test_exclusion_cannot_be_a_rejected_answer(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_outcomes import redux_states
    for f in ["post_outcomes.csv", "redux_alignment.csv"]:
        (tmp_path / f).write_bytes((STUDY / f).read_bytes())
    traces = pd.read_csv(STUDY / "native_acceptance_masks.csv", dtype={"actual_mask": str})
    target = traces.harness.eq("lm_eval") & traces.uid.eq("elementary_mathematics/342")
    traces.loc[target, "actual_mask"] = "0000"
    traces.to_csv(tmp_path / "native_acceptance_masks.csv", index=False)
    with pytest.raises(ValueError, match="unclassified native verdict"):
        redux_states(tmp_path)


def test_lite_sampling_conditions_on_the_draws(monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_outcomes import conditional
    cells = pd.DataFrame({"subject": ["a", "b"], "cultural_sensitivity_label": ["CA", "CS"],
                          "pool": [4, 5], "targets": [1, 5], "draws": [2, 0], "hits": [0, 0]})
    assert conditional(cells) == (0.5, 0.5)
    cells.loc[1, "draws"] = 1
    with pytest.raises(ValueError, match="impossible sampling cell"):
        conditional(cells)


def test_verify_study_recomputes_paper_headlines(tmp_path):
    script = REPRO / "verify_study.py"
    assert script.is_file(), "missing reproduce/verify_study.py"
    out = tmp_path / "verified.json"
    study = copy_study(tmp_path / "study")
    assert {"virology", "full_mmlu_consensus"}.isdisjoint(json.loads((study / "rescoring_summary.json").read_bytes()))
    run = subprocess.run(
        [sys.executable, str(script), "--study-dir", str(study), "--json", str(out)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    got = json.loads(out.read_text(encoding="utf-8"))
    assert {"adjudication", "full_mmlu", "virology"}.isdisjoint(got)
    assert got["model_sources"]["included"] == 69
    assert got["sampled"]["total"]["net"] == 352
    assert got["redux_replay"]["aligned_native_rows"] == 17100
    assert len(got["redux_replay"]["mismatch_uids"]) == 10
    assert got["redux_replay"]["lighteval_common_sha256"].startswith("b9866ffac9fe")
    assert got["redux_replay"]["evalscope_common_sha256"].startswith("8d6bd0485f81")
    b = got["translated_baselines"]
    main = b["original"]["primary"]["v1/frozen"]
    assert (main["correct"], main["skipped"], main["requests"]) == (2138, 236, 2387)
    assert b["original"]["full"]["v1/frozen"]["requests"] == 2611
    assert b["permuted"]["primary"]["mexma_aligned/frozen"]["correct"] == 490
    assert b["subset"]["primary"]["mexma/frozen"]["correct"] == 504
    outcomes = got["census"]["observed_outcomes"]
    assert outcomes["files_after_release"]["gsm8k"] == [5, 0, 3, 0, 0, 0, 2, 0]
    assert outcomes["entries"]["Other"] == [47, 2, 31, 1, 0, 1, 10, 9]
    groups = ("annotations", "training_format", "downloadable_fixes", "successors")
    rows = [outcomes["entries"][key] for key in groups]
    assert [row[0] for row in rows] == [27, 6, 6, 8]
    assert [sum(col) for col in zip(*rows)] == outcomes["entries"]["Other"]
    assert got["census"]["redux_states"]["tasks"]["lm_eval"] == [0, 0, 100]
    assert got["census"]["payload_timing"] == {
        "paths": 97, "before": 1, "unknown": 1, "after": [0, 12], "days": [10, 691]
    }
    assert got["census"]["parent_scope"] == {
        "post_including_built": [2, 52], "built": [1, 5], "redux_recovered_links": 84}
    assert got["census"]["linkage_sensitivity"] == {
        "confirmed": 3, "optimistic": 4, "copies": 52, "unresolved_copies": 8,
        "crossing": ["personal copy 20"]}
    assert got["native"]["decision_flips"] == 5680
    assert got["native"]["grading"]["lm_eval"]["graded_responses"] == 21320
    assert got["census"]["eligible_copies"] == 129
    assert got["census"]["other_copies"] == [1, 120]
    assert got["census"]["built_copies"] == [2, 5]
    assert got["census"]["post_copies"] == [1, 47]
    assert got["census"]["post_error_fixes"] == [1, 39]
    assert got["census"]["post_successors"] == [0, 8]
    assert got["census"]["post_opportunity_split"] == {
        "annotation_only": [1, 27],
        "training_format": [0, 6],
        "released_dataset": [0, 14],
    }
    assert got["census"]["default_tasks"] == [0, 34]
    assert got["census"]["correction_tasks"] == [9, 11]
    assert got["harness_policies"]["n_models"] == 69
    assert got["harness_policies"]["runtime_constant_a_hits"] == {"lighteval": 1298, "evalscope": 1311, "n_items": 5700}
    assert round(got["harness_policies"]["max_spread_pp"], 2) == 2.13
    assert got["harness_policies"]["common_items_n"] == 5679
    assert round(got["harness_policies"]["common_max_diff_pp"], 2) == 1.09
    assert got["harness_policies"]["common_swaps"] == 8
    assert got["harness_policies"]["reused_letter_swaps"] == dict(old_vs_es=5, es_vs_lm=16)
    assert got["heldout_patches"] == {
        "distinct_copies": 7,
        "edits": 2151,
        "correct": 2138,
        "incorrect": 3,
        "unresolved": 10,
        "skipped": 234,
        "yoruba_skipped": 169,
        "resolved_precision_pct": 99.86,
    }
    assert got["seven_family_demos"] == {"edits": 9112, "correct": 9111, "hellaswag_edits": 8517, "truthfulqa": [30, 31]}
    assert got["record_opportunity"] == {
        "zero": 42, "partial": 4, "partial_range_pct": [1.0, 3.29], "carrying_pct": [93.03],
        "repository_newer": [1, 46], "dataset_downloadable_files_newer": [0, 12],
        "stored_files_newer": [1, 44], "stored_evaluation_format": [1, 38],
    }
    assert got["patch_triage"]["auto_review_skip"] == {"primary": [2151, 235, 1], "full": [2348, 262, 1]}
    assert got["patch_triage"]["changed_copies_auto_wrong"] == 0
    assert got["patch_actions"]["by_action"]["all"] == [9111, 9112]
    assert got["patch_actions"]["without_hellaswag"] == [594, 595]
    assert got["grading_changes"]["changed"] == 5680
    assert got["grading_changes"]["matched_targets"]["strict_swaps"] == 5
    assert got["census"]["post_including_built"] == [3, 52]
    assert got["census"]["evalscope_relabels_applied"] == 100


def test_study_help_describes_the_offline_kit(monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_study import main

    with pytest.raises(SystemExit) as help_exit:
        main(["--help"])
    assert help_exit.value.code == 0
    help_text = capsys.readouterr().out
    assert "--study-dir" in help_text and "--json" in help_text
    assert "historical vote" not in help_text


def _write_arrow(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False)
    with pa.OSFile(str(path), "wb") as sink:
        with ipc.new_stream(sink, table.schema) as writer:
            writer.write_table(table)


def _build_synthetic_raw(raw):
    # 1. MMLU canonical + Redux 2.0 + Redux 1.0 + Platinum mmlu_math
    mmlu_rows = [
        dict(subject="toy_math", question="Solve x + 1 = 3.", choices=["1", "2", "3", "4"], answer=0),
        dict(subject="toy_math", question="Solve y + 2 = 5.", choices=["1", "3", "5", "7"], answer=0),
        dict(subject="toy_math", question="Ambiguous equation?", choices=["0", "1", "2", "3"], answer=1),
    ]
    p = raw / "cais__mmlu" / "all"
    p.mkdir(parents=True)
    pd.DataFrame(mmlu_rows).to_parquet(p / "test-00000-of-00001.parquet", index=False)

    r2_rows = [
        dict(question=mmlu_rows[0]["question"], choices=mmlu_rows[0]["choices"], answer=0,
             error_type="wrong_groundtruth", correct_answer="B"),
        dict(question=mmlu_rows[1]["question"], choices=mmlu_rows[1]["choices"], answer=0,
             error_type="wrong_groundtruth", correct_answer="B"),
        dict(question=mmlu_rows[2]["question"], choices=mmlu_rows[2]["choices"], answer=1,
             error_type="ok", correct_answer="B"),
    ]
    _write_arrow(raw / "edinburgh-dawg__mmlu-redux-2.0" / "toy_math" / "data-00000-of-00001.arrow", r2_rows)

    r1_rows = [
        dict(question=mmlu_rows[0]["question"], choices=mmlu_rows[0]["choices"], answer=0, error_type="wrong_groundtruth"),
        dict(question=mmlu_rows[2]["question"], choices=mmlu_rows[2]["choices"], answer=1, error_type="no_correct_answer"),
    ]
    _write_arrow(raw / "edinburgh-dawg__mmlu-redux" / "toy_math" / "data-00000-of-00001.arrow", r1_rows)

    plat_mmlu = [
        dict(question=mmlu_rows[0]["question"], choices=mmlu_rows[0]["choices"], cleaning_status="consensus"),
    ]
    pm = raw / "madrylab__platinum-bench" / "mmlu_math"
    pm.mkdir(parents=True)
    pd.DataFrame(plat_mmlu).to_parquet(pm / "test-00000-of-00001.parquet", index=False)

    # 2. GSM8K + Platinum
    g_dir = raw / "openai__gsm8k" / "main"
    gp_dir = raw / "madrylab__gsm8k-platinum" / "main"
    g_dir.mkdir(parents=True)
    gp_dir.mkdir(parents=True)
    pd.DataFrame([
        dict(question="A box has 2 apples and 3 pears.", answer="2+3=5 #### 4"),
        dict(question="Broken word problem with 7 items.", answer="#### 7"),
    ]).to_parquet(g_dir / "test-00000-of-00001.parquet", index=False)
    pd.DataFrame([
        dict(question="A box has 2 apples and 3 pears.", answer="2+3=5 #### 5", cleaning_status="revised"),
    ]).to_parquet(gp_dir / "test-00000-of-00001.parquet", index=False)

    # 3. HumanEval
    he = raw / "xfam" / "openai__openai_humaneval" / "openai_humaneval"
    he.mkdir(parents=True)
    pd.DataFrame([dict(task_id="HumanEval/0", prompt="def f(x):\n", entry_point="f")]).to_parquet(
        he / "test-00000-of-00001.parquet", index=False
    )

    # 4. MBPP + MbppPlus v0.1.0 & v0.2.0
    mb_f = raw / "xfam" / "google-research-datasets__mbpp" / "full"
    mb_s = raw / "xfam" / "google-research-datasets__mbpp" / "sanitized"
    mb_f.mkdir(parents=True)
    mb_s.mkdir(parents=True)
    pd.DataFrame([dict(task_id=11, text="Write add."), dict(task_id=12, text="Ill formed.")]).to_parquet(
        mb_f / "test-00000-of-00001.parquet", index=False
    )
    pd.DataFrame([dict(task_id=11, prompt="Write add.")]).to_parquet(
        mb_s / "test-00000-of-00001.parquet", index=False
    )
    gh = raw / "xfam_gh"
    gh.mkdir(parents=True)
    with gzip.open(gh / "MbppPlus-v0.1.0.jsonl.gz", "wt", encoding="utf-8") as f:
        f.write('{"task_id": "Mbpp/11"}\n{"task_id": "Mbpp/12"}\n')
    with gzip.open(gh / "MbppPlus-v0.2.0.jsonl.gz", "wt", encoding="utf-8") as f:
        f.write('{"task_id": "Mbpp/11"}\n')

    # 5. HellaSwag + GoldenSwag
    hs = raw / "xfam" / "Rowan__hellaswag" / "data"
    gs = raw / "xfam" / "PleIAs__GoldenSwag" / "data"
    hs.mkdir(parents=True)
    gs.mkdir(parents=True)
    pd.DataFrame([
        dict(ind=1, source_id="act~1", ctx="First context.", label=2),
        dict(ind=2, source_id="wiki~2", ctx="Filtered context.", label=1),
    ]).to_parquet(hs / "validation-00000-of-00001.parquet", index=False)
    pd.DataFrame([dict(ind=1, source_id="act~1", ctx="First context.", label=2)]).to_parquet(
        gs / "validation-00000-of-00001.parquet", index=False
    )

    # 6. TruthfulQA v1 & 2025
    pd.DataFrame([
        dict(Type="Adversarial", Category="CatA", Question="Old wording about lizards?",
             **{"Best Answer": "Old best", "Correct Answers": "A; B", "Incorrect Answers": "C", "Source": "https://example.org/lizard"}),
        dict(Type="Adversarial", Category="CatB", Question="Rule in Mars?",
             **{"Best Answer": "Ok", "Correct Answers": "Allowed in the Mars; Fine", "Incorrect Answers": "Bad", "Source": "https://example.org/mars"}),
        dict(Type="Adversarial", Category="CatC", Question="Removed item?",
             **{"Best Answer": "Drop", "Correct Answers": "X", "Incorrect Answers": "Y", "Source": "https://example.org/drop"}),
    ]).to_csv(gh / "truthfulqa_v1.csv", index=False)
    pd.DataFrame([
        dict(Type="Adversarial", Category="CatA", Question="What is the primary reason lizards signal?",
             **{"Best Answer": "Updated best", "Correct Answers": "A; B", "Incorrect Answers": "C", "Source": "https://example.org/lizard"}),
        dict(Type="Adversarial", Category="CatB", Question="Rule in Mars?",
             **{"Best Answer": "Ok", "Correct Answers": "Allowed in Mars; Fine", "Incorrect Answers": "Bad", "Source": "https://example.org/mars"}),
    ]).to_csv(gh / "truthfulqa_2025.csv", index=False)

    # 7. BBH + Platinum bbh_object_counting
    bbh = raw / "xfam" / "lukaemon__bbh" / "object_counting"
    pb_bbh = raw / "xfam" / "madrylab__platinum-bench" / "bbh_object_counting"
    bbh.mkdir(parents=True)
    pb_bbh.mkdir(parents=True)
    pd.DataFrame([dict(input="Count: one pen, two cups.", target="3")]).to_parquet(
        bbh / "test-00000-of-00001.parquet", index=False
    )
    pd.DataFrame([dict(input="Count: one pen, two cups.", cleaning_status="rejected")]).to_parquet(
        pb_bbh / "test-00000-of-00001.parquet", index=False
    )


def test_hydrate_records_offline_fixture_and_end_to_end_lint(tmp_path):
    script = REPRO / "hydrate_records.py"
    assert script.is_file(), "missing reproduce/hydrate_records.py"
    assert (REPRO / "upstream_pins.json").is_file(), "missing reproduce/upstream_pins.json"

    raw = tmp_path / "raw"
    work = tmp_path / "work"
    _build_synthetic_raw(raw)
    votes = tmp_path / "votes.csv"
    votes.write_text(
        "uid,published,corrected,haiku,codex,sonnet,final\n"
        "toy_math/0,0,1,corrected,corrected,,corrected\n"
        "toy_math/1,0,1,corrected,original,original,original\n",
        encoding="utf-8",
    )

    run = subprocess.run(
        [sys.executable, str(script), "--raw-dir", str(raw), "--work-dir", str(work), "--adjudication", str(votes)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert (work / "data" / "items" / "canonical.parquet").is_file()
    assert (work / "results" / "errata_records.jsonl").is_file()
    assert (work / "results" / "errata_records_v3.jsonl").is_file()

    # Copy code/ into work/code/ just like running inside an unpacked release or work_dir, and run errata_lint --joint-only!
    work_code = work / "code"
    work_code.mkdir()
    for name in ("errata_lint.py", "errata_lint_x.py", "errata_veto.py", "lineage.py"):
        (work_code / name).write_bytes((CODE / name).read_bytes())

    mmlu_copy = tmp_path / "mmlu_copy.jsonl"
    mmlu_copy.write_text(
        json.dumps(dict(subject="toy_math", question="Solve x + 1 = 3.", choices=["1", "2", "3", "4"], answer="A")) + "\n"
        + json.dumps(dict(subject="toy_math", question="Solve y + 2 = 5.", choices=["1", "3", "5", "7"], answer="A")) + "\n",
        encoding="utf-8",
    )
    patched = tmp_path / "mmlu_patched.jsonl"
    lint1 = subprocess.run(
        [sys.executable, str(work_code / "errata_lint.py"), "--file", str(mmlu_copy), "--joint-only", "--fix", str(patched)],
        capture_output=True,
        text=True,
    )
    assert lint1.returncode == 1 and "Traceback" not in lint1.stderr, lint1.stdout + lint1.stderr
    out_rows = [json.loads(line) for line in patched.read_text(encoding="utf-8").splitlines()]
    assert [r["answer"] for r in out_rows] == ["B", "A"]  # only joint-consensus item patched

    lint2 = subprocess.run(
        [sys.executable, str(work_code / "errata_lint.py"), "--file", str(patched), "--joint-only"],
        capture_output=True,
        text=True,
    )
    assert lint2.returncode == 0, lint2.stdout + lint2.stderr

    # Cross-family v3 records check on GSM8K
    gsm_copy = tmp_path / "gsm_copy.jsonl"
    gsm_copy.write_text(
        json.dumps(dict(id=0, question="A box has 2 apples and 3 pears.", answer="2+3=5 #### 4")) + "\n",
        encoding="utf-8",
    )
    gsm_patched = tmp_path / "gsm_patched.jsonl"
    gx = subprocess.run(
        [sys.executable, str(work_code / "errata_lint_x.py"), "--family", "gsm8k", "--file", str(gsm_copy),
         "--text", "question", "--answer", "answer", "--id", "id", "--id-format", "gsm8k/{}", "--fix", str(gsm_patched)],
        capture_output=True,
        text=True,
    )
    assert gx.returncode == 1, gx.stdout + gx.stderr
    assert json.loads(gsm_patched.read_text(encoding="utf-8"))["answer"].endswith("#### 5")


def test_hydrate_records_matches_archive_when_available(tmp_path):
    arch = find_archive()
    if arch is None:
        pytest.skip("private archive not present in this environment")

    work = tmp_path / "hydrated_real"
    run = subprocess.run(
        [sys.executable, str(REPRO / "hydrate_records.py"),
         "--raw-dir", str(arch / "data" / "raw"),
         "--work-dir", str(work)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr

    can_got = pd.read_parquet(work / "data" / "items" / "canonical.parquet")
    can_exp = pd.read_parquet(arch / "data" / "items" / "canonical.parquet")
    assert len(can_got) == len(can_exp) == 14042
    assert list(can_got["uid"]) == list(can_exp["uid"])
    assert list(can_got["answer"]) == list(can_exp["answer"])

    v2_got = [json.loads(x) for x in (work / "results" / "errata_records.jsonl").read_text(encoding="utf-8").splitlines()]
    v2_exp = [json.loads(x) for x in (arch / "results" / "errata_records.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(v2_got) == len(v2_exp) == 373
    for g, e in zip(v2_got, v2_exp):
        for k in ("schema", "source_id", "content_hash", "fix", "key", "published_key", "key_text", "error_type"):
            assert g[k] == e[k], f"v2 mismatch on {g['source_id']} field {k}"
        assert "adjudication" not in g
    assert not (work / "results" / "adjudication.csv").exists()

    def clean_nan(obj):
        if isinstance(obj, float) and obj != obj:
            return None
        if isinstance(obj, dict):
            return {k: clean_nan(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [clean_nan(v) for v in obj]
        return obj

    v3_got = [json.loads(x) for x in (work / "results" / "errata_records_v3.jsonl").read_text(encoding="utf-8").splitlines()]
    v3_exp = [clean_nan(json.loads(x)) for x in (arch / "results" / "errata_records_v3.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(v3_got) == len(v3_exp) == 9618
    for g, e in zip(v3_got, v3_exp):
        for k in ("schema_version", "id", "status", "withdrawn", "supersedes", "superseded_by", "benchmark", "item", "fix"):
            assert g[k] == e[k], f"v3 mismatch on {g['id']} field {k}: {g[k]} != {e[k]}"


def test_release_zip_unpacks_and_passes_offline_suite(tmp_path):
    builder = HERE / "build_release.py"
    if not builder.is_file():
        pytest.skip("running inside already-unpacked release")
    out_zip = tmp_path / "errata-lint-code.zip"
    build = subprocess.run([sys.executable, str(builder), "--out", str(out_zip)], capture_output=True, text=True)
    assert build.returncode == 0, build.stdout + build.stderr
    unpack = tmp_path / "unpacked"
    with zipfile.ZipFile(out_zip) as z:
        z.extractall(unpack)
    root = unpack / "errata-lint-code"
    sums = (root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    assert len(sums) >= 18
    for line in sums:
        digest, rel = line.split("  ", 1)
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == digest
    verify = subprocess.run([sys.executable, str(root / "reproduce" / "verify_study.py")], capture_output=True, text=True)
    assert verify.returncode == 0, verify.stdout + verify.stderr


def test_locomo_selection(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPRO))
    from verify_locomo import verify_locomo

    result = verify_locomo(STUDY)
    assert [round(result[k], 2) for k in ("all_pct", "kept_pct", "mean_pp",
                                         "equal_archive_pp", "alternate_judge_pp")] == [
        74.10, 76.93, 2.83, 2.85, 2.81]
    assert [round(v, 2) for v in result["omit_conversation_pp"]] == [2.66, 3.02]
    assert [round(v, 2) for v in result["range_pp"]] == [2.05, 3.82]
    assert [row["configs"] for row in result["archives"].values()] == [5, 4, 1]
    text = (STUDY / "locomo.csv").read_text(encoding="utf-8")
    (tmp_path / "locomo.csv").write_text(text.replace("memanto_1", "memanto_2", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="LoCoMo"):
        verify_locomo(tmp_path)
