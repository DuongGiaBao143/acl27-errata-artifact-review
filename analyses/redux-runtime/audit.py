"""Execute the published CPU task; the only substitute is the constant-A model."""
import hashlib
import json
import os
import sys
import traceback
from collections import Counter
from pathlib import Path

name = sys.argv[1]
out = Path(os.environ["AUDIT_OUT"])
out.mkdir(parents=True, exist_ok=True)
trace = out / (name + "-trace.jsonl")


def event(**fields):
    with trace.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(fields, default=str) + "\n")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def scope():
    from evalscope import TaskConfig, run_task
    from evalscope.models.mockllm import MockLLM
    from evalscope.api.dataset.hub import DatasetHub
    from evalscope.benchmarks.mmlu_redux.mmlu_redux_adapter import MMLUReduxAdapter

    load = DatasetHub.load
    convert = MMLUReduxAdapter.record_to_sample
    match = MMLUReduxAdapter.match_score

    def observed_load(self, split, subset="default", **kwargs):
        event(stage="load_request", repo=self.data_id_or_path, hub=self.data_source, subset=subset, split=split)
        records = load(self, split, subset, **kwargs)
        event(stage="loaded", subset=subset, split=split, count=len(records), fingerprint=records._fingerprint)
        return records

    def observed_convert(self, record):
        info = dict(q=digest(record["question"]), published=record["answer"],
                    annotation=record["error_type"], correction_type=type(record["correct_answer"]).__name__)
        if record["error_type"] in ("wrong_groundtruth","multiple_correct_answers"):
            info["key_annotation"] = str(record["correct_answer"])[:80]
        before = list(record["choices"])
        try:
            sample = convert(self,record)
        except Exception as exc:
            event(stage="conversion_error", **info, error=repr(exc))
            raise
        event(stage="sample", **info, target=sample.target, rewrite=before!=list(sample.choices))
        return sample

    def observed_match(self, original_prediction, filtered_prediction, reference, task_state):
        scored = match(self, original_prediction, filtered_prediction, reference, task_state)
        event(stage="graded", target=reference, prediction=filtered_prediction, value=scored.value)
        return scored

    DatasetHub.load = observed_load
    MMLUReduxAdapter.record_to_sample = observed_convert
    MMLUReduxAdapter.match_score = observed_match
    model = MockLLM(model_name="constant-A")
    model.default_output = "ANSWER: A"
    settings = {}
    mode = os.getenv("AUDIT_SCOPE_MODE", "default")
    if mode.startswith("mirror"):
        # Supply the verified ModelScope files at the same boundary as a warm SDK cache.
        # Leave the registered task, subset loader, Arrow schema and grading untouched.
        from evalscope.api.dataset import hub
        from evalscope.benchmarks.mmlu_redux.mmlu_redux_adapter import SUBSET_LIST
        mirror = Path(os.environ["AUDIT_MIRROR"])
        official = "AI-ModelScope/mmlu-redux-2.0"
        manifest = json.loads(Path(os.environ["AUDIT_MANIFEST"]).read_text())
        checked = [r for r in manifest if r["site"] == "MS"]
        assert len(checked) == 58
        for r in checked:
            assert hashlib.sha256((mirror/r["file"]).read_bytes()).hexdigest() == r["sha256"]
        original_cache_lookup = hub._try_modelscope_cached_snapshot
        def mirror_lookup(repo, revision=None):
            if repo == official and revision is None:
                return str(mirror)
            return original_cache_lookup(repo,revision)
        hub._try_modelscope_cached_snapshot = mirror_lookup
        event(stage="transport", mode="verified_local_modelscope_snapshot", files=len(checked))
        if mode=="mirror_except_macro":
            settings["subset_list"] = [s for s in SUBSET_LIST if s!="high_school_macroeconomics"]
    elif mode == "online_macro":
        settings["subset_list"] = ["high_school_macroeconomics"]
    config = TaskConfig(model=model, dataset_args={"mmlu_redux":settings}, datasets=["mmlu_redux"], work_dir=str(out/"evalscope-native"),
                        eval_batch_size=4)
    run_task(task_cfg=config)
    counts = Counter()
    for line in trace.read_text().splitlines():
        counts[json.loads(line)["stage"]] += 1
    if not counts["graded"]:
        raise RuntimeError(f"Task produced zero graded predictions: {counts}")
    event(stage="finished", counts=counts)
    print("EvalScope", counts, flush=True)


def light():
    from lighteval.pipeline import Pipeline, PipelineParameters, ParallelismManager
    from lighteval.logging.evaluation_tracker import EvaluationTracker
    from lighteval.models.dummy.dummy_model import DummyModel, DummyModelConfig
    from lighteval.models.model_output import ModelResponse
    from lighteval.tasks import lighteval_task

    real_load = lighteval_task.load_dataset
    def observed_load(*args, **kw):
        event(stage="load_request", repo=kw.get("path"), subset=kw.get("name"), revision=kw.get("revision"))
        result = real_load(*args, **kw)
        ds = result["test"]
        counts = Counter(int(r["answer"]) for r in ds)
        event(stage="loaded", subset=kw["name"], fingerprint=ds._fingerprint, count=len(ds), published_a=counts[0])
        for r in ds:
            event(stage="raw", subset=kw["name"], q=digest(r["question"]), published=r["answer"],
                  correction=str(r["correct_answer"]) if r["error_type"]=="wrong_groundtruth" else None)
        return result
    lighteval_task.load_dataset = observed_load

    class ConstantA(DummyModel):
        def greedy_until(self, docs):
            return [ModelResponse(text=["A"]) for _ in docs]
        def loglikelihood(self, docs):
            return [ModelResponse(logprobs=[0 if c.strip()=="A" else -10 for c in doc.choices],
                                  argmax_logits_eq_gold=[c.strip()=="A" for c in doc.choices]) for doc in docs]

    tracker = EvaluationTracker(output_dir=str(out/"lighteval-native"), save_details=False)
    pipe = Pipeline(tasks="mmlu_redux_2|0", pipeline_parameters=PipelineParameters(
        launcher_type=ParallelismManager.NONE, bootstrap_iters=0), evaluation_tracker=tracker,
        model=ConstantA(DummyModelConfig(model_name="constant-A")))
    for task, docs in pipe.documents_dict.items():
        for doc in docs:
            question = doc.query.split("\n\n",1)[1].rsplit("\nA. ",1)[0]
            event(stage="doc", task=task, q=digest(question), gold=doc.gold_index)
    pipe.evaluate()
    result = pipe.get_results()
    pipe.save_and_push_results()
    event(stage="finished", results=result["results"])
    print("lighteval complete", list(result["results"])[-3:], flush=True)


if __name__ == "__main__":
    try:
        {"evalscope": scope, "lighteval": light}[name]()
    except Exception as exc:
        event(stage="failed", error=repr(exc))
        traceback.print_exc()
        sys.exit(1)
