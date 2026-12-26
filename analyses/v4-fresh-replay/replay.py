"""Offline, text-free scoring of the frozen private repair tool. See PROTOCOL.md."""
import argparse
import csv
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V1 = ROOT / "artifact/code/errata_lint_x.py"
V1_SHA = "b0ff561abb819905a54855db18123bd0896ef4df04374055cfff1e71073778d4"
V4_SHA = "b542ff29a971e6e63b9a7c6c52e7b4c081025c223b16eeea39b898c40844f301"
ADAPTER_SHA = "6fc2427789dfac39fd2bb2b56f2f8c5195a41c8bad2c30ff9a4ebfb692da803a"
INPUT_SHA = "caf5818726501bdc774eb94405cf4c65febf2bc72ea94646972e3e23281c70e0"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).replace("’", "'").lower().split())


def read_inputs(folder, download):
    manifest = (HERE / "inputs.json").read_bytes().replace(b"\r\n", b"\n")
    check(digest(manifest) == INPUT_SHA, "Pin manifest changed")
    result = {}
    for name, pin in json.loads(manifest).items():
        path = folder / name
        if download and not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(pin["url"], timeout=90) as stream:
                raw = stream.read(5_000_000)
            check(digest(raw) == pin["sha256"], name)
            path.write_bytes(raw)
        check(digest(path.read_bytes()) == pin["sha256"], name)
        if name.endswith(".csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                result[path.stem] = list(csv.DictReader(stream))
        else:
            result[path.stem] = pq.read_table(path).to_pylist()
    return result


def frozen(archive, folder):
    check(digest(V1.read_bytes().replace(b"\r\n", b"\n")) == V1_SHA, "Wrong V1")
    with zipfile.ZipFile(archive) as z:
        for rel, sha in [("artifact/code/errata_lint_x.py", V4_SHA),
                         ("analyses/external-qa/native_choices.py", ADAPTER_SHA)]:
            data = z.read("source/V4/" + rel)
            check(digest(data) == sha, "Archived file mismatch")
            (folder / Path(rel).name).write_bytes(data)
    spec = importlib.util.spec_from_file_location("native_choices", folder / "native_choices.py")
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    return folder / "errata_lint_x.py", adapter


def qa(q, a):
    check(q.strip() and a.strip(), "Empty source")
    return dict(question=q, best_answer=a, correct_answers=[a], incorrect_answers=[])


def record(i, src, dst):
    return dict(schema_version="errata-patch/3", id=f"r{i}", status="active",
                benchmark=dict(family="replay"),
                item=dict(source_id=f"s{i}", content_hash=hashlib.md5(norm(src["question"]).encode()).hexdigest(),
                          anchors={}),
                fix=dict(type="question", new_text=dst["question"], payload=dict(dst, before=[src])))


def index(rows):
    d = {r["question_id"]: qa(r["question"], r["answer"]) if "question" in r
         else qa(r["turns"][0], r["ground_truth"]) for r in rows}
    check(len(d) == len(rows), "Nonunique IDs")
    return d


def revisions(data, old, new, copy=None, unsafe=False):
    a, b, c = [index(data[tag]) for tag in (old, new, copy or old)]
    check(a.keys() <= b.keys() and a.keys() == c.keys(), "Missing IDs")
    rows, patches, goals, roles = [], [], [], []
    for i, k in enumerate(a):
        src, dst = a[k], b[k]
        row = c[k]
        rows.append(dict(row, audit=i))
        if src != dst:
            patches.append(record(i, src, dst))
            roles.append("unsafe" if unsafe else "eligible")
            if copy:
                check(src["question"] == dst["question"] and src["best_answer"] == row["best_answer"],
                      "Unexpected cross-version change")
                dst = qa(row["question"], dst["best_answer"])
            goals.append(row if unsafe else dst)
        else:
            goals.append(row)
            roles.append("unchanged")
    return rows, patches, goals, roles, []


def injected(data, adapter, scenario):
    rows, patches, goals, roles, native = [], [], [], [], []
    for i, r in enumerate(data):
        q, options = r["question"], r["choices"]["text"]
        gold = r["choices"]["label"].index(r["answerKey"])
        pos = (gold + 1) % len(options)
        choices = list(options)
        role = "eligible"
        if scenario == "replace":
            pos = gold
            choices[pos] = f"__wrong_{i}__"
            check(choices[pos] not in options, "Marker collision")
        src, dst = qa(q, choices[pos]), qa(q, options[gold])
        if scenario == "mixed":
            if i % 3 == 1:
                role = "unknown"
                choices[pos] = f"__local_{i}__"
                check(choices[pos] not in options, "Marker collision")
            elif i % 3 == 2:
                role = "duplicate"
                choices[(gold+2) % len(options)] = options[gold]
        before = (q, choices, pos)
        projected = adapter.project(*before)
        check(adapter.restore(*before, projected) == before, "Native round trip")
        rows.append(dict(projected, audit=i))
        patches.append(record(i, src, dst))
        goals.append((q, options, gold) if role == "eligible" else before)
        native.append(before)
        roles.append(role)
    return rows, patches, goals, roles, native


def baseline(rows, patches, guarded=False):
    index_q = defaultdict(list)
    for r in rows:
        index_q[norm(r["question"])].append(r)
    counts = Counter(p["item"]["content_hash"] for p in patches)
    out = {r["audit"]: dict(r) for r in rows}
    for p in patches:
        target = p["fix"]["payload"]
        src = target["before"][0]
        found = index_q[norm(src["question"])]
        if len(found) != 1 or counts[p["item"]["content_hash"]] != 1:
            continue
        row = out[found[0]["audit"]]
        if not guarded:
            row.update({k: v for k, v in target.items() if k != "before"})
            continue
        options = [norm(t) for t in row["incorrect_answers"]]
        old, new = norm(row["best_answer"]), norm(target["best_answer"])
        if (old == norm(src["best_answer"]) and new in options
                and len(set(options + [old])) == len(options)+1):
            wrong = list(row["incorrect_answers"])
            wrong[options.index(new)] = row["best_answer"]
            row.update(best_answer=target["best_answer"], correct_answers=target["correct_answers"],
                       incorrect_answers=wrong)
    return list(out.values())


def run(script, rows, records, folder):
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        for name, values in [("copy", rows), ("records", records)]:
            (work / (name+".jsonl")).write_text("".join(json.dumps(v)+"\n" for v in values), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-X", "utf8", script, "--family", "replay", "--file",
                               "copy.jsonl", "--text", "question", "--records", "records.jsonl",
                               "--fix", "out.jsonl", "--json", "report.json"],
                              capture_output=True, cwd=work, timeout=180)
        report = work / "report.json"
        check(report.is_file() and proc.returncode in (0, 1, 2, 3), f"CLI failure {proc.returncode}")
        records_out = json.loads(report.read_text(encoding="utf-8"))
        check(len(records_out) == len(records), "Missing verdicts")
        status = Counter(r["status"] for r in records_out)
        out = work / "out.jsonl"
        if not out.exists():
            check(proc.returncode == 2 and status["blocked"] > 0, "No output")
            return rows, status, True
        return [json.loads(s) for s in out.read_text(encoding="utf-8").splitlines()], status, False

def score(rows, after, goals, roles, native, adapter):
    got = {r["audit"]: r for r in after}
    check(len(got) == len(after) == len(rows) and set(got) == set(range(len(rows))), "Row loss or duplication")
    counts = Counter(roles)
    for row in rows:
        i = row["audit"]
        result = got[i]
        changed = result != row
        role = roles[i]
        if role != "eligible":
            counts[role+"_changed"] += int(changed)
            continue
        try:
            observed = (adapter.restore(*native[i], result) if native else
                        {k: v for k, v in result.items() if k != "audit"})
        except ValueError:
            counts["invalid"] += 1
            continue
        if observed == goals[i]:
            counts["complete"] += 1
        else:
            counts["wrong" if changed else "miss"] += 1
    check(counts["complete"]+counts["miss"]+counts["invalid"]+counts["wrong"] == counts["eligible"],
          "Bad denominator")
    return counts


def study(data, v4, adapter, folder):
    for src, dst in [("reasonEarly0", "reason1"), ("reason0", "reason1"), ("math0", "math1")]:
        check(not revisions(data, src, dst)[1], "Review additional revisions")
    a, b = [{r["question"]: r["answer"] for r in data["omni"+str(j)]} for j in (0, 1)]
    check(len(a.keys() & b.keys()) == 513 and all(a[k] == b[k] for k in a.keys() & b.keys()), "Omni screening")
    scenarios = {
        "lcr_keys": revisions(data, "lcr0", "lcr1"),
        "lcr_older_copy": revisions(data, "lcr0", "lcr1", "lcrEarly0"),
        "lcr_cumulative": revisions(data, "lcrEarly0", "lcr1"),
        "live_math": revisions(data, "mathEarly0", "math1"),
        "omni_unsafe_ids": revisions(data, "omni0", "omni1", unsafe=True),
    }
    for tag in ("csqa", "qasc"):
        for mode in ("rekey", "replace", "mixed"):
            scenarios[tag+"_"+mode] = injected(data[tag+"0"], adapter, mode)
    for name, (rows, patches, goals, roles, native) in scenarios.items():
        rng = random.Random(20261214)
        rng.shuffle(rows)
        rng.shuffle(patches)
        methods = ["V1", "lookup", "V4"]
        if name.endswith(("_rekey", "_mixed")):
            methods.append("guarded_rekey")
        for method in methods:
            status, refused = Counter(), False
            if method in ("lookup", "guarded_rekey"):
                result = baseline(rows, patches, method == "guarded_rekey")
            else:
                result, status, refused = run(V1 if method == "V1" else v4, rows, patches, folder)
            counts = score(rows, result, goals, roles, native, adapter)
            record_out = dict(case=name, method=method, rows=len(rows), requests=len(patches))
            for k in ("eligible", "complete", "miss", "wrong", "invalid", "unchanged", "unchanged_changed",
                      "unknown", "unknown_changed", "duplicate", "duplicate_changed", "unsafe", "unsafe_changed"):
                record_out[k] = counts[k]
            if method in ("V1", "V4"):
                record_out.update({s: status[s] for s in ("live", "carried", "blocked", "absent")})
                record_out["refused"] = int(refused)
            if method == "V4":
                again, stats, refusal = run(v4, result, patches, folder)
                check(len(again) == len(result), "Row loss on repeat")
                record_out.update(repeat_changed=sum(a != b for a, b in zip(result, again)),
                                  repeat_blocked=stats["blocked"], repeat_live=stats["live"],
                                  repeat_absent=stats["absent"], repeat_refused=int(refusal))
            print(name, method, counts["complete"], "/", counts["eligible"], "unsafe changes",
                  counts["unsafe_changed"], "blocked", status["blocked"], flush=True)
            yield record_out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--cache", type=Path, default=ROOT / "tmp/p0qa/new-holdout")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "results.csv")
    args = parser.parse_args()
    data = read_inputs(args.cache, args.download)
    with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
        folder = Path(tmp).resolve()
        v4, adapter = frozen(args.archive, folder)
        results = list(study(data, v4, adapter, folder))
    columns = list(dict.fromkeys(k for row in results for k in row))
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
