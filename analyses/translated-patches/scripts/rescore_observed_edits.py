"""Score the file changes recorded in the two ledgers against each review reference."""

import json
from collections import Counter, defaultdict

from build_errata_counts import RESULTS_DIR, read_csv, write_csv

CONFIG_KEY = ("source_id", "dataset", "config")
SKIPS = ("absent", "changed_key_skipped", "already_corrected", "unpatchable", "missing_id", "duplicate_id")
EDITS = ("correct_edit", "wrong_question_edit", "wrong_option_edit", "unresolved_edit")


def key(row, extra=()):
    return tuple(row[k] for k in (*CONFIG_KEY, *extra))


def unique(rows, extra=()):
    indexed = {key(r, extra): r for r in rows}
    if len(indexed) != len(rows):
        raise ValueError("Duplicate input key")
    return indexed


def score(record, method, row, replacement):
    is_id = method == "id_only"
    selected = record["id_row_0based" if is_id else "lint_row_0based"]
    join = int(selected != row) if selected and row else ""
    observed = record["observed_edit"]
    if observed == "none":
        if is_id:
            outcome = record["decision"]
        else:
            outcome = {"absent": "absent", "changed": "changed_key_skipped",
                       "forwarded": "already_corrected", "UNFORWARDED": "unpatchable"}[record["lint_status"]]
        assert outcome in SKIPS
        if outcome == "unpatchable":
            assert record["fix"] == "relabel" and record["outcome"] == "unpatchable"
        return outcome, join
    assert selected and observed == record["fix"]
    if observed == "relabel":
        assert record["new_key"] in list("ABCD") and record["new_key"] != record["old_key"]
    else:
        assert record["new_key"] == ""
    if join == "":
        outcome = "unresolved_edit"
    elif join:
        outcome = "wrong_question_edit"
    elif observed == "drop":
        outcome = "correct_edit"
    elif replacement == "no_equivalent":
        outcome = "wrong_option_edit"
    elif replacement not in list("ABCD"):
        outcome = "unresolved_edit"
    else:
        outcome = "correct_edit" if record["new_key"] == replacement else "wrong_option_edit"
    return outcome, join


def aggregate(rows):
    result = []
    groups = defaultdict(list)
    for r in rows:
        group = tuple(r[k] for k in ("dataset", "config", "threshold", "policy"))
        for action in ("all", r["fix"]):
            groups[(*group, action)].append(r)
    for (dataset, config, threshold, policy, fix), group in sorted(groups.items()):
        denom = {"primary": {"all":341, "drop":273, "relabel":68},
                 "full": {"all":373, "drop":273, "relabel":100}}[policy][fix]
        assert len(group) == len({r["source_id"] for r in group}) == denom
        s = dict(dataset=dataset, config=config, threshold=threshold, policy=policy, fix=fix, eligible=denom)
        for m in ("id_only", "lint"):
            counts = Counter(r[f"{m}_outcome"] for r in group)
            assert not counts.keys() - set(EDITS + SKIPS)
            n = sum(counts[k] for k in EDITS)
            assessed = denom - counts["unresolved_edit"]
            data = dict(correct=counts["correct_edit"], wrong_question_edit=counts["wrong_question_edit"],
                        wrong_option_edit=counts["wrong_option_edit"], unresolved_edits=counts["unresolved_edit"],
                        skipped=denom-n, **{k:counts[k] for k in SKIPS},
                        wrong_question_joins=sum(r[f"{m}_wrong_question_join"] == 1 for r in group),
                        observed_edits=n, scored_records=assessed, scored_record_fraction=assessed/denom,
                        scored_edits=n-counts["unresolved_edit"], observed_edit_fraction=n/denom,
                        correct_per_eligible=counts["correct_edit"]/denom)
            assert data["skipped"] == sum(data[k] for k in SKIPS)
            assert n == sum(r[f"{m}_observed_edit"] != "none" for r in group)
            s.update({f"{m}_{k}": v for k,v in data.items()})
        result.append(s)
    assert len(result) == 48
    by_key = {(r["dataset"],r["config"],r["policy"],r["threshold"],r["fix"]):r for r in result}
    for k, r in by_key.items():
        if k[-1] != "all":
            continue
        for field in r:
            if isinstance(r[field], int):
                assert r[field] == sum(by_key[(*k[:-1], fix)][field] for fix in ("relabel","drop"))
    return result


def main():
    reference = unique(read_csv(RESULTS_DIR / "reference_reconciled.csv"))
    scopes = unique(read_csv(RESULTS_DIR / "id_only_ledger.csv"), ("policy",))
    lint = unique(read_csv(RESULTS_DIR / "lint_comparison_ledger.csv"), ("policy", "threshold"))
    assert len(scopes) == 2856 and len(reference) == 1492
    eligible = {(*k, policy) for k,r in reference.items()
                for policy in (("full","primary") if r["in_primary_scope"] == "1" else ("full",))}
    assert set(scopes) == eligible and set(lint) == {(*k,t) for k in scopes for t in ("0.62","0.65")}
    output = []
    for k, e in lint.items():
        i = scopes[k[:-1]]
        ref = reference[k[:3]]
        assert i["fix"] == e["fix"] == ref["fix"]
        assert i["translation_file"] == e["translation_file"] == ref["translation_file"]
        assert (i["id_row_0based"], i["observed_edit"], i["outcome"]) == tuple(e[f"id_only_{f}"] for f in ("row_0based","observed_edit","outcome"))
        r = {f:e[f] for f in (*CONFIG_KEY, "policy", "threshold", "fix", "translation_file")}
        r.update(case_number=ref["case_number"], reference_row_0based=ref["reference_row_0based"],
                 reference_option=ref["verified_target_option"], review_status=ref["review_status"],
                 reference_provenance=ref["reference_provenance"], reference_evidence=ref["review_evidence"])
        for m, src, loc in (("id_only",i,"id_row_0based"),("lint",e,"lint_row_0based")):
            r[f"{m}_row_0based"] = src[loc]
            for f in ("observed_edit", "old_key", "new_key"):
                r[f"{m}_{f}"] = src[f]
            actual, join = score(src, m, ref["reference_row_0based"], ref["verified_target_option"])
            assert src["reference_row_0based"] == ref["frozen_row_0based"]
            assert src["reference_option"] == ref["frozen_target_option"]
            original, _ = score(src, m, ref["frozen_row_0based"], ref["frozen_target_option"])
            assert original == src["outcome"]
            for p in ("pass1", "pass2"):
                r[f"{m}_{p}_outcome"] = (score(src, m, ref[f"{p}_row_0based"], ref[f"{p}_target_option"])[0]
                                          if ref["case_number"] else original)
            r[f"{m}_frozen_outcome"] = original
            r[f"{m}_outcome"] = actual
            r[f"{m}_wrong_question_join"] = join
        r.update(id_only_decision=i["decision"], id_only_published_key=i["published_key"], id_only_proposed_key=i["proposed_key"],
                 lint_stage=e["stage"], lint_score=e["score"], lint_permutation=e["permutation"], lint_status=e["lint_status"])
        output.append(r)
    summary = aggregate(output)
    write_csv(RESULTS_DIR / "paired_ledger.csv", output)
    write_csv(RESULTS_DIR / "paired_results.csv", summary)
    (RESULTS_DIR / "paired_results.json").write_text(json.dumps(summary,indent=2) + "\n",encoding="utf-8")
    pending = []
    for r in output:
        for m in ("id_only", "lint"):
            if r[f"{m}_outcome"] != "unresolved_edit" or (m == "id_only" and r["threshold"] != "0.62"):
                continue
            pending.append(dict(source_id=r["source_id"], dataset=r["dataset"], config=r["config"],
                                case_number=r["case_number"], method=m, policy=r["policy"],
                                threshold=r["threshold"] if m == "lint" else "", fix=r["fix"],
                                row_0based=r[f"{m}_row_0based"], old_key=r[f"{m}_old_key"],
                                new_key=r[f"{m}_new_key"], evaluation=r[f"{m}_outcome"],
                                reason=r["reference_evidence"]))
    if pending:
        write_csv(RESULTS_DIR / "unresolved_edits.csv", pending)
    else:
        (RESULTS_DIR / "unresolved_edits.csv").write_text(
            "source_id,dataset,config,case_number,method,policy,threshold,fix,row_0based,old_key,new_key,evaluation,reason\n",
            encoding="utf-8-sig")
    print(f"{len(output)} paired records, {len(summary)} summary rows")


if __name__ == "__main__":
    main()
