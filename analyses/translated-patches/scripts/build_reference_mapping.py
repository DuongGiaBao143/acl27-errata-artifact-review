"""Locate the handoff correction records in the original English and translated test files."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS, RESULTS_DIR, build_tables, read_csv, write_csv


SHARD = "test-00000-of-00001.parquet"
ENGLISH = f"data/raw/cais__mmlu/all/{SHARD}"
WORLD = "high_school_world_history/213"
LETTERS = "ABCD"


class Snapshot:
    def __init__(self, artifact):
        self.artifact = artifact
        self.hashes = {}
        for line in (artifact.parent / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
            digest, name = line.split(None, 1)
            self.hashes[name.strip()] = digest

    def file(self, name):
        path = self.artifact / name
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != self.hashes[f"artifact/{name}"]:
            raise ValueError(f"Snapshot checksum mismatch for {name}")
        return path


def global_file(language):
    return f"data/raw/CohereForAI__Global-MMLU/{language}/{SHARD}"


def signature(row):
    return (row["question"], *(row["option_" + letter] for letter in "abcd"))


def cache_text(item):
    return item[0] + "\n" + " | ".join(item[1:])


def vectors(snapshot, tag):
    # The original text index is an object array. Verify the archived bytes before opening it.
    name = f"data/emb_cache/{tag}_bge-m3.npz"
    with np.load(snapshot.file(name), allow_pickle=True) as cache:
        return dict(zip(cache["texts"], cache["E"], strict=True))


def manual_review(uid, lang, reviews):
    # These reviews apply to the hash-checked snapshot. Each reviewed both the stem and A-D.
    if uid == WORLD:
        local_id = 214 if lang == "zh" else 213
        return f"high_school_world_history/{local_id}", "Kerdir inscription and Sassanid Buddhism prompt; all four explanations align in order."
    math_notes = {
        "high_school_mathematics/43": "Factorization expression and all four factors match in order.",
        "high_school_mathematics/181": "Parametric-curve fragment and all four pi-valued choices match in order.",
        "high_school_mathematics/249": "Excluded interval, two coefficients and all four interval choices match in order.",
    }
    if uid in math_notes:
        return uid, math_notes[uid]
    if (uid, lang) in reviews:
        return uid, reviews[uid, lang]
    return None


def build_language(snapshot, lang, config, canonical, scope, fixes, english_vectors, reviews):
    global_path = global_file(lang)
    mm_path = f"data/raw/openai__MMMLU/test/mmlu_{config}.csv"
    global_rows = pq.read_table(snapshot.file(global_path)).to_pylist()
    mm_rows = read_csv(snapshot.file(mm_path))
    by_id = {}
    by_subject = defaultdict(list)
    for index, row in enumerate(global_rows):
        uid = row["sample_id"].replace("/test/", "/")
        if uid in by_id:
            raise ValueError(f"Duplicate Global-MMLU ID: {uid}")
        by_id[uid] = (index, row)
        by_subject[row["subject"]].append(uid)

    positions = {}
    controls = defaultdict(Counter)
    for index, (source, mm) in enumerate(zip(canonical, mm_rows, strict=True)):
        uid = source["uid"]
        _, g = by_id[uid]
        if (mm["Subject"] != source["subject"] or g["subject"] != source["subject"]
                or signature(g) != (mm["Question"], *(mm[c] for c in LETTERS))
                or g["answer"] != mm["Answer"]):
            raise ValueError(f"Translated files disagree at {uid}, {lang}")
        positions[uid] = index
        if uid not in scope:
            counts = controls[source["subject"]]
            counts["all"] += 1
            counts["agree"] += mm["Answer"] == LETTERS[source["answer"]]
    if len(by_id) != len(positions):
        raise ValueError(f"Subject roster mismatch for {lang}")

    target_vectors = vectors(snapshot, f"CohereForAI__Global-MMLU_{lang}")
    rows = []
    for subject, ids in by_subject.items():
        target_texts = [cache_text(signature(by_id[uid][1])) for uid in ids]
        candidates = np.asarray([target_vectors[t] for t in target_texts], dtype="float32")
        for uid in ids:
            if uid not in scope:
                continue
            src_index = positions[uid]
            source = canonical[src_index]
            fix = fixes[uid]
            manual = manual_review(uid, lang, reviews)
            key = fix["key"] if fix["fix"] == "relabel" else None
            gold_letter = LETTERS[key] if key is not None else ""
            target_letter = ""
            reason = ""
            evidence = ""
            method = ""
            if manual:
                target_uid, evidence = manual
                method = "stem_and_four_options_review"
                target_letter = gold_letter
            else:
                target_uid = uid
                query = cache_text((source["question"], *source["choices"]))
                vector = english_vectors.get(query)
                if vector is None:
                    reason = "No cached English content vector."
                else:
                    scores = candidates @ vector.astype("float32")
                    best, runner = np.argsort(scores)[-2:][::-1]
                    if ids[best] != uid:
                        reason = "Content retrieval and the documented or positional ID disagree."
                    elif scores[best] < 0.50 or scores[best] - scores[runner] < 0.015:
                        reason = "Content retrieval gives weak or ambiguous support for this ID."
                ctrl = controls[subject]
                if ctrl["agree"] / ctrl["all"] < 0.99:
                    reason = "Subject key agreement on non-inventory rows is below 99%."
                if not reason:
                    method = "id_position_and_content"
                    margin = scores[best] - scores[runner]
                    evidence = (f"ID and position agree; subject top cosine {scores[best]:.3f}, "
                                f"lead {margin:.3f}; control keys {ctrl['agree']}/{ctrl['all']}; "
                                "both translated files match verbatim.")
                    if key is not None:
                        option = source["choices"][key]
                        translated = signature(by_id[uid][1])[1:]
                        exact = [i for i, value in enumerate(translated) if value == option]
                        if exact == [key]:
                            target_letter = gold_letter
                        else:
                            opts = np.asarray([target_vectors[v] for v in translated], dtype="float32")
                            scores = opts @ english_vectors[option].astype("float32")
                            best, runner = np.argsort(scores)[-2:][::-1]
                            if best == key and scores[best] >= 0.50 and scores[best] - scores[runner] >= 0.025:
                                target_letter = gold_letter
            global_index, global_row = by_id[target_uid]
            mm_index = positions[target_uid]
            targets = [
                ("CohereForAI/Global-MMLU", lang, global_path, global_index, global_row["sample_id"]),
                ("openai/MMMLU", config, mm_path, mm_index, target_uid),
            ]
            for dataset, cfg, file, row_index, target_id in targets:
                rows.append(dict(source_id=uid, english_file=ENGLISH, english_row_0based=src_index,
                                 dataset=dataset, config=cfg, translation_file=file,
                                 translated_id="" if reason else target_id,
                                 translation_row_0based="" if reason else row_index,
                                 fix=fix["fix"], in_primary_scope=scope[uid]["in_primary_scope"],
                                 english_corrected_option=gold_letter, translated_corrected_option=target_letter,
                                 mapping_status="unresolve" if reason else "resolved",
                                 option_status=("not_applicable" if key is None else
                                                "resolved" if target_letter else "unresolve"),
                                 verification_method=method, evidence=evidence,
                                 reason=reason or ("Corrected option alignment is ambiguous."
                                                   if key is not None and not target_letter else "")))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()
    snap = Snapshot(args.artifact_dir)
    for file in ["key_audit.csv", "adjudication.csv", "errata_records.jsonl"]:
        snap.file(f"results/{file}")
    _, records = build_tables(args.artifact_dir / "results")
    scope = {r["source_id"]: r for r in records}
    with (args.artifact_dir / "results/errata_records.jsonl").open(encoding="utf-8") as stream:
        fixes = {r["source_id"]: r for r in map(json.loads, stream)}
    canonical = pq.read_table(snap.file("data/items/canonical.parquet")).to_pylist()
    english = pq.read_table(snap.file(ENGLISH)).to_pylist()
    documented = {r["sample_id"].replace("/test/", "/"): signature(r)
                  for r in pq.read_table(snap.file(global_file("en"))).to_pylist()}
    for source, raw in zip(canonical, english, strict=True):
        item = (source["question"], *source["choices"])
        if (item != (raw["question"], *raw["choices"]) or item != documented[source["uid"]]
                or raw["subject"] != source["subject"]):
            raise ValueError(f"English row identity mismatch at {source['uid']}")
    english_vectors = vectors(snap, "src_redux")
    reviews = {}
    for review in read_csv(RESULTS_DIR / "reference_reviews.csv"):
        for lang in review["languages"].split():
            reviews[review["source_id"], lang] = review["review_note"]
    rows = []
    for lang, config in [("zh", "ZH-CN"), ("ko", "KO-KR")]:
        rows.extend(build_language(snap, lang, config, canonical, scope, fixes, english_vectors, reviews))
    rows.sort(key=lambda r: (r["english_row_0based"], r["dataset"], r["config"]))
    if len(scope) != 373 or len({(r["source_id"], r["dataset"], r["config"]) for r in rows}) != 1492:
        raise ValueError("Incomplete or duplicated source coverage.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "reference_mapping.csv", rows)
    print(Counter((r["mapping_status"], r["option_status"]) for r in rows))


if __name__ == "__main__":
    main()
