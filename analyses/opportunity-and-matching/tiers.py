"""Write the three-tier reproducibility tables. Offline: runs release/reproduce/verify_study.py in process.

  python analyses/opportunity-and-matching/tiers.py

reproducibility_tiers.csv    what each tier needs, how to run it, what it checks and what it cannot check
reproducibility_results.csv  each principal result, the tier that supports it and whether the verifier recomputes it
reproducibility_withheld.csv each withheld input and the digest of the public aggregate that stands in for it

Digests are SHA-256 after CRLF -> LF, so they agree between Windows and Linux checkouts. Runtimes were observed once on
one Windows 11 laptop (Python 3.12) on 14 December 2026 and are indicative.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "release/study"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "release/reproduce"))
from verify_study import verify  # noqa: E402

TIERS = [
    dict(tier=1, name="Offline verification", network="none", credentials="none",
         inputs="release archive only",
         command="python reproduce/verify_study.py",
         observed_runtime="about 3 s",
         checks="census counts and opportunity split; file dates; LLM vote counts; grading-policy spreads and rank swaps; "
                "patch totals; matcher baselines; partial uptake; triage and per-action totals",
         cannot_check="how each ledger row was derived from upstream data"),
    dict(tier=2, name="Pinned hydration", network="Hugging Face and GitHub, public", credentials="none",
         inputs="11 dataset revisions and 4 SHA-256-checked files from reproduce/upstream_pins.json",
         command="python reproduce/hydrate_records.py --work-dir . --family all",
         observed_runtime="53 s, about 32 MB",
         checks="14,042 canonical MMLU items, 373 MMLU patch records and 9,618 seven-family records; then lint or patch "
                "any public copy",
         cannot_check="the audited snapshot of each copy; live copies can change"),
    dict(tier=3, name="Withheld inputs", network="not applicable", credentials="authors only",
         inputs="see reproducibility_withheld.csv",
         command="none",
         observed_runtime="not applicable",
         checks="a public aggregate with a fixed digest stands in for each withheld input",
         cannot_check="a digest fixes the published aggregate but does not let a reader recheck the withheld rows"),
]

ROWS, PER_COPY, PER_MODEL = "recomputed from item or copy rows", "recomputed from per-copy counts", "recomputed from per-model scores"
STORED, FORMS = "stored aggregate, read back", "aggregate of archived forms, origin unresolved"
RESULTS = [  # result, expected value, basis, file, path in the verifier output
    ("Post-release copies carrying the changes", [1, 47], ROWS, "census_copies.csv", "census.post_copies"),
    ("  annotations only", [1, 27], ROWS, "census_copies.csv", "census.post_opportunity_split.annotation_only"),
    ("  training format", [0, 6], ROWS, "census_copies.csv", "census.post_opportunity_split.training_format"),
    ("  corrected dataset downloadable", [0, 14], ROWS, "census_copies.csv", "census.post_opportunity_split.released_dataset"),
    ("  of these, files newer than the specific release", [0, 12], ROWS, "timing.csv", "census.payload_timing.after"),
    ("Other copies carrying the changes", [1, 120], ROWS, "census_copies.csv", "census.other_copies"),
    ("Copies built on a correction", [2, 5], ROWS, "census_copies.csv", "census.built_copies"),
    ("Default harness tasks", [0, 34], ROWS, "census_copies.csv", "census.default_tasks"),
    ("Correction harness tasks", [9, 11], ROWS, "census_copies.csv", "census.correction_tasks"),
    ("Relabels supported by both LLMs, of 100", 68, ROWS, "adjudication_votes.csv", "adjudication.joint_consensus"),
    ("Relabels upheld after the tie-break, of 100", 79, ROWS, "adjudication_votes.csv", "adjudication.upheld_after_tiebreak"),
    ("Largest grading-policy spread (pp)", 2.13, PER_MODEL, "runtime_model_scores.csv", "harness_policies.max_spread_pp"),
    ("Largest spread on common items (pp)", 1.09, PER_MODEL, "runtime_model_scores.csv", "harness_policies.common_max_diff_pp"),
    ("Pairwise rank swaps on common items", 8, PER_MODEL, "runtime_model_scores.csv", "harness_policies.common_swaps"),
    ("Constant-A hits in lighteval, of 5,700", 1298, STORED, "rescoring_summary.json",
     "harness_policies.runtime_constant_a_hits.lighteval"),
    ("Constant-A hits in EvalScope, of 5,700", 1311, STORED, "rescoring_summary.json",
     "harness_policies.runtime_constant_a_hits.evalscope"),
    ("Largest full-MMLU gain from relabels (pp)", .36, STORED, "rescoring_summary.json", "full_mmlu.relabel_max_pp"),
    ("Mean virology gain from relabels (pp)", 14.0, STORED, "rescoring_summary.json", "virology.relabel_gain_pp"),
    ("Mean virology gain from relabels and drops (pp)", 20.4, STORED, "rescoring_summary.json", "virology.total_gain_pp"),
    ("Precision of translated patches against the automatic reference (%)", 99.86, PER_COPY, "heldout_summary.csv",
     "heldout_patches.resolved_precision_pct"),
    ("Correct edits in the seven-family demonstrations, of 9,112", 9111, PER_COPY, "demo_summary.csv",
     "seven_family_demos.correct"),
    ("Correct edits by the linter on the seven original copies, of 2,387", 2138, PER_COPY, "baseline_summary.csv",
     "translated_baselines.original.primary.v1/frozen.correct"),
]
WITHHELD = [  # withheld input, reason, stand-ins
    ("Names of the 31 masked personal repositories and their commit IDs", "privacy of individual maintainers",
     [STUDY / "census_copies.csv", STUDY / "timing.csv"]),
    ("Per-request ledgers of the matcher comparison", "row-level links into third-party benchmark copies",
     [STUDY / "baseline_summary.csv", STUDY / "baseline_development.csv"]),
    ("Patched copies and their per-item ledgers", "third-party benchmark text",
     [STUDY / "heldout_summary.csv", STUDY / "paired_results.csv", STUDY / "demo_summary.csv"]),
    ("Per-question model outputs used for rescoring", "upstream cards declare no terms",
     [STUDY / "runtime_model_scores.csv", STUDY / "rescoring_summary.json"]),
    ("LLM prompts and transcripts", "contain benchmark text", [STUDY / "adjudication_votes.csv"]),
    ("Archived rating forms", "reviewer privacy and benchmark text",
     [STUDY / "human_agreement.csv", STUDY / "human_comparison.csv"]),
]


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def lookup(report, path):
    for part in path.split("."):
        report = report[part]
    return report


def results(report):
    rows = []
    for name, expected, basis, file, path in RESULTS:
        got = lookup(report, path)
        assert (round(got, 2) if isinstance(expected, float) else got) == expected, (name, got)
        value = f"{expected[0]}/{expected[1]}" if isinstance(expected, list) else expected
        rows.append(dict(result=name.strip(), value=value, tier=1, basis=basis, file=f"release/study/{file}",
                         verifier_path=path))
    for name, path in [("Matching pairs of archived forms, translated rows", "translated_rows_agree"),
                       ("Matching pairs of archived forms, proposed keys", "proposed_keys_agree")]:
        k, n = report["archived_rating_forms"][path]
        rows.append(dict(result=name, value=f"{k}/{n}", tier=3, basis=FORMS, file="release/study/human_agreement.csv",
                         verifier_path=f"archived_rating_forms.{path}"))
    return pd.DataFrame(rows)


def withheld():
    shipped = {f["src"] for f in json.loads((ROOT / "release/manifest.json").read_text(encoding="utf-8"))["files"]}
    rows = []
    for item, reason, files in WITHHELD:
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            rows.append(dict(withheld_input=item, reason=reason, public_aggregate=rel, in_release_archive=rel in shipped,
                             sha256_lf=digest(f)))
    return pd.DataFrame(rows)


def build():
    return dict(reproducibility_tiers=pd.DataFrame(TIERS), reproducibility_results=results(verify(STUDY)),
                reproducibility_withheld=withheld())


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    for name, frame in build().items():
        frame.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(name, frame.to_string(), sep="\n", end="\n\n")


if __name__ == "__main__":
    main()
