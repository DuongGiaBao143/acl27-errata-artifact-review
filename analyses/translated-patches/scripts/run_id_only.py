"""Apply an ID-only clean patch and score observed file changes against the reference."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS, RESULTS_DIR, build_tables, read_csv, write_csv
from build_reference_mapping import LETTERS, Snapshot, global_file


def apply_and_diff(raw, key_field, edits):
    """Carry original record indices across deletion and compare every surviving field."""
    changes = {}
    seen = set()
    with TemporaryDirectory(prefix="mmlu-id-only-") as tmp:
        path = Path(tmp) / "patched.jsonl"
        with path.open("w", encoding="utf-8") as output:
            for index, row in enumerate(raw):
                if index in edits:
                    if edits[index] is None:
                        continue
                    row = {**row, key_field: edits[index]}
                output.write(json.dumps([index, row], ensure_ascii=False) + "\n")
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                index, patched = json.loads(line)
                if index in seen or not 0 <= index < len(raw):
                    raise ValueError("Invalid row identity in patched output")
                seen.add(index)
                original = raw[index]
                if patched != original:
                    new_key = patched[key_field]
                    if patched != {**original, key_field: new_key} or new_key not in LETTERS:
                        raise ValueError(f"Unexpected content edit at row {index}")
                    changes[index] = new_key
    changes.update({i: None for i in range(len(raw)) if i not in seen})
    if changes != edits:
        raise ValueError("Observed file differences do not reconcile to applied edits")
    return changes


def test_policy(dataset, config, path, policy, eligible, fixes, raw, key_field, index, refs):
    ledger = []
    edits = {}
    for uid in eligible:
        fix = fixes[uid]
        action = fix["fix"]
        published = LETTERS[fix["published_key"]]
        replacement = LETTERS[fix["key"]] if action == "relabel" else ""
        matches = index.get(uid, [])
        row = None
        before = ""
        if len(matches) != 1:
            decision = "duplicate_id" if matches else "missing_id"
        else:
            row = matches[0]
            before = raw[row][key_field]
            if action == "relabel" and before == replacement:
                decision = "already_corrected"
            elif before != published:
                decision = "changed_key_skipped"
            else:
                decision = action
                if row in edits:
                    raise ValueError(f"Multiple patches for original row {row}")
                edits[row] = replacement if action == "relabel" else None
        ref = refs[uid]
        ref_row = ref["translation_row_0based"]
        known = ref["mapping_status"] == "resolved"
        if (ref["translation_file"] != path or ref["fix"] != action or
                (known and not 0 <= int(ref_row) < len(raw))):
            raise ValueError(f"Reference mismatch for {dataset}/{config}/{uid}")
        wrong_join = int(row != int(ref_row)) if known and row is not None else ""
        ledger.append(dict(dataset=dataset, config=config, policy=policy, source_id=uid,
                           fix=action, translation_file=path, id_row_0based=row,
                           reference_row_0based=ref_row, old_key=before, published_key=published,
                           proposed_key=replacement, reference_option=ref["translated_corrected_option"],
                           decision=decision, wrong_question_join=wrong_join))

    changes = apply_and_diff(raw, key_field, edits)
    for entry in ledger:
        row = entry["id_row_0based"]
        changed = row in changes
        new_key = changes.get(row) if changed else entry["old_key"]
        entry["observed_edit"] = ("relabel" if new_key else "drop") if changed else "none"
        entry["new_key"] = new_key or ""
        if not changed:
            outcome = entry["decision"]
        elif entry["wrong_question_join"] == "":
            outcome = "unresolved_reference"
        elif entry["wrong_question_join"]:
            outcome = "wrong_question_edit"
        elif entry["fix"] == "relabel" and not entry["reference_option"]:
            outcome = "unresolved_option"
        elif entry["fix"] == "relabel" and new_key != entry["reference_option"]:
            outcome = "wrong_option_edit"
        else:
            outcome = "correct_edit"
        entry["outcome"] = outcome
    return ledger


def summarize(rows, action):
    counts = Counter(r["outcome"] for r in rows)
    first = rows[0]
    return dict(dataset=first["dataset"], config=first["config"], policy=first["policy"],
                fix=action, eligible=len(rows),
                wrong_question_joins=sum(r["wrong_question_join"] == 1 for r in rows),
                wrong_question_edits=counts["wrong_question_edit"],
                wrong_option_edits=counts["wrong_option_edit"], correct_edits=counts["correct_edit"],
                observed_edits=sum(r["observed_edit"] != "none" for r in rows),
                already_corrected=counts["already_corrected"], changed_key_skipped=counts["changed_key_skipped"],
                missing_id=counts["missing_id"], duplicate_id=counts["duplicate_id"],
                unresolved_edits=counts["unresolved_reference"] + counts["unresolved_option"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--reference", type=Path, default=RESULTS_DIR / "reference_mapping.csv")
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()
    snap = Snapshot(args.artifact_dir)
    for name in ["key_audit.csv", "adjudication.csv", "errata_records.jsonl"]:
        snap.file(f"results/{name}")
    _, detail = build_tables(args.artifact_dir / "results")
    full = [r["source_id"] for r in detail]
    primary = [r["source_id"] for r in detail if r["in_primary_scope"]]
    if (len(full), len(primary)) != (373, 341):
        raise ValueError("Unexpected policy sizes")
    with (args.artifact_dir / "results/errata_records.jsonl").open(encoding="utf-8") as stream:
        fixes = {r["source_id"]: r for r in map(json.loads, stream)}
    canonical = pq.read_table(snap.file("data/items/canonical.parquet"), columns=["uid", "answer"]).to_pylist()
    for r in canonical:
        if r["uid"] in fixes and fixes[r["uid"]]["published_key"] != r["answer"]:
            raise ValueError(f"Published key mismatch for {r['uid']}")
    reference = read_csv(args.reference)
    ledger, summary = [], []
    for lang, region in [("zh", "ZH-CN"), ("ko", "KO-KR")]:
        for dataset, config in [("CohereForAI/Global-MMLU", lang), ("openai/MMMLU", region)]:
            if dataset == "openai/MMMLU":
                path = f"data/raw/openai__MMMLU/test/mmlu_{region}.csv"
                raw = read_csv(snap.file(path))
                if len(raw) != len(canonical):
                    raise ValueError("MMMLU length differs from the canonical test split")
                ids = [r["uid"] for r in canonical]
                key_field = "Answer"
            else:
                path = global_file(lang)
                raw = pq.read_table(snap.file(path)).to_pylist()
                ids = [r["sample_id"].replace("/test/", "/") for r in raw]
                key_field = "answer"
            index = defaultdict(list)
            for i, uid in enumerate(ids):
                index[uid].append(i)
            group = [r for r in reference if (r["dataset"], r["config"]) == (dataset, config)]
            refs = {r["source_id"]: r for r in group}
            if set(refs) != set(full) or len(group) != len(full):
                raise ValueError(f"Incomplete or duplicate reference for {dataset}/{config}")
            for policy, eligible in [("primary", primary), ("full", full)]:
                rows = test_policy(dataset, config, path, policy, eligible, fixes, raw, key_field, index, refs)
                ledger.extend(rows)
                summary.append(summarize(rows, "all"))
                for action in ["relabel", "drop"]:
                    summary.append(summarize([r for r in rows if r["fix"] == action], action))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "id_only_summary.csv", summary)
    write_csv(args.output_dir / "id_only_ledger.csv", ledger)
    with args.reference.open("rb") as stream:
        print("Reference SHA-256:", hashlib.file_digest(stream, "sha256").hexdigest())
    print(f"Verified 8 patched copies and {len(ledger)} policy-specific records.")


if __name__ == "__main__":
    main()
