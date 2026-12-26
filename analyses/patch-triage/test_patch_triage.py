"""Offline checks for the patch-triage aggregates. No private file is needed.

  python -m pytest analyses/patch-triage/test_patch_triage.py

To rebuild from the private inputs and compare byte for byte, run this file with
  --private --files <artifacts> --archive <snapshot>/artifact
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from triage import NATURAL, OUTCOMES, REASONS, decide, edit


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


SUMMARY = read(HERE / "results/policy_comparison_summary.csv")
DETAIL = read(HERE / "results/policy_by_action_and_lang.csv")
TAU = read(HERE / "results/threshold_062_vs_065.csv")
FORMS = read(HERE / "results/human_policy_evaluation.csv")
NUMBERS = json.loads((HERE / "results/triage_numbers.json").read_text(encoding="utf-8"))
AUDIT = json.loads((HERE / "results/provenance_audit.json").read_text(encoding="utf-8"))
LEDGER = [r for r in read(ROOT / "analyses/patch-precision/results/heldout_ledger.csv") if r["config"] in NATURAL]
BASELINE = read(ROOT / "release/study/baseline_summary.csv")


def pick(rows, **want):
    found = [r for r in rows if all(r[k] == v for k, v in want.items())]
    assert len(found) == 1, (want, len(found))
    return found[0]


def row(row=5, old=1, new=3, action="relabel", status="UNFORWARDED", edited=True):
    return dict(row=row, old=old, new=new, action=action, status=status, edited=edited)


NONE = row(row=None, old=None, new=None, status="absent", edited=False)


# ---------------------------------------------------------------- the rule
def test_auto_needs_the_same_row_key_and_action():
    drop = row(new=None, action="drop")
    assert decide(row(), row()) == decide(drop, drop) == ("AUTO", "agree")
    for other in (row(row=6), row(new=2), row(old=0)):
        assert decide(row(), other) == ("REVIEW", "disagree_row_or_key")


def test_one_sided_edits_go_to_review():
    assert decide(row(), NONE) == ("REVIEW", "only_v1_edits")
    assert decide(NONE, row()) == ("REVIEW", "only_id_edits")


def test_skip_reasons_need_both_methods_to_agree():
    still = lambda status, at=5: row(row=at, new=1, status=status, edited=False)
    assert decide(NONE, NONE) == ("SKIP", "absent")
    assert decide(still("forwarded"), still("forwarded")) == ("SKIP", "already_corrected")
    assert decide(still("changed"), still("changed")) == ("SKIP", "changed_key")
    for other in (NONE, still("forwarded"), still("changed", 6)):
        assert decide(still("changed"), other) == ("SKIP", "mixed_status")


def test_verdicts_cannot_change_a_decision():
    good, bad = dict(row(), outcome="correct"), dict(row(), outcome="wrong_question")
    assert decide(good, good) == decide(bad, bad) == decide(row(), row())


def test_incomplete_edits_are_rejected():
    for broken in (row(row=None), row(old=None), row(new=None), row(action="drop")):
        with pytest.raises(ValueError):
            edit(broken)


# ---------------------------------------------------------------- the census
def test_every_row_adds_up():
    for r in SUMMARY + DETAIL:
        n = {k: int(r[k]) for k in ("requests", "auto", "review", "skip", *OUTCOMES)}
        assert n["auto"] + n["review"] + n["skip"] == n["requests"]
        assert sum(n[k] for k in OUTCOMES) == n["auto"]
        if r["method"] == "consensus":
            assert sum(int(r["review_" + k]) for k in REASONS["REVIEW"]) == n["review"]
            assert sum(int(r["skip_" + k]) for k in REASONS["SKIP"]) == n["skip"]
        else:
            assert n["review"] == 0


def test_copies_and_actions_sum_to_the_total():
    for policy, size in (("primary", 2387), ("full", 2611)):
        for method in ("id_position", "v1_0.65", "consensus"):
            rows = [r for r in DETAIL if r["request_policy"] == policy and r["method"] == method]
            total = pick(rows, copy="ALL", action="all")
            assert int(total["requests"]) == size
            for k in ("requests", "auto", "review", "skip", *OUTCOMES):
                assert int(total[k]) == sum(int(r[k]) for r in rows if r["copy"] != "ALL" and r["action"] == "all")
                assert int(total[k]) == sum(int(r[k]) for r in rows if r["copy"] == "ALL" and r["action"] != "all")
    assert {r["copy"] for r in DETAIL} == {"ALL", *NATURAL}


def test_both_baselines_match_the_released_summary():
    cohorts = {"natural_7": None, "zh_ko_natural": "{}", "shuffled_ids_kept": "{}_shuffle",
               "shuffled_20pct_removed_ids_kept": "{}_subset", "subset_options_permuted_ids_kept": "{}_permuted"}
    methods = {"id_position": ("id", "fixed"), "v1_0.65": ("v1", "frozen")}
    for r in SUMMARY:
        if r["cohort"] in cohorts and r["method"] in methods:
            name = cohorts[r["cohort"]]
            copies = NATURAL if name is None else [name.format(c) for c in
                                                   (("zh", "ko") if r["copy"] == "ALL" else (r["copy"],))]
            method, setting = methods[r["method"]]
            got = [pick(BASELINE, config=c, method=method, setting=setting, policy=r["request_policy"], action="all")
                   for c in copies]
            for ours, theirs in (("requests", "requests"), ("auto", "edits"), *((k, k) for k in OUTCOMES)):
                assert int(r[ours]) == sum(int(x[theirs]) for x in got), (r["cohort"], r["copy"], ours)


def test_gate_keeps_every_primary_v1_edit():
    """On the seven natural copies the gate adds no filter to V1 in the primary policy."""
    v1 = pick(SUMMARY, cohort="natural_7", request_policy="primary", method="v1_0.65")
    gate = pick(SUMMARY, cohort="natural_7", request_policy="primary", method="consensus")
    assert [gate[k] for k in ("auto", *OUTCOMES)] == [v1[k] for k in ("auto", *OUTCOMES)] == ["2151", "2138", "3", "0", "10"]
    assert (gate["review_only_id_edits"], gate["review"], gate["skip_changed_key"]) == ("235", "235", "1")
    assert NUMBERS["gate_effect_on_v1_edits"]["primary"]["moved_to_review"] == 0
    assert NUMBERS["gate_effect_on_v1_edits"]["full"]["moved_to_review"] == 1


def test_auto_frame_rebuilds_from_the_tracked_ledger():
    edits = sorted(f"{r['config']}|{r['correction_id']}" for r in LEDGER
                   if r["policy"] == "primary" and r["threshold"] == "0.65" and r["verdict"] != "skipped")
    frame = NUMBERS["v2_frames"]["A_auto"]
    assert (len(edits), hashlib.sha256("\n".join(edits).encode()).hexdigest()) == (frame["size"], frame["sha256"])


def test_skip_totals_reconcile():
    skipped = sum(r["policy"] == "primary" and r["threshold"] == "0.65" and r["verdict"] == "skipped" for r in LEDGER)
    assert skipped == NUMBERS["skip_reconciliation"]["heldout_ledger_skips"] == 234
    assert NUMBERS["skip_reconciliation"]["v1_not_edited"] == skipped + len(
        NUMBERS["skip_reconciliation"]["omitted_from_ledger"]) == 236


def test_auto_never_writes_a_wrong_edit_under_stress():
    stress = [r for r in SUMMARY if r["cohort"] != "natural_7"]
    assert len({r["cohort"] for r in stress}) == 9
    for r in stress:
        if r["method"] == "consensus":
            assert r["wrong_question"] == r["wrong_option"] == r["unresolved"] == "0"
            if r["cohort"].startswith(("ids_missing", "stale")):
                assert r["auto"] == "0"
        if r["method"] == "v1_0.65":  # V1 alone is also clean here, so the gate only guards against ID
            assert r["wrong_question"] == r["wrong_option"] == "0"
    bad = lambda cohort, kind: int(pick(stress, cohort=cohort, copy="ALL", request_policy="primary",
                                        method="id_position")[kind])
    assert bad("subset_options_permuted_ids_kept", "wrong_option") == 11
    assert bad("stale_row_numbers_shuffle", "wrong_question") == 165
    assert bad("stale_row_numbers_subset", "wrong_question") == 135


# ---------------------------------------------------------------- thresholds
def test_thresholds_match_the_tracked_ledger():
    for tau in ("0.62", "0.65"):
        for policy in ("primary", "full"):
            for copy in NATURAL:
                rows = [r for r in LEDGER if (r["config"], r["threshold"], r["policy"]) == (copy, tau, policy)]
                ours = pick(TAU, tau=tau, request_policy=policy, copy=copy, action="all")
                assert int(ours["edits"]) == sum(r["verdict"] != "skipped" for r in rows)
                assert int(ours["correct"]) == sum(r["verdict"] == "correct" for r in rows)


def test_threshold_moves():
    moves = NUMBERS["threshold_moves_0.65_to_0.62"]
    assert moves["primary"]["edited_only_at_0.62"] == 43 and moves["full"]["edited_only_at_0.62"] == 51
    for policy in moves:
        assert moves[policy]["edited_only_at_0.62:wrong_question"] == 1
        assert not {"edited_only_at_0.65", "edited_at_both_different"} & set(moves[policy])


def test_named_cases():
    cases = {(c["correction"], c["request_policy"]): c for c in NUMBERS["named_cases"]}
    hindi = cases["logical_fallacies/93", "primary"]
    assert (hindi["v1@0.62"]["row"], hindi["id"]["row"], hindi["v1@0.65"]["edited"]) == (6706, 6765, False)
    assert hindi["gate@0.62"] == "REVIEW/disagree_row_or_key"
    assert cases["abstract_algebra/24", "primary"] == dict(
        copy="yo", correction="abstract_algebra/24", request_policy="primary", requested=False)
    yoruba = cases["abstract_algebra/24", "full"]
    assert (yoruba["v1@0.65"]["after"], yoruba["id"]["after"]) == ("C", "D")
    assert yoruba["gate@0.65"] == "REVIEW/disagree_row_or_key"
    for n in (69, 92, 94):
        c = cases[f"business_ethics/{n}", "primary"]
        assert c["gate@0.65"] == "AUTO/agree" and c["id"] == c["v1@0.65"]


# ---------------------------------------------------------------- forms
def test_form_table_matches_the_tracked_comparison():
    tracked = {r["group"]: r for r in read(ROOT / "analyses/human-validation/results/comparison.csv")}
    ours = {a: pick(FORMS, edits="v1_0.65_edits", action=a) for a in ("all", "drop", "relabel")}
    for action, group in (("all", "W2_edits"), ("drop", "W2_drop"), ("relabel", "W2_relabel")):
        a, b = ours[action], tracked[group]
        assert [a["n_checked"], a["support"], a["changed_meaning"], a["wrong_key"]] == [
            b["sample"], b["support"], b["changed_meaning"], b["wrong_key"]]
        assert int(a["open"]) == int(b["split"]) + int(b["unclear"])
    assert [ours["all"][k] for k in ("support_low_pct", "support_high_pct", "max_design_se_pp")] == [
        tracked["W2_edits"][k] for k in ("weighted_support_pct", "if_all_open_support_pct", "max_design_se_pp")]


def test_every_label_dependent_output_is_marked():
    status = AUDIT["status"]
    assert "non_independent" in status and "provenance_unresolved" in status
    assert {r["evidence_status"] for r in FORMS} == {status} == {NUMBERS["recorded_labels"]["evidence_status"]}


def test_auto_and_v1_share_one_form_result():
    for action in ("all", "drop", "relabel"):
        a, b = (dict(pick(FORMS, edits=e, action=action), edits="") for e in ("consensus_auto_edits", "v1_0.65_edits"))
        assert a == b
    join = NUMBERS["form_join"]
    assert (join["pairs"], join["id_edits_the_shown_row"], join["id_edits_another_row"]) == (110, 110, 0)


def test_provenance_counts_and_dates():
    c = AUDIT["counts"]
    assert (c["W2_pairs"], c["W5_items"], c["items"], c["ratings"], c["reviewer_slots"]) == (110, 28, 138, 276, 24)
    assert (c["W2_edits"], c["W2_skip_candidates"]) == (83, 27)
    agreement = {r["task"]: f"{r['agree']}/{r['paired_items']}"
                 for r in read(ROOT / "analyses/human-validation/results/agreement.csv")}
    assert AUDIT["agreement"]["archived_forms"] == agreement == {"W2": "103/110", "W5": "25/28"}
    other = AUDIT["W5_strata"]["other_subjects"]
    assert (other["checked"], other["of"], other["max_design_se_pp"]) == (6, 46, 19.25)
    assert other["by_subject"] == dict(abstract_algebra=1, college_chemistry=2, electrical_engineering=1,
                                       global_facts=1, public_relations=1)
    times, register = AUDIT["file_times_utc+7"], AUDIT["register_dates"]
    assert register["assigned"][1] < times["sample_and_key_written"][:10]  # the contradiction itself
    assert sum(times["archived_forms_last_written"].values()) == 24
    assert min(times["archived_forms_last_written"]) > times["blank_packets_written"]


# ---------------------------------------------------------------- protocol and privacy
def lower_bound(population, sample, supported):
    """Smallest count K that a one-sided exact 5% test does not reject, as a share."""
    for k in range(supported, population + 1):
        tail = sum(comb(k, i) * comb(population - k, sample - i) for i in range(supported, sample + 1))
        if 20 * tail > comb(population, sample):
            return k / population


def test_protocol_bounds():
    text = (HERE / "protocol_v2_blind.md").read_text(encoding="utf-8")
    for unsupported, expected in ((0, "98.09"), (1, "96.98"), (2, "96.00"), (3, "95.03"), (4, "94.14")):
        assert f"{100 * lower_bound(2151, 150, 150 - unsupported):.2f}" == expected
        assert f"| {unsupported} | {expected}% |" in text
    assert lower_bound(2151, 273, 273) >= .99 > lower_bound(2151, 272, 272)
    for frame in ("A_auto", "B_not_auto"):
        assert NUMBERS["v2_frames"][frame]["sha256"] in text


def test_outputs_hold_no_private_content():
    for path in [*(HERE / "results").iterdir(), HERE / "README.md", HERE / "protocol_v2_blind.md",
                 HERE / "provenance.py", HERE / "build.py"]:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\bR(0[1-9]|1\d|2[0-4])\b", text), f"Reviewer code in {path.name}"
        assert not re.search(r"\bE[0-9A-F]{7}\b", text), f"Form ID in {path.name}"
        if path.suffix in (".csv", ".json"):
            assert text.isascii(), f"Unexpected script in {path.name}"


if __name__ == "__main__":
    if "--private" in sys.argv:
        import subprocess
        sys.argv.remove("--private")
        sys.exit(subprocess.call([sys.executable, str(HERE / "build.py"), "--check", *sys.argv[1:]]))
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
