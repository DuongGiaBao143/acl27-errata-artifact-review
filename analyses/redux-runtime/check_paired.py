"""Report native constant-A results and cross-check both graders against the inventory."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

out = Path(os.environ["AUDIT_OUT"])
mirror = Path(os.environ["AUDIT_MIRROR"])
inventory = Path("/mnt/d/PROJECT/NCKH/ACL27-P05-ERRATA-ce761f/artifact/data/errata/redux2_all.parquet")


def events(harness):
    return [json.loads(line) for line in (out / f"{harness}-trace.jsonl").read_text().splitlines()]


light = events("lighteval")
scope = events("evalscope")
docs = Counter((r["task"].split(":")[1].split("|")[0], r["q"], r["gold"])
               for r in light if r["stage"] == "doc")
samples = [r for r in scope if r["stage"] == "sample"]
scores = [r for r in scope if r["stage"] == "graded"]
assert docs.total() == len(samples) == len(scores) == 5700
assert all(r["prediction"] == "A" for r in scores)
indexed = {}
published_docs = Counter()
for folder in sorted(f.parent for f in mirror.glob("*/*.arrow")):
    rows = pa.ipc.open_stream(str(folder / "data-00000-of-00001.arrow")).read_all().to_pylist()
    for i, raw in enumerate(rows):
        q = hashlib.sha256(raw["question"].encode()).hexdigest()
        sample = samples[len(indexed)]
        assert (q, raw["answer"], raw["error_type"]) == (sample["q"], sample["published"], sample["annotation"])
        published_docs[(folder.name, q, raw["answer"])] += 1
        indexed[(folder.name, i)] = sample

assert published_docs == docs
changes = [r for r in pq.read_table(inventory).to_pylist() if r["fix_action"] == "relabel"]
assert len(changes) == 100
old_hits = new_hits = 0
for r in changes:
    sample = indexed[(r["subject"], r["redux_idx"])]
    assert sample["target"] == ["ABCD"[int(r["fixed_answer"])]]
    old_hits += sample["published"] == 0
    new_hits += "A" in sample["target"]

light_hits = sum(n for (_, _, key), n in docs.items() if key == 0)
scope_hits = sum(r["value"]["accuracy"] for r in scores)
assert abs(light[-1]["results"]["all"]["acc"] * 5700 - light_hits) < 1e-6
assert scope_hits == sum("A" in r["target"] for r in samples)
summary = dict(items=len(scores), lighteval_correct=light_hits, evalscope_correct=scope_hits,
               checked_relabel_items=len(changes), lighteval_correct_on_changes=old_hits,
               evalscope_correct_on_changes=new_hits, evalscope_option_rewrites=sum(r["rewrite"] for r in samples))
(out / "paired-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print("Verified both native runs:", json.dumps(summary))
