"""Execute the archived MBPP+ programs under both graders, then compare with the released verdicts.

Follow MBPP.md. The four commands are prepare, lm, scope and compare. Programs come from third
parties and run only inside the containers in sandbox.py, never on the host. Needs Linux or WSL.
"""
import argparse
import concurrent.futures as cf
import csv
import hashlib
import importlib.metadata
import importlib.util
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "study"
sys.path[:0] = [str(HERE), str(HERE.parent)]
from sandbox import Pool  # noqa: E402
import verify_mbpp as main_set  # noqa: E402
import verify_mbpp_extra as extra_set  # noqa: E402
from verify_mbpp import ARMS, digest, require  # noqa: E402

IMAGE = "errata-mbpp-exec"
# python:3.11-slim with Python 3.11.18, pinned by digest. The driver checks both versions again.
DOCKERFILE = """\
FROM python:3.11-slim@sha256:d53230baf257e695b3d3096b8bfe47bb24ebde171eb74b9d3c5164cf017849cf
RUN pip install --no-cache-dir numpy==1.26.4
COPY execute.py /opt/hf/execute.py
USER 65534:65534
"""
LEDGERS = {"mbpp_paired.csv": main_set.LEDGER, "mbpp_extra.csv": extra_set.LEDGER}
CONTROLS = {
    "defective": "def is_not_prime(n): return any(n%d==0 for d in range(2,int(n**.5)+1))",
    "corrected": "def is_not_prime(n): return n<2 or any(n%d==0 for d in range(2,int(n**.5)+1))",
    "always_false": "def is_not_prime(n): return False",
}
RESULT_FIELDS = {"lm": ("lm",), "scope": ("first3", "basic", "scope")}


def pinned():
    return json.loads(main_set.checked_text(STUDY / "mbpp_sources.json", main_set.PINS))


def released():
    """Rows of both ledgers, checked against their pinned digests."""
    return {name: list(csv.DictReader(main_set.checked_text(STUDY / name, sha).splitlines()))
            for name, sha in LEDGERS.items()}


def wanted(ledgers):
    return {(int(row["task"]), row["solution_sha256"]) for rows in ledgers.values() for row in rows}


def checked(path, expected):
    require(hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected,
            f"Unexpected bytes in {Path(path).name}")
    return Path(path)


def download(url, expected, path):
    if not path.is_file():
        from urllib.request import urlopen
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=90) as response:
            path.write_bytes(response.read())
    return checked(path, expected)


def prepare(args):
    """Fetch pinned public files, match every program to the ledgers and build the image."""
    from mbpp_sources import match_extra_sources
    pins, inputs = pinned(), args.work / "inputs"
    for tag, pin in {"snapshot": pins["snapshot"], **pins["responses"]}.items():
        download(pin["url"], pin["sha256"], inputs / (tag + ".parquet"))
    for name, pin in pins["graders"]["code_eval"]["files"].items():
        download(pin["url"], pin["sha256"], args.work / "metric" / name)

    collected = [(3, program) for program in CONTROLS.values()]
    ledgers = released()
    main_set.match_sources(main_set.index(ledgers["mbpp_paired.csv"]), pins, inputs, collected)
    extra_pins = json.loads(main_set.checked_text(STUDY / "mbpp_extra_sources.json", extra_set.PINS))
    match_extra_sources(extra_set.index(ledgers["mbpp_extra.csv"]), extra_pins, extra_set.URL_IDS, collected)
    programs = {(task, digest(program)): program for task, program in collected}
    require(programs.keys() == wanted(ledgers), "Programs differ from the released rows")
    rows = [dict(task=task, solution_sha256=sha, program=programs[task, sha]) for task, sha in sorted(programs)]
    (args.work / "programs.json").write_text(json.dumps(rows), encoding="utf-8")
    print(f"Matched {sum(map(len, ledgers.values()))} rows, {len(rows)} distinct programs. Building the image.",
          flush=True)

    context = args.work / "image"
    context.mkdir(exist_ok=True)
    shutil.copyfile(args.work / "metric/execute.py", context / "execute.py")
    (context / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8", newline="\n")
    subprocess.run([args.docker, "build", "-t", IMAGE, "."], cwd=context, check=True)


def lm_setup(args, data, pool):
    """Score through ConfigurableTask, pass_at_1 and code_eval, with check_correctness in the container."""
    pins = pinned()["graders"]
    source = args.source / "lm_eval"
    for name, sha in pins["lm_eval"]["files"].items():
        checked(source / name, sha)
    sys.path.insert(0, str(args.source))
    from datasets import Dataset, DatasetDict
    import evaluate
    import lm_eval
    from lm_eval.api.task import ConfigurableTask
    from lm_eval.tasks._yaml_loader import load_yaml
    require(Path(lm_eval.__file__).resolve().parent == source.resolve(), "Imported another lm-eval")
    require(evaluate.__version__ == "0.4.6", "Expected evaluate 0.4.6")
    metric_files = pins["code_eval"]["files"]
    for name, pin in metric_files.items():
        checked(args.work / "metric" / name, pin["sha256"])
    metric = evaluate.load(str(args.work / "metric/code_eval.py"), keep_in_memory=True)
    scope = metric._compute.__globals__
    checked(inspect.getfile(metric._compute), metric_files["code_eval.py"]["sha256"])
    checked(inspect.getfile(scope["check_correctness"]), metric_files["execute.py"]["sha256"])

    def transport(program, timeout, task, completion):
        require(timeout == 3.0, "Unexpected lm-eval timeout")
        return pool.run("lm", program, timeout, task, completion)

    scope["check_correctness"] = transport
    state = threading.local()

    class Routed:
        def compute(self, **values):
            if not hasattr(state, "metric"):
                state.metric = type(metric)(keep_in_memory=True)
            result = state.metric.compute(**values)
            state.trace = result[1][0][0][1]
            return result

    folder = source / "tasks/mbpp"
    spec = importlib.util.spec_from_file_location("pinned_mbpp_utils", folder / "utils.py")
    utils = importlib.util.module_from_spec(spec)
    os.environ["HF_ALLOW_CODE_EVAL"] = "1"
    with patch.object(evaluate, "load", lambda name: Routed()):
        spec.loader.exec_module(utils)
    config = load_yaml(folder / "mbpp_plus.yaml", resolve_func=False)
    require(config["dataset_path"] == "evalplus/mbppplus" and config["task"] == "mbpp_plus", "Unexpected task")
    config["metric_list"][0]["metric"] = utils.pass_at_1
    config.pop("fewshot_config", None)
    config["num_fewshot"] = 0
    with patch("datasets.load_dataset",
               lambda *a, **k: DatasetDict(test=Dataset.from_list(list(data.values())))):
        task = ConfigurableTask(config=config)
        docs = {doc["task_id"]: doc for doc in task.test_docs()}
    require(docs == data, "The task changed the records")

    def grade(item):
        doc, code = docs[item["task"]], item["program"]
        state.trace = None
        accuracy, trace = task.process_results(doc, [code])["pass_at_1"], state.trace
        require(accuracy in (0, 1) and bool(accuracy) == trace["passed"]
                and trace["digest"] == digest("\n".join([code, *doc["test_list"][:3]])), "Inconsistent verdict")
        return dict(lm=int(accuracy), lm_reason=trace["result"], lm_program=trace["digest"])
    return grade


def scope_setup(args, data, pool):
    """Score through record_to_sample, match_score and the sandbox mixin with a local container backend."""
    from evalscope.api.mixin import CodeExecutionSandboxMixin
    from evalscope.benchmarks.mbppplus.mbppplus_adapter import MBPPplusAdapter
    checked(inspect.getfile(MBPPplusAdapter), pinned()["graders"]["evalscope"]["adapter"])

    class Receiver(CodeExecutionSandboxMixin):
        use_sandbox = True
        review_timeout = 60

        def __init__(self):
            self._backend = self

        def is_ready(self):
            return True

        def execute(self, code, timeout, language):
            require(language == "python" and timeout == 60, "Unexpected EvalScope call")
            return pool.run("scope", code, timeout)

    receiver = Receiver()

    def score(row, code):
        sample = MBPPplusAdapter.record_to_sample(receiver, row)
        result = MBPPplusAdapter.match_score(receiver, code, code, sample.target,
                                             SimpleNamespace(metadata=sample.metadata))
        trace = result.metadata["execution_result"]
        require(result.value["acc"] == (trace["status"] == "success"), "Inconsistent verdict")
        return int(result.value["acc"]), trace["result"], trace["digest"]

    def grade(item):
        row, code = data[item["task"]], item["program"]
        short = dict(row, test_list=row["test_list"][:3], test_imports=[], test="")
        ordinary = dict(row, test="")
        first = score(short, code)
        # Identical controls share one execution.
        values = first, first if short == ordinary else score(ordinary, code), score(row, code)
        return {arm + suffix: value for arm, triple in zip(RESULT_FIELDS["scope"], values)
                for suffix, value in zip(("", "_reason", "_program"), triple)}
    return grade


def execute(args):
    """Grade each distinct program once per repeat and record text-free verdicts."""
    data = main_set.parquet(args.work / "inputs/snapshot.parquet", pinned()["snapshot"], None)
    items = json.loads((args.work / "programs.json").read_text(encoding="utf-8"))
    require({(x["task"], x["solution_sha256"]) for x in items} == wanted(released())
            and all(digest(x["program"]) == x["solution_sha256"] for x in items), "Unexpected programs")
    setup = lm_setup if args.command == "lm" else scope_setup
    execute_sha = pinned()["graders"]["code_eval"]["files"]["execute.py"]["sha256"]
    packages = {}
    for name in ("lm-eval", "evalscope", "evaluate", "datasets", "numpy", "pyarrow"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    with Pool(args.workers, args.docker, IMAGE, execute_sha) as pool:
        grade = setup(args, data, pool)
        for repeat in range(1, args.repeats + 1):
            start, rows = time.monotonic(), []
            with cf.ThreadPoolExecutor(args.workers) as threads:
                for item, result in zip(items, threads.map(grade, items)):
                    rows.append(dict(task=item["task"], solution_sha256=item["solution_sha256"], **result))
                    if len(rows) % 1000 == 0:
                        print(args.command, repeat, len(rows), "/", len(items), flush=True)
            report = dict(command=args.command, repeat=repeat, programs=len(rows), workers=args.workers,
                          seconds=round(time.monotonic() - start), host_python=sys.version.split()[0],
                          packages=packages, rows=rows)
            (args.work / f"{args.command}-{repeat}.json").write_text(json.dumps(report), encoding="utf-8")
            print(f"{args.command} repeat {repeat}: {len(rows)} programs in {report['seconds']} s", flush=True)


def totals(rows):
    rows = list(rows)
    return dict(n=len(rows), **{arm: sum(int(r[arm]) for r in rows) for arm in ARMS},
                lost=sum((int(r["lm"]), int(r["scope"])) == (1, 0) for r in rows),
                gained=sum((int(r["lm"]), int(r["scope"])) == (0, 1) for r in rows))


def compare_repeat(ledgers, observed):
    """Match one repeat to the ledgers. Digests must agree. Verdict and reason differences are listed."""
    verdicts, reasons, rerun = [], [], {}
    for name, rows in ledgers.items():
        rerun[name] = []
        for row in rows:
            result = observed[int(row["task"]), row["solution_sha256"]]
            for arm in ARMS:
                require(result[arm + "_program"] == row[arm + "_program"], "Different test program")
                entry = [row["panel"], int(row["task"]), arm, row[arm + "_reason"], result[arm + "_reason"]]
                if int(row[arm]) != result[arm]:
                    verdicts.append(entry)
                elif entry[3] != entry[4]:
                    reasons.append(entry)
            rerun[name].append(dict(row, **{arm: result[arm] for arm in ARMS}))
    groups = {"three_qwen": ("mbpp_paired.csv", main_set.FULL), "six_other": ("mbpp_extra.csv", extra_set.MAIN)}
    return dict(rows=sum(map(len, ledgers.values())), verdict_differences=verdicts, reason_differences=reasons,
                **{group: totals(r for r in rerun[name] if r["panel"] in tags)
                   for group, (name, tags) in groups.items()})


def compare(args):
    ledgers, repeats, seen = released(), [], []
    count = min(len(list(args.work.glob(f"{kind}-[0-9]*.json"))) for kind in RESULT_FIELDS)
    require(count > 0, "Run lm and scope first")
    for k in range(1, count + 1):
        parts = [json.loads((args.work / f"{kind}-{k}.json").read_text(encoding="utf-8")) for kind in RESULT_FIELDS]
        observed = {}
        for part in parts:
            keyed = {(row["task"], row["solution_sha256"]): row for row in part["rows"]}
            require(len(keyed) == len(part["rows"]) and keyed.keys() == wanted(ledgers), "Incomplete run")
            for key, row in keyed.items():
                observed.setdefault(key, {}).update(row)
        seen.append(observed)
        repeats.append(dict(compare_repeat(ledgers, observed),
                            runs=[{k: v for k, v in part.items() if k != "rows"} for part in parts]))
    unstable = [key for key in seen[0] if len({tuple(run[key][arm] for arm in ARMS) for run in seen}) > 1]
    report = dict(kind="mbpp_repeated_execution", distinct_programs=len(seen[0]), arms=list(ARMS),
                  programs_changing_between_repeats=len(unstable), repeats=repeats)
    args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
    for k, row in enumerate(repeats, 1):
        print(f"repeat {k}: {len(row['verdict_differences'])} verdict and {len(row['reason_differences'])} reason "
              f"differences over {row['rows'] * len(ARMS)} released verdicts")
        print("  three Qwen archives", row["three_qwen"])
        print("  six other archives ", row["six_other"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "lm", "scope", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("--work", type=Path, required=True, help="directory for downloads and results")
        if name != "compare":
            sub.add_argument("--docker", default="docker", help="Docker client")
        if name in RESULT_FIELDS:
            sub.add_argument("--workers", type=int, default=6, help="containers, one CPU and 512 MiB each")
            sub.add_argument("--repeats", type=int, default=1)
    commands.choices["lm"].add_argument("--source", type=Path, required=True, help="pinned lm-eval checkout")
    commands.choices["compare"].add_argument("--out", type=Path, required=True, help="text-free JSON report")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    dict(prepare=prepare, lm=execute, scope=execute, compare=compare)[args.command](args)


if __name__ == "__main__":
    main()
