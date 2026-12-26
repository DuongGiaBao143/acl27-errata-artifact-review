"""Run one real translated CLI invocation and check its candidate on disk.

The references are read only by the audit. The CLI receives the complete
hydrated kit, the publisher copy and two new output paths.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import verify_copies as links

HERE = Path(__file__).resolve().parents[1]
RULE = "harrier_mexma_veto_055"
FREEDOM = ("Arabic", "Chinese", "Hindi", "Indonesian", "Portuguese", "Spanish")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(raw):
    """Use the same ordering as in the archived proposal comparison."""
    files = {}
    for path in sorted((raw / "jon-tow__okapi_mmlu/data").glob("*_test.json")):
        files["okapi", path.name.split("_")[0]] = [path]
    for path in sorted((raw / "EC-DGT-AI__EU-MMLU/data/test").glob("*/*.parquet")):
        if path.parent.name != "EN_GB":
            key = "eu", path.parent.name
            require(key not in files, f"Multiple EU files for {key}")
            files[key] = [path]
    for language in FREEDOM:
        root = raw if language in FREEDOM[:3] else raw / "xfam_mmlu"
        path = root / f"FreedomIntelligence__MMLU_{language}" / f"mmlu_{language}/test"
        files["freedom", language] = sorted(path.glob("*.csv"))
    require(len(files) == 53 and all(files.values()), "Incomplete publisher file set")
    return files


def prepare(suite, paths, work):
    if suite == "okapi":
        return paths[0], json.loads(paths[0].read_text(encoding="utf-8"))
    if suite == "eu":
        import pyarrow.parquet as pq
        return paths[0], pq.read_table(paths[0]).to_pandas(integer_object_nulls=True).to_dict("records")
    require(suite == "freedom" and len(paths) == 57, "Expected all 57 test CSVs")
    rows = []
    path = work / "test.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for file in paths:
            with file.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.reader(stream):
                    require(len(row) == 6, f"Unexpected field count in {file.name}")
                    item = dict(question=row[0], choices=row[1:5], answer=row[5])
                    rows.append(item)
                    print(json.dumps(item, ensure_ascii=False), file=out)
    return path, rows


def references(study):
    links.verify(study)
    refs = defaultdict(dict)
    for row in links.read(study / "third_party_links.csv"):
        refs[row["suite"], row["language"]][row["uid"]] = row
    require(len(refs) == 53 and all(len(x) == 100 for x in refs.values()), "Request set changed")
    marks = {(r["language"], r["uid"], int(r["row"]), int(r["option"])):
             (r["same_question"] == "1", r["same_option"] == "1")
             for r in links.read(study / "third_party_judged.csv") if r["decoy"] == "0"}
    return refs, marks


def label(value):
    if type(value) is int and 0 <= value < 4:
        return value
    if type(value) is str and len(value.strip()) == 1:
        symbol = value.strip().upper()
        if symbol in "ABCD":
            return "ABCD".index(symbol)
        if symbol in "0123":
            return int(symbol)
    return None


def check_order(suite, rows, refs, published):
    if suite == "freedom":
        return
    ids = defaultdict(list)
    for i, r in enumerate(rows):
        uid = (r["id"].replace("/test/", "/") if suite == "okapi"
               else f'{r["Subject"]}/{r["Index"]}')
        ids[uid].append(i)
    for uid, ref in refs.items():
        found = ids[uid]
        i = found[0] if len(found) == 1 else None
        key = "Answer" if suite == "eu" else "answer"
        known = len(found) <= 1 and (i is None or label(rows[i][key]) == published[uid])
        require(ref["ref_row"] == ("" if i is None else str(i)) and ref["known"] == str(known),
                f"Row order or published label differs for {uid}")


def assess(ref, edit, marks):
    if ref["suite"] != "freedom":
        return links.outcome(ref, edit)
    if edit is None:
        return "skipped"
    exact = (ref["language"], ref["uid"], *edit)
    if exact not in marks:
        return "unjudged"
    q, option = marks[exact]
    return ("correct" if option else "wrong_option") if q else "wrong_question"


def readback(before, path, column, plans):
    """Reopen the candidate and compare complete typed records in order."""
    changed = set()
    with path.open(encoding="utf-8") as stream:
        for i, (old, line) in enumerate(zip(before, stream, strict=True)):
            new = json.loads(line)
            expected = old
            if i in plans:
                src, dst = plans[i]
                require(label(old[column]) == src and src != dst and label(new[column]) == dst
                        and type(old[column]) is type(new[column]), f"Wrong key at {i}")
                expected = old | {column: new[column]}
                changed.add(i)
            require(json.dumps(expected, sort_keys=True) == json.dumps(new, sort_keys=True),
                    f"Unexpected change at {i}")
    require(changed == set(plans), "Missing written row")
    return changed


def audit(key, before, report, candidate, refs, marks):
    suite, language = key
    require(len(report) == 373 and len({r["uid"] for r in report}) == 373,
            "Expected 373 distinct requests")
    require(all(r["matcher"] == "harrier_mexma_veto" and r["tau"] == 0.55 and
                r["policy"] == "full" and r["decision"] in ("AUTO", "REVIEW", "SKIP")
                and r["written"] is (r["decision"] == "AUTO") for r in report),
            "Unexpected matcher, policy, threshold or write decision")
    require(all(r["fix"] == "relabel" or (r["fix"] == "drop" and not r["written"])
                for r in report), "Non-relabel edit")
    tasks = {r["uid"]: r for r in report if r["fix"] == "relabel"}
    require(len(tasks) == 100 and tasks.keys() == refs.keys(), "Relabel IDs changed")
    check_order(suite, before, refs, {uid: r["orig_label"] for uid, r in tasks.items()})
    plans, ledger = {}, []
    for uid, ref in refs.items():
        r = tasks[uid]
        prior = links.write(ref, RULE)
        proposal = tuple(r["candidate"]) if r["candidate"] is not None else None
        require(int(ref["ref_key"]) == r["fixed_label"], f"Wrong replacement for {uid}")
        if proposal is not None:
            i, new = proposal
            require(type(i) is int and 0 <= i < len(before) and i == r["row"] and
                    type(new) is int and 0 <= new <= 3, f"Bad proposal for {uid}")
        if r["written"]:
            require(proposal is not None and r["content_proposal"] is not None,
                    f"Missing proposal for {uid}")
            i, old, new = r["content_proposal"]
            require((i, new) == proposal and i not in plans, f"Conflicting edits for {uid}")
            plans[i] = (old, new)
        ledger.append(dict(suite=suite, language=language, uid=uid, decision=r["decision"],
                           reason=r["reason"], veto=r["veto"], archived=prior,
                           proposed=proposal, written=proposal if r["written"] else None,
                           proposed_outcome=assess(ref, proposal, marks),
                           written_outcome=assess(ref, proposal if r["written"] else None, marks),
                           proposal_changed=proposal != prior))
    readback(before, candidate, "Answer" if suite == "eu" else "answer", plans)
    return ledger


def summarize(items):
    return dict(requests=len(items), proposed=sum(r["proposed"] is not None for r in items),
                written=sum(r["written"] is not None for r in items),
                changed_proposals=sum(r["proposal_changed"] for r in items),
                decisions=Counter(r["decision"] for r in items),
                withheld=Counter(r["reason"] or "unspecified" for r in items
                                 if r["proposed"] is not None and r["written"] is None),
                proposed_outcomes=Counter(r["proposed_outcome"] for r in items),
                written_outcomes=Counter(r["written_outcome"] for r in items))


def run_one(kit, key, paths, work, refs, marks):
    work.mkdir(parents=True, exist_ok=True)
    input_path, before = prepare(key[0], paths, work)
    report, candidate = work / "report.json", work / "candidate.jsonl"
    require(not report.exists() and not candidate.exists(), "Use an empty output directory")
    cmd = [sys.executable, "-B", "-u", str(kit / "code/errata_lint.py"),
           "--translated", "--file", str(input_path), "--json", str(report),
           "--fix", str(candidate)]
    start = time.monotonic()
    result = subprocess.run(cmd, check=False)
    seconds = time.monotonic() - start
    # Exit 1 indicates live errata or REVIEWs. Both files still have to pass.
    require(result.returncode in (0, 1) and report.is_file() and candidate.is_file(),
            f"CLI failed for {key} (exit {result.returncode})")
    records = json.loads(report.read_text(encoding="utf-8"))
    ledger = audit(key, before, records, candidate, refs, marks)
    return dict(rows=len(before), input_sha256=digest(input_path), report_sha256=digest(report),
                candidate_sha256=digest(candidate), cli_exit=result.returncode,
                cli_seconds=round(seconds, 3), summary=summarize(ledger), ledger=ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE, help="Hydrated release root")
    parser.add_argument("--raw", type=Path, required=True, help="Publisher directories")
    parser.add_argument("--out", type=Path, required=True, help="New private output directory")
    args = parser.parse_args()
    files = sources(args.raw)
    refs, marks = references(HERE / "study")
    require(files.keys() == refs.keys(), "Wrong publisher copies")
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for key in sorted(files):
        with tempfile.TemporaryDirectory(dir=args.out) as tmp:
            result = run_one(args.kit, key, files[key], Path(tmp), refs[key], marks)
        rows.extend(result["ledger"])
        (args.out / ("-".join(key) + ".json")).write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for suite in ("identified", "freedom"):
        print(suite, json.dumps(summarize(
            [r for r in rows if (r["suite"] == "freedom") == (suite == "freedom")])))


if __name__ == "__main__":
    main()
