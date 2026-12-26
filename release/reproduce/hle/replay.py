"""Replay HLE filtering and key changes from pinned datasets and the ZenMux ZIP."""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_hle import FIELDS, VERDICT_FIELDS  # noqa: E402

BASE = ("cais/hle", "5a81a4c7271a2a2a312b9a690f0c2fde837e4c29")
AUDIT = ("skylenage-ai/HLE-Verified", "0bc83643672d4f68a5f89998617a639d85e7318b")
ZENMUX = "3caf28239dc9bbfdad3ead29bc21672ec3904752"
GOLD_IDS_SHA256 = "6e4ec672816329c28682b5743f4dc319d9da069cc006eea069aea7bbb70a6133"
MEMBERSHIP_FIELDS = ("id", "gold", "is_image", "revised_text_mcq")
MEMBERSHIP_EXPECTED = {
    "gold": (668, GOLD_IDS_SHA256),
    "gold_text": (575, "dd94f4b22706b5496699582ed3bd4b735791dbba87e0df4cc6df374a0f5597d0"),
    "gold_image": (93, "ab90367b5a1c2e267c01ea388d09e6982b2ee92fd69f662d884717a7c03f5def"),
    "revised_text_mcq": (89, "79deb70aa7d519241575327e75c081ae4cfd6744bad7511f277739a8c1d96864"),
}
PARQUET_SHA256 = {
    "test-00000-of-00001.parquet": "6d0ee0602e8aea6b159509577e884f48ecac7b8e3f6822a35f51335a446c726a",
    "Gold_subset.part01.parquet": "0f9347730c0b9a7b690931bfe38f748d2b142be8b4b3318e16d23844b18af98b",
    "Gold_subset.part02.parquet": "9661a90148056d7d39e0fef058159e72532119aa8ee30a26f06dfa27b61d015f",
    "Gold_subset.part03.parquet": "ace18833057f09e9071be632239b255a1cd23a3a602dddd524b88e573bf427aa",
    "Gold_subset.part04.parquet": "f09e14efe051a8a5af54e5f14f0bb2231ddb4b68cbba8886afb2f0a2995e3737",
    "Gold_subset.part05.parquet": "23211a403e2c013b01dd8634ffa982b9f6dfcb6a4c126a3223c2a18913030ee2",
    "Revision_subset.part01.parquet": "2a0765c0cc3f5b93a42083ea18ab4f8f23fbd59196e01114ed1c4a6b1a756485",
    "Revision_subset.part02.parquet": "a7cf12a8eb817aa5ac16a52069f3f8685857d309acd5fb8944401414ce7eed70",
    "Revision_subset.part03.parquet": "ed1016a6f67aba3dfbadd9cc42f22c049bb7e3ab7d1dad1dfd33b2556fa0d6f8",
    "Revision_subset.part04.parquet": "e33e244b55c8b7da7a9e2b6c1e4cf0195b645fc633d25c76a0a19e0990996ea8",
    "Revision_subset.part05.parquet": "acfd27b451d93fb6359c9e915efb3928ed24a28ddc8159e13f523e96de6d2d1d",
    "Uncertain_subset.part01.parquet": "fa0e633a35428a277acd8d5f498b68769fa5bb19fcaf51440bdc8fb951394fb3",
    "Uncertain_subset.part02.parquet": "9841a3d24b20223791c3bfbcc0cd048d502f70eee053991c0e496a1c70f9adde",
    "Uncertain_subset.part03.parquet": "dba01ea0638636e90fea3ec22541a80ba7366a85d9249b775d731aac579858a1",
    "Uncertain_subset.part04.parquet": "5c7fb2fbf8b8a64ec50dc7495303559417d12c31096ac2c0247b000c82fa5299",
    "Uncertain_subset.part05.parquet": "fd29c164426dfc8bb99e5a6774b2cf2a029bf99ef571c09235c6c215359294c5",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def eligible_replacement(base_row, row, metadata):
    image, reference, kind, question = base_row
    original, revised = str(reference).strip(), str(row["answer"]).strip()
    return (row["Verified_Classes"] == "Revision subset" and not image
            and kind == "multipleChoice" and row["question"] == question
            and ("original_question" not in metadata or metadata["original_question"] == question)
            and "original_answer" in metadata
            and str(metadata["original_answer"]).strip() == original
            and original != revised and re.fullmatch(r"[A-Z]", original) is not None
            and re.fullmatch(r"[A-Z]", revised) is not None)


def read_dataset(dataset, filenames, columns, cache_dir=None):
    from pyarrow.parquet import ParquetFile

    repo, revision = dataset
    if cache_dir is None:
        from huggingface_hub import snapshot_download

        snapshot = Path(snapshot_download(repo, repo_type="dataset", revision=revision,
                                         allow_patterns="data/*.parquet"))
    else:
        # Direct cache reading needs neither huggingface_hub nor a network connection.
        snapshot = Path(cache_dir) / ("datasets--" + repo.replace("/", "--")) / "snapshots" / revision
    paths = sorted((snapshot / "data").glob("*.parquet"))
    require({path.name for path in paths} == filenames, "Unexpected dataset files")
    seen = set()
    for path in paths:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == PARQUET_SHA256[path.name], "Dataset hash mismatch")
        for batch in ParquetFile(path).iter_batches(columns=columns, batch_size=64):
            for row in batch.to_pylist():
                uid = row["id"]
                require(uid and uid not in seen, "Invalid or duplicate dataset ID")
                seen.add(uid)
                yield row


def aligned_membership(cache_dir=None):
    base_files = {"test-00000-of-00001.parquet"}
    base = {row["id"]: (bool(row["image"]), row["answer"], row["answer_type"], row["question"])
            for row in read_dataset(BASE, base_files,
                                    ["id", "image", "answer", "answer_type", "question"], cache_dir)}
    classes = {}
    revised_keys = {}
    for row in read_dataset(AUDIT, PARQUET_SHA256.keys() - base_files,
                            ["id", "Verified_Classes", "json", "answer", "question"], cache_dir):
        uid = row["id"]
        metadata = json.loads(row["json"], object_pairs_hook=unique)
        require(uid == metadata["id"] and uid in base and uid not in classes, "Audit row ID mismatch")
        classes[uid] = row["Verified_Classes"]
        if eligible_replacement(base[uid], row, metadata):
            revised_keys[uid] = (str(base[uid][1]).strip(), str(row["answer"]).strip())
    require(len(base) == 2500 and base.keys() == classes.keys(), "Unexpected dataset alignment")
    require(Counter(classes.values()) == {"Gold subset": 668, "Revision subset": 1143,
                                          "Uncertain subset": 689}, "Unexpected audit partition")
    gold = {uid for uid, label in classes.items() if label == "Gold subset"}
    digest = hashlib.sha256("\n".join(sorted(gold)).encode()).hexdigest()
    require(digest == GOLD_IDS_SHA256, "Gold ID hash mismatch")
    require(not gold.intersection(revised_keys), "Gold and revised IDs overlap")
    membership = [dict(id=uid, gold=int(uid in gold), is_image=int(base[uid][0]),
                       revised_text_mcq=int(uid in revised_keys))
                  for uid in sorted(gold | revised_keys.keys())]
    summary = membership_summary(membership)
    require(all((summary[name]["n"], summary[name]["ids_sha256"]) == expected
                for name, expected in MEMBERSHIP_EXPECTED.items()), "Membership ID hash mismatch")
    text = {uid: row[1] for uid, row in base.items() if not row[0]}
    gold &= text.keys()
    require((len(text), len(gold)) == (2158, 575), "Unexpected text panel size")
    require(len(revised_keys) == 89, "Unexpected matched key replacement count")
    return text, gold, revised_keys, membership


def aligned_text(cache_dir=None):
    # Keep the three-value interface used by the grader replay.
    return aligned_membership(cache_dir)[:3]


def membership_summary(rows):
    """Sorted ID digests use UTF-8, LF separators and no terminal LF."""
    groups = {
        "gold": [r["id"] for r in rows if r["gold"]],
        "gold_text": [r["id"] for r in rows if r["gold"] and not r["is_image"]],
        "gold_image": [r["id"] for r in rows if r["gold"] and r["is_image"]],
        "revised_text_mcq": [r["id"] for r in rows if r["revised_text_mcq"]],
    }
    return {name: dict(n=len(ids), ids_sha256=hashlib.sha256(
        "\n".join(sorted(ids)).encode("utf-8")).hexdigest()) for name, ids in groups.items()}


def write_membership(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=MEMBERSHIP_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["id"]))


def key_replay(predictions, revised_keys, system):
    """Only release the ID rank and the relationship of the saved token to each key."""
    for slot, uid in enumerate(sorted(revised_keys)):
        original, revised = revised_keys[uid]
        judge = predictions[uid]["judge_response"]
        require(judge["correct"] in ("yes", "no") and original != revised,
                "Invalid verdict or replacement")
        saved_answer = judge.get("model_answer")
        match = re.match(r"\W*([A-Z])\b", str(saved_answer or "").strip())
        category = "unparsed" if not match else {
            original: "original", revised: "revised"
        }.get(match.group(1), "other")
        yield dict(system=system, slot=str(slot), saved_yes=str(int(judge["correct"] == "yes")),
                   token=category)


def tally(archive, text, gold, revised_keys, verdict_rows=None):
    members = archive.namelist()
    root = f"zenmux-benchmark-{ZENMUX}/"
    require(all(name.startswith(root) for name in members), "Unexpected ZenMux ZIP revision")

    def read(name):
        matches = [member for member in members if PurePosixPath(member).name == name]
        require(len(matches) == 1, "Missing or duplicate ZenMux file")
        return json.loads(archive.read(matches[0]), object_pairs_hook=unique)

    stamp = "20250922_122904.json"
    metadata = read(f"judge_statistics_{stamp}")["model_statistics"]
    excluded = set(read(f"metrics_statistics_{stamp}")["failure_lists"]["excluded_models"])
    metrics = {r["model_identifier"]: r for r in read(f"metrics_summary_{stamp}")["model_results"]}
    require(len(metadata) == 60 and metadata.keys() == metrics.keys()
            and excluded == {k for k, row in metrics.items() if row["excluded_from_metrics"]},
            "Unexpected ZenMux metadata or exclusions")
    require(len({row["judged_file"] for row in metadata.values()}) == 60,
            "Duplicate judged prediction file")

    rows = []
    for system, meta in sorted(metadata.items()):
        predictions = read(meta["judged_file"])["judged_predictions"]
        verdicts = {uid: (row.get("judge_response") or {}).get("correct")
                    for uid, row in predictions.items()}
        if system in excluded or verdicts.keys() != text.keys() or any(
            verdict not in ("yes", "no") for verdict in verdicts.values()
        ):
            continue
        require(all((row.get("response") or "").strip()
                    and row["judge_response"].get("correct_answer") == text[uid]
                    for uid, row in predictions.items()), "Unexpected response coverage or reference key")
        yes = {uid for uid, verdict in verdicts.items() if verdict == "yes"}
        require(round(100 * len(yes) / len(text), 2) == metrics[system]["metrics"]["accuracy"],
                "Published ZenMux accuracy mismatch")
        paired = list(key_replay(predictions, revised_keys, system))
        if verdict_rows is not None:
            verdict_rows.extend(paired)
        counts = Counter(row["token"] for row in paired)
        rows.append(dict(system=system, model=system.split(":")[0],
                         all_n=str(len(text)), all_yes=str(len(yes)),
                         gold_n=str(len(gold)), gold_yes=str(len(yes & gold)),
                         key_n=str(len(paired)), key_original_yes=str(counts["original"]),
                         key_revised_yes=str(counts["revised"]), key_unparsed=str(counts["unparsed"])))
    require(len(rows) == 42, "Unexpected eligible ZenMux panel size")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, nargs="?", help="ZenMux ZIP at the pinned revision")
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    parser.add_argument("--expect", type=Path, help="reference hle.csv (required for verdict replay)")
    parser.add_argument("--cache-dir", type=Path, help="read only this Hugging Face hub cache; never download")
    parser.add_argument("--membership-only", action="store_true",
                        help="export only public IDs and indicators; no ZenMux ZIP or responses needed")
    args = parser.parse_args()
    if not args.membership_only and (args.zip is None or args.expect is None):
        parser.error("verdict replay requires zip and --expect")

    # Report stages only so exception messages cannot expose dataset or archive contents.
    stage = "dataset alignment"
    try:
        text, gold, revised_keys, membership = aligned_membership(args.cache_dir)
        if args.membership_only:
            stage = "membership output"
            args.out.mkdir(parents=True, exist_ok=True)
            write_membership(args.out / "hle_membership.csv", membership)
            print(json.dumps(membership_summary(membership), sort_keys=True))
            return
        stage = "ZenMux tally"
        verdict_rows = []
        with ZipFile(args.zip) as archive:
            rows = tally(archive, text, gold, revised_keys, verdict_rows)
        stage = "reference CSV comparison"
        with args.expect.open(encoding="utf-8", newline="") as stream:
            reference = csv.DictReader(stream)
            require(tuple(reference.fieldnames or ()) == FIELDS and
                    sorted(reference, key=lambda row: row["system"]) == rows,
                    "Replay differs from reference")
        stage = "CSV output"
        args.out.mkdir(parents=True, exist_ok=True)
        with (args.out / "hle.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        with (args.out / "hle_verdicts.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=VERDICT_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(verdict_rows)
    except Exception:
        parser.exit(1, f"HLE replay failed during {stage}.\n")
    print(f"Verified {len(rows)} HLE configurations.")


if __name__ == "__main__":
    main()
