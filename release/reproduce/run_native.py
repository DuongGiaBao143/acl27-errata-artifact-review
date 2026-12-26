"""Execute a pinned Redux grader on A-D, then compare its text-free trace.

Use the per-task environments and snapshot paths in NATIVE.md.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import inspect
import json
import os
from pathlib import Path
import sys

# The archive is read-only, including Python's implicit bytecode writes.
sys.dont_write_bytecode = True
for _key in ("HF_HUB_OFFLINE", "HF_DATASETS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
    os.environ[_key] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("OMP_NUM_THREADS", "2")

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study"
LETTERS = "ABCD"
PINS = {
    "lighteval": "b97a6533bec22c4184b88526366fdf5d73d502c9",
    "evalscope": "fb61a8ddb4127e56162873d3c3bf1a6293e68ea1",
    "lm_eval": "d6de81643928d653435c431bae19945d41d32520",
}


def sha(value):
    return hashlib.sha256(value).hexdigest()


def text_sha(value):
    return sha(value.encode("utf-8"))


def options_sha(options):
    """Ordered, exact strings; JSON UTF-8 without whitespace or ASCII escaping."""
    return text_sha(json.dumps(list(options), ensure_ascii=False, separators=(",", ":")))


def source_record(subject, index, record):
    return dict(subject=subject, redux_idx=index,
                question_sha256=text_sha(record["question"]),
                ordered_options_sha256=options_sha(record["choices"]),
                published_index=int(record["answer"]), error_type=record["error_type"])


def provenance(name, objects):
    """Hash every owning module actually executed, using portable names only."""
    files = {}
    for obj in objects:
        mod = inspect.getmodule(obj)
        file = Path(inspect.getsourcefile(obj) or mod.__file__)
        files[mod.__name__] = sha(file.read_bytes())
    packages = {}
    for package in ("datasets", "numpy", "pandas", "pyarrow", "torch", "transformers"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    return dict(revision=PINS[name], version=importlib.metadata.version(name.replace("_", "-")),
                executed_source_sha256=files, environment=packages)


def validate_source(meta, source):
    """Match imported code to the pre-existing pinned snapshot, not its name."""
    assert source is not None, "Supply the pinned source tree with --harness-source / --lm-source"
    for module, digest in meta["executed_source_sha256"].items():
        relative = Path(*module.split(".")).with_suffix(".py")
        if module.startswith("lighteval."):
            relative = Path("src") / relative
        assert sha((source / relative).read_bytes()) == digest, module
    meta["pinned_source_modules_verified"] = True


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check_mirror(folder):
    """The ModelScope and Hugging Face snapshots share the same 58 file hashes."""
    pins = json.loads((HERE / "redux_sources.json").read_text(encoding="utf-8"))
    files = next(d["files"] for d in pins["datasets"] if d["name"] == "redux")
    if len(files) != 58:
        raise ValueError("Expected the dataset card and 57 subject files")
    for record in files:
        if sha((folder / record["path"]).read_bytes()) != record["sha256"]:
            raise ValueError(f"Unexpected Redux file {record['path']}")
    return files


def probe_light(args):
    from lighteval.tasks.tasks.mmlu_redux import TASKS_TABLE
    from lighteval.tasks.lighteval_task import LightevalTask
    from lighteval.models.model_output import ModelResponse
    from lighteval.metrics.utils.metric_utils import Metric

    rows = []
    functions = []
    for cfg in TASKS_TABLE:
        task = LightevalTask(cfg)
        if args.mirror:
            task.dataset_path = str(args.mirror.resolve())
        task.dataset = task.download_dataset_worker(task)
        records = list(task.dataset["test"])
        docs = task.eval_docs()
        assert len(records) == len(docs) == 100
        for index, (record, doc) in enumerate(zip(records, docs)):
            row = source_record(cfg.hf_subset, index, record)
            row.update(included=1, targets="|".join(doc.get_golds()), rewritten_options=0)
            for c in LETTERS:
                # A canonical selected choice, including the generative letter.
                response = ModelResponse(text=[c], logprobs=[0.0 if c == x else -10.0 for x in LETTERS])
                results = {}
                for metric in task.metrics:
                    results.update(metric.compute_sample(doc=doc, model_response=response))
                    functions.append(type(metric.sample_level_fn).compute)
                values = list(results.values())
                assert len(values) == 2 and all(v in (0, 1) for v in values), results
                # Store both real native metric outputs; never use target membership here.
                row["grade_" + c] = int(values[0])
                row["generative_grade_" + c] = int(values[1])
            rows.append(row)
        print("lighteval", cfg.hf_subset, len(rows), flush=True)
    assert len(rows) == 5700
    meta = provenance("lighteval", [LightevalTask, TASKS_TABLE[0].prompt_function, Metric, *functions[:2]])
    validate_source(meta, args.harness_source)
    meta["functions"] = ["LightevalTask.download_dataset_worker", "LightevalTask.eval_docs",
                         "mmlu_redux_2_prompt", "Metric.compute_sample", *sorted({f.__qualname__ for f in functions})]
    meta["metrics"] = [m.metric_name for m in TASKS_TABLE[0].metrics]
    return dict(provenance=meta, rows=rows)


def probe_scope(args):
    from evalscope import TaskConfig
    from evalscope.api.registry import get_benchmark, get_metric
    from evalscope.api.dataset import hub
    from evalscope.api.evaluator import TaskState
    from evalscope.benchmarks.mmlu_redux.mmlu_redux_adapter import MMLUReduxAdapter
    from evalscope.api.benchmark.adapters.default_data_adapter import DefaultDataAdapter
    from evalscope.api.benchmark.adapters.multi_choice_adapter import MultiChoiceAdapter

    from evalscope.api.model import ModelOutput
    checked = check_mirror(args.mirror)
    archived = {}
    if args.public_cache:
        from public_redux import sources
        sources(args.public_cache, False)
        for model in ("bonsai", "qwen-iq2xxs"):
            for path in (args.public_cache / "evalscope" / model).glob("*.jsonl"):
                for line in path.read_bytes().splitlines():
                    rec = json.loads(line)
                    archived[model, path.stem, rec["index"]] = rec
        assert len(archived) == 684
    replayed = len(archived)
    differences = []
    legacy = args.task == "evalscope190"
    if legacy:
        # 1.9.0 delegates remote loading to MsDataset. Supply the verified
        # local snapshot to its native local loader at the same split boundary.
        load = hub.load_dataset_from_hub
        def local(data_id_or_path, **kwargs):
            assert data_id_or_path == "AI-ModelScope/mmlu-redux-2.0"
            kwargs["data_source"] = hub.HubType.LOCAL
            return load(str(args.mirror), **kwargs)
        hub.load_dataset_from_hub = local
    else:
        real_lookup = hub._try_modelscope_cached_snapshot
        def lookup(repo, revision=None):
            if repo == "AI-ModelScope/mmlu-redux-2.0" and revision is None:
                return str(args.mirror)
            return real_lookup(repo, revision)
        hub._try_modelscope_cached_snapshot = lookup
    adapter = get_benchmark("mmlu_redux", TaskConfig(datasets=["mmlu_redux"]))
    observed = []
    convert = adapter.record_to_sample
    def observe(record):
        # Copy before native converter may rewrite the choices in place.
        snapshot = {**record, "choices": list(record["choices"])}
        sample = convert(record)
        observed.append((snapshot, sample))
        return sample
    adapter.record_to_sample = observe
    subsets = adapter.load_dataset()
    rows = []
    offset = 0
    for subject, dataset in subsets.items():
        samples = list(dataset)
        assert len(samples) == 100
        for index, sample in enumerate(samples):
            record, converted = observed[offset]
            offset += 1
            assert sample is converted
            row = source_record(subject, index, record)
            row.update(included=1, targets="|".join(sample.target),
                       rewritten_options=int(list(sample.choices) != record["choices"]),
                       native_options_sha256=options_sha(sample.choices))
            state = TaskState(model="deterministic-probe", sample=sample, completed=True)
            for c in LETTERS:
                original = "ANSWER: " + c
                if legacy:  # 1.9.0 reads the completion from TaskState.
                    state.output = ModelOutput.from_content("deterministic-probe", original)
                filtered = adapter.filter_prediction(original, state)
                assert filtered == c, (subject, index, c, filtered)
                score = adapter.match_score(original, filtered, sample.target, state)
                assert (legacy or score.status.is_usable) and set(score.value) in ({"acc"}, {"accuracy"}), score
                value = next(iter(score.value.values()))
                assert value in (0, 1), value
                row["grade_" + c] = int(value)
            if args.public_cache and index < 6:
                for model in ("bonsai", "qwen-iq2xxs"):
                    rec = archived.pop((model, subject, index))
                    original = rec["messages"][-1]["content"][-1]["text"]
                    state.output = ModelOutput.from_content(model, original)
                    filtered = adapter.filter_prediction(original, state)
                    score = adapter.match_score(original, filtered, sample.target, state)
                    saved = rec["sample_score"]["score"]
                    assert set(rec["target"]) == set(sample.target)
                    assert legacy or score.status.is_usable
                    grade, = score.value.values()
                    if filtered != saved["extracted_prediction"] or grade != saved["value"]["acc"]:
                        differences.append(dict(model=model, subject=subject, index=index,
                                                extraction_changed=filtered != saved["extracted_prediction"],
                                                logged=int(saved["value"]["acc"]), observed=int(grade)))
            rows.append(row)
        print("evalscope", subject, len(rows), flush=True)
    assert offset == len(observed) == len(rows) == 5700
    meta = provenance("evalscope", [MMLUReduxAdapter, DefaultDataAdapter, MultiChoiceAdapter,
                                    hub.DatasetHub, get_metric("acc")])
    meta["functions"] = ["get_benchmark", "DefaultDataAdapter.load_dataset", "DatasetHub.load",
                         "MMLUReduxAdapter.record_to_sample", "DefaultDataAdapter.filter_prediction",
                         "MultiChoiceAdapter.extract_answer", "MultiChoiceAdapter.match_score",
                         "DefaultDataAdapter.match_score", "Accuracy.__call__"]
    if legacy:
        meta["functions"].remove("MultiChoiceAdapter.match_score")
        assert meta["version"] == "1.9.0"
        meta["revision"] = "1.9.0"
    else:
        from evalscope.version import __version__
        meta["version"] = __version__
    assert not archived
    meta["public_responses_checked"] = replayed
    meta["public_differences"] = differences
    assert not legacy or not differences, differences
    meta["verified_modelscope_files"] = len(checked)
    meta["effective_metrics"] = adapter.metric_list
    validate_source(meta, args.harness_source)
    return dict(provenance=meta, rows=rows)


def probe_lm(args):
    """Build the archived pinned source offline in scratch, never in the archive."""
    import shutil
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        work = Path(tmp)
        copied = work / "lm-source-grader-only"
        # Only the native library and EN Redux configuration are required;
        # avoid copying thousands of unrelated task assets from the archive.
        def ignore(directory, names):
            if Path(directory) == args.lm_source / "lm_eval/tasks":
                return [n for n in names if n != "mmlu-redux" and not n.endswith(".py")]
            return [n for n in names if n in ("__pycache__", ".git", ".cache")]
        shutil.copytree(args.lm_source / "lm_eval", copied / "lm_eval", ignore=ignore)
        shutil.copyfile(args.lm_source / "pyproject.toml", copied / "pyproject.toml")
        for name in ("README.md", "LICENSE"):
            source = args.lm_source / name
            if not source.exists():
                source = source.with_suffix(".txt")
            if source.is_file():
                shutil.copyfile(source, copied / name)
        installed = subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
                                    "--no-build-isolation", "--target", str(work / "site"), str(copied)],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (args.out / "lm-install.log").write_text(installed.stdout)
        installed.check_returncode()
        return score_lm(args, work / "site")


def score_lm(args, site):
    sys.path.insert(0, str(site))
    from lm_eval.api.task import ConfigurableTask
    from lm_eval.tasks._yaml_loader import load_yaml
    from lm_eval.api.instance import Instance
    from lm_eval.filters.extraction import RegexFilter
    from lm_eval.filters.selection import TakeFirstFilter
    from lm_eval.api.metrics import exact_match_fn
    import datasets

    archive = args.archive / "data" if args.archive else None
    native_load = datasets.load_dataset
    cached_files = {}
    def cached_load(path, name=None, **kwargs):
        if path == "fxmarty/mmlu-redux-2.0-ok":
            folder = (archive / "raw/fxmarty__mmlu-redux-2.0-ok" if archive else args.fxmarty) / name
            cached_files[name] = sha((folder / "data-00000-of-00001.arrow").read_bytes())
            if archive:
                split = datasets.load_from_disk(str(folder))
            else:
                split = datasets.Dataset.from_file(str(folder / "data-00000-of-00001.arrow"))
            return datasets.DatasetDict(test=split)
        return native_load(path, name=name, **kwargs)
    # Transport only: the registered YAML, native download(), test_docs(),
    # target rendering, filters and exact-match grader all remain unchanged.
    datasets.load_dataset = cached_load
    import pandas as pd
    if archive:
        rx = pd.read_parquet(archive / "errata/redux2_all.parquet").sort_values(["subject", "redux_idx"])
    else:
        import pyarrow.ipc as ipc
        frames = []
        for path in sorted(args.mirror.glob("*/data-00000-of-00001.arrow")):
            frame = ipc.open_stream(str(path)).read_all().to_pandas()
            frames.append(frame.assign(subject=path.parent.name, redux_idx=range(len(frame))))
        rx = pd.concat(frames, ignore_index=True)
    rows = []
    templates = []
    for subject, group in rx.groupby("subject", sort=True):
        yaml_path = site / "lm_eval/tasks/mmlu-redux/generative" / ("mmlu_" + subject + ".yaml")
        cfg = load_yaml(str(yaml_path))
        task = ConfigurableTask(config=cfg)
        records = list(task.test_docs())
        expected = group[group.error_type.eq("ok")]
        # Join by complete ordered identity, handling repeated question hashes.
        # A missing UID link must not turn a present native record into an exclusion.
        native = {}
        for record in records:
            identity = (text_sha(record["question"]), options_sha(record["choices"]), int(record["answer"]), record["error_type"])
            native.setdefault(identity, []).append(record)
        assert len(records) == len(expected)
        for index, record in enumerate(group.to_dict("records")):
            row = source_record(subject, int(record["redux_idx"]), record)
            identity = (row["question_sha256"], row["ordered_options_sha256"], row["published_index"], row["error_type"])
            matches = native.get(identity, [])
            present = matches.pop(0) if matches else None
            row.update(included=int(present is not None), targets="", rewritten_options=0)
            if present is None:
                row.update({"grade_" + c: None for c in LETTERS})
            else:
                row["targets"] = task.doc_to_target(present)
                task._instances = []
                for c in LETTERS:
                    instance = Instance(request_type="generate_until", doc=present, arguments=("", {}), idx=0,
                                        metadata=(cfg["task"], index, 1))
                    instance.resps = [c]
                    task._instances.append(instance)
                task.apply_filters()
                for c, instance in zip(LETTERS, task._instances):
                    assert set(instance.filtered_resps) == {"default"}
                    filtered = instance.filtered_resps["default"]
                    assert filtered == c
                    grade = task.process_results(present, [filtered])
                    assert set(grade) == {"exact_match"} and grade["exact_match"] in (0, 1)
                    row["grade_" + c] = int(grade["exact_match"])
            rows.append(row)
        assert not any(native.values())
        templates.append(sha(yaml_path.read_bytes()))
        print("lm_eval", subject, len(records), len(rows), flush=True)
    meta = provenance("lm_eval", [ConfigurableTask, load_yaml, RegexFilter, TakeFirstFilter, exact_match_fn])
    meta["functions"] = ["load_yaml", "ConfigurableTask.download", "ConfigurableTask.test_docs",
                         "ConfigurableTask.doc_to_target", "ConfigurableTask.apply_filters", "RegexFilter.apply",
                         "TakeFirstFilter.apply", "ConfigurableTask.process_results", "exact_match_fn"]
    meta["template_sha256"] = sha((site / "lm_eval/tasks/mmlu-redux/generative/_default_template_yaml").read_bytes())
    meta["subject_yaml_sha256"] = templates
    meta["dataset"] = "fxmarty/mmlu-redux-2.0-ok"
    meta["transport"] = "verified_saved_arrow_at_datasets_load_dataset_boundary" if archive else "pinned_hub_arrow"
    meta["dataset_arrow_sha256"] = cached_files
    validate_source(meta, args.lm_source)
    return dict(provenance=meta, rows=rows)


def compare_trace(name, trace, study=STUDY):
    """Join by split position, then check the input and each observed verdict."""
    summary = json.loads((study / "native_grading_summary.json").read_text(encoding="utf-8"))
    reference = summary["functions"][name]
    for field in ("revision", "executed_source_sha256", "template_sha256", "subject_yaml_sha256",
                  "dataset_arrow_sha256"):
        if reference.get(field) != trace["provenance"].get(field):
            raise ValueError(f"{name}: {field} changed")
    observed = {(r["subject"], r["redux_idx"]): r for r in trace["rows"]}
    if len(observed) != len(trace["rows"]) or len(observed) != 5700:
        raise ValueError(f"{name}: incomplete or duplicate input")
    graded = 0
    with (study / "native_acceptance_masks.csv").open(encoding="utf-8", newline="") as stream:
        for saved in csv.DictReader(stream):
            if saved["harness"] != name:
                continue
            row = observed.pop((saved["subject"], int(saved["redux_idx"])))
            for key in ("question_sha256", "ordered_options_sha256", "published_index", "error_type",
                        "included", "rewritten_options"):
                if str(row[key]) != saved[key]:
                    raise ValueError(f"{name} {saved['uid']}: {key} changed")
            if row.get("native_options_sha256", row["ordered_options_sha256"]) != saved["native_options_sha256"]:
                raise ValueError(f"{name} {saved['uid']}: native option order changed")
            mask = ""
            for letter in LETTERS:
                grade = row["grade_" + letter]
                if name == "lighteval" and row["generative_grade_" + letter] != grade:
                    raise ValueError(f"{name} {saved['uid']}: metric disagreement")
                if (grade is None) != (row["included"] == 0):
                    raise ValueError(f"{name} {saved['uid']}: missing or unexpected verdict")
                value = "" if grade is None else str(grade)
                if value != saved["grade_" + letter]:
                    raise ValueError(f"{name} {saved['uid']}: verdict for {letter} changed")
                mask += value
            if mask != saved["actual_mask"]:
                raise ValueError(f"{name} {saved['uid']}: mask changed")
            graded += len(mask)
    if observed or graded != summary["grading"][name]["graded_responses"]:
        raise ValueError(f"{name}: incomplete comparison")
    print(f"{name}: 5700 rows and {graded} A-D responses matched")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=[*PINS, "evalscope190"])
    parser.add_argument("--out", type=Path, required=True, help="Scratch directory for text-free JSON")
    parser.add_argument("--source", type=Path, required=True, help="Pinned harness checkout")
    parser.add_argument("--redux", type=Path, required=True, dest="mirror", help="Redux 2.0 snapshot")
    parser.add_argument("--public-cache", type=Path, help="Also replay 684 EvalScope responses from PUBLIC.md")
    parser.add_argument("--fxmarty", type=Path, help="Filtered English snapshot for lm_eval")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled (omit -O)")
    if args.task == "lm_eval" and not args.fxmarty:
        parser.error("lm_eval needs --fxmarty")
    if args.public_cache and not args.task.startswith("evalscope"):
        parser.error("--public-cache requires an EvalScope task")
    args.archive = None
    args.harness_source = args.lm_source = args.source.resolve()
    args.out = args.out.resolve()
    args.mirror = args.mirror.resolve()
    if not args.task.startswith("evalscope"):
        check_mirror(args.mirror)
    args.out.mkdir(parents=True, exist_ok=True)
    probes = {"lighteval": probe_light, "evalscope": probe_scope, "evalscope190": probe_scope, "lm_eval": probe_lm}
    trace = probes[args.task](args)
    if args.task != "evalscope190":
        compare_trace(args.task, trace)
    write_json(args.out / (args.task + ".json"), trace)


if __name__ == "__main__":
    main()
