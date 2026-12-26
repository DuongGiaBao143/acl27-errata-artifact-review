"""Re-run the HumanEval-only Task 7 sensitivity from the complete eligible census."""
import argparse
import json
import tempfile
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from batch_history import get_history, trace, write_table
from build_roster import ARCHIVE, HERE, REL, archived_modified_dates, read_rows
from census_scope import Census, local_paths

RELEASE = "https://api.github.com/repos/evalplus/humanevalplus_release/releases/tags/v0.1.10"


def published_release():
    req = Request(RELEASE, headers={"User-Agent": "task7-census", "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=25) as response:
        release = json.load(response)
    if release["tag_name"] != "v0.1.10" or release["draft"] or not release["published_at"].endswith("Z"):
        raise ValueError("Expected a published UTC release of HumanEval+ v0.1.10")
    return release


def eligible_rows():
    # Same 'oth' population as final_consolidation.py, before either date filter.
    excluded = {"original", "correction", "correction (annotation layer)", "built on correction"}
    rows = read_rows(ARCHIVE / "results/xfam_table_copies.csv")
    return [r for r in rows if r["family"] == "humaneval" and r["rule_ok"] == "True"
            and r["applicable"] == "True" and r["edge"] not in excluded
            and not r["edge"].startswith("harness task")]


def group(created, modified, reference):
    if created and created > reference:
        return "post"
    if modified and modified > reference:
        return "pre_mod"
    if not created or not modified:
        return "outside_undated"
    return "outside"


def compare_rows(cache, release):
    census = Census()
    dates = archived_modified_dates()
    cutoffs = {"old": REL["humaneval"], "new": release["published_at"][:10]}
    result = []
    for entry in eligible_rows():
        repo = entry["repo"]
        row = dict(family=entry["family"], copy=entry["copy"], repo_id=repo, edge=entry["edge"],
                   created=entry["created"], modified=dates.get(repo, ""), carries=entry["carries"],
                   release_published_utc=release["published_at"], release_url=release["html_url"])
        is_hub = entry["edge"] != "harness file"
        if is_hub:
            pin, snapshot, paths, split, _ = census.scope(row)
            history = get_history(cache, repo, pin)
            row.update(pinned_sha=pin, config=" | ".join(sorted({c for cs in paths.values() for c in cs})),
                       split=split, paths=" | ".join(sorted(paths)), snapshot_date=snapshot)
        else:
            # External file read directly by fam_humaneval(), not a Hub dataset revision.
            path = "data/raw/xfam_oc/humaneval/humaneval/human-eval-v2-20210705.jsonl"
            source = ARCHIVE / path
            if not local_paths(source.parent, source.name):
                raise ValueError("Archived OpenCompass input missing")
            row.update(pinned_sha="", config="test", split="test", paths=path, snapshot_date=census.cross["_accessed"])
        for label, reference in cutoffs.items():
            membership = group(row["created"], row["modified"], reference)
            fields = dict(reference_date=reference, group=membership,
                          days_from_correction=(date.fromisoformat(row["snapshot_date"])-date.fromisoformat(reference)).days)
            if is_hub:
                tested = dict(row, reference_date=reference, group=membership,
                              history_url=f"https://huggingface.co/datasets/{repo}/commits/{pin}")
                trace(tested, paths, history)
                fields.update({key: tested[key] for key in ("outcome", "commits_after_reference",
                              "evidence_date", "evidence_sha", "evidence_path", "evidence_url", "notes")})
                if not tested["commits_after_reference"]:
                    fields["notes"] = "No commit in the strictly-after-reference window through the archived pin."
            else:
                fields.update(outcome="undetermined", commits_after_reference="", evidence_date="",
                              evidence_sha="", evidence_path="", evidence_url="",
                              notes="Archived harness file without Hub dates or a versioned data-file history.")
            row.update({f"{label}_{k}": v for k, v in fields.items()})
        row["group_changed"] = row["old_group"] != row["new_group"]
        row["outcome_changed"] = row["old_outcome"] != row["new_outcome"]
        result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-json", type=Path, help="Archived GitHub release metadata")
    parser.add_argument("--git-cache", type=Path, help="Reusable cache of pinned Git repositories")
    args = parser.parse_args()
    release = (json.loads(args.release_json.read_text(encoding="utf-8"))
               if args.release_json else published_release())
    if args.git_cache:
        rows = compare_rows(args.git_cache, release)
    else:
        with tempfile.TemporaryDirectory() as folder:
            rows = compare_rows(Path(folder), release)
    baseline = {r["copy"]: (r["group"], r["outcome"]) for r in read_rows(HERE/"audit_67.csv")
                if r["family"] == "humaneval"}
    old = {r["copy"]: (r["old_group"], r["old_outcome"]) for r in rows if r["old_group"] in {"post","pre_mod"}}
    if old != baseline or len({r["copy"] for r in rows}) != len(rows):
        raise ValueError("Old-date reconstruction differs from the adjudicated census or contains duplicates.")
    target = HERE/"humaneval_date_sensitivity.csv"
    write_table(target, rows, list(rows[0]))
    print(release["published_at"], target)
    for r in rows:
        print(r["copy"], r["old_group"], r["new_group"], r["old_outcome"], r["new_outcome"])


if __name__ == "__main__":
    main()
