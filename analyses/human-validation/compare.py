"""Compare a frozen private snapshot with the V1 ledger and Redux votes.

Stdout contains aggregate data only. No answer key is used during review.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LETTERS = "ABCD"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def records(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def design(seed):
    """Rebuild pools, selection and blind IDs from the two tracked frames."""
    pools = defaultdict(list)
    ledger = ROOT / "analyses/patch-precision/results/heldout_ledger.csv"
    for row in records(ledger.read_bytes()):
        c = row["config"]
        if c not in ("HI-IN", "hi", "bn", "id", "it", "pt", "yo"):
            continue
        if row["policy"] != "primary" or row["threshold"] != "0.65":
            continue
        kind = row["verdict"]
        if kind == "correct":
            kind += "_" + row["action"]
        elif kind == "skipped":
            kind = "skip_absent" if row["lint_status"] == "absent" else "skip_key"
        pools[f"W2/{c}/{kind}"].append((c + "|" + row["correction_id"], row))
    for row in records((ROOT / "release/study/adjudication_votes.csv").read_bytes()):
        if row["haiku"] == row["codex"] == "corrected":
            group = "virology" if row["uid"].startswith("virology/") else "other"
            pools["W5/" + group].append((row["uid"], row))

    sample = {}
    for group, pool in pools.items():
        kind = group.split("/")[-1]
        factor = 3 if group.startswith("W2/yo/") else 1
        n = {"correct_drop": 5, "correct_relabel": 5, "skip_absent": 2 * factor,
             "skip_key": factor, "other": 6}.get(kind, len(pool))
        ordered = sorted(pool, key=lambda pair: digest(f"{seed}|sample|{group}|{pair[0]}".encode()))
        for unit, row in ordered[:n]:
            uid = "E" + digest(f"{seed}|id|{unit}".encode())[:7].upper()
            check(uid not in sample, "Duplicate sample ID")
            sample[uid] = group, len(pool), n, row
    return sample


def verify_key(key, sample):
    group, size, n, source = sample[key["ID"]]
    check((key["stratum"], int(key["N"]), int(key["n"])) == (group, size, n),
          "Sampling design changed")
    if group.startswith("W5/"):
        check(key["uid"] == source["uid"] and
              key["proposed"] == LETTERS[int(source["corrected"])] and
              key["published"] == LETTERS[int(source["published"])], "Wrong source key")
    else:
        check(all(key[k] == v for k, v in source.items()), "Wrong V1 ledger row")
        skip = key["verdict"] == "skipped"
        position = source["reference_row" if skip else "observed_row"]
        check(int(key["shown_index0"]) == float(position), "Wrong displayed row")
        check(key["shown_basis"] == ("reference_candidate" if skip else "observed_edit"),
              "Wrong display basis")


def compare(key, forms):
    """Require exact paired agreement before crediting any edit or source key."""
    if "uid" in key:
        a, b = [r["Answer"].strip().upper() for r in forms]
        if a != b:
            return "split"
        if a == key["proposed"]:
            return "support"
        if a == key["published"]:
            return "published"
        return "other" if a in set(LETTERS) else "unclear"

    fields = ["Same item"] + ["EN " + c for c in LETTERS]
    a, b = [tuple(r[k].strip().upper() for k in fields) for r in forms]
    if a != b:
        return "split"
    if a[0] == "NO":
        return "changed_meaning"
    if a[0] != "YES":
        return "unclear"
    mapping = dict(zip(LETTERS, a[1:]))
    old = mapping[key["original_en"]]
    new = mapping[key["proposed_en"]] if key["action"] == "relabel" else None
    if old not in set(LETTERS) or (new is not None and new not in set(LETTERS)):
        return "unclear"
    if old != key["original_target"]:
        return "wrong_key"
    if key["verdict"] != "skipped":
        expected = "drop" if new is None else f"{old}->{new}"
        if key["observed_change"] != expected:
            return "wrong_key"
    return "support"


def analyze(snapshot):
    hashes = json.loads((snapshot / "snapshot.json").read_text())["sha256"]
    for name, expected in hashes.items():
        check(digest((snapshot / name).read_bytes()) == expected, "Changed snapshot")
    checked = {r["ID"]: r for r in records((snapshot / "intake.csv").read_bytes())}
    pairs = defaultdict(list)
    for path in (snapshot / "returns").rglob("*.csv"):
        check(path.relative_to(snapshot).as_posix() in hashes, "Untracked response")
        for row in records(path.read_bytes()):
            pairs[row["ID"]].append(row)
    with zipfile.ZipFile(snapshot / "kit/PRIVATE-coordinator.zip") as archive:
        seed = json.loads(archive.read("sources.json"))["seed"]
        keys = records(archive.read("W2_key.csv")) + records(archive.read("W5_key.csv"))
    sample = design(seed)
    check(len(keys) == len(sample) == 138 and
          {k["ID"] for k in keys} == pairs.keys() == sample.keys() == checked.keys(),
          "Incomplete or mismatched sample")
    for key in keys:
        uid = key["ID"]
        verify_key(key, sample)
        forms = pairs[uid]
        check(len(forms) == 2 and len({r["Reviewer"].strip().lower() for r in forms}) == 2,
              "Expected two different reviewer codes")
        outcome = compare(key, forms)
        status = "disagree" if outcome == "split" else "agree"
        check(checked[uid]["pair_status"] == status, "Pair status mismatch")
        yield key, outcome


def subsets(key):
    if "uid" in key:
        return ["W5_keys", key["stratum"].replace("/", "_")]
    if key["verdict"] == "skipped":
        return ["W2_candidates"]
    return ["W2_edits", "W2_" + key["verdict"], "W2_" + key["action"]]


def summary(rows):
    totals = defaultdict(Counter)
    weights = defaultdict(Counter)
    strata = defaultdict(dict)
    for key, outcome in rows:
        for group in subsets(key):
            totals[group][outcome] += 1
            weights[group][outcome] += Fraction(int(key["N"]), int(key["n"]))
            strata[group][key["stratum"]] = int(key["N"]), int(key["n"])
    for group, size in (("W2_edits", 2151), ("W2_candidates", 234), ("W5_keys", 68)):
        check(sum(weights[group].values()) == size, "Unexpected frame size")
    categories = ["support", "changed_meaning", "wrong_key", "published", "other",
                  "split", "unclear"]
    yield ["group", "sample", *categories, "frame", "weighted_support_pct",
           "if_all_open_support_pct", "max_design_se_pp"]
    for group in sorted(totals):
        counts, w = totals[group], weights[group]
        size = sum(w.values())
        lower = w["support"] / size
        upper = lower + (w["split"] + w["unclear"]) / size
        # For independent SRS without replacement, p*(1-p) <= 1/4
        # bounds the design variance even when one item was sampled.
        variance = sum((N / size)**2 * Fraction(N - n, 4 * n * (N - 1))
                       for N, n in strata[group].values() if n < N)
        # The two action subgroups cross sampled strata. Report raw counts only.
        weighted = ["", "", "", ""] if group in {"W2_drop", "W2_relabel"} else [
            int(size), f"{float(lower)*100:.2f}", f"{float(upper)*100:.2f}",
            f"{math.ceil(math.sqrt(variance)*10000)/100:.2f}"]
        yield [group, sum(counts.values()), *(counts[k] for k in categories), *weighted]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    csv.writer(sys.stdout, lineterminator="\n").writerows(summary(analyze(args.snapshot)))
