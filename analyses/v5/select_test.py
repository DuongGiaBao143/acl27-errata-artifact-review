"""Pin a pair of new MCQ families from a declarative field map only after freeze."""
import csv
import hashlib
import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
from cases import ROOT, HERE, WORK, SEED, get_data, verify_freeze, sha, legacy_check
from v5 import norm, validate


def code(q):
    return hashlib.md5(norm(q).encode()).hexdigest()


def historical():
    seen = set()
    for split in ("dev", "validation"):
        d = get_data(split)
        for rows in d["mc"].values():
            seen.update(code(x["question"]) for x in rows)
        for triples in d["revisions"].values():
            seen.update(code(x["question"]) for a in triples for x in a)
    base = ROOT/"artifact"
    seen.update(code(q) for q in pq.read_table(base/"data/items/canonical.parquet", columns=["question"])["question"].to_pylist())
    with (base/"results/errata_records_v3.jsonl").open(encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            seen.add(r["item"].get("content_hash"))
    return seen


def project(row, spec):
    opts = spec["options"]
    if isinstance(opts, list):
        choices = [row[k] for k in opts]
    else:
        choices = row[opts]
    labels = spec.get("labels")
    if isinstance(choices, dict):
        labels = choices["label"]
        choices = choices["text"]
    key = row[spec["key"]]
    if labels is not None:
        position = list(labels).index(key)
    else:
        if type(key) not in (str, int):
            raise ValueError("Invalid index type")
        position = int(key) - spec.get("base", 0)
    r = dict(question=row[spec["question"]], choices=choices, gold=position)
    validate(r)
    if len(choices) < 3:
        raise ValueError("Too few choices")
    return r


def load(path):
    if path.suffix == ".parquet":
        return pq.read_table(path).to_pylist()
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix == ".jsonl":
        return [json.loads(s) for s in text.splitlines() if s.strip()]
    return json.loads(text)


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", type=Path, help="Initial selection only, a JSON map of tag to source")
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args()
    legacy_check()
    verify_freeze()
    dest = HERE/"test_sources.json"
    if args.map and dest.exists():
        raise ValueError("Already selected")
    prior = None if args.map else json.loads(dest.read_text(encoding="utf8"))
    specs = json.loads(args.map.read_text(encoding="utf8")) if args.map else prior["sources"]
    if len(specs) != 2:
        raise ValueError("Specify both test families")
    seen = historical()
    combined = {}
    WORK.mkdir(exist_ok=True, parents=True)
    for tag, source in specs.items():
        if not tag.isalnum() or Path(source["file"]).name != source["file"]:
            raise ValueError("Invalid input path")
        path = WORK/source["file"]
        if not path.exists() and args.download:
            with urllib.request.urlopen(source["url"], timeout=90) as stream:
                raw = stream.read(50_000_000)
            if hashlib.sha256(raw).hexdigest() != source["sha256"]:
                raise ValueError("Wrong download")
            path.write_bytes(raw)
        if sha(path) != source["sha256"]:
            raise ValueError("Wrong input")
        rows = load(path)
        stats = Counter(total=len(rows))
        order = sorted(range(len(rows)),key=lambda i:hashlib.sha256(f"{SEED}|{tag}|{i}".encode()).digest())
        valid = []
        for i in order:
            try:
                item = project(rows[i], source["fields"])
            except (ValueError, KeyError, TypeError):
                stats["bad_schema"] += 1
                continue
            if code(item["question"]) in seen:
                stats["overlap"] += 1
                continue
            valid.append(item)
        if not valid:
            raise ValueError(f"No eligible rows for {tag}")
        combined[tag] = valid[:500]
        seen.update(code(r["question"]) for r in valid)
        stats.update(used=len(combined[tag]), beyond_cap=max(0,len(valid)-500))
        source["counts"] = dict(stats)
        print(tag, dict(stats))
    data = json.dumps(dict(mc=combined, revisions={}), ensure_ascii=False, sort_keys=True).encode()
    ledger = dict(freeze=sha(HERE/"freeze.json"), sources=specs, test_sha256=hashlib.sha256(data).hexdigest())
    if args.map:
        with dest.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(ledger, indent=2)+"\n")
    elif ledger != prior:
        raise ValueError("Selection changed")
    (WORK/"test.json").write_bytes(data)


if __name__ == "__main__":
    main()
