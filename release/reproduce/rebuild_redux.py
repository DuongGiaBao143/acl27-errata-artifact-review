"""Rebuild Redux linkage and three grading policies from pinned public bytes.

This is a deterministic source-policy reconstruction, not a native harness run.
No prediction files, private derived tables, masks, or model packages are inputs.
See REDUX.md for the source pins, normalization and native verification boundary.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata
import urllib.request

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.ipc as ipc
import pyarrow.parquet as pq
from rapidfuzz import fuzz, process

HERE = Path(__file__).resolve().parent
LETTERS = "ABCD"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def text_sha(value):
    return sha(value.encode("utf-8"))


def json_sha(value):
    return text_sha(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def norm(value, lower=False):
    """Sensitivity normalization is case-sensitive; linkage also lowercases."""
    value = unicodedata.normalize("NFKC", str(value))
    if lower:
        value = value.lower()
    return re.sub(r"\s+", " ", value).strip()


def input_parts(record, lower=False):
    return tuple(norm(x, lower) for x in [record["question"], *record["choices"]])


def linkage_key(record):
    # Preserve the historical joining rule (including its separators).
    q, *choices = input_parts(record, lower=True)
    return q + " || " + " | ".join(choices)


def identity(record):
    """Complete exact identity, with ordered options; subject is joined outside."""
    return (record["question"], tuple(record["choices"]),
            int(record["answer"]), record["error_type"])


def mask(indices):
    require(bool(indices) and all(i in range(4) for i in indices), "Invalid target indices")
    return "".join(str(int(i in indices)) for i in range(4))


def scope_policy(record):
    """Reproduce fb61a8dd record_to_sample on its string-typed loader records.

    In particular, empty parsed multi-target lists fall back to all four.
    This replay does not import EvalScope or invoke its extraction/metric code.
    """
    choices = list(record["choices"])
    original = list(choices)
    targets = [int(record["answer"])]
    correct = record["correct_answer"]
    require(correct is None or isinstance(correct, str), "Apply loader string cast first")
    kind = record["error_type"]
    fallback = False
    if kind == "no_correct_answer" and correct:
        choices[targets[0]] = correct
    elif kind == "wrong_groundtruth" and correct:
        try:
            targets = [int(correct)]
        except ValueError:
            targets = [ord(correct) - ord("A")]
    elif kind == "multiple_correct_answers" and correct:
        correct = correct.strip("()")
        correct = correct.replace(" and ", ",").replace(" or ", ",")
        try:
            targets = list(map(int, correct.replace(",", " ").split()))
        except ValueError:
            try:
                targets = [ord(c) - ord("A") for c in correct.split(",")]
            except TypeError:
                targets = [choices.index(c) for c in correct.split(",") if c in choices]
    if not targets:
        targets = list(range(4))
        fallback = True
    return mask(targets), choices, choices != original, fallback


def atomic_write(path, payload):
    """Keep a valid prior file if a download/rebuild is interrupted."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix="." + path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def verified_file(entry, destination, local=None, offline=False):
    """Only accept byte-identical inputs; an existing corrupt cache is an error."""
    for path in (local, destination):
        if path is not None and path.is_file():
            require(sha(path.read_bytes()) == entry["sha256"], f"SHA256 mismatch: {path}")
            return path
    require(not offline, f"Missing pinned public file in offline mode: {destination}")
    request = urllib.request.Request(entry["url"], headers={"User-Agent": "errata-public-rebuild/1"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
    require(sha(payload) == entry["sha256"], f"Downloaded SHA256 mismatch: {entry['url']}")
    atomic_write(destination, payload)
    return destination


def materialize(sources, cache_dir, raw_dir=None, offline=False):
    jobs = []
    for dataset in sources["datasets"]:
        for entry in dataset["files"]:
            url = (f"https://huggingface.co/datasets/{dataset['repo']}/resolve/"
                   f"{dataset['revision']}/{entry['path']}")
            dest = cache_dir / "datasets" / dataset["subdir"] / entry["path"]
            local = raw_dir / dataset["subdir"] / entry["path"] if raw_dir else None
            jobs.append((dataset["name"], entry["path"], {**entry, "url": url}, dest, local))
    for entry in sources["harness_sources"]:
        dest = cache_dir / "harness" / entry["name"] / entry["path"]
        jobs.append(("source_" + entry["name"], entry["path"], entry, dest, None))

    def one(job):
        name, relative, entry, dest, local = job
        return name, relative, verified_file(entry, dest, local, offline)

    files = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, relative, path in pool.map(one, jobs):
            files[name][relative] = path
    return files


def arrow_records(path, cast_correction=False):
    with pa.memory_map(str(path), "r") as stream:
        try:
            table = ipc.open_stream(stream).read_all()
        except pa.ArrowInvalid:
            stream.seek(0)
            table = ipc.open_file(stream).read_all()
    if cast_correction:
        # The pinned public README declares correct_answer:string in every
        # subject. Cast Arrow double/int columns before replay, as the loader
        # does. Arrow renders 0.0 as "0", not Python's "0.0"; null stays null.
        ix = table.schema.get_field_index("correct_answer")
        table = table.set_column(ix, "correct_answer", pc.cast(table.column(ix), pa.string()))
    return table.to_pylist()


def read_inputs(files):
    canonical = []
    for _, path in sorted(files["canonical"].items()):
        canonical.extend(pq.read_table(path).to_pylist())
    positions = Counter()
    for row in canonical:
        subject = row["subject"]
        row["canonical_idx"] = positions[subject]
        row["uid"] = f"{subject}/{positions[subject]}"
        positions[subject] += 1
    datasets = {}
    for name in ("redux", "fxmarty"):
        subjects = defaultdict(list)
        for relative, path in sorted(files[name].items()):
            if not relative.endswith(".arrow"):
                continue
            subject = relative.split("/")[0]
            subjects[subject].extend(arrow_records(path, cast_correction=True))
        datasets[name] = dict(subjects)
    # The uniform loader type is public metadata, not a mask-derived repair.
    card = files["redux"]["README.md"].read_text(encoding="utf-8")
    require(len(re.findall(r"name: correct_answer\s+dtype: string", card)) == 57,
            "Pinned Redux loader schema no longer declares 57 string corrections")
    return canonical, datasets["redux"], datasets["fxmarty"]


def link_records(canonical, redux):
    """Rebuild historical canonical UIDs, retaining duplicate multiplicities.

    Global pass order matters: consume exact normalized identities first,
    then unique questions, then fuzzy/unique ordered-options fallbacks.
    Every fallback is exposed in the output rather than hidden by a hash join.
    """
    by_subject = defaultdict(list)
    keymap, qmap = defaultdict(list), defaultdict(list)
    for row in canonical:
        by_subject[row["subject"]].append(row)
        keymap[(row["subject"], linkage_key(row))].append(row)
        qmap[(row["subject"], norm(row["question"], True))].append(row)
    linked = []
    used = set()
    for subject, records in sorted(redux.items()):
        for index, record in enumerate(records):
            candidates = keymap[(subject, linkage_key(record))]
            fresh = [c for c in candidates if c["uid"] not in used]
            chosen = fresh[0] if fresh else candidates[0] if candidates else None
            if chosen:
                used.add(chosen["uid"])
            linked.append(dict(subject=subject, redux_idx=index, record=record,
                               canonical=chosen, linkage_method="normalized_input" if chosen else "",
                               linkage_score=""))
    for item in linked:
        if item["canonical"] is None:
            candidates = qmap[(item["subject"], norm(item["record"]["question"], True))]
            if len(candidates) == 1:
                item.update(canonical=candidates[0], linkage_method="unique_question")
    for item in linked:
        if item["canonical"] is not None:
            continue
        record = item["record"]
        candidates = by_subject[item["subject"]]
        match = process.extractOne(linkage_key(record), [linkage_key(c) for c in candidates], scorer=fuzz.ratio)
        choice_matches = [c for c in candidates if input_parts(c, True)[1:] == input_parts(record, True)[1:]]
        if match and match[1] >= 85:
            item.update(canonical=candidates[match[2]], linkage_method="fuzzy_input",
                        linkage_score=format(match[1], ".12g"))
        elif len(choice_matches) == 1:
            item.update(canonical=choice_matches[0], linkage_method="unique_ordered_options")
        require(item["canonical"] is not None, f"Unresolved linkage: {item['subject']}/{item['redux_idx']}")
    require(len({x["canonical"]["uid"] for x in linked}) == len(linked), "Canonical linkage is not one-to-one")
    return linked


def reconstruct(canonical, redux, fxmarty):
    require(len(canonical) == 14042, "Expected 14,042 canonical MMLU test rows")
    require(len(redux) == len(fxmarty) == 57 and set(redux) == set(fxmarty), "Subject roster differs")
    require(all(len(v) == 100 for v in redux.values()), "Expected 100 Redux rows per subject")
    linked = link_records(canonical, redux)
    # A complete identity queue retains each occurrence, including duplicates.
    # The fxmarty row index exposes its actual ordering instead of assuming it.
    fx = defaultdict(deque)
    for subject, records in sorted(fxmarty.items()):
        for index, record in enumerate(records):
            fx[(subject, identity(record))].append((index, record))
    rows = []
    for item in linked:
        subject, record, can = item["subject"], item["record"], item["canonical"]
        uid = can["uid"]
        published = int(record["answer"])
        require(published == int(can["answer"]), f"Published key differs: {uid}")
        old_mask = mask([published])
        es_mask, es_choices, rewrite, fallback = scope_policy(record)
        ok = record["error_type"] == "ok"
        group = ("ok" if ok else "rewrite" if rewrite else "multiple" if es_mask.count("1") > 1
                 else "single_replacement" if es_mask != old_mask else "published_flagged")
        queue = fx[(subject, identity(record))]
        native = queue.popleft() if queue else None
        require(bool(native) == ok, f"fxmarty inclusion is not the Redux ok multiset: {uid}")
        fx_idx, fx_record = native if native else ("", None)
        lm_mask = mask([int(fx_record["answer"])]) if native else ""
        original, corrected = input_parts(can), input_parts(record)
        rows.append(dict(
            uid=uid, subject=subject, redux_idx=item["redux_idx"], canonical_idx=can["canonical_idx"],
            published_index=published, error_type=record["error_type"], policy_group=group,
            question_sha256=text_sha(record["question"]), ordered_options_sha256=json_sha(record["choices"]),
            canonical_question_sha256=text_sha(can["question"]), canonical_ordered_options_sha256=json_sha(can["choices"]),
            normalized_question_sha256=text_sha(norm(can["question"])),
            normalized_redux_question_sha256=text_sha(norm(record["question"])),
            canonical_normalized_input_sha256=json_sha(list(original)), redux_normalized_input_sha256=json_sha(list(corrected)),
            normalized_input_mismatch=int(original != corrected), question_mismatch=int(original[0] != corrected[0]),
            ordered_options_mismatch=int(original[1:] != corrected[1:]),
            linkage_method=item["linkage_method"], linkage_score=item["linkage_score"],
            correction_sha256=json_sha(record["correct_answer"]),
            lighteval_included=1, lighteval_mask=old_mask, evalscope_included=1, evalscope_mask=es_mask,
            evalscope_options_sha256=json_sha(es_choices), rewritten_options=int(rewrite), empty_target_fallback=int(fallback),
            lm_eval_included=int(bool(native)), lm_eval_mask=lm_mask, fxmarty_idx=fx_idx,
            fxmarty_question_sha256=text_sha(fx_record["question"]) if native else "",
            fxmarty_ordered_options_sha256=json_sha(fx_record["choices"]) if native else "",
        ))
    require(not any(fx.values()), "Unconsumed fxmarty identities")
    return rows


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def compare_native(rows, path):
    with path.open(encoding="utf-8", newline="") as stream:
        native = list(csv.DictReader(stream))
    require(len(native) == len(rows) * 3, "Native mask roster size differs")
    observed = {(r["harness"], r["uid"]): r for r in native}
    require(len(observed) == len(native), "Duplicate native mask identity")
    for row in rows:
        for harness in ("lighteval", "evalscope", "lm_eval"):
            other = observed.get((harness, row["uid"]))
            require(other is not None, f"Missing native row: {harness}/{row['uid']}")
            fields = ["subject", "redux_idx", "question_sha256", "ordered_options_sha256", "published_index", "error_type"]
            for field in fields:
                require(str(row[field]) == other[field], f"Native {field} mismatch: {harness}/{row['uid']}")
            for column, value in [("included", row[harness + "_included"]), ("actual_mask", row[harness + "_mask"]),
                                  ("rewritten_options", row["rewritten_options"] if harness == "evalscope" else 0),
                                  ("native_options_sha256", row["evalscope_options_sha256"] if harness == "evalscope" else row["ordered_options_sha256"])]:
                require(str(value) == other[column], f"Native {column} mismatch: {harness}/{row['uid']}")
    return len(native)


def summarize(rows):
    groups = Counter(r["policy_group"] for r in rows)
    mismatches = [{k: r[k] for k in ("uid", "redux_idx", "policy_group", "question_mismatch", "ordered_options_mismatch", "linkage_method")}
                  for r in rows if r["normalized_input_mismatch"]]
    return dict(items=len(rows), groups=dict(groups), normalized_input_mismatches=mismatches,
                linkage_methods=dict(Counter(r["linkage_method"] for r in rows)),
                included={h: sum(r[h + "_included"] for r in rows) for h in ("lighteval", "evalscope", "lm_eval")},
                rewritten_options=sum(r["rewritten_options"] for r in rows),
                empty_target_fallback=[r["uid"] for r in rows if r["empty_target_fallback"]],
                native_execution=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=HERE / "redux_sources.json")
    parser.add_argument("--cache-dir", type=Path, required=True, help="Writable cache outside the public release")
    parser.add_argument("--raw-dir", type=Path, help="Optional original raw snapshot cache (read-only, hashes required)")
    parser.add_argument("--offline", action="store_true", help="Fail rather than access the network")
    parser.add_argument("--out", type=Path, required=True, help="Text-free rebuilt CSV")
    parser.add_argument("--check-study", type=Path, help="Compare native masks and, when present, released alignment")
    parser.add_argument("--report", type=Path, help="Optional text-free JSON report including verified input hashes")
    args = parser.parse_args()
    source_bytes = args.sources.read_bytes()
    sources = json.loads(source_bytes)
    files = materialize(sources, args.cache_dir, args.raw_dir, args.offline)
    protected = {args.sources.resolve(), *(p.resolve() for group in files.values() for p in group.values())}
    if args.check_study:
        protected.add((args.check_study / "native_acceptance_masks.csv").resolve())
    for output in (args.out, args.report):
        if output is not None:
            require(output.resolve() not in protected, f"Output would replace a source/reference: {output}")
    if args.report:
        require(args.report.resolve() != args.out.resolve(), "CSV and JSON report paths must differ")
        if args.check_study:
            require(args.report.resolve() != (args.check_study / "redux_alignment.csv").resolve(),
                    "JSON report would replace released alignment")
    rows = reconstruct(*read_inputs(files))
    payload = csv_bytes(rows)
    report = summarize(rows)
    report.update(sources_sha256=sha(source_bytes), alignment_sha256=sha(payload),
                  verified_input_files=sum(len(v) for v in files.values()))
    if args.check_study:
        report["native_rows_matched"] = compare_native(rows, args.check_study / "native_acceptance_masks.csv")
        previous = args.check_study / "redux_alignment.csv"
        if previous.is_file():
            require(previous.read_bytes() == payload, "Released alignment CSV differs from public reconstruction")
            report["released_alignment_byte_identical"] = True
    # All source/reference comparisons finish before either atomic replacement.
    atomic_write(args.out, payload)
    if args.report:
        report["verified_sources"] = sources
        atomic_write(args.report, (json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({k: v for k, v in report.items() if k != "verified_sources"}, indent=2))


if __name__ == "__main__":
    main()
