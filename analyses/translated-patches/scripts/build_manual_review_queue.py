"""Select the item-level manual checks in the handoff from the two saved ledgers."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from build_errata_counts import DEFAULT_RESULTS, RESULTS_DIR, read_csv, write_csv


def key(row):
    return row["dataset"], row["config"], row["source_id"]


def make_case(ref, runs, id_runs):
    expected_policies = {"primary", "full"} if ref["in_primary_scope"] == "1" else {"full"}
    by_run = {(r["policy"], r["threshold"]): r for r in runs}
    if (set(by_run) != {(p, t) for p in expected_policies for t in ("0.62", "0.65")}
            or len(by_run) != len(runs) or set(id_runs) != expected_policies):
        raise ValueError(f"Incomplete or duplicate results at {key(ref)}")
    id_row = id_runs["full"]["id_row_0based"]
    positional = ref["english_row_0based"]
    gold = ref["translation_row_0based"]
    result = {k: ref[k] for k in ("source_id", "dataset", "config", "fix", "english_file",
              "english_row_0based", "translation_file", "translated_id", "translation_row_0based",
              "english_corrected_option", "translated_corrected_option")}
    result.update(policies="primary and full" if "primary" in expected_policies else "full only",
                  positional_row_0based=positional, id_row_0based=id_row,
                  id_outcome=id_runs["full"]["outcome"])
    reasons = []
    if ref["source_id"].startswith("high_school_world_history/"):
        reasons.append("World history: the handoff requires review of every evaluated item in this subject.")
    if ref["mapping_status"] != "resolved" or ref["option_status"] == "unresolve":
        reasons.append("The saved reference has an unresolved question or replacement option.")
    if len({x for x in (id_row, positional, gold) if x}) > 1:
        reasons.append("ID-only, positional lookup and reference do not all point to the same row.")
    if id_runs["full"]["observed_edit"] == "none":
        reasons.append(f"ID-only skipped the edit ({id_runs['full']['outcome']}).")
    flags = defaultdict(list)
    for tau in ("0.62", "0.65"):
        r = by_run["full", tau]
        lint_row = r["lint_row_0based"]
        perm = json.loads(r["permutation"]) if r["permutation"] else None
        for policy in expected_policies:
            other = by_run[policy, tau]
            if (any(r[k] != other[k] for k in ("lint_row_0based", "permutation", "lint_status", "outcome",
                                               "observed_edit", "new_key"))
                    or id_runs[policy]["id_row_0based"] != id_row
                    or id_runs[policy]["outcome"] != result["id_outcome"]):
                raise ValueError(f"Cannot combine policy-specific outcomes at {key(ref)}")
        if r["id_only_row_0based"] != id_row or r["reference_row_0based"] != gold:
            raise ValueError(f"Ledger locator mismatch at {key(ref)}")
        if lint_row and any(lint_row != v for v in (id_row, positional, gold) if v):
            flags["Linter selected a different row; inspect both candidates."].append(tau)
        if perm is not None and perm != [0, 1, 2, 3]:
            flags["Linter option alignment differs from A-B-C-D order; check all four choices."].append(tau)
        if r["observed_edit"] == "none":
            skip = {"absent": "No link passed the matcher; check whether the reference question is present.",
                    "changed_key_skipped": "Linter marked the key as changed and skipped the edit.",
                    "already_corrected": "Linter treated the selected key as already corrected and skipped it.",
                    "unpatchable": "Linter could not map the proposed option and skipped the edit."}
            flags[skip[r["outcome"]]].append(tau)
        if r["outcome"] in {"wrong_option_edit", "wrong_question_edit"}:
            flags["Observed linter edit disagrees with the reference."].append(tau)
        result.update({f"lint_{tau}_row_0based": lint_row, f"lint_{tau}_permutation": r["permutation"],
                       f"lint_{tau}_status": r["lint_status"], f"lint_{tau}_outcome": r["outcome"]})
    reasons.extend(f"{'/'.join(taus)}: {text}" for text, taus in flags.items())
    if reasons:
        return dict(**result, review_reason=" ".join(reasons), previous_reference_method=ref["verification_method"],
                    previous_reference_evidence=ref["evidence"])


def show_case(row, artifact):
    import pyarrow.parquet as pq
    print(row["source_id"], row["dataset"], row["config"])
    locations = defaultdict(list)
    locations[row["english_file"], row["english_row_0based"]].append("English")
    for field in ("id_row_0based", "positional_row_0based", "translation_row_0based",
                  "lint_0.62_row_0based", "lint_0.65_row_0based"):
        if row[field]:
            locations[row["translation_file"], row[field]].append(field)
    for (name, index), labels in locations.items():
        path = artifact / name
        if path.suffix == ".csv":
            item = read_csv(path)[int(index)]
            question, options = item["Question"], [item[ch] for ch in "ABCD"]
        else:
            item = pq.read_table(path).slice(int(index), 1).to_pylist()[0]
            question = item["question"]
            options = item["choices"] if "choices" in item else [item["option_" + ch] for ch in "abcd"]
        print(f"\n{', '.join(labels)} | {name} | row {index}\n{question}")
        for letter, option in zip("ABCD", options, strict=True):
            print(f"  {letter}. {option}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", type=int, metavar="CASE_NUMBER")
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    args = parser.parse_args()
    path = RESULTS_DIR / "manual_review_queue.csv"
    if args.show is not None:
        rows = read_csv(path)
        if not 1 <= args.show <= len(rows):
            parser.error(f"Choose a case from 1 to {len(rows)}")
        show_case(rows[args.show - 1], args.artifact_dir)
        return
    lint = defaultdict(list)
    baseline = defaultdict(dict)
    for row in read_csv(RESULTS_DIR / "lint_comparison_ledger.csv"):
        lint[key(row)].append(row)
    for row in read_csv(RESULTS_DIR / "id_only_ledger.csv"):
        baseline[key(row)][row["policy"]] = row
    refs = read_csv(RESULTS_DIR / "reference_mapping.csv")
    if set(lint) != set(baseline) or set(lint) != set(map(key, refs)) or len(refs) != 1492:
        raise ValueError("Ledgers do not cover the reference snapshot.")
    cases = []
    for ref in refs:
        case = make_case(ref, lint[key(ref)], baseline[key(ref)])
        if case:
            cases.append(case)
    cases.sort(key=lambda r: (r["source_id"] != "high_school_world_history/213",
                              r["config"] != "ZH-CN", int(r["english_row_0based"]), r["dataset"], r["config"]))
    write_csv(path, [dict(case_number=i, **case) for i, case in enumerate(cases, 1)])
    print(f"{len(cases)} question/configuration cases, {len({r['source_id'] for r in cases})} English IDs.")


if __name__ == "__main__":
    main()
