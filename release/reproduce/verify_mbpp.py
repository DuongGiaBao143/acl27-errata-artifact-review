"""Check the MBPP+ paired verdicts offline. Optionally match public inputs without running code."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
import re

STUDY = Path(__file__).resolve().parents[1] / "study"
FULL = ("q3", "q17", "q4")
STORED = tuple(p + "_stored" for p in FULL)
SIZES = ("0.5", "1.5", "3", "7", "14", "32")
TRANSFER = tuple("coder_" + size for size in SIZES)
CONTROLS = {"defective": "1110", "corrected": "1111", "always_false": "0000"}
ARMS = ("lm", "first3", "basic", "scope")
EXAMPLES = {3, 4, 6}
LEDGER = "31403a564f70fe59e83f43545155259ae951f6ccc236c383dc138078cdfc648c"
PINS = "f7f0b41dd447e3d7328a7f6550a279cb6823f1ede534266275e4d1986cf25430"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def checked_text(path, expected):
    # Universal newlines make Windows source checkouts and the LF release identical.
    text = path.read_text(encoding="utf-8")
    require(digest(text) == expected, f"Unexpected SHA-256 for {path.name}")
    return text


def index_verdicts(rows):
    panels = defaultdict(dict)
    seen = {}
    for row in rows:
        tag, task = row["panel"], int(row["task"])
        require(task not in panels[tag], f"Duplicate pair {tag}/{task}")
        trace = "".join(row[k] for k in ARMS)
        for k in ARMS:
            require(row[k] in ("0", "1") and (row[k] == "1") == (row[k + "_reason"] == "passed"),
                    f"Inconsistent verdict {k} for {tag}/{task}")
        require(int(row["changed"]) == int(trace[3]) - int(trace[0]), "Wrong signed change")
        key = (task, row["solution_sha256"])
        require(seen.setdefault(key, trace) == trace, "Inconsistent repeated program")
        panels[tag][task] = dict(row, trace=trace)
    for tag, wanted in CONTROLS.items():
        require(set(panels[tag]) == {3} and panels[tag][3]["trace"] == wanted, f"Failed control {tag}")
    return panels


def index(rows):
    panels = index_verdicts(rows)
    expected = set(FULL + STORED + TRANSFER) | set(CONTROLS) | {"reference"}
    require(set(panels) == expected, "Missing or extra archive")
    tasks = set(panels["reference"])
    require(len(tasks) == 378 and EXAMPLES <= tasks, "Wrong MBPP+ scope")
    for tag in FULL:
        stored = panels[tag + "_stored"]
        require(panels[tag].keys() == stored.keys() == tasks, f"Unpaired archive {tag}")
        require(all(r["response_sha256"] == stored[i]["response_sha256"]
                    for i, r in panels[tag].items()), f"Different raw responses for {tag}")
    subset = set(panels[TRANSFER[0]])
    require(len(subset) == 83 and subset < tasks and
            all(panels[t].keys() == subset for t in TRANSFER), "Unpaired MBPP subset")
    return panels


def summarize(rows):
    rows = list(rows)
    n = len(rows)
    traces = Counter(r["trace"] for r in rows)
    passes = {k: sum(int(r[k]) for r in rows) for k in ARMS}
    flips = [r for r in rows if r["changed"] != "0"]
    lost = sum(r["changed"] == "-1" for r in flips)
    gained = len(flips) - lost
    require(gained - lost == passes["scope"] - passes["lm"], "Inconsistent totals")
    reasons = Counter(r["scope_reason"] for r in rows if r["trace"] == "1110")
    return dict(n=n, **passes, lost=lost, gained=gained,
                delta_pp=round(100 * (gained - lost) / n, 4),
                changed_tasks=len({r["task"] for r in flips}),
                first_three_disagreements=sum(r["lm"] != r["first3"] for r in rows),
                timeout_rows=sum(any(r[k + "_reason"] == "timed out" for k in ARMS) for r in rows),
                basic_to_full_pp=round(100 * (passes["scope"] - passes["basic"]) / n, 4),
                augmented_gains=sum(r["basic"] == "0" and r["scope"] == "1" for r in rows),
                augmented_losses=sum(r["basic"] == "1" and r["scope"] == "0" for r in rows),
                passed_all_before_augmentation=traces["1110"], reasons_for_1110=dict(reasons),
                assertion_tasks=len({r["task"] for r in rows if r["trace"] == "1110"
                                     and r["scope_reason"] == "AssertionError"}),
                traces=dict(sorted(traces.items())))


def distinct_programs(rows):
    """Give each (problem, exact program) one vote within this archive group.

    index_verdicts already checks agreement of all four grades on duplicates.
    """
    unique = {(r["task"], r["solution_sha256"]): r for r in rows}
    result = summarize(unique.values())
    losses = Counter(r["task"] for r in unique.values() if r["changed"] == "-1")
    result["loss_tasks"] = len(losses)
    result["top_ten_losses"] = sum(n for _, n in losses.most_common(10))
    result["losses_per_task"] = dict(sorted(losses.items(), key=lambda pair: int(pair[0])))
    return result


def verify_mbpp(study_dir=STUDY, inputs=None):
    study_dir = Path(study_dir)
    pins = json.loads(checked_text(study_dir / "mbpp_sources.json", PINS))
    ledger = checked_text(study_dir / "mbpp_paired.csv", LEDGER)
    panels = index(csv.DictReader(io.StringIO(ledger)))
    report = {"panels": {k: summarize(v.values()) for k, v in panels.items() if k not in CONTROLS}}
    for name, tags in (("full", FULL), ("stored", STORED), ("transfer", TRANSFER)):
        report[name] = summarize(r for tag in tags for r in panels[tag].values())
    report["distinct_programs"] = distinct_programs(r for tag in FULL for r in panels[tag].values())
    require(report["full"]["first_three_disagreements"] == 0, "First-three control mismatch")
    good = {i for i, r in panels["reference"].items() if r["trace"] == "1111"}
    report["sensitivity"] = {
        tag: {"no_examples": summarize(r for i, r in panels[tag].items() if i not in EXAMPLES),
              "reference_passes_all": summarize(r for i, r in panels[tag].items() if i in good)}
        for tag in FULL}
    report["examples"] = {str(i): {tag: panels[tag][i]["trace"] for tag in FULL + ("reference",)}
                          for i in (98, 118, 787)}
    if inputs is not None:
        report["source_check"] = match_sources(panels, pins, Path(inputs))
    return report


def extract(answer):
    """Frozen common extraction. No target name, tests or verdict enter selection."""
    final = answer.rsplit("</think>", 1)[-1]
    blocks = re.findall(r"\x60{3}(?:python3?|py)?[ \t]*\r?\n(.*?)\x60{3}", final, re.I | re.S)
    for block in blocks:
        if re.search(r"(?m)^[ \t]*(?:async\s+)?def\s+\w+\s*\(", block):
            return block, "first_function_block"
    return (blocks[0], "first_block") if blocks else (final, "unfenced")


def parquet(path, pin, columns):
    import pyarrow.parquet as pq
    blob = path.read_bytes()
    require(hashlib.sha256(blob).hexdigest() == pin["sha256"], f"Wrong public file {path.name}")
    rows = pq.ParquetFile(io.BytesIO(blob)).read(columns=columns).to_pylist()
    data = {r["task_id"]: r for r in rows}
    require(len(rows) == len(data), f"Duplicate source IDs in {path.name}")
    return data


def check_source_row(panels, data, tag, i, raw, program, how):
    r, doc = panels[tag][i], data[i]
    require(digest(raw) == r["response_sha256"] and digest(program) == r["solution_sha256"]
            and how == r["extraction"], f"Extraction mismatch {tag}/{i}")
    first = "\n".join([program, *doc["test_list"][:3]])
    ordinary = "\n".join([program, *doc["test_imports"], *doc["test_list"]])
    # The adapter joins an empty test field as the last component in the two controls.
    for k, text in zip(ARMS, (first, first + "\n", ordinary + "\n", ordinary + "\n" + doc["test"])):
        require(digest(text) == r[k + "_program"], f"Mismatch for {tag}/{i} in {k}")


def match_sources(panels, pins, directory, collect=None):
    """Read data only. Compare exact bytes entering the executors via UTF-8 hashes.

    A list passed as collect receives each verified (task, program) pair.
    """
    data = parquet(directory / "snapshot.parquet", pins["snapshot"],
                   ["task_id", "prompt", "code", "test_imports", "test_list", "test"])
    require(data.keys() == panels["reference"].keys(), "Wrong source task IDs")
    prompts = {}
    verified = 0

    def check(tag, i, raw, program, how):
        nonlocal verified
        check_source_row(panels, data, tag, i, raw, program, how)
        verified += 1
        if collect is not None:
            collect.append((i, program))

    for i, doc in data.items():
        check("reference", i, doc["code"], doc["code"], "dataset_reference")
    for tag, pin in pins["responses"].items():
        full = tag in FULL
        fields = (["prompt", "gpt_completion", "generation"] if full
                  else ["text", "generated_code", "test_list"])
        source = parquet(directory / (tag + ".parquet"), pin, ["task_id", *fields])
        if full:
            require(source.keys() == data.keys(), f"Wrong IDs for {tag}")
            for i, rec in source.items():
                text = rec["prompt"]
                require(prompts.setdefault(i, text) == text, f"Prompts disagree on {i}")
                question = text.rsplit("Here is my problem:", 1)[-1]
                require(all(s in question for s in [data[i]["prompt"], *data[i]["test_list"]]),
                        f"Unmatched question or ordinary test {tag}/{i}")
                answer = rec["gpt_completion"]
                check(tag, i, answer, *extract(answer))
                check(tag + "_stored", i, answer, rec["generation"], "as_archived")
        else:
            overlap = source.keys() & data.keys()
            ids = {i for i in overlap if source[i]["text"].strip() == data[i]["prompt"].strip()
                   and source[i]["test_list"][:3] == data[i]["test_list"][:3]}
            require(len(source) == 500 and len(overlap) == 224 and ids == panels["coder_" + tag].keys(),
                    f"Transfer cohort mismatch {tag}")
            for i in ids:
                (answer,) = source[i]["generated_code"]
                check("coder_" + tag, i, answer, *extract(answer))
    prefix = prompts[2].split("Here is my problem:", 1)[0]
    require({i for i, d in data.items() if all(t in prefix for t in [d["prompt"], *d["test_list"][:3]])}
            == EXAMPLES, "Demonstrations mismatch")
    require(verified == 3144, "Missing archived or reference program")
    return {"matched_rows": verified, "programs_executed": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, help="Local directory of pinned Parquet files")
    args = parser.parse_args()
    print(json.dumps(verify_mbpp(inputs=args.inputs), indent=2, sort_keys=True))
