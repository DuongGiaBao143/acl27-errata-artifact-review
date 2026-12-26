"""Reproduce the single-item example in Appendix A from the archived MMLU files.

Run from the project root with python analyses/redux-runtime/trace_item.py artifact
using a complete version-matched artifact root (code/, data/ and results/) and the
linter dependencies installed. The CLI works on the entire subject split.
Only identifiers, hashes, grades and prediction scores go to stdout.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq


SUBJECT = "elementary_mathematics"
UID = f"{SUBJECT}/342"
MODEL = "01-ai/Yi-1.5-34B"
LETTERS = "ABCD"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def one_record(path, field, value):
    with path.open(encoding="utf-8") as rows:
        record, = (r for r in map(json.loads, rows) if r[field] == value)
    return record


def patch(archive, copy):
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "audit.json"
        output = Path(tmp) / "patched.jsonl"
        command = [sys.executable, str(archive / "code/errata_lint.py"),
                   "--file", str(copy), "--joint-only", "--fix-mode", "relabel",
                   "--json", str(report), "--fix", str(output)]
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        # The CLI reports live errata on the input with status 1 even when it writes a fix.
        if result.returncode != 1 or not output.exists() or not report.exists():
            raise RuntimeError(
                f"Unexpected linter result (rc={result.returncode})\n"
                f"stderr\n{result.stderr.strip()}\n"
                f"stdout\n{result.stdout.strip()}"
            )
        entry, = (r for r in read_json(report) if r["uid"] == UID)
        with output.open(encoding="utf-8") as rows:
            patched = list(map(json.loads, rows))
    return entry, patched


def trace(archive):
    data = archive / "data"
    results = archive / "results"
    manifest = read_json(data / "manifest.json")
    canonical, = pq.read_table(data / "items/canonical.parquet", filters=[("uid", "=", UID)]).to_pylist()
    redux_dir = data / "raw/edinburgh-dawg__mmlu-redux-2.0" / SUBJECT
    shard, = redux_dir.glob("data-*.arrow")
    with pa.ipc.open_stream(str(shard)) as stream:
        redux_rows = stream.read_all().to_pylist()
    copy = data / "raw/lighteval__mmlu" / SUBJECT / "test-00000-of-00001.parquet"
    rows = pq.read_table(copy).to_pylist()

    # Locate both rows independently of errata-lint, including the order of the choices.
    def same_item(row):
        return row["question"] == canonical["question"] and row["choices"] == canonical["choices"]

    redux_index, = (i for i, r in enumerate(redux_rows) if same_item(r))
    mirror_index, = (i for i, r in enumerate(rows) if same_item(r))
    redux = redux_rows[redux_index]
    before = rows[mirror_index]
    old = before["answer"]
    new = int(redux["correct_answer"])
    assert redux["error_type"] == "wrong_groundtruth" and old == canonical["answer"] == redux["answer"]
    assert (old, new) == (0, 1)
    assert before["choices"][old] == "4" and before["choices"][new] == "6"
    assert int(before["choices"][new]) * 18 == 12 * 9

    # The CLI consumes v2 records. Check the corresponding released v3 identifier and payload.
    v2 = one_record(results / "errata_records.jsonl", "source_id", UID)
    v3 = one_record(results / "errata_records_v3.jsonl", "id", "EP-MMLU-00097")
    assert v3["status"] == "active" and v3["item"]["source_id"] == UID
    assert v2["content_hash"] == v3["item"]["content_hash"]
    assert v2["fix"] == v3["fix"]["type"] == "relabel"
    for field, expected in (("published_key", old), ("key", new)):
        assert v2[field] == v3["fix"][field] == expected
    with (results / "adjudication.csv").open(encoding="utf-8", newline="") as f:
        verdict, = (r for r in csv.DictReader(f) if r["uid"] == UID)
    assert verdict["haiku"] == verdict["codex"] == "corrected"

    # The native Redux runs recorded targets for a constant predictor. Only use their keys.
    digest = hashlib.sha256(before["question"].encode()).hexdigest()
    with gzip.open(Path(__file__).with_name("graded-targets.csv.gz"), "rt") as f:
        targets, = (r for r in csv.DictReader(f) if r["question_sha256"] == digest)
    assert targets["rewritten_options"] == "False"
    assert int(targets["published_index"]) == old and targets["evalscope_targets"] == LETTERS[new]

    # Pinned lighteval mmlu.py:28-43,271-283 maps this mirror's integer answer to gold_index.
    adapter = data / "harness/huggingface_lighteval/src/lighteval/tasks/tasks/mmlu.py"
    adapter_hash = hashlib.sha256(adapter.read_bytes()).hexdigest()
    assert adapter_hash == "80645fed983c2474a096775e32a9a52d04f2735889a934a79b3d02b036d3891e"
    prediction_file = data / "olb" / (MODEL.replace("/", "__") + ".parquet")
    prediction, = pq.read_table(prediction_file, filters=[("uid", "=", UID)]).to_pylist()
    logp = [prediction["ll" + letter] for letter in LETTERS]
    assert prediction["order_ok"] == 1 and logp.count(max(logp)) == 1
    choice = logp.index(max(logp))

    entry, patched = patch(archive, copy)
    assert entry["row"] == mirror_index and entry["link"] == "exact"
    assert entry["status"] == "UNFORWARDED" and entry["fix"] == "relabel"
    assert len(patched) == len(rows)
    after = patched[mirror_index]
    assert after == dict(before, answer=new)
    scores = [int(choice == row["answer"]) for row in (before, after)]
    assert scores == [0, 1]
    return {
        "source_id": UID, "patch_id": v3["id"], "content_hash": v2["content_hash"],
        "question_sha256": digest, "zero_based_rows": True,
        "redux": {"revision": manifest["edinburgh-dawg/mmlu-redux-2.0"]["sha"],
                  "row": redux_index, "answer": LETTERS[old], "correct_answer": LETTERS[new]},
        "mirror": {"repo": "lighteval/mmlu", "revision": manifest["lighteval/mmlu"]["sha"],
                   "split": "test", "row": mirror_index, "link": entry["link"],
                   "answer_before": LETTERS[old], "answer_after": LETTERS[after["answer"]]},
        "grading_field": "answer",
        "lighteval_revision": read_json(results / "harness_commits.json")["lighteval"],
        "model": MODEL, "archived_run": read_json(data / "olb/manifest.json")[MODEL]["run"],
        "log_likelihoods": dict(zip(LETTERS, logp)), "prediction": LETTERS[choice],
        "score_before": scores[0], "score_after": scores[1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "artifact",
        type=Path,
        help="Complete version-matched artifact root containing code/, data/ and results/",
    )
    args = parser.parse_args()
    print(json.dumps(trace(args.artifact.resolve()), indent=2, allow_nan=False))
