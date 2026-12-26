"""Optional data-only source checks for the additional MBPP+ archives."""
from collections import Counter
import gzip
import hashlib
import io
import json
import re
import time
from urllib.request import urlopen

from verify_mbpp import check_source_row, extract, require


def public_bytes(pin):
    """Check the revision's bytes before parsing. Do not persist downloaded content."""
    for attempt in range(3):
        try:
            with urlopen(pin["url"], timeout=90) as response:
                blob = response.read(pin["bytes"] + 1)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    require(len(blob) == pin["bytes"] and hashlib.sha256(blob).hexdigest() == pin["sha256"],
            f"Wrong source bytes for {pin['url']}")
    return blob


def task_id(value):
    return int(str(value).split("/")[-1])


def by_task(records):
    result = {}
    for record in records:
        i = task_id(record["task_id"])
        require(i not in result, f"Duplicate source ID {i}")
        result[i] = record
    return result


def match_extra_sources(panels, pins, url_ids, collect=None):
    """Match the exact archived fields, extracted programs and four program/test strings.

    A list passed as collect receives each verified (task, program) pair. Nothing is executed here.
    """
    import pyarrow.parquet as pq

    used = set()

    def fetch(key):
        used.add(key)
        return public_bytes(pins[key])

    def table(key, columns=None):
        return pq.ParquetFile(io.BytesIO(fetch(key))).read(columns=columns).to_pylist()

    target = by_task(table("target"))
    require(target.keys() == panels["reference"].keys(), "Wrong snapshot")
    companion = gzip.decompress(fetch("evalplus"))
    # EvalPlus stores this legacy identifier. SHA-256 was checked before parsing.
    identifier = hashlib.md5(companion, usedforsecurity=False).hexdigest()
    questions = by_task(json.loads(line) for line in companion.splitlines())
    require(questions.keys() == target.keys(), "Wrong EvalPlus task IDs")
    matched = set()

    def check(name, i, raw, program, how):
        require((name, i) not in matched, f"Duplicate {name}/{i}")
        check_source_row(panels, target, name, i, raw, program, how)
        matched.add((name, i))
        if collect is not None:
            collect.append((i, program))

    for i, doc in target.items():
        text = re.sub(r"https?://\S+", "", doc["prompt"])
        require((i in url_ids) == (text != doc["prompt"]), f"Incorrect URL mask {i}")
        prompt = '"""\n' + text + "\n" + doc["test_list"][0] + '\n"""'
        require(questions[i]["prompt"].strip() == prompt, f"Wrong companion question {i}")
        check("reference", i, doc["code"], doc["code"], "dataset_reference")

    archives = {
        "claude-haiku-4.5": "anthropic__claude-haiku-4.5__greedy",
        "gemini-2.5-flash-lite": "google__gemini-2.5-flash-lite__greedy",
        "gpt-4o-mini": "openai__gpt-4o-mini__greedy",
        "kimi-k2": "non-thinking/kimi-k2",
        "deepseek-v3.1": "non-thinking/deepseek-v3.1",
        "deepseek-v3.1-thinking": "thinking/deepseek-v3.1",
    }
    for name, key in archives.items():
        greedy = key.endswith("__greedy")
        results = json.loads(fetch(key + "_results" if greedy else key))
        require(results["hash"] == identifier, f"Wrong EvalPlus identifier {name}")
        solutions = {}
        for task, records in results["eval"].items():
            i = task_id(task)
            require(i not in solutions and len(records) == 1 and task_id(records[0]["task_id"]) == i,
                    f"Expected one result per task for {name}/{i}")
            solutions[i] = records[0]["solution"]
        require(solutions.keys() == target.keys(), f"Missing solutions {name}")
        if greedy:
            source = by_task(json.loads(line) for line in fetch(key).splitlines())
            require(solutions == {i: r["solution"] for i, r in source.items()}, f"Greedy mismatch {name}")
        for i, answer in solutions.items():
            check(name, i, answer, answer, "as_archived")

    for part in range(8):
        chunk = f"c{part:03d}"
        ids = [task_id(x["extra_info"]["task_id"]) for x in table("chunk-" + chunk, ["extra_info"])]
        counts = Counter()
        for line in fetch("llama-" + chunk).splitlines():
            row = json.loads(line)
            i = task_id(row["extra_info"]["task_id"])
            doc = target[i]
            require(doc["prompt"] in row["input"] and doc["test_list"][0] in row["input"],
                    f"Wrong Llama problem {i}")
            counts[i] += 1
            if counts[i] == 1:
                check("llama3b-sft-step13", i, row["output"], *extract(row["output"]))
        require(len(ids) == len(counts) and set(ids) == counts.keys() and set(counts.values()) == {160},
                f"Wrong generation coverage {chunk}")

    base = by_task(table("DeepSeek-Coder-1.3B-Base"))
    require(len(base) == 399 and target.keys() <= base.keys(), "Wrong DeepSeek-Coder coverage")
    for i, doc in target.items():
        _, prompt, tail = base[i]["solution"].split('"""', 2)
        require(doc["prompt"] in prompt and doc["test_list"][0] in prompt, f"Wrong embedded problem {i}")
        check("deepseek-coder-1.3b-base", i, tail, *extract(tail.removesuffix("<｜end▁of▁sentence｜>")))

    ppe = {"Meta-Llama-3-8B-Instruct": "ppe-llama-3-8b", "claude-3-haiku-20240307": "ppe-claude-3-haiku",
           "gemma-2-9b-it": "ppe-gemma-2-9b", "gpt-4o-mini-2024-07-18": "ppe-gpt-4o-mini"}
    for row in table("PPE", ["task_id", "prompt", "test_list", "test", "model_name", "response_1", "mean_score"]):
        i = task_id(row["task_id"])
        doc = target[i]
        require(doc["prompt"] in row["prompt"] and all(doc[k] == row[k] for k in ("test_list", "test"))
                and 0 < row["mean_score"] < 1, f"Wrong PPE problem or subset {i}")
        check(ppe[row["model_name"]], i, row["response_1"], *extract(row["response_1"]))

    require(used == pins.keys() and len(matched) == 3909, "Incomplete input verification")
    return dict(matched_rows=len(matched), files=len(used), programs_executed=0)
