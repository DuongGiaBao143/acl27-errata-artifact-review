"""Recompute the Appendix B.8 file-write results from the recorded CLI decisions."""
from collections import Counter
import hashlib
import json

import write_copies as wc

SHA256 = "fb865e3532dccfc8b45aaebbe8069b79a05ebe10f57e1c5d47d6198c73f78a51"


def by_source(rows):
    """Count recurring source replacements. Absence and abstention are not errors."""
    sources = {r["uid"] for r in rows}
    result = {"requests": len(sources)}
    for stage in ("proposed", "written"):
        edits = [r for r in rows if r[stage] is not None]
        disagreements = Counter(
            r["uid"] for r in edits
            if r[stage + "_outcome"] in ("wrong_question", "wrong_option"))
        result[stage] = dict(
            covered=len({r["uid"] for r in edits}),
            disagreements=sum(disagreements.values()),
            distinct_disagreements=len(disagreements),
            repeated={uid: n for uid, n in disagreements.items() if n > 1})
    return result


def check_rows(rows, refs, marks):
    pending = {(key, uid) for key, group in refs.items() for uid in group}
    written_rows = set()
    groups = {"structural": [], "model": []}
    for r in rows:
        key = r["suite"], r["language"]
        uid = r["uid"]
        wc.require((key, uid) in pending, f"Unknown or repeated request {key} {uid}")
        pending.remove((key, uid))
        ref = refs[key][uid]
        prior = wc.links.write(ref, wc.RULE)
        proposed, written = r["proposed"], r["written"]
        wc.require(r["archived"] == (list(prior) if prior is not None else None)
                   and r["proposal_changed"] is (proposed != r["archived"]),
                   f"Archived proposal mismatch for {key} {uid}")
        if proposed is not None:
            wc.require(isinstance(proposed, list) and len(proposed) == 2
                       and all(type(n) is int for n in proposed)
                       and proposed[0] >= 0 and 0 <= proposed[1] < 4, "Invalid row or key")
        wc.require(r["decision"] in ("AUTO", "REVIEW", "SKIP")
                   and (r["decision"] == "AUTO") == (written is not None),
                   f"Invalid write decision for {key} {uid}")
        if written is not None:
            wc.require(written == proposed and (key, written[0]) not in written_rows,
                       f"Conflicting write for {key} {uid}")
            written_rows.add((key, written[0]))
        for stage in ("proposed", "written"):
            outcome = wc.assess(ref, r[stage], marks)
            wc.require(outcome != "unjudged" and outcome == r[stage + "_outcome"],
                       f"Unverified {stage} outcome for {key} {uid}")
        groups["model" if key[0] == "freedom" else "structural"].append(r)
    wc.require(not pending, "Incomplete request coverage")
    results = {}
    for name, group in groups.items():
        results[name] = wc.summarize(group)
        results[name]["source_items"] = by_source(group)
        results[name]["withheld_outcomes"] = Counter(
            r["proposed_outcome"] for r in group
            if r["proposed"] is not None and r["written"] is None)
    results["source_union"] = by_source(rows)
    return results


def verify(study=wc.HERE / "study"):
    rows = json.loads((study / "third_party_writes.json").read_text(encoding="utf-8"))
    result = check_rows(rows, *wc.references(study))
    canonical = json.dumps(rows, sort_keys=True, indent=2) + "\n"
    wc.require(hashlib.sha256(canonical.encode()).hexdigest() == SHA256, "Writer ledger changed")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
