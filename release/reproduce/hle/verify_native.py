"""Offline module-level HLE loader verification. Never starts an evaluation job.

Reads restricted data only from the authorized Hugging Face cache. Writes only
aggregate checks and hashes. See README.md for the explicit import/I/O seams.
"""
from __future__ import annotations

import argparse
import ast
import asyncio
import hashlib
import importlib
import importlib.metadata
import importlib.util
import inspect
import json
import logging
import os
from pathlib import Path
import socket
import sys
import types
from collections import Counter

HERE = Path(__file__).resolve().parent
BASE_REV = "5a81a4c7271a2a2a312b9a690f0c2fde837e4c29"
AUDIT_REV = "0bc83643672d4f68a5f89998617a639d85e7318b"
GOLD_ID = "66eaa401c7a3252f0f3fe535"
REVISION_ID = "66ecf59741de2844089fc54b"


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest(value) -> str:
    """Canonical JSON: UTF-8, unescaped Unicode, sorted keys, compact separators."""
    return digest_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))


def progress(msg):
    print(msg, flush=True)


def module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def package(name: str, **attrs):
    obj = types.ModuleType(name)
    obj.__path__ = [str(HERE)]
    obj.__dict__.update(attrs)
    sys.modules[name] = obj
    return obj


def constant(file: str, name: str):
    for node in ast.parse((HERE / file).read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                return ast.literal_eval(node.value)
    raise AssertionError(f"No literal constant {name}")


def forbidden(*args, **kwargs):
    raise AssertionError("This offline loader check forbids network/model/evaluation calls")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "native_report.json")
    parser.add_argument("--with-inspect-routing", action="store_true",
                        help="After saving loader results, directly call native regex_judge with mock transport")
    args = parser.parse_args()
    manifest = json.loads((HERE / "source_manifest.json").read_text(encoding="utf-8"))
    for filename, item in manifest.items():
        assert digest_bytes((HERE / filename).read_bytes()) == item["sha256"], filename
    for key in ("HF_HUB_OFFLINE", "HF_DATASETS_OFFLINE", "TRANSFORMERS_OFFLINE"):
        os.environ[key] = "1"
    os.environ.pop("GBENCH_SHARD", None)
    progress("Importing installed native framework and Arrow (no model calls)...")
    import pyarrow.parquet as pq
    import datasets
    from huggingface_hub import hf_hub_download, constants as hf_constants
    from inspect_ai.dataset import hf_dataset as native_hf_dataset
    from inspect_evals_utils.ids import create_stable_id
    import inspect_evals_utils.prompts as native_prompts
    import inspect_evals_utils.huggingface as native_hf_helpers
    progress("Native framework imports complete; reading existing pinned cache only.")

    # hf_hub_download is cache-only. No restricted bytes enter this output tree.
    base_path = Path(hf_hub_download("cais/hle", "data/test-00000-of-00001.parquet",
                                   repo_type="dataset", revision=BASE_REV, local_files_only=True))
    audit_root = Path(hf_constants.HF_HUB_CACHE) / "datasets--skylenage-ai--HLE-Verified" / "snapshots" / AUDIT_REV
    audit_paths = sorted((audit_root / "data").glob("*.parquet"))
    assert len(audit_paths) == 15, "Expected all 15 HLE-Verified shards in the standard cache"
    base_rows = pq.read_table(base_path).to_pylist()
    audit_rows = [row for path in audit_paths for row in pq.read_table(path).to_pylist()]
    base_ids = [r["id"] for r in base_rows]
    assert len(base_rows) == len(set(base_ids)) == 2500
    assert len(audit_rows) == len({r["id"] for r in audit_rows}) == 2500
    assert set(r["id"] for r in audit_rows) == set(base_ids)
    base_by_id = {r["id"]: r for r in base_rows}
    audit_by_id = {r["id"]: r for r in audit_rows}
    gold_ids = {r["id"] for r in audit_rows if r["Verified_Classes"] == "Gold subset"}
    input_ds = datasets.Dataset.from_list(base_rows)
    audit_ds = datasets.Dataset.from_list(audit_rows)
    load_calls = []

    def cache_load(path, *pargs, split=None, revision=None, **kwargs):
        # Preserve the upstream dataset request and revision. Substitute only Hub I/O.
        assert not pargs
        expected = {"cais/hle": ("test", BASE_REV, input_ds),
                    "skylenage-ai/HLE-Verified": ("train", AUDIT_REV, audit_ds)}
        assert path in expected
        ex_split, ex_rev, data = expected[path]
        assert (split, revision) == (ex_split, ex_rev)
        load_calls.append({"path": path, "split": split, "revision": revision})
        return data

    datasets.load_dataset = cache_load
    # Native helper wrappers imported load_dataset at module scope on some versions.
    # Keep their retry/wrapper code; inject the same cache-only leaf if necessary.
    for key, value in list(vars(native_hf_helpers).items()):
        if key in ("_load_dataset", "datasets_load_dataset"):
            setattr(native_hf_helpers, key, cache_load)
    # Native hf_dataset otherwise writes a redundant restricted Arrow cache.
    hf_impl = importlib.import_module(native_hf_dataset.__module__)
    assert hasattr(hf_impl, "_save_to_cache")
    hf_impl._save_to_cache = lambda *a, **kw: None

    # Import namespace bridges only. Sample, Content, MemoryDataset, filter,
    # hf_dataset, stable IDs and prompt implementation remain native.
    package("inspect_evals")
    package("inspect_evals.hle")
    package("inspect_evals.utils", create_stable_id=create_stable_id)
    sys.modules["inspect_evals.utils.prompts"] = native_prompts
    sys.modules["inspect_evals.utils.huggingface"] = native_hf_helpers
    metric_key = constant("inspect_metrics.py", "CAIS_DATASET_SIZE")
    module("inspect_evals.hle.metrics", "inspect_metrics.py")
    run_config = module("inspect_evals.hle.run_config", "inspect_run_config.py")
    run_config.DEFAULT_RUN_CONFIG = HERE / "default.yaml"
    module("inspect_evals.hle.prompts", "inspect_prompts.py")
    loader = module("inspect_evals.hle.dataset", "inspect_dataset.py")
    default_args = run_config.default_run_config()["task"]["args"]
    assert default_args["include_multi_modal"] is True
    assert default_args["only_hle_verified_gold"] is True
    assert default_args["rolling"] is False
    assert all(default_args[k] is None for k in ("category", "subject", "answer_type"))

    # gbench moved shared helpers to runners/eval_suites at this same commit.
    # All are imported in full; simpleqa's unused evaluation helper is a tripwire.
    package("native_gbench")
    sampling = module("native_gbench.sampling", "gbench_sampling.py")
    base = module("native_gbench.base", "gbench_base.py")
    module("native_gbench.limit_plan", "gbench_limit_plan.py")
    module("native_gbench.metrics", "gbench_metrics.py")
    package("native_gbench.simpleqa", withhold_if_nothing_scored=forbidden)
    gbench = module("native_gbench.hle", "gbench_hle.py")
    assert base.apply_shard(base_rows, "humanitys_last_exam")[1] is None
    assert sampling.stratified_sample(base_rows, None, lambda r: r["category"]) == base_rows
    # Windows creates a local socketpair when initializing asyncio. Create this
    # control loop first; then deny every connect during all actual checks.
    offline_loop = asyncio.new_event_loop()
    # Defense in depth: after native imports, every Python socket connect fails.
    socket.socket.connect = forbidden
    socket.socket.connect_ex = forbidden
    socket.create_connection = forbidden
    gbench.run_eval_suite = forbidden
    base.run_eval_suite = forbidden
    base.judge_generate_cascade = forbidden
    gbench.judge_generate_cascade = forbidden
    progress("Calling original Inspect loader twice and original gbench loader once...")

    def inspect_load(gold):
        return loader.get_hle_dataset(
            include_multi_modal=default_args["include_multi_modal"],
            categories=default_args["category"], subjects=default_args["subject"],
            answer_type=default_args["answer_type"], only_hle_verified_gold=gold,
            rolling=default_args["rolling"],
            system_prompt=loader.SYSTEM_MESSAGES[default_args["system_prompt"]])

    inspect_default = inspect_load(True)
    inspect_unfiltered = inspect_load(False)
    google_samples = gbench._load_humanitys_last_exam_samples(limit=None)
    actual_kept = [s.metadata["uid"] for s in inspect_default]
    expected_kept = [uid for uid in base_ids if uid in gold_ids]
    excluded = [uid for uid in base_ids if uid not in gold_ids]
    assert actual_kept == expected_kept
    assert [s.metadata["uid"] for s in inspect_unfiltered] == base_ids
    assert len(google_samples) == len(inspect_unfiltered) == 2500
    assert len({s.id for s in inspect_unfiltered}) == 2500
    assert all(s.metadata[metric_key] == len(inspect_default) for s in inspect_default)
    assert all(s.metadata[metric_key] == 2500 for s in inspect_unfiltered)
    preserved = Counter()
    media_changes = []
    for row, ins, goog in zip(base_rows, inspect_unfiltered, google_samples):
        messages, answer, meta = goog
        assert ins.metadata["uid"] == row["id"]
        assert ins.id == create_stable_id(row["id"], prefix="hle")
        assert ins.target == answer == row["answer"]
        assert ins.input[1].content[0].text == gbench._question_text(messages) == row["question"]
        assert ins.input[0].content == messages[0]["content"]
        assert ins.metadata["category"] == meta["category"] == row["category"]
        if row["image"]:
            i_image = ins.input[1].content[1].image
            g_image = messages[1]["content"][1]["image_url"]["url"]
            assert g_image == row["image"]
            if i_image != g_image:
                assert row["id"] in loader._MIME_TYPE_FIXES
                assert i_image.partition(",")[2] == g_image.partition(",")[2]
                media_changes.append({"id": row["id"], "inspect_sha256": digest_bytes(i_image.encode()),
                                      "gbench_sha256": digest_bytes(g_image.encode()),
                                      "payload_identical": True})
            preserved["image_payload"] += 1
        preserved["question_including_option_order"] += 1
        preserved["answer_exact_with_whitespace"] += 1
        preserved["system_prompt"] += 1
        preserved["category"] += 1
    default_by_id = {s.metadata["uid"]: s for s in inspect_default}
    for sample in inspect_unfiltered:
        uid = sample.metadata["uid"]
        if uid in gold_ids:
            retained = default_by_id[uid]
            # ChatMessage has a fresh framework-generated id on each load.
            # Compare the exact messages actually sent, excluding those log IDs.
            assert [(m.role, m.content) for m in retained.input] == [(m.role, m.content) for m in sample.input]
            assert retained.target == sample.target

    controls = {}
    for uid in (GOLD_ID, REVISION_ID):
        row, audit = base_by_id[uid], audit_by_id[uid]
        idx = base_ids.index(uid)
        sample = inspect_unfiltered[idx]
        assert audit["Verified_Classes"] == ("Gold subset" if uid == GOLD_ID else "Revision subset")
        # Audit originals are nested inside the Parquet `json` payload.
        # Top-level question/answer contain the audited/revised values.
        payload = json.loads(audit["json"])
        assert payload["id"] == uid
        audit_original_question = payload.get("original_question", payload["question"])
        audit_original_answer = payload.get("original_answer", payload["answer"])
        assert row["question"] == audit_original_question
        assert row["answer"] == audit_original_answer
        controls[uid] = {
            "base_index_zero_based": idx, "audit_class": audit["Verified_Classes"],
            "inspect_stable_id": sample.id,
            "question_sha256": digest_bytes(row["question"].encode()),
            "base_answer_sha256": digest_bytes(row["answer"].encode()),
            "audit_answer_sha256": digest_bytes(audit["answer"].encode()),
            "base_question_equals_audit_original": True,
            "base_answer_equals_audit_original": True,
            "audit_question_equals_base": audit["question"] == row["question"],
            "audit_answer_equals_base": audit["answer"] == row["answer"],
            "inspect_default_present": uid in actual_kept,
            "inspect_filter_off_present": True, "gbench_present": True,
            "filter_off_restores_original_input_and_answer": True,
        }
    assert controls[GOLD_ID]["inspect_default_present"]
    assert not controls[REVISION_ID]["inspect_default_present"]
    assert not controls[REVISION_ID]["audit_answer_equals_base"]
    checkpoint = {"status": "PASS", "kind": "native_loader_checks_before_scorer_fixtures",
                  "base": 2500, "inspect_default": len(inspect_default),
                  "inspect_excluded": len(excluded), "inspect_filter_off": len(inspect_unfiltered),
                  "gbench_no_limit_no_shard": len(google_samples), "preserved_counts": dict(preserved),
                  "base_ordered_ids_sha256": digest(base_ids),
                  "retained_ordered_ids_sha256": digest(actual_kept),
                  "excluded_ordered_ids_sha256": digest(excluded),
                  "media_header_changes": media_changes, "controls": controls}
    (HERE / "loader_checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n", encoding="utf-8")
    progress("Loader checks saved: " + json.dumps({k: checkpoint[k] for k in
             ("base", "inspect_default", "inspect_excluded", "inspect_filter_off", "gbench_no_limit_no_shard")}))

    # Direct gbench judge-routing unit fixture for the two controls. No job, model,
    # or external judge. Captures actual formatted prompt, never saves its content.
    response = "Explanation: offline routing fixture\nAnswer: A\nConfidence: 100%"
    routed = []
    async def judge_fixture(prompt, config=None):
        routed.append(prompt)
        return json.dumps({"extracted_final_answer": "A", "reasoning": "FIXTURE",
                           "correct": "no", "confidence": 100, "strict": True}), "offline-fixture"
    gbench.judge_generate_cascade = judge_fixture
    gbench.hle_judge_config = lambda: None
    traces = []
    expected_prompts = []
    for uid in (GOLD_ID, REVISION_ID):
        messages, answer, _ = google_samples[base_ids.index(uid)]
        traces.append({"messages": messages, "gold_answer": answer, "response_text": response})
        expected_prompts.append(gbench.JUDGE_PROMPT.format(
            question=base_by_id[uid]["question"], correct_answer=answer, response=response))
    offline_loop.run_until_complete(gbench._async_judge_humanitys_last_exam(traces, judge_concurrency=1))
    assert routed == expected_prompts
    assert all(t["judge_model"] == "offline-fixture" and t["judge_grade"] == "no" for t in traces)
    for uid, prompt in zip((GOLD_ID, REVISION_ID), routed):
        controls[uid]["gbench_fixed_response_reached_fixture"] = True
        controls[uid]["gbench_fixture_prompt_sha256"] = digest_bytes(prompt.encode())
        controls[uid]["inspect_fixed_response_eligible_by_membership"] = uid in actual_kept
    # Native scorer is intentionally not invoked for Inspect. Membership is not
    # equivalent to an observed scorer call or an external judge verdict.

    audit_counts = Counter(r["Verified_Classes"] for r in audit_rows)
    excluded_classes = Counter(audit_by_id[uid]["Verified_Classes"] if uid in audit_by_id else "not_in_audit"
                               for uid in excluded)
    file_evidence = [{"repo": "cais/hle", "revision": BASE_REV,
                      "filename": "data/test-00000-of-00001.parquet",
                      "bytes": base_path.stat().st_size, "sha256": digest_bytes(base_path.read_bytes())}]
    for path in audit_paths:
        file_evidence.append({"repo": "skylenage-ai/HLE-Verified", "revision": AUDIT_REV,
                              "filename": "data/" + path.name, "bytes": path.stat().st_size,
                              "sha256": digest_bytes(path.read_bytes())})
    report = {
        "status": "PASS", "kind": "offline_module_loader_checks_not_evaluation",
        "python": sys.version, "packages": {name: importlib.metadata.version(name) for name in
                    ("inspect-ai", "inspect-evals-utils", "datasets", "pyarrow", "huggingface_hub", "numpy")},
        "dataset_files": file_evidence, "load_calls": load_calls,
        "default_dataset_args": {k: default_args[k] for k in
                    ("answer_type", "category", "subject", "include_multi_modal", "only_hle_verified_gold", "rolling", "system_prompt")},
        "counts": {"base": 2500, "audit": len(audit_rows), "audit_classes": dict(audit_counts),
                   "inspect_default": len(inspect_default), "inspect_filter_off": len(inspect_unfiltered),
                   "gbench_no_limit_no_shard": len(google_samples), "inspect_excluded": len(excluded),
                   "answers_with_surrounding_whitespace": sum(r["answer"] != r["answer"].strip() for r in base_rows),
                   "excluded_audit_classes": dict(excluded_classes)},
        "hash_scheme": "sha256 canonical JSON; ensure_ascii=False, sort_keys=True, separators=(',',':'); IDs in base order",
        "id_hashes": {"base_ordered": digest(base_ids), "inspect_default_ordered": digest(actual_kept),
                      "inspect_filter_off_ordered": digest([s.metadata["uid"] for s in inspect_unfiltered]),
                      "gbench_by_verified_base_position_ordered": digest(base_ids),
                      "excluded_ordered": digest(excluded), "gold_sorted": digest(sorted(gold_ids)),
                      "inspect_stable_ids_ordered": digest([s.id for s in inspect_unfiltered])},
        "checks": {"unique_base_ids": True, "audit_ids_join_base": True,
                   "inspect_default_exact_gold_membership_and_base_order": True,
                   "gbench_position_wise_input_answer_join": True,
                   "inspect_filter_off_exact_base_order": True,
                   "retained_samples_input_answer_equal_filter_off": True,
                   "gbench_ids": "upstream samples drop IDs; joined by all 2500 position-wise exact question/answer checks",
                   "preserved_counts": dict(preserved), "media_header_changes": media_changes,
                   "no_question_or_answer_normalization": True,
                   "gbench_two_control_fixture_prompts_exact": True,
                   "inspect_scorer_invoked": False,
                   "external_judge_called": False, "evaluation_job_started": False},
        "controls": controls,
        "limitations": [
            "Hub I/O is replaced by exact revision/split-checked cache Dataset objects; network transport and retry behavior are not tested.",
            "Native hf_dataset cache persistence is disabled to avoid an additional restricted Arrow copy.",
            "Namespace bridges select the pinned modules without importing whole repository registries.",
            "Native Inspect metric module is imported for metadata key and native scorer helpers; no metric aggregates execute.",
            "gbench unused simpleqa evaluation helper is a raising tripwire; no suite runner executes.",
            "The gbench judge configuration is replaced by None and judge transport by a fixed no-verdict fixture for two routing checks only.",
            "Inspect scorer reachability is inferred from membership, not an observed scorer invocation.",
            "No semantic answer accuracy, model behavior, published run usage, official HLE score or effect size is measured.",
        ],
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    progress("PASS: " + json.dumps(report["counts"], sort_keys=True))
    progress("Saved aggregate/hash report: " + str(args.out))
    if args.with_inspect_routing:
        progress("Running direct native regex_judge checks with deterministic mockllm transport...")
        from inspect_routing import check as check_inspect_routing
        routing = check_inspect_routing(
            default_samples=inspect_default, unfiltered_samples=inspect_unfiltered,
            default_args=default_args, response=response, module_loader=module,
            digest=digest, digest_bytes=digest_bytes, loop=offline_loop)
        (HERE / "inspect_routing_report.json").write_text(json.dumps(routing, indent=2) + "\n", encoding="utf-8")
        report["inspect_routing"] = routing
        report["checks"]["inspect_scorer_invoked"] = True
        report["limitations"] = [x for x in report["limitations"] if not x.startswith("Inspect scorer reachability")]
        report["limitations"].extend(routing["limitations"])
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        progress("PASS: native regex_judge + model_graded_qa, 6 mock transport calls, no external calls.")
    offline_loop.close()


if __name__ == "__main__":
    main()
