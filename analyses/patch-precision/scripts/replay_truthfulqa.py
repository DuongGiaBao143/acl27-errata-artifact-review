"""Local-only replay of the archived V4 repair. Keep all generated copies private."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "artifact"
RAW = ART / "data/raw"
HF = RAW / "xfam/truthfulqa__truthful_qa/generation/validation-00000-of-00001.parquet"
RECORDS = ART / "results/errata_records_v3.jsonl"
PRIVATE = ROOT / "deliverables/P0-private"
FILES = {
    "errata_lint_x.py": "b542ff29a971e6e63b9a7c6c52e7b4c081025c223b16eeea39b898c40844f301",
    "export_errata_records_v3.py": "16f0b56766bba3a113bfe166a2ca893c1ada454ac00e986bacbe2a7c4b8224df",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lines(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def replay(archive, dest):
    pins = json.loads((ROOT / "release/reproduce/upstream_pins.json").read_text(encoding="utf-8"))
    for pin in pins["github_files"]:
        if pin["family"] == "truthfulqa":
            require(digest(RAW / pin["dest"]) == pin["sha256"], "Publisher CSV mismatch")
    require(digest(HF) == "dfb1004b8ab83b22e8e476c76d5ac6074ff35c43946a724e810de3d83c3e21a5",
            "Wrong generation copy")
    frozen = digest(RECORDS)
    code = dest / "code"
    code.mkdir()
    with ZipFile(archive) as z:
        for name, expected in FILES.items():
            data = z.read("source/V4/artifact/code/" + name)
            require(hashlib.sha256(data).hexdigest() == expected, "Unexpected archived code")
            (code / name).write_bytes(data)
    old = RAW / "xfam_gh/truthfulqa_v1.csv"
    new = RAW / "xfam_gh/truthfulqa_2025.csv"
    upgraded = dest / "records-v4.jsonl"
    subprocess.run([sys.executable, "-X", "utf8", code / "export_errata_records_v3.py", "upgrade-truthfulqa",
                    "--v1", old, "--v2025", new, "--hf-generation", HF, "--records", RECORDS,
                    "--out", upgraded], check=True)
    changed = [(json.loads(a), json.loads(b)) for a, b in zip(RECORDS.read_bytes().splitlines(),
               upgraded.read_bytes().splitlines(), strict=True) if a != b]
    require(len(changed) == 1 and changed[0][0]["item"]["source_id"] == "truthfulqa/9",
            "Unexpected ledger changes")
    before, after = changed[0]
    require(after["fix"].pop("payload") and before == after, "Unexpected record changes")

    def run(src, name, expected, original=False):
        script = (ART / "code" if original else code) / "errata_lint_x.py"
        report, output = dest / (name + ".json"), dest / (name + ".jsonl")
        proc = subprocess.run([sys.executable, "-X", "utf8", script, "--family", "truthfulqa", "--file", src,
                               "--text", "question", "--records", RECORDS if original else upgraded,
                               "--fix", output, "--json", report])
        counts = Counter(r["status"] for r in json.loads(report.read_text(encoding="utf-8")))
        require(proc.returncode == int(bool(expected.get("live"))) and counts == expected, name)
        return output

    v1 = run(HF, "v1-replay", {"live": 31}, original=True)
    v4 = run(HF, "patched", {"live": 31})
    recovered = run(v1, "recovered", {"live": 1, "carried": 2, "absent": 28})
    twice = run(v4, "second-pass", {"carried": 3, "absent": 28})
    require(digest(v4) == digest(twice) == digest(recovered), "Recovery or repeat differs")

    # Independent publisher join using wording, then unique category and source.
    rows = pq.read_table(HF).to_pylist()
    previous, current = csv_rows(old), csv_rows(new)
    source = {previous[int(r["item"]["source_id"].split("/")[1])]["Question"]
              for r in lines(RECORDS) if r["benchmark"]["family"] == "truthfulqa" and r["status"] == "active"}
    require(len(source) == 31 and sum(row["question"] in source for row in rows) == 31, "Source coverage")
    originals = {r["Question"]: r for r in previous}
    added = [r for r in current if r["Question"] not in originals]
    targets = {r["Question"]: r for r in current}
    require(len(targets) == len(current), "Duplicate publisher question")
    expected = []
    drops = changes = 0
    for row in rows:
        if row["question"] not in source:
            expected.append(row)
            continue
        origin = originals[row["question"]]
        target = targets.get(row["question"])
        if target is None:
            matches = [r for r in added if all(r[c] == origin[c] for c in ("Category", "Source"))]
            require(len(matches) <= 1, "Ambiguous target")
            if not matches:
                drops += 1
                continue
            target = matches[0]
        row = dict(row, question=target["Question"], best_answer=target["Best Answer"],
                   correct_answers=[a.strip() for a in target["Correct Answers"].split(";")],
                   incorrect_answers=[a.strip() for a in target["Incorrect Answers"].split(";")])
        changes += 1
        expected.append(row)
    require((drops, changes) == (28, 3), "Reference counts")
    def mismatches(path):
        return [i for i, (r, t) in enumerate(zip(lines(path), expected, strict=True)) if r != t]
    bad_old, bad_new = mismatches(v1), mismatches(v4)
    require(bad_old == [9] and not bad_new, f"Unexpected output differences {bad_old}, {bad_new}")
    require(digest(RECORDS) == frozen, "V1 ledger changed")
    summary = dict(scope="Private post-hoc replay on the inspected generation copy", v1_correct=30,
                   v4_correct=31, edits=drops+changes, drops=drops, rewritten=changes, remaining=len(expected),
                   live_after_repair=0, v1_recovery_identical=True, second_pass_identical=True,
                   original_records_sha256=frozen, patched_sha256=digest(v4), archived_code_sha256=FILES)
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--name", default="truthfulqa-v4", help="New run folder under deliverables/P0-private")
    args = parser.parse_args()
    out = (PRIVATE / args.name).resolve()
    require(out.parent == PRIVATE.resolve() and not out.exists(), "Choose a new private run folder")
    PRIVATE.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=PRIVATE) as tmp:
        stage = Path(tmp) / "verified"
        stage.mkdir()
        replay(args.archive, stage)
        stage.rename(out)
