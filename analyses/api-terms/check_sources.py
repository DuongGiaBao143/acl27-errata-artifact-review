"""Check cached adjudication IDs against the private snapshot, without API calls.

Only aggregate counts are printed. Cached outputs do not contain request bodies.
Run with Python 3.12 and pyarrow. The argument is the snapshot's project root.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def check(root):
    data = root / "artifact/data"
    results = root / "artifact/results"
    manifest = (root / "SHA256SUMS.txt").read_text(encoding="utf-8")
    hashes = {line[66:]: line[:64] for line in manifest.splitlines() if len(line) > 66}

    def verified(path):
        name = path.relative_to(root).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Snapshot checksum mismatch for {name}")
        return path

    groups = defaultdict(set)
    cached = 0
    for path in sorted((results / "adjudication_raw").glob("*.jsonl")):
        with verified(path).open(encoding="utf-8") as stream:
            for line in stream:
                tags = json.loads(line)["id"].split(":")
                groups[tags[0]].add(tags[-1])
                cached += 1
    if cached != 1419 or {k: len(v) for k, v in groups.items()} != {
        "wk": 100, "ok": 100, "hard": 100, "memo": 200
    }:
        raise ValueError("Unexpected cache inventory")
    uids = set().union(*groups.values())
    if len(uids) != 300 or groups["memo"] != groups["wk"] | groups["hard"]:
        raise ValueError("Unexpected overlap across controls")

    raw = data / "raw"
    redux = raw / "edinburgh-dawg__mmlu-redux-2.0"
    for source in (raw / "cais__mmlu", redux):
        verified(source / "README.txt")

    counts = Counter()
    original = {}
    mmlu = verified(raw / "cais__mmlu/all/test-00000-of-00001.parquet")
    for row in pq.read_table(mmlu).to_pylist():
        subject = row["subject"]
        uid = f"{subject}/{counts[subject]}"
        counts[subject] += 1
        if uid in uids:
            original[uid] = row

    def selected(file):
        rows = pq.read_table(verified(file)).to_pylist()
        found = {r["uid"]: r for r in rows if r["uid"] in uids}
        if found.keys() != uids:
            raise ValueError(f"Missing linked items in {file.name}")
        return found

    canonical = selected(data / "items/canonical.parquet")
    for uid in uids:
        for field in ("question", "choices", "answer", "subject"):
            if original[uid][field] != canonical[uid][field]:
                raise ValueError(f"MMLU source mismatch for {uid} ({field})")

    annotations = selected(data / "errata/redux2_all.parquet")
    with verified(results / "adjudication.csv").open(encoding="utf-8") as stream:
        proposals = list(csv.DictReader(stream))
    if len(proposals) != 100 or {r["uid"] for r in proposals} != groups["wk"]:
        raise ValueError("Mismatch between correction records and cached IDs")

    subjects = {}
    for row in proposals:
        uid = row["uid"]
        link = annotations[uid]
        subject = link["subject"]
        if subject not in subjects:
            shard, = (redux / subject).glob("data-*.arrow")
            with pa.ipc.open_stream(str(verified(shard))) as stream:
                subjects[subject] = stream.read_all().to_pylist()
        source = subjects[subject][link["redux_idx"]]
        if not (
            source["error_type"] == link["error_type"] == "wrong_groundtruth"
            and str(source["correct_answer"]) == link["correct_answer"]
            and int(link["fixed_answer"]) == int(row["corrected"])
            and int(original[uid]["answer"]) == int(row["published"])
        ):
            raise ValueError(f"Correction lineage mismatch for {uid}")
    print(f"{cached} cached outputs, {len(uids)} MMLU items, {len(proposals)} Redux proposals")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    check(parser.parse_args().snapshot.resolve())
