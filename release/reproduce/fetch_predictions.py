#!/usr/bin/env python
"""Fetch immutable public five-shot runs; rebuild UID-aligned likelihood caches."""
import argparse
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import unicodedata
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

if os.name == "nt" and (Path(sys.prefix) / "Library/bin").is_dir():
    _dll = os.add_dll_directory(str(Path(sys.prefix) / "Library/bin"))
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DEFAULT_SOURCES = HERE.parent / "study/model_sources.json"
LL = ["llA", "llB", "llC", "llD"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def likelihood_digest(frame):
    """Serialization-independent identity: sorted UID LF, four little-endian f64s."""
    require(not frame.uid.duplicated().any(), "Duplicate prediction UIDs")
    h = hashlib.sha256()
    for row in frame.sort_values("uid")[["uid", *LL]].itertuples(index=False, name=None):
        h.update((str(row[0]) + "\n").encode("utf-8"))
        h.update(np.asarray(row[1:], dtype="<f8").tobytes())
    return h.hexdigest()


def norm(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text))).strip().lower()


def key(question, choices):
    # Tuple boundaries avoid delimiter collisions. Choice order is never sorted.
    return tuple(norm(x) for x in [question, *choices])


def parse_example(example):
    match = re.fullmatch(r"(.*)\nA\. (.*)\nB\. (.*)\nC\. (.*)\nD\. (.*)\nAnswer:\s*", str(example), re.S)
    require(match is not None, "Unrecognized archived MMLU query format")
    return match.group(1), list(match.group(2, 3, 4, 5))


def likelihoods(value):
    if isinstance(value, str):
        value = value.strip("[]").replace(",", " ").split()
    result = np.asarray(value, dtype=np.float64).ravel()
    require(result.shape == (4,) and np.isfinite(result).all(), "Expected four finite likelihoods")
    return result


def cached_source(repo, revision, file, cache_dir, offline=False, timeout=120):
    """Content-addressed names also work on Windows (upstream names contain |/:)."""
    path = Path(cache_dir) / (file["sha256"] + ".parquet")
    if path.is_file():
        require(digest(path) == file["sha256"], "Corrupt cached public file: " + path.name)
        return path
    require(not offline, "Offline cache missing SHA256 " + file["sha256"])
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/datasets/{repo}/resolve/{revision}/{quote(file['path'], safe='/')}"
    for attempt in range(4):
        try:
            request = Request(url, headers={"User-Agent": "ERRATA-public-reproduction/1"})
            with urlopen(request, timeout=timeout) as response:
                payload = response.read()
            require(len(payload) == file["size"], "Public download length mismatch")
            require(hashlib.sha256(payload).hexdigest() == file["sha256"], "Public download SHA256 mismatch")
            temp = path.with_suffix("." + uuid4().hex + ".part")
            temp.write_bytes(payload)
            temp.replace(path)
            return path
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def load_canonical(pin, cache_dir, offline=False):
    frame = pd.read_parquet(cached_source(pin["repo"], pin["revision"], pin["file"], cache_dir, offline))
    frame["canonical_idx"] = frame.groupby("subject", sort=False).cumcount()
    frame["uid"] = frame.subject + "/" + frame.canonical_idx.astype(str)
    require(len(frame) == frame.uid.nunique() == 14042, "Canonical test split must have 14042 unique items")
    return frame


def link_subject(raw, canonical):
    """Replay original FIFO linking, with explicit coverage and ambiguity checks."""
    candidates = defaultdict(deque)
    for row in canonical.itertuples():
        candidates[key(row.question, row.choices)].append(row.uid)
    duplicate_keys = sum(len(v) > 1 for v in candidates.values())
    rows = []
    for row in raw.itertuples():
        question, choices = parse_example(row.example)
        queue = candidates.get(key(question, choices))
        require(bool(queue), "Archived query has no unused canonical match")
        uid = queue.popleft()
        values = likelihoods(row.predictions)
        rows.append(dict(uid=uid, **dict(zip(LL, values))))
    require(len(rows) == len(canonical) and all(not q for q in candidates.values()), "Incomplete subject coverage")
    return rows, duplicate_keys


def duplicate_audit(frame, canonical):
    groups = defaultdict(list)
    for row in canonical.itertuples():
        groups[(row.subject, key(row.question, row.choices))].append(row.uid)
    duplicates = [uids for uids in groups.values() if len(uids) > 1]
    indexed = frame.set_index("uid")
    varied = 0
    for uids in duplicates:
        values = indexed.loc[uids, LL].to_numpy()
        varied += int(not np.array_equal(values, np.broadcast_to(values[0], values.shape)))
    return dict(duplicate_keys=len(duplicates), duplicate_rows=sum(map(len, duplicates)),
                duplicate_keys_with_different_likelihoods=varied)


def fetch_model(entry, canonical, cache_dir, out_dir, offline=False, workers=12):
    require(entry["included"], "Cannot fetch an excluded model")
    file = Path(out_dir) / (entry["model"].replace("/", "__") + ".parquet")
    if file.is_file():
        frame = pd.read_parquet(file)
        require(likelihood_digest(frame) == entry["likelihood_sha256"], "Existing prediction cache differs")
        return {"model": entry["model"], "items": len(frame), "reused": True,
                "likelihood_sha256": likelihood_digest(frame), **duplicate_audit(frame, canonical)}
    sources = entry["files"]
    require(len(sources) == 57, "Expected 57 public subject files")
    def fetch(source):
        return cached_source(entry["repo"], entry["revision"], source, cache_dir, offline)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        paths = list(pool.map(fetch, sources))
    rows, duplicates = [], 0
    seen = set()
    for source, path in zip(sources, paths):
        subject = re.search(r"hendrycksTest-([a-z_]+)\|5_", source["path"])
        require(subject is not None, "Expected five-shot subject filename")
        subject = subject.group(1)
        require(subject not in seen, "Duplicate public subject file")
        seen.add(subject)
        raw = pd.read_parquet(path, columns=["example", "predictions"])
        linked, dup = link_subject(raw, canonical.loc[canonical.subject.eq(subject)])
        rows.extend(linked)
        duplicates += dup
    result = pd.DataFrame(rows)
    require(len(result) == result.uid.nunique() == 14042, "Prediction coverage differs")
    require(likelihood_digest(result) == entry["likelihood_sha256"], "Public numeric likelihoods differ from archive")
    file.parent.mkdir(parents=True, exist_ok=True)
    temp = file.with_suffix(".part")
    result.to_parquet(temp, index=False)
    require(likelihood_digest(pd.read_parquet(temp)) == entry["likelihood_sha256"], "Written cache failed identity check")
    temp.replace(file)
    return {"model": entry["model"], "items": len(result), "duplicate_keys": duplicates,
            "likelihood_sha256": likelihood_digest(result), "reused": False, **duplicate_audit(result, canonical)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--model", action="append", help="Repeat for subsets; default all 69 retained models")
    parser.add_argument("--offline", action="store_true", help="Only read previously fetched content-addressed raw files")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent files per active model")
    parser.add_argument("--model-workers", type=int, default=3, help="Concurrent models (total connections = workers times model-workers)")
    args = parser.parse_args()
    require(1 <= args.workers <= 32, "workers must be 1..32")
    require(1 <= args.model_workers <= 8 and args.model_workers * args.workers <= 64, "Use at most 64 total download workers")
    sources = json.loads(args.sources.read_text(encoding="utf-8"))
    entries = [x for x in sources["models"] if x["included"] and (not args.model or x["model"] in args.model)]
    require(bool(entries), "No retained models selected")
    if args.model:
        require(set(args.model) == {x["model"] for x in entries}, "Unknown or excluded model requested")
    canonical = load_canonical(sources["canonical_source"], args.cache_dir, args.offline)
    reports = []
    def rebuild(entry):
        report = fetch_model(entry, canonical, args.cache_dir, args.out_dir, args.offline, args.workers)
        print(json.dumps(report), flush=True)
        return report
    with ThreadPoolExecutor(max_workers=args.model_workers) as pool:
        for report in pool.map(rebuild, entries):
            reports.append(report)
            temp = args.out_dir / "fetch_report.json.part"
            temp.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
            temp.replace(args.out_dir / "fetch_report.json")


if __name__ == "__main__":
    main()
