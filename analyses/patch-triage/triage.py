"""Consensus gate over frozen V1 and the direct ID/position join.

The gate reads only what the two methods wrote. Reference verdicts and human
labels never enter `decide`. They are used afterwards, to count outcomes.
"""
from collections import Counter

NATURAL = ("bn", "hi", "HI-IN", "id", "it", "pt", "yo")
DECISIONS = ("AUTO", "REVIEW", "SKIP")
REASONS = {
    "AUTO": ("agree",),
    "REVIEW": ("disagree_row_or_key", "only_id_edits", "only_v1_edits"),
    "SKIP": ("absent", "already_corrected", "changed_key", "mixed_status"),
}
OUTCOMES = ("correct", "wrong_question", "wrong_option", "unresolved")
METHODS = ("id_position", "v1_0.65", "consensus")


def number(text):
    """Ledger integers were written by pandas as '12.0' or ''."""
    if text in ("", None):
        return None
    value = float(text)
    if not value.is_integer():
        raise ValueError(f"Expected an integer, got {text!r}")
    return int(value)


def edit(row):
    """The written change: destination row, key before, key after (None = drop)."""
    if not row["edited"]:
        return None
    if row["row"] is None or row["old"] is None or (row["new"] is None) != (row["action"] == "drop"):
        raise ValueError("Edit without a complete row, key and action")
    return row["row"], row["action"], row["old"], row["new"]


def decide(v1, direct):
    """Return (decision, reason) for one request."""
    a, b = edit(v1), edit(direct)
    if a and b:
        return ("AUTO", "agree") if a == b else ("REVIEW", "disagree_row_or_key")
    if a or b:
        return "REVIEW", "only_v1_edits" if a else "only_id_edits"
    seen = {v1["status"], direct["status"]}
    if seen == {"absent"}:
        return "SKIP", "absent"
    if len(seen) == 1 and v1["row"] == direct["row"]:
        return "SKIP", {"forwarded": "already_corrected", "changed": "changed_key"}.get(
            v1["status"], "mixed_status")
    return "SKIP", "mixed_status"


def tally(pairs):
    """Count all three policies over [(v1, id)] rows for the same requests.

    ID and V1 write every edit they find, so their REVIEW count is zero.
    `review_ref_correct` counts REVIEW requests for which at least one
    candidate matches the automated reference.
    """
    out = {}
    for method, side in (("id_position", 1), ("v1_0.65", 0)):
        c = Counter(requests=len(pairs))
        for pair in pairs:
            row = pair[side]
            c["auto" if row["edited"] else "skip"] += 1
            if row["edited"]:
                c[row["outcome"]] += 1
        out[method] = c
    c = Counter(requests=len(pairs))
    for v1, direct in pairs:
        decision, reason = decide(v1, direct)
        c[decision.lower()] += 1
        c[f"{decision.lower()}_{reason}"] += 1
        if decision == "AUTO":
            if v1["outcome"] != direct["outcome"]:
                raise ValueError("Identical edits received different verdicts")
            c[v1["outcome"]] += 1
        elif decision == "REVIEW":
            c["review_ref_correct"] += "correct" in (v1["outcome"], direct["outcome"])
    out["consensus"] = c
    return out


COLUMNS = ["requests", "auto", "review", "skip", "auto_pct", "review_pct", "skip_pct",
           *OUTCOMES, *(f"review_{r}" for r in REASONS["REVIEW"]), "review_ref_correct",
           *(f"skip_{r}" for r in REASONS["SKIP"])]


def flat(counts, method):
    """One CSV row. Reason columns stay blank for the two ungated methods."""
    n = counts["requests"]
    row = {k: counts[k] for k in COLUMNS}
    row.update({f"{d.lower()}_pct": f"{100 * counts[d.lower()] / n:.2f}" for d in DECISIONS})
    if method != "consensus":
        row.update({k: "" for k in COLUMNS if k.startswith(("review_", "skip_")) and not k.endswith("pct")})
    return row
