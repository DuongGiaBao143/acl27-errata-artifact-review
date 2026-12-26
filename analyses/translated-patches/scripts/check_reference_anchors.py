"""Check the frozen programmatic row locators using literal within-subject anchors."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import unicodedata

import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS, RESULTS_DIR, read_csv, write_csv
from build_reference_mapping import LETTERS, Snapshot, signature


NUMBERS = re.compile(r"[0-9]+(?:\.[0-9]+)?")
# Literal Latin initialisms and multiword capitalized names. Keep this narrow:
# ordinary sentence-initial words and translated/transliterated names are uninformative.
NAMES = re.compile(r"(?<![A-Za-z])(?:[A-Z]{2,}|[A-Z][a-z]{2,}(?:[ -][A-Z][a-z]{2,})+)(?![A-Za-z])")
NON_NAMES = {"II", "III", "IV", "VI", "VII", "VIII", "IX", "TRUE", "FALSE", "EXCEPT", "NOT", "AND", "OR"}


def anchors(fields):
    found = set()
    for field in fields:
        value = unicodedata.normalize("NFKC", field)
        found.update(("number", token) for token in NUMBERS.findall(value))
        found.update(("name_like", token) for token in NAMES.findall(value) if token not in NON_NAMES)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR / "reference_anchor_checks.csv")
    args = parser.parse_args()
    snap = Snapshot(args.artifact_dir)
    english = pq.read_table(snap.file("data/items/canonical.parquet")).to_pylist()
    by_file = defaultdict(list)
    for row in read_csv(RESULTS_DIR / "reference_reconciled.csv"):
        if row["review_status"] == "outside_queue" and row["frozen_method"] == "id_position_and_content":
            by_file[row["translation_file"]].append(row)
    output = []
    for filename, refs in sorted(by_file.items()):
        path = snap.file(filename)
        targets = pq.read_table(path).to_pylist() if path.suffix == ".parquet" else read_csv(path)
        occurrences = defaultdict(set)
        for index, row in enumerate(targets):
            if path.suffix == ".parquet":
                subject, fields = row["subject"], signature(row)
            else:
                subject, fields = row["Subject"], [row["Question"], *(row[key] for key in LETTERS)]
            for token in anchors(fields):
                occurrences[subject, token].add(index)
        for ref in refs:
            src = english[int(ref["english_row_0based"])]
            if src["uid"] != ref["source_id"]:
                raise ValueError("Frozen English locator disagrees with snapshot")
            target = int(ref["reference_row_0based"])
            subject = src["subject"]
            if targets[target].get("subject", targets[target].get("Subject")) != subject:
                raise ValueError("Frozen target subject disagrees with snapshot")
            token_sets = {token: occurrences[subject, token] for token in anchors([src["question"], *src["choices"]])}
            hits = {token: ids for token, ids in token_sets.items() if target in ids}
            # A distinguishing conjunction on the recorded row is supporting evidence only.
            # This conditional test does not predict a row or independently align options.
            candidates = set.intersection(*hits.values()) if hits else set()
            status = ("unique_in_subject" if len(candidates) == 1 else
                      "shared_with_other_rows" if hits else "no_shared_anchor")
            # Rank all subject rows by literal overlap before consulting the frozen locator.
            overlap = Counter(i for ids in token_sets.values() for i in ids)
            most = max(overlap.values(), default=0)
            top = {i for i, n in overlap.items() if n == most}
            retrieval = ("no_candidate" if not top else "other_rows_lead" if target not in top else
                         "sole_leader" if len(top) == 1 else "tied_leader")
            output.append(dict(dataset=ref["dataset"], config=ref["config"], source_id=src["uid"],
                               reference_row_0based=target, shared_numbers=sum(t[0] == "number" for t in hits),
                               shared_name_like=sum(t[0] == "name_like" for t in hits),
                               rows_sharing_all_hits=len(candidates), anchor_status=status,
                               highest_overlap=most, rows_at_highest_overlap=len(top), retrieval_status=retrieval))
    if len(output) != 1174 or len({(r["config"], r["source_id"]) for r in output}) != len(output):
        raise ValueError("Unexpected programmatic reference roster")
    write_csv(args.output, output)
    print(Counter(r["anchor_status"] for r in output))
    print(Counter(r["retrieval_status"] for r in output))


if __name__ == "__main__":
    main()
