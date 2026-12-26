"""Batch history audit for the original 47 Post and 20 pre_mod census entries."""
import csv
import os
import re
import tempfile
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from build_roster import HERE, build_roster, entry_key, read_rows
from census_scope import Census
from check_history import git


def write_table(path, records, fields):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     newline="", encoding="utf-8-sig") as handle:
        temp = Path(handle.name)
    try:
        with temp.open("w", newline="", encoding="utf-8-sig") as out:
            writer = csv.DictWriter(out, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def get_history(cache, repo, pin):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError("Invalid repository or pinned SHA")
    local = cache / pin
    if not (local / "HEAD").exists():
        local.mkdir(parents=True, exist_ok=True)
        git(local, "init", "--quiet", "--bare")
    try:
        ready = git(local, "rev-parse", "--verify", "refs/audit/pin").strip() == pin
    except RuntimeError:
        ready = False
    if not ready:
        git(local, "fetch", "--no-tags", "--filter=blob:none",
            "https://huggingface.co/datasets/" + repo, pin + ":refs/audit/pin")
    if git(local, "rev-parse", "--is-shallow-repository").strip() != "false":
        raise ValueError("Incomplete (shallow) Git history")
    log = git(local, "-c", "core.quotePath=false", "log", "--reverse", "--first-parent",
              "--diff-merges=first-parent", "--root", "--raw", "--no-renames", "--no-abbrev",
              "--format=COMMIT %H %cI %P", pin)
    commits = []
    for line in log.splitlines():
        if line.startswith("COMMIT "):
            _, sha, stamp, *parents = line.split()
            day = datetime.fromisoformat(stamp).astimezone(timezone.utc).date().isoformat()
            commits.append((sha, day, parents, {}))
        elif line.startswith(":"):
            meta, path = line.split("\t", 1)
            _, _, old, new, status = meta.split()
            if old != new:
                commits[-1][3][path] = status
    if not commits or commits[0][2] or commits[-1][0] != pin:
        raise ValueError("Incomplete first-parent history")
    return commits


# These pinned histories were inspected: first uploads of subject/language shards were
# split across commits on one day. Still inspect all subsequent edits and migrations.
STAGED = {
    "baber/multilingual_mmlu", "li-lab/MMLU-ProX-Lite", "INSAIT-Institute/rit-mmlu",
    "PromptEval/MMLU_multi_prompt_v0", "akanepajs/mmlux-research", "llamastack/mmlu_cot",
    "nthngdy/mmlu_olmo_contamination", "nthngdy/mmlu_olmo_decontaminated",
    "sarvamai/gsm8k-indic", "ellamind/humaneval-multilingual", "iNeil77/HumanEval-XL",
    "ellamind/mbpp-multilingual",
}


def predecessors(repo, configs):
    # Verified former backing files of the SAME evaluated split. Match the
    # archived test-language selectors, including the Python-only mirror.
    if repo == "juletxara/mgsm":
        return {f"mgsm_{c}.tsv" for c in configs}
    if repo == "jon-tow/okapi_hellaswag":
        return {f"data/{c}_validation.json" for c in configs}
    return {
        # CS CSV at 7a807d7 includes Split=test; later separated into per-split Parquets.
        "EC-DGT-AI/EU-MMLU": {"eu_mmlu_CS_CZ.csv"},
        # Same test shard, successive HF filename fingerprints; all three LFS payloads differ.
        "codeparrot/instructhumaneval": {"data/test-00000-of-00001-96f958a1a383b211.parquet",
                                         "data/test-00000-of-00001-04d095eb1035b769.parquet"},
        "hails/mmlu_no_train": {"all/test-00000-of-00001.parquet", "data.tar"},
        "lighteval/mmlu": {"data.tar"},
        "bigcode/humanevalpack": {"data/python/data/humanevalpack.jsonl"},
        "TalTechNLP/MMLU_et": {"test.jsonl"},
        "cs-giung/clean-gsm8k-aug": {"test/data-00000-of-00001.arrow"},
        "cs-giung/clean-gsm8k-aug-nl": {"test/data-00000-of-00001.arrow"},
    }.get(repo, set())


def trace(row, paths, commits):
    seen, present = set(), set()
    reference = row["reference_date"]
    first = change = ambiguous = None
    repo = row["repo_id"]
    historical = predecessors(repo, {c for cfgs in paths.values() for c in cfgs})
    prior_seen = set()
    prior_first = None
    migration = None
    release_addition = None
    for sha, day, parents, edits in commits:
        hits = sorted(paths.keys() & edits.keys())
        in_window = day > reference and day >= row["created"]
        for old in sorted(historical & edits.keys()):
            if old not in prior_seen and edits[old] == "A" and prior_first is None:
                prior_first = sha, day, old
            if old in prior_seen and edits[old] == "M" and in_window and change is None and old != "data.tar":
                change = sha, day, old
            prior_seen.add(old)
        if in_window and prior_first and prior_first[0] != sha and migration is None and any(edits[p] == "A" for p in hits):
            migration = sha, day, next(p for p in hits if edits[p] == "A")
        # ProX v2 adds an evaluated language to the released v1 benchmark.
        if repo == "li-lab/MMLU-ProX" and in_window and sha.startswith("08c4e30d6") and edits.get("af/test-00000-of-00001.parquet") == "A":
            release_addition = sha, day, "af/test-00000-of-00001.parquet"
        earlier_upload = bool(seen)
        if hits and first is None:
            first = sha, day, hits[0]
        for p in hits:
            status = edits[p]
            if in_window and p in seen and change is None:
                change = sha, day, p
            if status == "D":
                present.discard(p)
            else:
                present.add(p)
            seen.add(p)
        if in_window and ambiguous is None:
            new_files = [p for p in hits if edits[p] == "A"]
            removed = [p for p, s in edits.items() if s == "D" and
                       p.lower().endswith((".parquet", ".csv", ".jsonl", ".json", ".tar", ".zip", ".gz", ".arrow"))]
            if new_files and removed:
                ambiguous = ("Check earlier filename or repack", sha, day, new_files[0], removed[0])
            elif new_files and earlier_upload and (repo not in STAGED or day != first[1]):
                ambiguous = ("Distinguish staged first uploads from adding data later", sha, day, new_files[0], "")
            elif len(parents) > 1:
                ambiguous = ("Inspect merged branch history", sha, day, "", "")
            elif removed and any(re.search(r"test" if row["split"] == "test" else "test|validation", p, re.I) for p in removed):
                ambiguous = ("Check whether removed historical split served this copy", sha, day,
                             next(p for p in removed if re.search("test" if row["split"] == "test" else "test|validation", p, re.I)), "")
    row["commits_checked"] = len(commits)
    row["commits_after_reference"] = sum(day > reference and day >= row["created"] for _, day, _, _ in commits)
    initial = prior_first or first
    if initial and initial[1] >= row["created"]:
        row["initial_upload_sha"], row["initial_upload_date"], row["initial_upload_path"] = initial
    if first:
        row["first_pinned_path_sha"], row["first_pinned_path_date"], _ = first
    change_note = "Subsequent change to a previously uploaded audited path."
    if change is None and migration:
        change = migration
        change_note = "Test data repackaged from " + ", ".join(sorted(prior_seen)[:3]) + ". File-level change; item edits not established."
    if change is None and release_addition:
        change = release_addition
        change_note = "Version 2 adds Afrikaans test data after the initial version 1 release."
    missing = paths.keys() - present
    if missing:
        row.update(outcome="undetermined", notes="Missing at pinned SHA: " + sorted(missing)[0])
    elif change:
        row["evidence_sha"], row["evidence_date"], row["evidence_path"] = change
        row.update(outcome="changed", notes=change_note)
    elif ambiguous:
        reason, sha, day, path, older = ambiguous
        row.update(outcome="undetermined", evidence_sha=sha, evidence_date=day, evidence_path=path,
                   notes=reason + (": " + older if older else ""))
    else:
        row.update(outcome="no_change", evidence_sha=commits[-1][0], evidence_date=commits[-1][1],
                   evidence_path=first[2], notes="Audited file history checked through pin; no subsequent data change.")
    if row["outcome"] == "undetermined" and repo == "tasksource/mmlu":
        row["notes"] = "Compare external Dropbox ZIP served by historical mmlu.py with the subject test Parquets first uploaded 2025-07-18; prior external revision is not pinned."
    if row["outcome"] == "undetermined" and repo == "sarvamai/mmlu-indic":
        row["notes"] = "Check whether older data/test-00000-of-00001.parquet contains English rows before attributing its replacement to the English-only copy."
    if row["outcome"] == "undetermined" and (repo not in STAGED):
        # Earliest known modern filename can be later than the actual first upload.
        if row["notes"].startswith(("Compare external", "Check earlier", "Check whether", "Identify test", "Inspect merged")):
            for key in ("initial_upload_sha", "initial_upload_date", "initial_upload_path"):
                row.pop(key, None)
    if initial and initial[1] < row["created"]:
        row["notes"] += " Earliest data commit predates repo creation (inherited history); local initial upload date unknown."
    if repo in STAGED and row["outcome"] == "no_change":
        row["notes"] += " Same-day initial publication across multiple shards/configs."
    if row["outcome"] == "undetermined":
        row["review_scope"] = "outcome"
    elif initial and initial[1] < row["created"]:
        row["review_scope"] = "initial upload date only"
    else:
        row["review_scope"] = ""
    if row.get("evidence_sha"):
        row["evidence_url"] = row["history_url"].replace("/commits/", "/commit/").rsplit("/", 1)[0] + "/" + row["evidence_sha"]


def audit_one(base, census, cache):
    row = dict(base)
    manifest_rows = []
    try:
        pin, snap, paths, split, source = census.scope(row)
        config = sorted({cfg for values in paths.values() for cfg in values})
        joined = " | ".join(sorted(paths))
        row.update(config=" | ".join(config), split=split, pinned_sha=pin,
                   audited_paths=joined if len(joined) < 24000 else "See audit_paths.csv (filter by copy)",
                   path_count=len(paths), snapshot_date=snap, scope_source=source,
                   days_from_correction=(date.fromisoformat(snap)-date.fromisoformat(row["reference_date"])).days,
                   history_url=f"https://huggingface.co/datasets/{row['repo_id']}/commits/{pin}")
        if row["group"] == "post":
            row["days_from_creation"] = (date.fromisoformat(snap)-date.fromisoformat(row["created"])).days
        for p, cfgs in sorted(paths.items()):
            file_split = split
            if row["repo_id"] == "baber/multilingual_mmlu":
                file_split = f"MMLU test; Hub config={p.split(chr(47))[1]}, split={cfgs[0]}"
            elif row["repo_id"] == "iNeil77/HumanEval-XL":
                file_split = f"HumanEval test; Hub config=python, split={cfgs[0]}"
            manifest_rows.append(dict(family=row["family"], copy=row["copy"], pinned_sha=pin,
                                      config=" | ".join(cfgs), split=file_split, path=p))
        trace(row, paths, get_history(cache, row["repo_id"], pin))
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        row.update(outcome="undetermined", review_scope="outcome", notes=str(error))
    print(f"{row['outcome']:12} {row['copy']}", flush=True)
    return row, manifest_rows


def batch(cache):
    census = Census()
    roster = build_roster()
    target = HERE / "audit_67.csv"
    saved = read_rows(target) if target.exists() else []
    if saved and ([entry_key(r) for r in saved] != [entry_key(r) for r in roster]):
        raise ValueError("Existing audit identities/order differ from the frozen roster.")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda row: audit_one(row, census, cache), roster))
    rows = [item[0] for item in results]
    mappings = [p for _, paths in results for p in paths]
    fields = list(saved[0]) if saved else list(roster[0])
    fields = list(dict.fromkeys([*fields, *(k for row in rows for k in row)]))
    if saved:
        generated = set().union(*(row.keys() for row in rows))
        for old, row in zip(saved, rows):
            row.update({k: v for k, v in old.items() if k not in generated})
    unclear = [r for r in rows if r.get("review_scope")]
    write_table(HERE / "audit_paths.csv", mappings, ["family","copy","pinned_sha","config","split","path"])
    write_table(HERE / "manual_review.csv", unclear, fields)
    write_table(target, rows, fields)
    print(dict(Counter(row["outcome"] for row in rows)))
