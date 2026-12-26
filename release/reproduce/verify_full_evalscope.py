"""Verify two internal full EvalScope 1.9.0 runs from text-free grades."""

import argparse
import csv
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from public_redux import LETTERS, STUDY, check, extract, sha

ALIGNMENT_SHA256 = "a883301ba49ac6eb29b097f50d626896b8ef092db2a71c56036f7d2032f0cb4a"
LEDGER_SHA256 = "4c01b9b730fdeb15d2e4fb41a3f6355070bf91f99746a95f9daba10c9ecdf5c4"
LEDGER = "full_evalscope.csv"
ARCHIVES = {
    "bonsai": ("bonsai-full-20261221T201442Z.zip",
               "0db75b5a598aec74efad3fd83e2e663238236c3fbc4773df867cb60d1cc0e57b"),
    "qwen": ("checkpoints/qwen-iq2xxs-20261221T110654Z.zip",
             "77b17410a656e51ac9872545361648fc2ff2587969134818db99563be774d4a9"),
}
FIELDS = ["uid"] + [f"{model}_{field}" for model in ARCHIVES
                    for field in ("published", "native", "invalid")]
VERSION_DIFFERENCES = {("international_law", 36), ("international_law", 98)}
CONFIG = {"    dataset_id: AI-ModelScope/mmlu-redux-2.0", "    few_shot_num: 0",
          "    shuffle: false", "    shuffle_choices: false",
          "evalscope_version: 1.9.0", "limit: 100"}


def csv_bytes(path):
    # Pin content independently of Git's line-ending conversion.
    return path.read_bytes().replace(b"\r\n", b"\n")


def alignment(study_dir):
    data = csv_bytes(study_dir / "redux_alignment.csv")
    check(sha(data) == ALIGNMENT_SHA256, "redux_alignment.csv SHA-256")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    items = {(row["subject"], int(row["redux_idx"])): row for row in rows}
    subjects = {subject for subject, _ in items}
    check(len(rows) == len(items) == len({row["uid"] for row in rows}) == 5700
          and len(subjects) == 57
          and items.keys() == {(subject, i) for subject in subjects for i in range(100)},
          "alignment coverage")
    check(Counter(row["policy_group"] for row in rows) ==
          dict(ok=5330, published_flagged=219, single_replacement=100, multiple=30, rewrite=21),
          "alignment policy groups")
    return items


def read_ledger(data, items):
    check(sha(data) == LEDGER_SHA256, f"{LEDGER} SHA-256")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
    check(reader.fieldnames == FIELDS, "grade columns")
    by_uid = {row["uid"]: row for row in items.values()}
    grades = {}
    for row in reader:
        uid = row["uid"]
        check(uid in by_uid and uid not in grades and None not in row, "grade UID coverage")
        item = by_uid[uid]
        rewrite = item["policy_group"] == "rewrite"
        grades[uid] = {}
        for model in ARCHIVES:
            old, native, invalid = (row[f"{model}_{field}"]
                                    for field in ("published", "native", "invalid"))
            check(old in ({""} if rewrite else {"0", "1"}) and
                  native in {"0", "1"} and invalid in {"0", "1"}, f"grade domain {uid}")
            check(invalid == "0" or (native == "0" and old != "1"), f"invalid grade {uid}")
            if item["policy_group"] in {"ok", "published_flagged"}:
                check(old == native, f"unchanged key {uid}")
            if item["policy_group"] == "multiple":
                check(old <= native, f"expanded keys {uid}")
            if item["policy_group"] == "single_replacement":
                check((old, native) != ("1", "1"), f"distinct single keys {uid}")
            grades[uid][model] = (None if rewrite else int(old), int(native), int(invalid))
    check(grades.keys() == by_uid.keys(), "grade UID coverage")
    return grades


def replay_archive(path, digest, items):
    check(sha(path.read_bytes()) == digest, f"{path.name} SHA-256")
    grades = {}
    differences = set()
    with zipfile.ZipFile(path) as archive:
        check(archive.testzip() is None, f"{path.name} ZIP CRC")
        names = archive.namelist()
        configs = [name for name in names if name.endswith("/configs/task_config.yaml")
                   or name == "configs/task_config.yaml"]
        check(configs and all(CONFIG <= set(archive.read(name).decode("utf-8").splitlines())
                              for name in configs), f"{path.name} run configuration")
        files = [name for name in names if name.startswith("reviews/") and name.endswith(".jsonl")]
        check(len(files) == 57, f"{path.name} subject logs")
        for name in files:
            subject = Path(name).stem.removeprefix("mmlu_redux_")
            with archive.open(name) as lines:
                for log in map(json.loads, lines):
                    key = (subject, log["index"])
                    check(key in items and key not in grades, f"source item coverage {key}")
                    item = items[key]
                    prompt = log["messages"][0]["content"].split("\n\n", 1)[1]
                    question, options = prompt.rsplit("\n\nA) ", 1)
                    choices = re.split(r"\n[BCD]\) ", options)
                    encoded = json.dumps(choices, ensure_ascii=False, separators=(",", ":")).encode()
                    check(sha(question.encode()) == item["question_sha256"],
                          f"question hash {key}")
                    check(len(choices) == 4 and sha(encoded) == item["evalscope_options_sha256"],
                          f"ordered option hash {key}")
                    score = log["sample_score"]["score"]
                    content = log["messages"][-1]["content"]
                    response = content if isinstance(content, str) else content[-1]["text"]
                    pred = score["extracted_prediction"]
                    check(response == score["prediction"] and pred == extract(response),
                          f"response extraction {key}")
                    check(log["sample_score"]["sample_metadata"]["error_type"] == item["error_type"],
                          f"error annotation {key}")
                    target = set(log["target"])
                    mask = {c for c, bit in zip(LETTERS, item["evalscope_mask"]) if bit == "1"}
                    if target != mask:
                        differences.add(key)
                        check(key in VERSION_DIFFERENCES and target == set(LETTERS),
                              f"version target {key}")
                    native = int(pred in target)
                    check(native == score["value"]["acc"] == int(pred in mask), f"native grade {key}")
                    old = int(pred == LETTERS[int(item["published_index"])])
                    published_mask = {c for c, bit in zip(LETTERS, item["lighteval_mask"]) if bit == "1"}
                    check(old == int(pred in published_mask), f"published grade {key}")
                    grades[key] = ("" if item["policy_group"] == "rewrite" else old,
                                   native, int(pred not in set(LETTERS)))
    check(grades.keys() == items.keys() and differences == VERSION_DIFFERENCES,
          f"{path.name} coverage and version differences")
    return grades


def rebuild(root, items):
    grades = {model: replay_archive(root / name, digest, items)
              for model, (name, digest) in ARCHIVES.items()}
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    for key, item in items.items():
        writer.writerow([item["uid"], *(bit for model in ARCHIVES for bit in grades[model][key])])
    return stream.getvalue().encode("utf-8")


def compare(pairs):
    n = len(pairs)
    gain = sum(old < new for old, new in pairs)
    loss = sum(old > new for old, new in pairs)
    return dict(n=n, published=sum(old for old, _ in pairs), revised=sum(new for _, new in pairs),
                gain=gain, loss=loss, net=gain-loss, delta_pp=round(100*(gain-loss)/n, 6))


def summarize(items, grades):
    report = {}
    for model in ARCHIVES:
        rows = [(item, *grades[item["uid"]][model]) for item in items.values()]
        fixed = [(item, old, new) for item, old, new, _ in rows if old is not None]
        single = "single_replacement"
        native = sum(new for _, _, new, _ in rows)

        def rollback(subset):
            changes = compare([(old if item["policy_group"] == single else new, new)
                               for item, old, new, _ in subset])
            changes["restored"] = changes.pop("published")
            changes["native"] = changes.pop("revised")
            changes["single_replacements"] = sum(item["policy_group"] == single
                                                  for item, *_ in subset)
            return changes

        report[model] = dict(
            n=len(rows), native_correct=native, native_accuracy_pct=round(100*native/len(rows), 6),
            invalid=sum(invalid for _, _, _, invalid in rows),
            fixed=compare([(old, new) for _, old, new in fixed]),
            single_only_fixed=compare([(old, new if item["policy_group"] == single else old)
                                       for item, old, new in fixed]),
            single_items=compare([(old, new) for item, old, new in fixed
                                  if item["policy_group"] == single]),
            multiple_items=compare([(old, new) for item, old, new in fixed
                                    if item["policy_group"] == "multiple"]),
            restore_only_single_5700=rollback(rows),
            first_six_single_only=rollback([r for r in rows if int(r[0]["redux_idx"]) < 6]),
            remaining_single_only=rollback([r for r in rows if int(r[0]["redux_idx"]) >= 6]),
            omit_virology_college_chemistry=compare([(old, new) for item, old, new in fixed
                if item["subject"] not in {"virology", "college_chemistry"}]),
        )
    return report


def verify_full_evalscope(study_dir=STUDY):
    """Recompute the reported comparisons from the pinned offline CSVs."""
    study_dir = Path(study_dir)
    items = alignment(study_dir)
    return summarize(items, read_ledger(csv_bytes(study_dir / LEDGER), items))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", type=Path, metavar="PRIVATE_ROOT",
                        help="verify both source ZIPs and rebuild the grade ledger")
    parser.add_argument("--out", type=Path, help="write regenerated CSV to a new file")
    args = parser.parse_args()
    if args.out and not args.rebuild:
        parser.error("--out requires --rebuild")
    if args.rebuild:
        items = alignment(STUDY)
        data = rebuild(args.rebuild, items)
        report = summarize(items, read_ledger(data, items))
        if args.out:
            with args.out.open("xb") as out:
                out.write(data)
        else:
            check(data == csv_bytes(STUDY / LEDGER), "generated grades vs released ledger")
    else:
        report = verify_full_evalscope()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
