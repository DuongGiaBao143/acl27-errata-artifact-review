"""Fixed input selection and scenario construction. See DESIGN.md."""
import csv
import hashlib
import json
from pathlib import Path
import sys
from collections import Counter
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT/"tmp/p0qa/new-holdout"
WORK = ROOT/"tmp/p0qa/v5"
ARCHIVE = Path.home()/"openresearch/files/acl27-p05-errata-ce761f/archive/ERRATA-tool-v2-v4-private.zip"
LEGACY = HERE.parent/"v4-fresh-replay"
SEED = 20261214
WRAP = "Please answer the following question: "
SPLITS = {
    "dev": ["csqa0", "qasc0", "lcr0", "lcr1", "lcrEarly0", "omni0", "omni1"],
    "validation": ["mathEarly0", "math1", "reasonEarly0", "reason1"],
}


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def legacy_check():
    for path, expected in json.loads((HERE/"legacy.json").read_text()).items():
        f = ARCHIVE if path == "archive" else ROOT/path
        if sha(f) != expected:
            raise ValueError("Changed legacy input: "+path)


def get_data(split):
    if split == "test":
        verify_freeze()
        return json.loads((WORK/"test.json").read_text(encoding="utf8"))
    files = json.loads((LEGACY/"inputs.json").read_text())
    data = {}
    for name, info in files.items():
        src = CACHE/name
        if src.stem not in SPLITS[split]:
            continue
        if sha(src) != info["sha256"]:
            raise ValueError("Prior input digest mismatch")
        if name.endswith(".csv"):
            with src.open(encoding="utf-8-sig", newline="") as f:
                data[src.stem] = list(csv.DictReader(f))
        else:
            data[src.stem] = pq.read_table(src).to_pylist()
    mc, revisions = {}, {}
    if split == "dev":
        for tag in ("csqa", "qasc"):
            mc[tag] = [dict(question=r["question"], choices=r["choices"]["text"],
                            gold=r["choices"]["label"].index(r["answerKey"])) for r in data[tag+"0"]]
        pairs = [("lcr", "lcr0", "lcr1"), ("cumulative", "lcrEarly0", "lcr1"),
                 ("older", "lcr0", "lcr1"), ("unsafe", "omni0", "omni1")]
    else:
        pairs = [("math", "mathEarly0", "math1"), ("reason", "reasonEarly0", "reason1")]
    for tag, old, new in pairs:
        def qa(name):
            rows = {r["question_id"]: dict(question=r["question"], answer=r["answer"]) if "question" in r
                    else dict(question=r["turns"][0], answer=r["ground_truth"]) for r in data[name]}
            if len(rows) != len(data[name]):
                raise ValueError("Repeated ID")
            return rows
        a, b = qa(old), qa(new)
        c = qa("lcrEarly0") if tag == "older" else a
        revisions[tag] = [[a[k], b[k], c[k]] for k in a if k in b]
        if split == "validation":
            source = list(a.values())
            items = []
            for i, row in enumerate(source):
                choices = []
                for q in source[i:]+source[:i]:
                    if q["answer"].strip() and q["answer"] not in choices:
                        choices.append(q["answer"])
                    if len(choices) == 4:
                        break
                if len(choices) < 4 or not row["answer"].strip():
                    continue
                pos = i % 4
                items.append(dict(question=row["question"], choices=choices[-pos:]+choices[:-pos], gold=pos))
            mc[tag] = items
    return {"mc": mc, "revisions": revisions}


def scenarios(data):
    for tag, series in data["revisions"].items():
        cases = []
        for i, (a, b, row) in enumerate(series):
            goal = b if tag != "older" else dict(row, answer=b["answer"])
            status = "unchanged" if a == b else "unsafe" if tag == "unsafe" else "eligible"
            cases.append((row, a, b, goal if status=="eligible" else row, status))
        if any(x[4] != "unchanged" for x in cases):
            yield tag, cases
    for tag, samples in data["mc"].items():
        for mode in ("rekey", "replace", "mixed", "drift"):
            cases = []
            for i, b in enumerate(samples):
                g, options = b["gold"], b["choices"]
                n = len(options)
                a = dict(b, gold=(g+1) % n)
                if mode == "replace":
                    values = list(options)
                    values[g] = f"__wrong_{i}__"
                    if values[g] in options:
                        raise ValueError("Marker collision")
                    a = dict(b, choices=values)
                row, goal, status = a, b, "eligible"
                if mode == "mixed" and i % 3:
                    values = list(options)
                    if i % 3 == 1:
                        values[a["gold"]] = f"__local_{i}__"
                        status = "unknown"
                    else:
                        values[(g+2) % n] = values[g]
                        status = "duplicate"
                    row = goal = dict(a, choices=values)
                if mode == "drift":
                    # Shift option zero to the end. Derive ground truth from the original index.
                    row = dict(a, question=WRAP+a["question"], choices=options[1:]+options[:1],
                               gold=(a["gold"]-1) % n)
                    goal = dict(row, gold=(g-1) % n)
                cases.append((row, a, b, goal, status))
            yield tag+"_"+mode, cases


def verify_freeze():
    manifest = json.loads((HERE/"freeze.json").read_text())
    for name, h in manifest["files"].items():
        if sha(HERE/name) != h:
            raise ValueError(f"Frozen component changed: {name}")
    if (WORK/"test.json").exists():
        pins = json.loads((HERE/"test_sources.json").read_text())
        if pins["freeze"] != sha(HERE/"freeze.json") or pins["test_sha256"] != sha(WORK/"test.json"):
            raise ValueError("Test selection changed")
