"""Offline W4 sensitivity. Run with Python 3 from the repository root."""

import csv, json, subprocess, tempfile, zipfile, re
from datetime import date, datetime, timezone
from pathlib import Path

HISTORY = Path("analyses/copy-update-history")
STUDY = Path("release/study")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], encoding="utf-8"
    ).splitlines()


def trace(cache, archive, pin, paths):
    """First-parent commit that introduced the current uninterrupted blob at each path."""
    assert re.fullmatch("[0-9a-f]{40}", pin)
    repo = cache / pin
    if not repo.exists():
        repo.mkdir()
        git(repo, "init", "--quiet", "--bare")
        for member in archive.namelist():
            if member.startswith(pin + "/"):
                name = member.split("/")[1]
                assert re.fullmatch("pack-[0-9a-f]{40}\\.(idx|pack)", name)
                (repo / "objects/pack" / name).write_bytes(archive.read(member))
    revisions = git(repo, "log", "--first-parent", "--format=%H %ct", pin)
    current = {}
    for line in reversed(revisions):
        rev, stamp = line.split()
        day = datetime.fromtimestamp(int(stamp), timezone.utc).date().isoformat()
        tree = {
            row.split("\t", 1)[1]: row.split()[2]
            for row in git(repo, "ls-tree", "-r", rev)
        }
        for path in paths:
            if path not in tree:
                current.pop(path, None)
            elif path not in current or current[path][0] != tree[path]:
                current[path] = (tree[path], day, rev)
    assert set(current) == paths
    return current


def main():
    rows = [
        r
        for r in read(STUDY / "census_copies.csv")
        if r["post_opportunity_group"] == "downloadable_release"
    ]
    dates = {r["family"]: r for r in read(STUDY / "releases.csv")}
    hist = read(HISTORY / "audit_67.csv")
    files = read(HISTORY / "audit_paths.csv")
    assert len(rows) == 14 and len(hist) == 67
    results = []
    with (
        tempfile.TemporaryDirectory() as tmp,
        zipfile.ZipFile(HISTORY / "inputs/git-packs.zip") as z,
    ):
        for r in rows:
            family, name = r["family"], r["copy"]
            private = name.startswith("personal copy ")
            # In this subset family + creation day is unique even for masked repos.
            (h,) = [
                x
                for x in hist
                if x["family"] == family
                and x["created"] == r["created"]
                and x["group"] == "post"
            ]
            assert (private or h["copy"] == name) and h["carries"].lower() == r[
                "carries"
            ].lower()
            pin = h["pinned_sha"]
            paths = {
                f["path"]
                for f in files
                if f["family"] == family
                and f["copy"] == h["copy"]
                and f["pinned_sha"] == pin
            }
            assert len(paths) == int(h["path_count"]) > 0
            events = trace(Path(tmp), z, pin, paths)
            observed = sorted((d, s) for _, d, s in events.values())
            cutoff = dates[family]["released_utc"]
            lo, hi = observed[0][0], observed[-1][0]
            unknown = not h["initial_upload_date"] or lo < r["created"]
            lag = lambda d: (date.fromisoformat(d) - date.fromisoformat(cutoff)).days
            status = (
                "unknown"
                if unknown
                else "after"
                if lo > cutoff
                else "before"
                if hi < cutoff
                else "same_day"
                if hi == lo
                else "mixed"
            )
            results.append(
                dict(
                    family=family,
                    copy=name,
                    version=dates[family]["version"],
                    release=cutoff,
                    file_count=len(paths),
                    earliest_current_blob_utc=lo,
                    latest_current_blob_utc=hi,
                    days_min="" if unknown else lag(lo),
                    days_max="" if unknown else lag(hi),
                    timing=status,
                    carries=r["carries"],
                    pinned_sha="" if private else pin,
                    data_commits=""
                    if private
                    else " ".join(sorted({s for d, s in observed})),
                    note="Inherited history. Date of local publication unknown."
                    if unknown
                    else "",
                )
            )
    path = STUDY / "timing.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    for kind in ("before", "same_day", "after", "mixed", "unknown"):
        subset = [r for r in results if r["timing"] == kind]
        print(
            kind,
            len(subset),
            "carrying",
            sum(r["carries"].lower() == "true" for r in subset),
        )
    print("Files:", sum(r["file_count"] for r in results))


if __name__ == "__main__":
    main()
