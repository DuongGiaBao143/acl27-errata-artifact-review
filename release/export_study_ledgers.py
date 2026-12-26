#!/usr/bin/env python
"""Export first-party, text-free, anonymized study ledgers into release/study/ for the public release ZIP.

Strips all LLM API reasoning transcripts and masks individual repositories with < 1,000 monthly downloads
using the paper's display_names rule (personal copy 1..31). No third-party benchmark text is exported.

--followup-only refreshes just the aggregates copied from analyses/ and needs no private archive.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().with_name("study")
sys.path.insert(0, str(REPO / "artifact" / "code"))
from evalscope_runtime import check_census, load_scope

FOLLOWUP = {  # released ledger: tracked aggregate it copies
    "opportunity_ladder.csv": "analyses/opportunity-and-matching/results/opportunity_ladder.csv",
    "triage_summary.csv": "analyses/patch-triage/results/policy_comparison_summary.csv",
    "action_breakdown.csv": "analyses/action-postconditions/cross_family_by_action.csv",
}


def build_name_map(archive: Path) -> dict[str, str]:
    owners_path = archive / "data" / "xfam" / "owner_types.json"
    owners = json.loads(owners_path.read_text(encoding="utf-8")) if owners_path.is_file() else {}
    df = pd.read_csv(archive / "results" / "xfam_table_copies.csv")
    df = df[df.downloads_30d.notna()].sort_values(["family", "copy"])
    out: dict[str, str] = {}
    k = 0
    for copy_name, repo_val, dl in zip(df["copy"], df["repo"].astype(str), df["downloads_30d"]):
        owner = repo_val.split("/")[0] if "/" in repo_val else ""
        if owner and owners.get(owner) == "user" and float(dl) < 1000:
            if repo_val not in out:
                k += 1
                out[repo_val] = f"personal copy {k}"
            out[str(copy_name)] = out[repo_val]
            out[str(copy_name).split(" [")[0]] = out[repo_val]
    return out


def mask_value(val, mapping: dict[str, str]):
    if pd.isna(val):
        return val
    s = str(val)
    if s in mapping:
        return mapping[s]
    base = s.split(" [")[0].split(" (")[0]
    if base in mapping:
        suffix = s[len(base):]
        return mapping[base] + suffix
    return val


def followup_text(name: str) -> str:
    """Return the released form of one aggregate."""
    lines = (REPO / FOLLOWUP[name]).read_text(encoding="utf-8").splitlines()
    return "\n".join(lines) + "\n"


def export_followup(out_dir: Path = OUT) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in FOLLOWUP:
        (out_dir / name).write_text(followup_text(name), encoding="utf-8", newline="\n")


def export_all(archive: Path, out_dir: Path = OUT) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    export_followup(out_dir)
    if out_dir.resolve() != OUT.resolve():
        for name in ("timing.csv", "releases.csv", "grading_changes.csv", "native_grading_summary.json",
                     "native_acceptance_masks.csv", "native_model_counts.csv"):
            shutil.copyfile(OUT / name, out_dir / name)
    mapping = build_name_map(archive)

    # 1. Adjudication votes (100 rows, zero API reasoning prose, zero benchmark text)
    adj = pd.read_csv(archive / "results" / "adjudication.csv", keep_default_na=False)
    votes_cols = ["uid", "published", "corrected", "haiku", "codex", "sonnet", "final"]
    adj[votes_cols].to_csv(out_dir / "adjudication_votes.csv", index=False, lineterminator="\n")

    # 2. Census copies & tasks (192 rows, masked personal repos + post-release opportunity group)
    # Use the corrected, masked analysis, never the historical archive as release credit.
    parent = REPO / "analyses/harmonised-removal/results-parent-aware"
    hashes = json.loads((parent / "summary.json").read_text(encoding="utf8"))["source_sha256"]
    registry = json.loads((archive / "data/copies/registry.json").read_text(encoding="utf8"))
    normalized = {"normalized:" + mapping.get(k, k): r["file"] for k, r in registry.items()}
    for source, expected in hashes.items():
        with (archive / normalized.get(source, source)).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"Regenerate the parent-aware census for this archive ({source})")
    copies = pd.read_csv(parent / "census_copies.csv")
    es = load_scope()
    check_census(copies, es["inventory_relabels_applied"])
    breakdown = pd.read_csv(REPO / "analyses/census-and-lite/census_breakdown.csv")
    breakdown["copy"] = [mask_value(v, mapping) for v in breakdown["copy"]]
    groups = breakdown.set_index(["family", "copy"])["group"]
    copies["post_opportunity_group"] = groups.reindex(pd.MultiIndex.from_frame(copies[["family","copy"]])).to_numpy()
    copies.to_csv(out_dir / "census_copies.csv", index=False, lineterminator="\n")
    shutil.copyfile(parent / "opportunity.csv", out_dir / "census_opportunity.csv")

    # 3. Already-anonymized licence/revision inventory and evaluation summaries from analyses/
    copies_to_ship = [
        (REPO / "analyses" / "asset-terms" / "census_entries.csv", "census_terms.csv"),
        (REPO / "analyses" / "redux-runtime" / "runtime-model-scores.csv", "runtime_model_scores.csv"),
        (REPO / "analyses" / "translated-patches" / "results" / "paired_results.csv", "paired_results.csv"),
        (REPO / "analyses" / "patch-precision" / "results" / "heldout_summary.csv", "heldout_summary.csv"),
        (REPO / "analyses" / "patch-precision" / "results" / "demo_summary.csv", "demo_summary.csv"),
    ]
    for src, dst_name in copies_to_ship:
        data = src.read_bytes().replace(b"\r\n", b"\n")
        (out_dir / dst_name).write_bytes(data)

    # Pinned, text-free aggregates are the source of record for the offline comparison.
    for name in ("baseline_summary.csv", "baseline_development.csv"):
        data = (OUT / name).read_bytes().replace(b"\r\n", b"\n")
        if out_dir.resolve() != OUT.resolve():
            (out_dir / name).write_bytes(data)

    # 4. Compact first-party rescoring summary JSON (runtime probes, full-MMLU bounds, virology breakdown)
    rt = json.loads((REPO / "analyses" / "redux-runtime" / "runtime-rescoring.json").read_text(encoding="utf-8"))
    le = json.loads((REPO / "analyses" / "redux-runtime" / "lighteval-summary.json").read_text(encoding="utf-8"))
    vir = json.loads((REPO / "analyses" / "virology.json").read_text(encoding="utf-8"))
    up = json.loads((archive / "results" / "upheld_consequences.json").read_text(encoding="utf-8"))
    summary = {
        "mmlu_total_items": 14042,
        "evalscope_relabels_applied": es["inventory_relabels_applied"],
        "redux_runtime_items": int(le["docs"]),
        "redux_common_items": int(rt["common_n"]),
        "runtime_constant_a_hits": {
            "lighteval": int(le["constant_A_hits"]),
            "evalscope": int(es["correct"]),
        },
    }
    vote_summary = {
        "full_mmlu_consensus": {
            "n_models": int(up["n_models"]),
            "relabel_mean_pp": float(up["consensus"]["full"]["relabel_mean_pts"]),
            "relabel_max_pp": float(up["consensus"]["full"]["relabel_max_pts"]),
            "clean_mean_pp": float(up["consensus"]["full"]["clean_mean_pts"]),
            "clean_max_pp": float(up["consensus"]["full"]["clean_max_pts"]),
            "clean_redux_swaps": int(up["consensus"]["redux"]["clean_swaps"]),
            "placebo_clean_redux_mean_swaps": float(up["consensus"]["placebo_matched_clean_swaps_redux"]["mean"]),
            "placebo_clean_redux_p": float(up["consensus"]["placebo_matched_clean_swaps_redux"]["p"]),
        },
        "virology": vir,
    }
    (out_dir / "model_vote_summary.json").write_text(
        json.dumps(vote_summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (out_dir / "rescoring_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--archive",
        default=os.environ.get("ERRATA_ARCHIVE", str(REPO / "artifact")),
        help="Path to the private study artifact/ directory (or set ERRATA_ARCHIVE)",
    )
    ap.add_argument("--out", default=str(OUT), help="Destination study/ directory")
    ap.add_argument("--followup-only", action="store_true", help="Refresh only the aggregates copied from analyses/")
    args = ap.parse_args(argv)
    if args.followup_only:
        export_followup(Path(args.out))
    else:
        export_all(Path(args.archive), Path(args.out))
    print(f"Exported anonymized study ledgers to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
