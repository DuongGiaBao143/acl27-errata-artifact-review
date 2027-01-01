"""Export the pinned Redux scoring manifest from the unpacked release kit."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


KIT = Path(__file__).resolve().parents[1]
LETTERS = "ABCD"
ALIGNMENT = "study/redux_alignment.csv"
TRACE = "study/native_acceptance_masks.csv"
SUMMARY = "study/native_grading_summary.json"
SOURCES = "reproduce/redux_sources.json"
INPUT_DIGESTS = {
    ALIGNMENT: "a883301ba49ac6eb29b097f50d626896b8ef092db2a71c56036f7d2032f0cb4a",
    TRACE: "2f203f090b2c06cd3c1eb41901ed4cfcc6e06ebf34fda31e69c98f3584b05375",
    SUMMARY: "043bafe66cdfc8de6a3a4aaee5601e8f1dfd47fd2b4a564519b7b613c46fc313",
    SOURCES: "e62c55c07aedce30c685e7e5500fedaffc0099082ef14f5b3114b8b7bc2adb1d",
}
GROUP_COUNTS = dict(ok=5330, single_replacement=100, multiple=30, rewrite=21, published_flagged=219)
TASKS = {
    "lighteval": ("mmlu_redux_2", "redux", "equal_subject_mean", ["acc", "pass@k:k=1"]),
    "evalscope": ("mmlu_redux", "redux", "item_weighted_subject_mean", ["accuracy"]),
    "lm_eval": ("mmlu-redux English generative", "fxmarty", "item_weighted_subject_mean", ["exact_match"]),
}
IDENTITY_FIELDS = ("subject", "redux_idx", "published_index", "error_type",
                   "question_sha256", "ordered_options_sha256")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_inputs(kit):
    inputs = {}
    for path, expected in INPUT_DIGESTS.items():
        raw = (kit / path).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(raw).hexdigest() == expected, f"{path}: released SHA-256 mismatch")
        inputs[path] = raw.decode("utf-8")
    return inputs


def csv_index(data, keys, label):
    rows = {}
    for row in csv.DictReader(io.StringIO(data), strict=True):
        key = tuple(row[field] for field in keys)
        require(None not in row and None not in row.values(), f"{label}: malformed row")
        require(key not in rows, f"{label}: duplicate key {key}")
        rows[key] = row
    return rows


def task_grade(task, row, native):
    uid = row["uid"]
    context = f"{task}/{uid}"
    include = task != "lm_eval" or row["policy_group"] == "ok"
    rewrite = task == "evalscope" and row["policy_group"] == "rewrite"
    require(all(row[field] == native[field] for field in IDENTITY_FIELDS), f"{context}: identity mismatch")
    require(native["included"] == row[task + "_included"] == str(int(include)),
            f"{context}: inclusion mismatch")
    require(native["rewritten_options"] == str(int(rewrite)), f"{context}: rewrite mismatch")
    option_hash = row["evalscope_options_sha256" if task == "evalscope" else "ordered_options_sha256"]
    require(native["native_options_sha256"] == option_hash, f"{context}: native option hash mismatch")
    require((option_hash != row["ordered_options_sha256"]) == rewrite, f"{context}: order/rewrite mismatch")

    grades = [native["grade_" + letter] for letter in LETTERS]
    mask = native["actual_mask"]
    require(mask == row[task + "_mask"] == native["expected_mask"] == "".join(grades),
            f"{context}: A–D mask mismatch")
    require((set(grades) <= {"0", "1"} and "1" in grades) if include else grades == [""] * 4,
            f"{context}: invalid grade values")
    dataset_idx = row["fxmarty_idx" if task == "lm_eval" else "redux_idx"]
    if task == "lm_eval":
        require(bool(dataset_idx) == include, f"{context}: filtered dataset position mismatch")
        if include:
            require(row["fxmarty_ordered_options_sha256"] == option_hash
                    and row["fxmarty_question_sha256"] == native["question_sha256"],
                    f"{context}: filtered dataset identity mismatch")
    all_four = None
    if task == "evalscope" and mask == "1111":
        all_four = "empty_target_fallback" if row["empty_target_fallback"] == "1" else "explicit_annotation"
    return {
        "dataset_idx": int(dataset_idx) if include else None,
        "ordered_options_sha256": option_hash if include else None,
        "rewritten_options": rewrite,
        "acceptance_mask": mask if include else None,
        "all_four_reason": all_four,
        "exclusion_reason": None if include else "absent_from_prefiltered_fxmarty_ok_dataset",
    }


def build_manifest(kit=KIT):
    inputs = read_inputs(kit)
    alignment = csv_index(inputs[ALIGNMENT], ("uid",), ALIGNMENT)
    trace = csv_index(inputs[TRACE], ("harness", "uid"), TRACE)
    summary, pins = (json.loads(inputs[path]) for path in (SUMMARY, SOURCES))
    require(set(trace) == {(task, uid) for task in TASKS for uid, in alignment},
            "Native trace must have exactly one row for every task and alignment ID")

    rows = sorted(alignment.values(), key=lambda row: (row["subject"], int(row["redux_idx"])))
    counts = Counter(row["policy_group"] for row in rows)
    require(counts == GROUP_COUNTS, "Unexpected Redux policy group counts")
    require(summary["items"] == len(rows) and summary["response_order"] == LETTERS,
            "Native summary coverage or response order mismatch")
    items = {}
    retained = {task: [] for task in TASKS}
    all_four = Counter()
    fallback_ids = set()
    for row in rows:
        uid, subject = row["uid"], row["subject"]
        group = row["policy_group"]
        require(uid == f"{subject}/{row['canonical_idx']}", f"{uid}: inconsistent canonical ID")
        require((row["error_type"] == "ok") == (group == "ok"), f"{uid}: inconsistent ok status")
        if group == "ok":
            require(row["question_sha256"] == row["fxmarty_question_sha256"],
                    f"{uid}: included English question changed")
        require(row["rewritten_options"] == str(int(group == "rewrite")), f"{uid}: inconsistent rewrite status")
        grades = {task: task_grade(task, row, trace[task, uid]) for task in TASKS}
        revised = grades["evalscope"]
        reason = revised["all_four_reason"]
        if reason:
            require(group == "multiple", f"{uid}: all-four acceptance outside multiple-answer group")
            all_four[reason] += 1
        if reason == "empty_target_fallback":
            fallback_ids.add(uid)
        require((row["empty_target_fallback"] == "1") == (uid in fallback_ids),
                f"{uid}: fallback must accept all four")
        for task, grade in grades.items():
            if grade["acceptance_mask"] is not None:
                retained[task].append((subject, grade["dataset_idx"], uid))
        items[uid] = {
            "subject": subject,
            "redux_idx": int(row["redux_idx"]),
            "question_sha256": row["question_sha256"],
            "policy_group": group,
            "error_type": row["error_type"],
            "published_answer": LETTERS[int(row["published_index"])],
            "normalized_input_mismatch": row["normalized_input_mismatch"] == "1",
            "canonical_ordered_options_sha256": row["canonical_ordered_options_sha256"],
            "redux_ordered_options_sha256": row["ordered_options_sha256"],
            "tasks": grades,
        }

    require(all_four == Counter(empty_target_fallback=4, explicit_annotation=1)
            and fallback_ids == set(summary["fallback_uids"])
            and len(fallback_ids) == summary["fallback_items"]
            and all_four.total() == summary["all_four_items"], "All-four provenance mismatch")
    datasets = {entry["name"]: {key: entry[key] for key in ("repo", "revision")}
                for entry in pins["datasets"]}
    for entry in pins["datasets"]:
        files = {record["path"]: record["sha256"] for record in entry["files"]}
        require(len(files) == len(entry["files"]), "Duplicate dataset file path")
        datasets[entry["name"]]["file_sha256"] = files
    require(len(datasets["redux"]["file_sha256"]) ==
            summary["functions"]["evalscope"]["verified_modelscope_files"],
            "Unexpected number of matched files in the ModelScope snapshot")
    filtered = next(entry for entry in pins["datasets"] if entry["name"] == "fxmarty")
    require({entry["path"].split("/")[0]: entry["sha256"] for entry in filtered["files"]
             if entry["path"].endswith(".arrow")} == summary["functions"]["lm_eval"]["dataset_arrow_sha256"],
            "Filtered Arrow pin mismatch")
    harnesses = {entry["name"]: entry for entry in pins["harness_sources"]}
    tasks = {}
    for task, (name, dataset, aggregation, metrics) in TASKS.items():
        uids = [uid for _, _, uid in sorted(retained[task])]
        sizes = Counter(items[uid]["subject"] for uid in uids)
        expected_n = GROUP_COUNTS["ok"] if task == "lm_eval" else len(items)
        require(len(sizes) == 57 and len(uids) == expected_n, f"{task}: retained ID coverage mismatch")
        require(all(index == next_index for next_index, index in _subject_positions(retained[task])),
                f"{task}: missing or duplicate dataset positions")
        require(summary["grading"][task] == dict(included=expected_n, excluded=len(items)-expected_n,
                                                 graded_responses=4*expected_n),
                f"{task}: native summary count mismatch")
        source, probe = harnesses[task], summary["functions"][task]
        require(source["revision"] == probe["revision"] and probe["pinned_source_modules_verified"] is True,
                f"{task}: native source revision mismatch")
        hashes = probe["executed_source_sha256"].values() if task != "lm_eval" else [probe["template_sha256"]]
        require(source["sha256"] in hashes, f"{task}: native task source hash mismatch")
        tasks[task] = {
            "name": name,
            "dataset_ref": dataset,
            "source": {key: source[key] for key in ("repo", "revision", "path", "sha256")},
            "probe_version": probe["version"],
            "task_default_aggregation": {"method": aggregation, "metrics": metrics},
            "retained_uids": uids,
            "retained_uids_sha256": hashlib.sha256(json_bytes(uids)).hexdigest(),
            "retained_by_subject": dict(sizes),
            "included": expected_n,
            "excluded": len(items) - expected_n,
        }
    tasks["evalscope"]["dataset_transport"] = {
        "configured_repo": "AI-ModelScope/mmlu-redux-2.0",
        "configured_revision": None,
        "probe": "verified Redux bytes at local ModelScope snapshot lookup",
    }
    tasks["lm_eval"]["dataset_transport"] = {"probe": summary["functions"]["lm_eval"]["transport"]}
    tasks["lighteval"]["dataset_transport"] = {"probe": "verified local Redux snapshot at dataset loader"}
    return {
        "schema": "errata-redux-scoring-manifest/1",
        "choice_order": LETTERS,
        "provenance": {
            "kind": "offline_export_of_native_canonical_choice_probe",
            "input_sha256_lf": dict(INPUT_DIGESTS),
            "model_inference": False,
            "harness_execution_during_export": False,
        },
        "datasets": datasets,
        "tasks": tasks,
        "policy_group_counts": dict(counts),
        "evalscope_all_four_counts": dict(all_four),
        "audit_aggregation": {
            "method": "pooled_item_accuracy",
            "unit": "correct included items / included items",
            "inclusion_comparison": {"full_n": len(items), "retained_n": len(retained["lm_eval"])},
            "answer_comparison": {"excluded_policy_groups": ["rewrite"], "common_n": len(items) - counts["rewrite"]},
        },
        "items": items,
    }


def _subject_positions(retained):
    positions = Counter()
    for subject, index, _ in sorted(retained):
        yield positions[subject], index
        positions[subject] += 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output JSON path")
    args = parser.parse_args(argv)
    try:
        if args.out.resolve() in {(KIT / path).resolve() for path in INPUT_DIGESTS}:
            raise ValueError("Output path would overwrite a released input")
        payload = json_bytes(build_manifest()) + b"\n"
        with NamedTemporaryFile(dir=args.out.parent, delete=False) as handle:
            temporary = Path(handle.name)
            try:
                handle.write(payload)
                handle.close()
                temporary.replace(args.out)
            finally:
                temporary.unlink(missing_ok=True)
    except (ValueError, OSError, KeyError, csv.Error) as exc:
        parser.exit(1, f"scoring manifest: {exc}\n")


if __name__ == "__main__":
    main()
