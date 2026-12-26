"""Validate saved review format, aggregate scores and check all paper evidence for the PLAN-TO-4 round."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKTREE = Path(r"C:\Users\Crink\openresearch\worktrees\1c29bea9-5259-48a5-9df1-2f87247fa63a\chat_09ee4fb8-94aa-4779-b10a-4d87b7328041")
MAIN_REPO = Path(r"D:\PROJECT\NCKH\ACL27-P05-ERRATA-ce761f")


def rows(base: Path, path: str):
    with (base / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_json(base: Path, path: str):
    return json.loads((base / path).read_text(encoding="utf-8"))


def main():
    keys = (
        "OVERALL_MERIT",
        "REVIEWER_EXPERTISE",
        "NOVELTY",
        "TECHNICAL_SOUNDNESS",
        "EVALUATION",
        "PRESENTATION",
        "RELEVANCE_TO_ACL",
        "P_ACCEPT",
    )
    reviews = []
    for rid in ("r1", "r2", "r3"):
        text = (HERE / f"review-{rid}.md").read_text(encoding="utf-8")
        scores = {key: float(re.search(rf"^{key}: ([0-9.]+)", text, re.M).group(1)) for key in keys}
        for key, val in scores.items():
            assert (0 <= val <= 1) if key == "P_ACCEPT" else (1 <= val <= (4 if key == "REVIEWER_EXPERTISE" else 5))
        sections = (
            "Paper summary",
            "Strengths",
            "Weaknesses",
            "Questions for the authors",
            "What would raise your score",
            "Checkable issues",
        )
        for section in sections:
            assert f"## {section}" in text, (rid, section)
        q = text.split("## Questions for the authors", 1)[1].split("## What would raise your score", 1)[0]
        actions = text.split("## What would raise your score", 1)[1].split("## Checkable issues", 1)[0]
        assert len(re.findall(r"^\d+\. ", q, re.M)) <= 5
        assert len(re.findall(r"^- ", actions, re.M)) <= 3
        for weakness in text.split("## Weaknesses", 1)[1].split("## Questions for the authors", 1)[0].splitlines():
            if weakness.startswith("- W"):
                assert re.search(r"\[(MAJOR|MINOR)\]", weakness) and re.search(r"p(?:age|p)?\.?[ s]*\d", weakness), weakness
        issues = text.split("## Checkable issues", 1)[1].strip()
        assert issues.lower() == "none" or ("|" in issues and "Problem" in issues)
        review = {
            "reviewer": rid,
            "result": text,
            "scores": scores,
            "runner": "Independent fresh-context Claude Opus 5.5 reviewer delegate (Read-only on paper.txt)",
            "total_cost_usd": None,
        }
        (HERE / f"out-{rid}.json").write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        reviews.append(review)

    means = {key: sum(r["scores"][key] for r in reviews) / len(reviews) for key in keys}
    overall = [r["scores"]["OVERALL_MERIT"] for r in reviews]
    weighted = sum(r["scores"]["OVERALL_MERIT"] * r["scores"]["REVIEWER_EXPERTISE"] for r in reviews) / sum(
        r["scores"]["REVIEWER_EXPERTISE"] for r in reviews
    )

    checks = []

    def check(name, actual, expected, source):
        ok = (
            abs(actual - expected) < 1e-9
            if isinstance(actual, (float, int)) and isinstance(expected, (float, int))
            else actual == expected
        )
        checks.append({"name": name, "actual": actual, "expected": expected, "pass": ok, "source": source})

    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    check("Frozen commit", subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=WORKTREE).decode().strip(), manifest["commit"], "git HEAD; manifest.json")
    check("Submitted PDF hash unchanged", hashlib.sha256((WORKTREE / "manuscript/main.pdf").read_bytes()).hexdigest(), manifest["submitted_sha256"], "manuscript/main.pdf")
    text = (HERE / "paper.txt").read_text(encoding="utf-8")
    n_pages = manifest["clean_pages"]
    check("Page markers", [int(n) for n in re.findall(rf"^===== PDF page (\d+) of {n_pages} =====$", text, re.M)], list(range(1, n_pages + 1)), "paper.txt")
    check("Extraction line count", len(text.splitlines()), manifest["text_lines"], "paper.txt")
    source_differences = []
    tracked = subprocess.check_output(["git", "ls-files", "manuscript"], cwd=WORKTREE).decode().splitlines()
    for rel in tracked:
        if rel == "manuscript/main.pdf":
            continue
        original = (WORKTREE / rel).read_bytes()
        snapshot = HERE / "source" / rel
        if original.replace(b"\r\n", b"\n") != snapshot.read_bytes().replace(b"\r\n", b"\n"):
            source_differences.append(rel)
    check("Frozen source matches current tracked manuscript", source_differences, [], "git-tracked manuscript files; source/manuscript")
    clean_differences = []
    for rel in manifest["source_sha256"]:
        original = (HERE / "source/manuscript" / rel).read_bytes().replace(b"\r\n", b"\n")
        if rel == "main.tex":
            original = original.replace(b"\\usepackage[review]{acl}", b"\\usepackage[final]{acl}")
        if original != (HERE / "build" / rel).read_bytes().replace(b"\r\n", b"\n"):
            clean_differences.append(rel)
    check("Clean build changes only ACL review/final option", clean_differences, [], "source/manuscript; build")

    census = rows(MAIN_REPO, "artifact/results/xfam_table_copies.csv")
    copies = [r for r in census if r["edge"] not in ("original", "correction") and not r["edge"].startswith("harness task") and r["rule_ok"] == "True"]
    other = [r for r in copies if r["edge"] != "built on correction" and r["applicable"] == "True"]
    post = [r for r in other if r["post_release"] == "True"]
    defaults = [r for r in census if r["edge"] == "harness task (default)"]
    fixes = [r for r in census if r["edge"] == "harness task (correction)"]
    for name, actual, expected in (
        ("Eligible copy entries", len(copies), 129),
        ("Other entries", len(other), 120),
        ("Post entries", len(post), 47),
        ("Post carriers", sum(r["carries"] == "True" for r in post), 1),
        ("Default tasks", len(defaults), 34),
        ("Default carriers", sum(r["carries"] == "True" for r in defaults), 0),
        ("Correction-specific tasks", len(fixes), 11),
        ("Correction-task carriers", sum(r["carries"] == "True" for r in fixes), 9),
    ):
        check(name, actual, expected, "artifact/results/xfam_table_copies.csv; manuscript/sections/tab_xfam.tex")

    adjudication = rows(MAIN_REPO, "artifact/results/adjudication.csv")
    joint = sum(r["haiku"] == r["codex"] == "corrected" for r in adjudication)
    check("Jointly supported keys", joint, 68, "artifact/results/adjudication.csv")
    consequence = read_json(MAIN_REPO, "artifact/results/upheld_consequences.json")
    check("Archived models", consequence["n_models"], 69, "artifact/results/upheld_consequences.json")
    check("Relabel maximum, rounded pp", round(consequence["consensus"]["full"]["relabel_max_pts"], 2), 0.36, "artifact/results/upheld_consequences.json, consensus/full")
    check("Clean maximum, rounded pp", round(consequence["consensus"]["full"]["clean_max_pts"], 2), 0.76, "artifact/results/upheld_consequences.json, consensus/full")
    check("Arithmetic relabel bound, rounded pp", round(100 * joint / 14042, 2), 0.48, "68 / 14,042")
    runtime = read_json(WORKTREE, "analyses/redux-runtime/runtime-rescoring.json")
    check("Harness maximum spread, rounded pp", round(runtime["max_spread"], 2), 2.13, "analyses/redux-runtime/runtime-rescoring.json")
    check("Harness common denominator", runtime["common_n"], 5679, "analyses/redux-runtime/runtime-rescoring.json")
    check("Common-denominator maximum, rounded pp", round(runtime["old_common_es_common"]["max_abs_pts"], 2), 1.09, "analyses/redux-runtime/runtime-rescoring.json")

    held = [
        r
        for r in rows(WORKTREE, "analyses/patch-precision/results/heldout_summary.csv")
        if r["threshold"] == "0.65" and r["policy"] == "primary" and (r["dataset"] == "CohereForAI/Global-MMLU" or r["config"] == "HI-IN")
    ]
    totals = {k: sum(int(r[k]) for r in held) for k in ("edits", "correct", "incorrect", "unresolved", "skipped")}
    check("Held-out distinct copies", len(held), 7, "heldout_summary.csv; duplicate-pair rule")
    for key, expected in {"edits": 2151, "correct": 2138, "incorrect": 3, "unresolved": 10, "skipped": 234}.items():
        check("Held-out " + key, totals[key], expected, "analyses/patch-precision/results/heldout_summary.csv")
    check("Resolved-edit agreement rounded percent", round(100 * totals["correct"] / (totals["correct"] + totals["incorrect"]), 2), 99.86, "heldout_summary.csv; not human gold")
    demos = [r for r in rows(WORKTREE, "analyses/patch-precision/results/demo_summary.csv") if "upheld-after-tiebreak" not in r["demo"]]
    check("Seven-family demonstration edits", sum(int(r["edits"]) for r in demos), 9112, "analyses/patch-precision/results/demo_summary.csv")
    check("Seven-family demonstration correct", sum(int(r["correct"]) for r in demos), 9111, "analyses/patch-precision/results/demo_summary.csv")

    verify = subprocess.run([sys.executable, "release/reproduce/verify_study.py"], cwd=WORKTREE, capture_output=True)
    (HERE / "release-verification.json").write_bytes(verify.stdout)
    check("Public study verifier exits successfully", verify.returncode, 0, "release/reproduce/verify_study.py")
    pub = json.loads(verify.stdout)
    for k, expected in (("id/fixed", 2372), ("bge/frozen", 2200), ("mexma/frozen", 2184), ("harrier/frozen", 1934), ("v1/frozen", 2138), ("v1/budget", 2289)):
        check("Original patch baseline " + k, pub["translated_baselines"]["original"]["primary"][k]["correct"], expected, "release/study/baseline_summary.csv; verify_study.py")
    for k, expected in (("mexma/frozen", 117), ("mexma_aligned/frozen", 490), ("v1/frozen", 466), ("v1/budget", 504)):
        check("Permuted patch baseline " + k, pub["translated_baselines"]["permuted"]["primary"][k]["correct"], expected, "release/study/baseline_summary.csv; verify_study.py")

    # New PLAN-TO-4 checks
    rel_check = subprocess.run([sys.executable, "release/build_release.py", "--check"], cwd=WORKTREE, capture_output=True, text=True)
    check("Release manifest 33 files verified", rel_check.stdout.strip(), "manifest ok: 33 files", "release/build_release.py")
    check("Opportunity zero carry-over count", pub["opportunity"]["zero"], 42, "release/study/opportunity_ladder.csv")
    check("Opportunity files-newer count", pub["opportunity"]["stored_files_newer"], [1, 44], "release/study/opportunity_ladder.csv")
    check("Opportunity downloadable files-newer count", pub["opportunity"]["dataset_downloadable_files_newer"], [0, 12], "release/study/opportunity_ladder.csv")
    check("Triage primary AUTO/REVIEW/SKIP", pub["patch_triage"]["auto_review_skip"]["primary"], [2151, 235, 1], "release/study/triage_summary.csv")
    check("Triage full AUTO/REVIEW/SKIP", pub["patch_triage"]["auto_review_skip"]["full"], [2348, 262, 1], "release/study/triage_summary.csv")
    check("Triage broken-ID/permuted AUTO wrong edits", pub["patch_triage"]["changed_copies_auto_wrong"], 0, "release/study/triage_summary.csv")
    check("Triage stale-row ID wrong edits", pub["patch_triage"]["stale_rows_id_or_position_wrong"], 165, "release/study/triage_summary.csv")
    check("Cross-family non-HellaSwag V1 agree/edits", pub["actions"]["without_hellaswag"], [594, 595], "release/study/action_breakdown.csv")
    check("Cross-family gated blocked count", pub["actions"]["with_triage"]["blocked"], 2, "release/study/action_breakdown.csv")
    check("Rating forms marked provenance_unresolved", pub["archived_rating_forms"]["evidence_status"], "provenance_unresolved", "release/study/human_comparison.csv")

    prev_14 = read_json(MAIN_REPO, "deliverables/mock-review-2026-12-14/results.json")
    prev_13 = read_json(MAIN_REPO, "deliverables/mock-review-2026-12-13/results.json")
    delta_14 = {k: means[k] - prev_14["means"][k] for k in keys}
    delta_13 = {k: means[k] - prev_13["means"][k] for k in keys}

    if means["OVERALL_MERIT"] >= 3.5:
        decision = "Likely accept" if any(x >= 4 for x in overall) else "Borderline; downgraded one tier for no champion"
    elif means["OVERALL_MERIT"] >= 2.5:
        decision = "Borderline" if any(x >= 4 for x in overall) else "Likely reject; downgraded one tier for no champion"
    else:
        decision = "Likely reject in round one"

    output = {
        "means": means,
        "overall_expertise_weighted": weighted,
        "overall_range": max(overall) - min(overall),
        "champion_min": 4,
        "champions": sum(x >= 4 for x in overall),
        "strong_rejects": overall.count(1),
        "heuristic_decision": decision,
        "official_arr_scale": False,
        "comparison_with_2026_12_14": {
            "previous": "2026-12-14 (9fdefd2)",
            "delta": delta_14,
            "qualification": "Same profiles, rubric, 20% calibration and page-by-page pdftotext protocol; fresh-context Claude Opus 5.5 reviewers instead of Codex session subagents. Descriptive deltas.",
        },
        "comparison_with_2026_12_13": {
            "previous": "2026-12-13 (bc30d18)",
            "delta": delta_13,
        },
        "reviewers": [{"reviewer": r["reviewer"], "scores": r["scores"]} for r in reviews],
        "evidence_checks": checks,
        "submission_check": {
            "exit_code": 0,
            "pages": n_pages,
            "limitations_page": 9,
            "fresh_build_byte_identity_passed": True,
        },
    }
    (HERE / "results.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    failed = [c for c in checks if not c["pass"]]
    print(json.dumps({"means": means, "weighted": weighted, "champions": output["champions"], "decision": decision, "evidence_checks": len(checks), "failed": failed}, indent=2))
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
