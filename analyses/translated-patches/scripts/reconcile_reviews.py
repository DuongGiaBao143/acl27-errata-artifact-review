"""Reconcile the two assistant readings and compare their effects on the saved edits."""

from collections import defaultdict

from build_errata_counts import RESULTS_DIR, read_csv, write_csv
from record_second_pass import MAP_FIELDS
from rescore_observed_edits import key, unique, main as replay

FIELDS = ("translation_row_0based","row_identity","stem_equivalence",*MAP_FIELDS,
          "verified_target_option","review_status")


def normalized(field, record):
    value = record[field]
    if field == "stem_equivalence" and value in ("aligned","confirmed"):
        return "equivalent"
    if value == "" and (field in MAP_FIELDS or (field == "verified_target_option" and record["fix"] == "relabel")):
        return "unresolved"
    return value


def differences(one, two):
    return [f for f in FIELDS if normalized(f, one) != two[f]]


def main():
    frozen = unique(read_csv(RESULTS_DIR / "reference_mapping.csv"))
    one = unique(read_csv(RESULTS_DIR / "manual_review_results.csv"))
    two = unique(read_csv(RESULTS_DIR / "manual_review_results_pass2.csv"))
    assert len(frozen) == 1492 and len(two) == 196 and one.keys() == two.keys() and two.keys() <= frozen.keys()
    reference = []
    for k, f in frozen.items():
        row = {n:f[n] for n in ("source_id","dataset","config","fix","in_primary_scope",
                                "english_file","english_row_0based","translation_file","english_corrected_option")}
        row.update(frozen_row_0based=f["translation_row_0based"], frozen_target_option=f["translated_corrected_option"],
                   frozen_method=f["verification_method"], case_number="", pass1_reviewer="", pass2_reviewer="",
                   pass1_row_0based="", pass1_target_option="", pass1_status="", pass2_row_0based="",
                   pass2_target_option="", pass2_status="", reference_row_0based=f["translation_row_0based"],
                   verified_target_option=f["translated_corrected_option"], review_status="outside_queue",
                   stem_equivalence="", **{n:"" for n in MAP_FIELDS}, unresolved_components="",
                   reference_provenance=f["verification_method"], review_evidence=f["evidence"],
                   reconciliation_note="Frozen reference retained outside the manual queue.")
        if k in two:
            a,b = one[k],two[k]
            assert a["case_number"] == b["case_number"] and a["fix"] == b["fix"] == f["fix"]
            assert a["english_corrected_option"] == b["english_corrected_option"] == f["english_corrected_option"]
            fields = differences(a,b)
            row.update(case_number=b["case_number"], pass1_reviewer=a["reviewer"], pass2_reviewer=b["reviewer"],
                       pass1_row_0based=a["translation_row_0based"], pass1_target_option=normalized("verified_target_option",a),
                       pass1_status=a["review_status"], pass2_row_0based=b["translation_row_0based"],
                       pass2_target_option=b["verified_target_option"], pass2_status=b["review_status"],
                       reference_row_0based=b["translation_row_0based"], verified_target_option=b["verified_target_option"],
                       review_status=b["review_status"], stem_equivalence=b["stem_equivalence"],
                       **{n:b[n] for n in MAP_FIELDS}, unresolved_components=b["unresolved_components"],
                       reference_provenance="Two assistant readings; second-pass item evidence",review_evidence=b["review_evidence"],
                       reconciliation_note=("Both passes support the same component judgments." if not fields else
                                            "Second-pass component reading retained after comparison. " + b["review_evidence"]))
            if f["source_id"] == "logical_fallacies/49" and f["config"] in ("zh","ZH-CN"):
                row.update(review_status="unresolved", stem_equivalence="unresolved", unresolved_components="stem",
                           reference_provenance="Two assistant readings and cross-language reconciliation",
                           reconciliation_note="Both passes accepted the Chinese stem. Comparing the threshold wording across languages raised a remaining question. The Chinese lower bound can include one claim, while the English excludes a single claim. The target row and replacement A are identifiable.",
                           review_evidence="The stem may change the minimum number of claims that qualifies. The four named alternatives including the intended replacement A retain their meanings.")
        elif f["source_id"] == "abstract_algebra/34":
            row.update(reference_provenance="Frozen positional/content reference and repeated outside-queue spot-check",
                       review_evidence="Raw row 34 in all four files preserves both linear-map statements, the printed dimension bound and all four ordered truth-value pairs.",
                       reconciliation_note="Previously documented spot-check repeated on the raw files, outside the 196-entry denominator.")
        reference.append(row)
    write_csv(RESULTS_DIR / "reference_reconciled.csv",reference)
    replay()

    ledger = defaultdict(list)
    for r in read_csv(RESULTS_DIR / "paired_ledger.csv"):
        ledger[key(r)].append(r)
    changes = []
    for k,b in sorted(two.items(),key=lambda entry:int(entry[1]["case_number"])):
        a = one[k]
        fields = differences(a,b)
        affected = {}
        for m in ("id_only","lint"):
            changes_in_runs = set()
            for r in ledger[k]:
                before,after = r[f"{m}_pass1_outcome"],r[f"{m}_pass2_outcome"]
                if before != after:
                    run = r["policy"] + ("/" + r["threshold"] if m == "lint" else "")
                    changes_in_runs.add(f"{run} {before} -> {after}")
            affected[m] = " | ".join(sorted(changes_in_runs)) or "none"
        for field in fields:
            affects_target = field in ("translation_row_0based","row_identity","verified_target_option",
                                      f"english_{b['english_corrected_option']}_maps_to")
            changes.append(dict(case_number=b["case_number"],source_id=k[0],dataset=k[1],config=k[2],fix=b["fix"],
                                field=field,pass1_value=normalized(field,a),pass1_stored_value=a[field],pass2_value=b[field],
                                second_pass_evidence=b["review_evidence"],second_pass_status=b["review_status"],
                                id_only_score_change=affected["id_only"] if affects_target else "none",
                                errata_lint_score_change=affected["lint"] if affects_target else "none"))
    write_csv(RESULTS_DIR / "review_changes.csv",changes)
    print(f"{len(changes)} field differences across {len({r['case_number'] for r in changes})} queue entries")


if __name__ == "__main__":
    main()
