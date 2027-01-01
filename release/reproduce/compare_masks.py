"""Compare saved Redux scoring rules. No grader code, predictions or annotations required."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def read_task(path, task):
    report = json.loads(Path(path).read_text(encoding="utf-8"))
    if report["schema"] != "errata-redux-scoring-manifest/1" or report["choice_order"] != "ABCD":
        raise ValueError("Expected a Redux scoring manifest in A-D order")
    kept = report["tasks"][task]["retained_uids"]
    by_id = {}
    for uid, item in report["items"].items():
        grade = item["tasks"][task]
        mask = grade["acceptance_mask"]
        if mask is None:
            if not grade["exclusion_reason"] or grade["ordered_options_sha256"] is not None:
                raise ValueError(f"Inconsistent exclusion on {uid}")
            continue
        hashes = item["question_sha256"], grade["ordered_options_sha256"]
        if (not re.fullmatch("[01]{4}", mask) or grade["exclusion_reason"] is not None
                or not all(re.fullmatch("[0-9a-f]{64}", h or "") for h in hashes)):
            raise ValueError(f"Invalid scoring row for {uid}")
        by_id[uid] = (*hashes, mask)
    if len(kept) != len(by_id) or set(kept) != by_id.keys():
        raise ValueError(f"Retained IDs disagree with {task} masks")
    return {uid: by_id[uid] for uid in kept}


def compare(left, right):
    """Align by ID. Use the left order for both digests and set changed inputs aside."""
    mismatches, changes = [], {}
    hashes = [hashlib.sha256(), hashlib.sha256()]
    shared = 0
    for uid, a in left.items():
        if uid not in right:
            continue
        b = right[uid]
        if a[:2] != b[:2]:
            mismatches.append(uid)
            continue
        shared += 1
        for digest, fields in zip(hashes, (a, b)):
            digest.update(("\t".join([uid, *fields]) + "\n").encode("utf-8"))
        if a[2] != b[2]:
            changes[uid] = {letter: [int(x), int(y)] for letter, x, y in zip("ABCD", a[2], b[2]) if x != y}
    return dict(left_only=sorted(left.keys() - right.keys()), right_only=sorted(right.keys() - left.keys()),
                changed_inputs=mismatches, common_inputs=shared, changed_items=len(changes),
                changed_choices=sum(map(len, changes.values())), changed_grades=changes,
                left_sha256=hashes[0].hexdigest(), right_sha256=hashes[1].hexdigest())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--other", type=Path, help="Optional second export for the right task")
    ap.add_argument("--left", default="lighteval")
    ap.add_argument("--right", default="evalscope")
    args = ap.parse_args()
    result = compare(read_task(args.manifest, args.left), read_task(args.other or args.manifest, args.right))
    print(json.dumps(dict(left=args.left, right=args.right, **result), indent=2))
