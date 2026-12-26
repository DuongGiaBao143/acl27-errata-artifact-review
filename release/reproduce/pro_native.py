"""Check MMLU-Pro native grades with offline public files in the NATIVE.md environments."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import string
import tempfile
from unittest.mock import patch

os.environ.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", CUDA_VISIBLE_DEVICES="",
                  HF_DATASETS_DISABLE_PROGRESS_BARS="1", OMP_NUM_THREADS="2")
import datasets
from run_native import provenance, validate_source

PINS = json.loads(Path(__file__).with_name("pro_sources.json").read_text())
REPO = "TIGER-Lab/MMLU-Pro"
OLD = "3373e0b32277875b8db2aa555a333b78a08477ea"
LETTERS = string.ascii_uppercase


def load(cache, tag):
    files = {}
    for split, suffix in [("test", ""), ("validation", "-val")]:
        path = cache / (tag + suffix + ".parquet")
        if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[path.name]["sha256"]:
            raise ValueError(path.name)
        files[split] = str(path)
    return datasets.load_dataset("parquet", data_files=files)


def light(data, selected):
    from lighteval.tasks.tasks.mmlu_pro import mmlu_pro
    from lighteval.tasks.lighteval_task import LightevalTask
    from lighteval.models.model_output import ModelResponse
    from lighteval.metrics.utils.metric_utils import Metric

    task = LightevalTask(mmlu_pro)
    with patch("lighteval.tasks.lighteval_task.load_dataset", return_value=data) as loader:
        docs = task.eval_docs()
    kw = loader.call_args.kwargs
    assert kw["path"] == REPO and kw["revision"] == OLD and kw["name"] == "default"
    assert len(docs) == len(data["test"]) == 12032
    metric, = task.metrics
    meta = provenance("lighteval", [LightevalTask, mmlu_pro.prompt_function, Metric,
                                    type(metric.sample_level_fn).compute])
    masks = {}
    for row_number, (row, doc) in enumerate(zip(data["test"], docs)):
        i = row["question_id"]
        assert int(doc.id) == row_number
        assert doc.get_golds() == [LETTERS[row["answer_index"]]]
        if i in selected:
            assert row["question"] in doc.query
            assert all(f"{x}: {v}" in doc.query for x, v in zip(LETTERS, row["options"]))
            grades = []
            for x in LETTERS[:len(row["options"])]:
                ans = ModelResponse(text=["ANSWER: " + x])
                grade, = metric.compute_sample(doc=doc, model_response=ans).values()
                assert grade in (0, 1)
                grades.append(int(grade))
            masks[i] = grades
    return masks, meta


def scope(data, selected, directory, available=None):
    from evalscope import TaskConfig
    from evalscope.api.registry import get_benchmark, get_metric
    from evalscope.api.dataset.hub import DatasetHub
    from evalscope.api.dataset.loader import dataset_loading_session
    from evalscope.api.evaluator import TaskState
    from evalscope.api.benchmark.adapters.multi_choice_adapter import MultiChoiceAdapter
    from evalscope.api.benchmark.adapters.default_data_adapter import DefaultDataAdapter

    adapter = get_benchmark("mmlu_pro", TaskConfig(datasets=["mmlu_pro"], dataset_hub="huggingface",
                                                    dataset_dir=directory))

    def local(**kw):
        assert kw["path"] == REPO and kw["revision"] is None
        assert kw["name"] in (None, "default")
        return copy.deepcopy((data if available is None else available)[kw["split"]])

    with patch("datasets.load_dataset", side_effect=local) as loader:
        subsets = adapter.load_dataset()
    assert loader.called == (available is None)
    meta = provenance("evalscope", [type(adapter), DatasetHub, dataset_loading_session.__wrapped__, DefaultDataAdapter,
                                    MultiChoiceAdapter, get_metric("acc")])
    rows = {r["question_id"]: r for r in data["test"]}
    masks, seen = {}, set()
    for subset in subsets.values():
        for sample in subset:
            i = sample.metadata["question_id"]
            assert i not in seen
            seen.add(i)
            row = rows[i]
            assert list(sample.choices) == row["options"] and sample.target == row["answer"]
            if i in selected:
                state = TaskState(model="probe", sample=sample, completed=True)
                grades = []
                for x in LETTERS[:len(row["options"])]:
                    ans = "ANSWER: " + x
                    filtered = adapter.filter_prediction(ans, state)
                    assert filtered == x
                    result = adapter.match_score(ans, filtered, sample.target, state)
                    grade, = result.value.values()
                    assert result.status.is_usable and grade in (0, 1)
                    grades.append(int(grade))
                masks[i] = grades
    assert seen == rows.keys() and len(seen) == 12032
    return masks, meta


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["lighteval", "evalscope"])
    for name in ("source", "cache", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    data = {tag: load(args.cache, tag) for tag in ("3373e0b", "b189ec7")}
    left, right = [{r["question_id"]: r for r in d["test"]} for d in data.values()]
    assert left.keys() == right.keys()
    selected = {i for i, r in left.items() if r["answer"] != right[i]["answer"]
                and all(r[k] == right[i][k] for k in ("question", "options"))}
    assert len(selected) == 14
    traces = {}
    for tag, d in data.items():
        if args.engine == "lighteval":
            masks, meta = light(d, selected)
        else:
            with tempfile.TemporaryDirectory() as directory:
                masks, meta = scope(d, selected, directory)
                if tag == "3373e0b":
                    cached, _ = scope(d, selected, directory, available=data["b189ec7"])
                    assert cached == masks
                    traces["warm"] = cached
                    print("EvalScope reused old keys, no download", flush=True)
        validate_source(meta, args.source)
        assert masks.keys() == selected
        rows = left if tag == "3373e0b" else right
        for i, grades in masks.items():
            assert sum(grades) == 1 and LETTERS[grades.index(1)] == rows[i]["answer"], (i, grades, rows[i]["answer"])
        traces[tag] = masks
        print(args.engine, tag, len(masks), sum(map(len, masks.values())), flush=True)
    out = dict(provenance=meta, masks=traces)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / (args.engine + ".json")).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
