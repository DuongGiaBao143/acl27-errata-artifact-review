"""Rebuild inputs/release_history.json: when did each MMLU correction record first become public?

Network, no credentials. Compares the annotation files of every Redux 2.0 revision and every Platinum mmlu_math
revision. Only ids, dates, revisions and error types are stored, never benchmark or annotation text.

  python release_dates.py --snapshot <study archive>/artifact --cache <new empty dir>
"""
import argparse
import io
import json
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc

HERE = Path(__file__).resolve().parent
REDUX, PLATINUM = "edinburgh-dawg/mmlu-redux-2.0", "madrylab/platinum-bench"
REDUX_PIN = "372ea425445d51e1ba1188c56e5e893f8138621f"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
    return urllib.request.urlopen(req, timeout=120).read()


def api(repo, tail):
    return json.loads(get(f"https://huggingface.co/api/datasets/{repo}/{tail}"))


def commits(repo):
    """Oldest first."""
    out, page = {}, 0
    while True:
        batch = api(repo, f"commits/main?limit=100&p={page}")
        new = [c for c in batch if c["id"] not in out]
        if not new:
            return sorted(out.values(), key=lambda c: c["date"])
        out.update({c["id"]: c for c in new})
        page += 1


def blobs(repo, sha, folder=""):
    try:
        tree = api(repo, f"tree/{sha}/{folder}?recursive=true&limit=1000")
    except urllib.error.HTTPError:
        return {}
    return {f["path"]: (f.get("lfs") or {}).get("oid") or f["oid"] for f in tree if f["type"] == "file"}


def norm(s):
    return " ".join(str(s).split()).lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    a = ap.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    can = pd.read_parquet(a.snapshot / "data/items/canonical.parquet")
    uid = {(s, norm(q)): u for s, q, u in zip(can.subject, can.question, can.uid)}

    def fetch(repo, sha, path, blob):
        f = a.cache / blob
        if not f.exists():
            f.write_bytes(get(f"https://huggingface.co/datasets/{repo}/resolve/{sha}/{path}"))
        return f.read_bytes()

    changes, prev, seen = [], {}, {}
    for c in commits(REDUX):
        files = {p: b for p, b in blobs(REDUX, c["id"]).items() if p.endswith(".arrow")}
        for path, blob in files.items():
            subject = path.split("/")[0]
            if subject not in set(can.subject) or seen.get(subject) == blob:
                continue
            first = subject not in seen
            seen[subject] = blob
            if first and c["date"][:10] == "2024-08-17":
                prev[subject] = (c["id"], path, blob)
                continue
            table = lambda ref: ipc.open_stream(pa.BufferReader(fetch(REDUX, *ref))).read_all().to_pylist()
            now = (c["id"], path, blob)
            for old, new in zip(table(prev[subject]), table(now), strict=True):
                if old["error_type"] != new["error_type"] or old["correct_answer"] != new["correct_answer"]:
                    changes.append(dict(date=c["date"][:10], revision=c["id"], uid=uid[subject, norm(new["question"])],
                                        error_type_before=old["error_type"], error_type_after=new["error_type"]))
            prev[subject] = now
        if c["id"] == REDUX_PIN:
            break
    assert len(seen) == can.subject.nunique() == 57

    first, last = {}, None
    for c in commits(PLATINUM):
        for path, blob in blobs(PLATINUM, c["id"], "mmlu_math").items():
            if not path.endswith(".parquet") or blob == last:
                continue
            last = blob
            d = pd.read_parquet(io.BytesIO(fetch(PLATINUM, c["id"], path, blob)))
            d = d[d.cleaning_status == "rejected"]
            for q in d.question:
                hits = {u for (s, t), u in uid.items() if t == norm(q)}
                assert len(hits) == 1
                first.setdefault(hits.pop(), dict(date=c["date"][:10], revision=c["id"]))

    v2 = [json.loads(x) for x in (a.snapshot / "results/errata_records.jsonl").read_text(encoding="utf-8").splitlines()]
    later = {x["uid"]: x["date"] for x in changes}
    later.update({u: x["date"] for u, x in first.items()})
    avail = pd.DataFrame([dict(fix=r["fix"], first_public=later.get(r["source_id"], "2024-08-17"),
                               source="Platinum mmlu_math" if r["error_type"] == "platinum_rejected" else "Redux 2.0")
                          for r in v2])
    counts = avail.groupby(["fix", "source", "first_public"]).size().rename("records").reset_index()
    out = dict(
        note="Ids, dates and error types only. Dates are UTC commit dates on the Hugging Face Hub.",
        redux_first_data_upload="2024-08-17", redux_pin=REDUX_PIN, redux_annotation_changes=changes,
        platinum_rejects={u: x for u, x in sorted(first.items())},
        mmlu_records=counts.to_dict("records"))
    path = HERE / "inputs/release_history.json"
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
