"""Audit a census data file through its pinned Hugging Face Git commit."""
import argparse
import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from build_roster import HERE, read_rows

# Paths actually read by artifact/code/xfam_census.py.
EXAMPLES = {
    "verl-team/gsm8k-v0.4.1": "test.parquet",
    "OpenLLM-Ro/ro_hellaswag": "ro_validation.json",
}


def git(folder, *args):
    result = subprocess.run(
        ["git", "--literal-pathspecs", *args], cwd=folder, capture_output=True,
        encoding="utf-8", errors="replace", timeout=180,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"},
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def census_pin(row):
    from census_scope import Census
    pin, _, _, _, _ = Census().scope(row)
    if not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError(f"No archived SHA for {row['copy']}.")
    return pin


def inspect_file(folder, row, path, pin):
    repo = row["repo_id"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(f"Unsupported Hub repository ID: {repo}")
    base = f"https://huggingface.co/datasets/{repo}"
    git(folder, "init", "--bare", "--quiet")
    git(folder, "fetch", "--no-tags", "--filter=blob:none", base, pin)
    log = git(folder, "log", "--reverse", "--first-parent", "--format=%H%x09%cI%x09%P", pin)
    events = []
    previous = ""
    appeared = False
    changed = False
    review = set()
    for line in log.splitlines():
        sha, timestamp, parents = line.split("\t")
        date = datetime.fromisoformat(timestamp).astimezone(timezone.utc).date().isoformat()
        in_window = date > row["reference_date"]
        tree = git(folder, "ls-tree", sha, "--", path)
        blob = tree.split("\t", 1)[0].split()[-1] if tree else ""
        if tree and tree.split()[1] != "blob":
            raise ValueError(f"Expected a file, got a directory: {path}")
        event = "unchanged" if blob else "absent"
        if blob and not appeared:
            event = "first_seen"
            # A first appearance alongside a removal may be a rename/migration.
            if parents and in_window:
                deleted = git(folder, "diff-tree", "--no-renames", "--diff-filter=D",
                              "--name-only", "-r", parents.split()[0], sha)
                if deleted.strip():
                    review.add("possible earlier filename at first appearance")
            appeared = True
        elif previous != blob:
            event = "modified" if previous and blob else ("removed" if previous else "restored")
            changed |= in_window
        if len(parents.split()) > 1 and in_window:
            review.add("merge in audit window; inspect side history")
        events.append(dict(copy=row["copy"], group=row["group"], path=path, pinned_sha=pin,
                           reference_date=row["reference_date"], commit_date_utc=date,
                           after_reference=in_window, event=event, blob_id=blob,
                           commit_sha=sha, commit_url=f"{base}/commit/{sha}"))
        previous = blob

    if not previous:
        review.add("audited path missing at pinned revision")
    if changed and previous:
        outcome = "changed"
    elif review:
        outcome = "undetermined"
    else:
        outcome = "no_change"
    for event_row in events:
        event_row.update(file_outcome=outcome, review_note="; ".join(sorted(review)))
    return events


def run(row, path):
    pin = census_pin(row)
    with tempfile.TemporaryDirectory() as folder:
        events = inspect_file(folder, row, path, pin)
    # Include the identity and path so that auditing a second split preserves the first report.
    label = re.sub(r"[^\w.-]+", "_", row["copy"])
    key = hashlib.sha256(f"{row['family']}\n{path}".encode()).hexdigest()[:8]
    target = HERE / f"history_{label}_{key}.csv"
    with tempfile.NamedTemporaryFile(dir=HERE, suffix=".tmp", delete=False, mode="w",
                                     encoding="utf-8-sig", newline="") as handle:
        tmp = Path(handle.name)
        try:
            writer = csv.DictWriter(handle, fieldnames=events[0].keys())
            writer.writeheader()
            writer.writerows(events)
        except Exception:
            handle.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    result = events[-1]
    print(f"{row['copy']} | {row['group']} | {result['file_outcome']} | {len(events)} commits")
    for event in events:
        if event["event"] not in {"absent", "unchanged"}:
            print(f"  {event['commit_date_utc']} {event['commit_sha'][:8]} {event['event']} {path}")
    if result["review_note"]:
        print(f"  Review: {result['review_note']}")
    print(f"  {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", help="Exact census copy ID. Default: run both worked examples.")
    parser.add_argument("--path", help="Exact audited file path relative to the dataset root.")
    parser.add_argument("--all", action="store_true", help="Audit all 67 copies and write audit_67.csv.")
    parser.add_argument("--git-cache", type=Path, help="Reusable directory for pinned Git metadata in batch mode.")
    args = parser.parse_args()
    if args.all:
        if args.copy or args.path:
            parser.error("--all cannot be combined with --copy or --path")
        from batch_history import batch
        if args.git_cache:
            batch(args.git_cache.resolve())
        else:
            with tempfile.TemporaryDirectory() as folder:
                batch(Path(folder))
        return 0
    if args.path and not args.copy:
        parser.error("--path requires --copy")
    jobs = {args.copy: args.path or EXAMPLES.get(args.copy)} if args.copy else EXAMPLES
    roster = read_rows(HERE / "roster_67.csv")
    failed = False
    for copy_id, path in jobs.items():
        rows = [row for row in roster if row["copy"] == copy_id]
        if len(rows) != 1 or not path:
            parser.error("Supply a unique roster copy and its audited file using --copy and --path.")
        try:
            run(rows[0], path)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"{copy_id}: incomplete audit: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
