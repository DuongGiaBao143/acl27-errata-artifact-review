"""Recompute the third-party copy test (Appendix B) from text-free decisions.

Each row of study/third_party_links.csv holds, for one copy and one Redux relabel, the reference row
(where the copy has item IDs) and the edit each encoder proposed with V1 linking at the loosest
threshold. The policies are applied here, so the counts do not rest on stored outcome labels.
"""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


STUDY = Path(__file__).resolve().parents[1] / "study"
EXACT = ("okapi", "eu")
OUTCOMES = ("correct", "wrong_question", "wrong_option", "unresolved", "skipped", "absent_ok")
# Policy: (writer, veto, shared threshold). The last three are post hoc controls.
POLICIES = {
    "row_number": ("position", None, None),
    "v1_mexma_062": ("mexma", None, 0.62),
    "v1_harrier_062": ("harrier", None, 0.62),
    "harrier_mexma_veto_055": ("harrier", "mexma", 0.55),
    "harrier_mexma_veto_062": ("harrier", "mexma", 0.62),
    "v1_mexma_055": ("mexma", None, 0.55),
    "v1_harrier_055": ("harrier", None, 0.55),
}
# Outcome counts in OUTCOMES order for the 4,700 requests on copies with item IDs.
EXPECTED = {
    "row_number": (0, 497, 0, 0, 2845, 1358),
    "v1_mexma_062": (3025, 1, 6, 1, 271, 1396),
    "v1_harrier_062": (3120, 1, 14, 1, 168, 1396),
    "harrier_mexma_veto_055": (3181, 1, 9, 1, 112, 1396),
    "harrier_mexma_veto_062": (3117, 1, 8, 1, 177, 1396),
    "v1_mexma_055": (3124, 1, 9, 1, 169, 1396),
    "v1_harrier_055": (3185, 2, 16, 1, 100, 1396),
}
# (edits, match, different question, different option, no edit) for the 600 judged requests.
EXPECTED_JUDGED = {
    "v1_mexma_062": (560, 558, 2, 0, 40),
    "harrier_mexma_veto_055": (565, 561, 3, 1, 35),
}


def proposal(row, name, tau):
    if row[f"{name}_after"] == "":
        return None
    if name != "position" and row[f"{name}_stage"] == "embed" and float(row[f"{name}_score"]) < tau:
        return None
    return int(row[f"{name}_row"]), int(row[f"{name}_after"])


def write(row, policy):
    writer, veto, tau = POLICIES[policy]
    edit = proposal(row, writer, tau)
    if veto and edit is not None:
        other = proposal(row, veto, tau)
        if other is not None and other != edit:
            return None
    return edit


def outcome(row, edit):
    known = row["known"] == "True"
    absent = known and row["ref_row"] == ""
    if edit is None:
        return "absent_ok" if absent else "skipped"
    if not known:
        return "unresolved"
    if absent or edit[0] != int(row["ref_row"]):
        return "wrong_question"
    return "correct" if edit[1] == int(row["ref_key"]) else "wrong_option"


def paired_changes(rows, before, after):
    """Count proposals gained and lost on the same requests, including offsetting changes."""
    added, withheld = Counter(), Counter()
    for row in rows:
        old, new = write(row, before), write(row, after)
        if old == new:
            continue
        if old is not None and new is not None:
            raise ValueError("Changing the cutoff or applying the veto cannot replace a Harrier edit")
        if new is None:
            withheld[outcome(row, old)] += 1
        else:
            added[outcome(row, new)] += 1
    return {"added": dict(added), "withheld": dict(withheld)}


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def select_threshold(study: Path) -> str:
    """Apply the published selection rule to the development counts only."""
    source = study / "veto_development.csv"
    digest = hashlib.sha256(source.read_text(encoding="utf-8").encode()).hexdigest()
    if digest != "c4a5b4876c88a4bcb71f2851066385c8b5bf839437a88018ecb01df67043df2c":
        raise ValueError("Unexpected development counts")
    arms = {"veto@" + t for t in ("0.45", "0.50", "0.55", "0.60", "0.62", "0.65", "0.70")} | {"tiered"}
    feasible = []
    for r in read(source):
        name = r["arm"]
        if name not in arms:
            continue
        arms.remove(name)
        matches = int(r["correct"])
        errors = int(r["wrong_question"]) + int(r["wrong_option"])
        if sum(int(r[key]) for key in OUTCOMES) != 13000 or errors != int(r["wrong"]):
            raise ValueError("Inconsistent development counts")
        if errors * 200 <= errors + matches:
            feasible.append((matches, -errors, float(name.partition("@")[2] or 0), name))
    if arms or not feasible or max(feasible)[-1] != "veto@0.55":
        raise ValueError("Could not reproduce threshold selection")
    return max(feasible)[-1]


def verify(study: Path = STUDY) -> dict:
    links = read(study / "third_party_links.csv")
    copies = Counter((r["suite"], r["language"]) for r in links)
    if Counter(suite for suite, _ in copies) != {"okapi": 31, "eu": 16, "freedom": 6} or set(copies.values()) != {100}:
        raise ValueError("Expected 100 requests on each of 31 + 16 + 6 copies")
    requests = {(r["suite"], r["language"], r["uid"]) for r in links}
    if len({r["uid"] for r in links}) != 100 or len(requests) != len(links):
        raise ValueError("Expected the same 100 distinct source IDs in every copy")

    identified = [r for r in links if r["suite"] in EXACT]
    exact = {}
    for policy in POLICIES:
        count = Counter(outcome(r, write(r, policy)) for r in identified)
        got = tuple(count[name] for name in OUTCOMES)
        if got != EXPECTED[policy]:
            raise ValueError(f"Unexpected outcome counts for {policy}: {got}")
        exact[policy] = dict(zip(OUTCOMES, got))

    # The post hoc comparisons use only the 47 copies with a structural reference.
    post_hoc = {
        "add_veto_062": paired_changes(identified, "v1_harrier_062", "harrier_mexma_veto_062"),
        "add_veto_055": paired_changes(identified, "v1_harrier_055", "harrier_mexma_veto_055"),
        "lower_veto_threshold": paired_changes(identified, "harrier_mexma_veto_062", "harrier_mexma_veto_055"),
    }

    # Only MEXMA at 0.62 and the veto at 0.55 have model judgements.
    verdicts, decoys = {}, []
    for r in read(study / "third_party_judged.csv"):
        same_question, same_option = r["same_question"] == "1", r["same_option"] == "1"
        if r["decoy"] == "1":
            decoys.append(same_question)
        else:
            verdicts[r["language"], r["uid"], int(r["row"]), int(r["option"])] = same_question, same_option
    if (len(decoys), sum(decoys)) != (58, 0):
        raise ValueError("Expected 58 rejected decoys")

    judged, used = {}, set()
    freedom = [r for r in links if r["suite"] == "freedom"]
    for policy, expected in EXPECTED_JUDGED.items():
        marks = []
        for r in freedom:
            edit = write(r, policy)
            if edit is not None:
                key = r["language"], r["uid"], *edit
                used.add(key)
                marks.append(verdicts[key])
        got = (len(marks), sum(q and o for q, o in marks), sum(not q for q, _ in marks),
               sum(q and not o for q, o in marks), len(freedom) - len(marks))
        if got != expected:
            raise ValueError(f"Unexpected judged counts for {policy}: {got}")
        judged[policy] = dict(zip(("edits", "match", "different_question", "different_option", "no_edit"), got))
    if used != set(verdicts):
        raise ValueError("Judged edits and proposed edits differ")
    return {"selected_on_development": select_threshold(study),
            "with_item_ids": exact, "post_hoc_with_item_ids": post_hoc, "judged_without_ids": judged}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
