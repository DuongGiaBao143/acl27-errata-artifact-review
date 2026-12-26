"""Rebuild the Task 7 handoff in an isolated directory, then check the release."""
import argparse
import csv
import hashlib
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path


PACKAGE = Path(__file__).resolve().parent
SCRIPTS = PACKAGE / "scripts"
PRIMARY_SHA256 = "faf84a7e7ce8c954e5b4150963fdefa98f87b947d38b68ea727862257866e2c2"
FIRST_PASS_SHA256 = "1b40354d8cb3263597d7ad013b87d297858c617581e4724cb4aef8313a5c4f54"
GROUPS = ("post", "pre_mod")
OUTPUTS = ("audit_67.csv", "audit_paths.csv", "humaneval_date_sensitivity.csv", "group_summary.csv")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def key(row):
    return row["family"], row["copy"], row["repo_id"]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unpack_git(cache):
    # Restore just the commit/tree packs and the audit ref. No checkout or remote.
    with zipfile.ZipFile(PACKAGE / "inputs/git-packs.zip") as archive:
        pins = set()
        for name in archive.namelist():
            match = re.fullmatch(r"([0-9a-f]{40})/(pack-[0-9a-f]{40}\.(?:pack|idx))", name)
            require(match, f"Unexpected Git pack member {name}")
            pin, filename = match.groups()
            repo = cache / pin
            if pin not in pins:
                subprocess.run(["git", "init", "--bare", "--quiet", str(repo)], check=True)
                pins.add(pin)
            with archive.open(name) as src, (repo / "objects/pack" / filename).open("xb") as dst:
                shutil.copyfileobj(src, dst)
        for pin in sorted(pins):
            subprocess.run(["git", "-C", str(cache / pin), "update-ref", "refs/audit/pin", pin], check=True)


def adjudicate(path):
    rows = read_csv(path)
    indexed = {key(row): row for row in rows}
    require(len(rows) == len(indexed) == 67, "Expected 67 distinct census copies")
    # The original CSV predates some columns. Restore its field order, using only
    # its header. Every data value still comes from the fresh Git pass or an edit.
    with (PACKAGE / "audit_67.csv").open(encoding="utf-8-sig", newline="") as source:
        header = next(csv.reader(source))
    require(set(header) == set(rows[0]), "Git pass produced a different schema")
    edits = read_csv(PACKAGE / "review/proposed_edits.csv")
    cells = set()
    for edit in edits:
        identity, column = key(edit), edit["column"]
        cell = identity, column
        require(identity in indexed and column in header and cell not in cells, f"Invalid edit {cell}")
        old = indexed[identity][column]
        require(old == edit["old_value"], f"{cell}: expected {edit['old_value']!r}, found {old!r}")
        require(old != edit["new_value"], f"Redundant edit {cell}")
        cells.add(cell)
    require(len(cells) == 20, "Expected 20 distinct edited cells")
    write_csv(path, rows, header)
    require(sha256(path) == FIRST_PASS_SHA256, "First-pass CSV differs from the archived baseline hash")
    for edit in edits:
        indexed[key(edit)][edit["column"]] = edit["new_value"]
    write_csv(path, rows, header)
    require(sha256(path) == PRIMARY_SHA256, "Final audit differs from the adjudicated SHA-256")
    return rows


def summarize(rows):
    result = []
    for group in (*GROUPS, "total"):
        subset = [r for r in rows if group == "total" or r["group"] == group]
        n = len(subset)
        counts = Counter(r["outcome"] for r in subset)
        changed = counts["changed"]
        carries = sum(r["outcome"] == "changed" and r["carries"] == "True" for r in subset)
        entry = {"group": group, "n": n}
        for outcome in ("changed", "no_change", "undetermined"):
            entry[outcome + "_of_all"] = f"{counts[outcome]}/{n}"
        entry["carries_of_changed"] = f"{carries}/{changed}"
        for field in ("days_from_correction", "days_from_creation"):
            values = [int(r[field]) for r in subset if r[field]]
            # Repo age is reported for the post group only.
            if len(values) == n:
                stats = (f"{statistics.median(values):g}", min(values), max(values))
            else:
                stats = ("", "", "")
            for suffix, value in zip(("median", "min", "max"), stats):
                entry[f"{field}_{suffix}"] = value
        result.append(entry)
    return result


def compare_cutoffs(rows, human):
    require(len(human) == len({key(r) for r in human}) == 6, "Expected six distinct HumanEval entries")
    require({r["old_reference_date"] for r in human} == {"2023-05-02"}
            and {r["release_published_utc"] for r in human} == {"2024-05-01T22:59:34Z"}
            and {r["new_reference_date"] for r in human} == {"2024-05-01"}, "Unexpected HumanEval cutoff")
    primary_human = {key(r): (r["group"], r["outcome"]) for r in rows if r["family"] == "humaneval"}
    others = [r["outcome"] for r in rows if r["family"] != "humaneval"]
    observed = []
    for label in ("old", "new"):
        included = {key(r): (r[label + "_group"], r[label + "_outcome"])
                    for r in human if r[label + "_group"] in GROUPS}
        if label == "old":
            require(included == primary_human, "Original HumanEval rows differ from the primary audit")
        outcomes = [status for _, status in included.values()]
        all_outcomes = others + outcomes
        observed.append((outcomes.count("changed"), len(outcomes), all_outcomes.count("changed"), len(all_outcomes)))
    require(observed == [(2, 4, 20, 67), (1, 3, 19, 66)], f"Unexpected sensitivity counts {observed}")
    return observed


def rebuild(args, work, cache):
    env = dict(os.environ, TASK07_WORK_DIR=str(work), TASK07_ARCHIVE=str(args.archive.resolve()),
               PYTHONDONTWRITEBYTECODE="1")
    def run(script, *options):
        subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, options)],
                       env=env, cwd=work, check=True)

    run("build_roster.py")
    run("check_history.py", "--all", "--git-cache", cache)
    rows = adjudicate(work / "audit_67.csv")
    run("humaneval_date_sensitivity.py", "--git-cache", cache,
        "--release-json", PACKAGE / "inputs/humanevalplus_v0.1.10.json")
    summary = summarize(rows)
    write_csv(work / "group_summary.csv", summary, list(summary[0]))
    counts = compare_cutoffs(rows, read_csv(work / "humaneval_date_sensitivity.csv"))
    for filename in OUTPUTS:
        rebuilt = (work / filename).read_bytes().replace(b"\r\n", b"\n")
        delivered = (PACKAGE / filename).read_bytes().replace(b"\r\n", b"\n")
        require(rebuilt == delivered,
                f"{filename} differs from the delivered file")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save verified tables in a new directory")
    parser.add_argument("--archive", type=Path, default=PACKAGE / "inputs/artifact",
                        help="Read the original artifact/ directory instead of the bundled census inputs")
    parser.add_argument("--git-cache", type=Path, help="Use an existing audit cache or fetch missing SHA pins")
    args = parser.parse_args()
    output = args.output.resolve() if args.output else None
    require(not output or not output.exists(), "Choose a new --output directory")
    with tempfile.TemporaryDirectory(dir=output.parent if output else None) as name:
        temp = Path(name)
        work = temp / "audit"
        work.mkdir()
        if args.git_cache:
            cache = args.git_cache.resolve()
        else:
            cache = temp / "git"
            cache.mkdir()
            unpack_git(cache)
        counts = rebuild(args, work, cache)
        if output:
            tables = temp / "tables"
            tables.mkdir()
            for filename in OUTPUTS:
                shutil.copyfile(work / filename, tables / filename)
            tables.rename(output)
    for label, (h, hn, total, n) in zip(("2023-05-02", "2024-05-01"), counts):
        print(f"HumanEval reference {label}: HumanEval {h}/{hn}, entire audit {total}/{n}")
    print(f"Verified all four CSVs after normalizing line endings. Final audit SHA-256 {PRIMARY_SHA256}")
    if output:
        print(output)


if __name__ == "__main__":
    main()
