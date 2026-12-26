"""Recompute public GSM8K scores, then filter and relabel the same outputs.
Requires Python 3.10+, requests and pyarrow. No inference or remote code execution.
"""
import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Run without -O so all audit checks are active.")


STUDY = ROOT.parent / "study"
COLUMNS = ["step", "rule", "id", "status", "original", "revised"]
# Original, retained, revised, gained, lost.
EXPECTED = {
    ("120", "strict-match"): (833, 781, 781, 3, 3),
    ("135", "strict-match"): (828, 779, 781, 4, 2),
    ("120", "flexible-extract"): (971, 915, 915, 4, 4),
    ("135", "flexible-extract"): (980, 924, 924, 4, 4),
}


def read_ledger(study_dir):
    with (Path(study_dir) / "gsm8k_grades.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        assert next(reader) == COLUMNS
        return list(reader)


def summarize(rows):
    groups = {key: {} for key in EXPECTED}
    mask = {}
    for step, rule, item, status, old, new in rows:
        i = int(item)
        group = groups[step, rule]
        assert i not in group and 0 <= i < 1319
        assert status in {"omitted", "unchanged", "revised"}
        assert mask.setdefault(i, status) == status
        assert old in {"0", "1"}
        if status == "omitted":
            assert new == ""
        else:
            assert new in {"0", "1"} and (old == new or status == "revised")
        group[i] = (int(old), int(new) if new else None)
    assert list(mask.values()).count("omitted") == 110
    assert list(mask.values()).count("revised") == 10
    report = {}
    for key, grades in groups.items():
        assert len(grades) == 1319
        kept = [(a, b) for a, b in grades.values() if b is not None]
        original = sum(a for a, _ in grades.values())
        retained = sum(a for a, _ in kept)
        revised = sum(b for _, b in kept)
        gains = sum(b > a for a, b in kept)
        losses = sum(b < a for a, b in kept)
        assert (original, retained, revised, gains, losses) == EXPECTED[key], key
        report["/".join(key)] = dict(
            original_n=len(grades), kept_n=len(kept), original_hits=original,
            kept_hits=retained, revised_hits=revised, gained=gains, lost=losses,
            filter_pp=100 * (retained / len(kept) - original / len(grades)),
            key_pp=100 * (revised - retained) / len(kept),
        )
    return report


def verify_gsm8k(study_dir):
    return summarize(read_ledger(study_dir))


def extract(raw, spec):
    matches = re.findall(spec["regex_pattern"], raw)
    if not matches:
        return "[invalid]"
    selected = matches[spec.get("group_select", 0)]
    if isinstance(selected, tuple):
        selected = next((s for s in selected if s), "[invalid]")
    return selected.strip()


def rebuild(cache):
    import pyarrow.parquet as pq
    import requests

    cache.mkdir(exist_ok=True, parents=True)
    sources = json.loads((ROOT / "gsm8k_sources.json").read_bytes())
    for name, src in sources.items():
        path = cache / name
        if not path.is_file():
            r = requests.get(src["url"], timeout=90)
            r.raise_for_status()
            assert hashlib.sha256(r.content).hexdigest() == src["sha256"], name
            path.write_bytes(r.content)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == src["sha256"], name
    for f in ["metrics.py", "extraction.py", "gsm8k.yaml"]:
        assert sources["official_" + f]["sha256"] == sources["snapshot_" + f]["sha256"]

    def read(name):
        return json.loads((cache / name).read_bytes())

    old = pq.read_table(cache / "original.parquet").to_pylist()
    clean = pq.read_table(cache / "platinum.parquet").to_pylist()
    idx = {r["question"]: i for i, r in enumerate(old)}
    new = {idx[r["question"]]: r for r in clean}
    assert len(old) == len(idx) == 1319 and len(new) == len(clean) == 1209
    assert sorted(new) == list(new)
    edited = {i for i, r in new.items() if r["cleaning_status"] == "revised"}
    assert len(edited) == 10
    ledger = []

    def record(step, mode, results, reported_mean, reported_se):
        assert set(results) == set(range(1319))
        before = []
        edits = set()
        for i, (prediction, base, corrected, logged) in sorted(results.items()):
            grade = int(prediction == base)
            assert grade == logged, (step, mode, i)
            before.append(grade)
            status, after = "omitted", ""
            if i in new:
                assert corrected is not None
                if corrected != base:
                    edits.add(i)
                status = "revised" if corrected != base else "unchanged"
                after = str(int(prediction == corrected))
            ledger.append([step, mode, str(i), status, str(grade), after])
        assert edits == edited
        assert statistics.mean(before) == reported_mean
        assert math.isclose(statistics.stdev(before) / math.sqrt(len(before)),
                            reported_se, rel_tol=0, abs_tol=1e-13)

    for step in ("120", "135"):
        report = read(step + ".json")
        cfg = report["configs"]["gsm8k"]
        assert report["git_hash"] == "9f152e0b" and report["lm_eval_version"] == "0.4.8"
        assert report["model_name"].rstrip("/").endswith("/global_step_" + step)
        assert report["n-shot"]["gsm8k"] == 5
        assert (cfg["dataset_path"], cfg["dataset_name"], cfg["test_split"]) == ("gsm8k","main","test")
        assert report["n-samples"]["gsm8k"] == {"original": 1319, "effective": 1319}
        assert sources[step+".json"]["url"].replace("/results_", "/samples_gsm8k_")+"l" == sources[step+".jsonl"]["url"]
        metric, = cfg["metric_list"]
        assert metric["metric"] == "exact_match" and metric["aggregation"] == "mean"
        assert metric["ignore_case"] and not metric["ignore_punctuation"]
        def norm(s):
            for pattern in metric["regexes_to_ignore"]:
                s = re.sub(pattern, "", s)
            return s.lower()
        data = [json.loads(line) for line in (cache / (step+".jsonl")).read_bytes().splitlines()]
        assert len(data) == 2638
        task_hash = hashlib.sha256()
        for item in data:
            for field, value in [
                ("doc_hash", json.dumps(item["doc"], indent=2, ensure_ascii=False)),
                ("prompt_hash", item["arguments"]["gen_args_0"]["arg_0"]),
                ("target_hash", item["target"]),
            ]:
                digest = hashlib.sha256(value.encode()).hexdigest()
                assert item[field] == digest
                task_hash.update(digest.encode())
        assert task_hash.hexdigest() == report["task_hashes"]["gsm8k"]
        seen = {}
        assert {f["name"] for f in cfg["filter_list"]} == {"strict-match", "flexible-extract"}
        for spec in cfg["filter_list"]:
            mode = spec["name"]
            regex, take = spec["filter"]
            assert regex["function"] == "regex" and take["function"] == "take_first"
            results = {}
            for row in data:
                if row["filter"] != mode:
                    continue
                i = row["doc_id"]
                assert i not in results and row["doc"] == old[i] and row["target"] == old[i]["answer"]
                prompt = row["arguments"]["gen_args_0"]["arg_0"]
                assert prompt.endswith("Question: " + old[i]["question"] + "\nAnswer:")
                candidates, = row["resps"]
                # ID 1311 has a duplicated identical completion in each checkpoint.
                assert len(candidates) == (2 if i == 1311 else 1)
                assert len(set(candidates)) == 1
                raw = candidates[0]
                pair = (prompt, raw)
                assert seen.setdefault(i, pair) == pair
                pred = extract(raw, regex)
                assert [pred] == row["filtered_resps"]
                results[i] = (norm(pred), norm(old[i]["answer"]),
                              norm(new[i]["answer"]) if i in new else None, row["exact_match"])
            metrics = report["results"]["gsm8k"]
            record(step, mode, results, metrics["exact_match,"+mode],
                   metrics["exact_match_stderr,"+mode])
    return ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Keep hash-checked public inputs here")
    parser.add_argument("--out", type=Path, help="Write a regenerated grade CSV here")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        rows = rebuild(args.cache or Path(tmp))
    report = summarize(rows)
    assert sorted(rows) == sorted(read_ledger(STUDY)), "source replay differs from shipped grades"
    if args.out:
        with args.out.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(COLUMNS)
            writer.writerows(rows)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
