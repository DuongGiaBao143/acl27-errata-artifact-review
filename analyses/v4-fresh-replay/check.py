"""Post-run diagnostics. Read-only. Use the same pins and V4 as the primary replay."""
import argparse
import csv
import random
import tempfile
from collections import Counter
from pathlib import Path

import replay as r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--cache", type=Path, default=r.ROOT / "tmp/p0qa/new-holdout")
    p.add_argument("--replica", type=Path)
    args = p.parse_args()
    published = r.HERE / "results.csv"
    if args.replica:
        r.check(published.read_bytes().replace(b"\r\n", b"\n") ==
                args.replica.read_bytes().replace(b"\r\n", b"\n"), "Replay changed")
    with published.open(encoding="utf-8", newline="") as stream:
        stats = {(x["case"], x["method"]): x for x in csv.DictReader(stream)}
    r.check(len(stats) == 37, "Missing runs")
    for (case, method), row in stats.items():
        r.check(sum(int(row[k]) for k in ["eligible", "unchanged", "unknown", "duplicate", "unsafe"])
                == int(row["rows"]), "Cohort size")
        if method != "V4":
            continue
        r.check(all(int(row[k]) == 0 for k in ("repeat_changed", "repeat_live", "unchanged_changed",
                                              "duplicate_changed", "unknown_changed")), case)
        if (case, "guarded_rekey") in stats:
            base = stats[case, "guarded_rekey"]
            r.check(all(row[k] == base[k] for k in ("complete", "unknown_changed", "duplicate_changed")),
                    "Baseline difference")
    data = r.read_inputs(args.cache, False)
    a, b, c = [r.index(data[t]) for t in ("lcrEarly0", "lcr0", "lcr1")]
    diff = [k for k in a if b[k] != c[k] and r.norm(a[k]["question"]) != r.norm(b[k]["question"])]
    r.check(diff == ["21"], "Older-copy mismatch")
    r.check(a["21"]["question"].replace("\u201a\u00c4\u00f4", "\u2019") == b["21"]["question"],
            "Unexpected encoding difference")
    print("AA-LCR 21   encoding drift confirmed")
    counts = Counter(r.norm(x["question"]) for x in data["qasc0"])
    r.check(Counter(counts.values()) == {1: 865, 2: 26, 3: 3}, "Repeated stem counts")
    print("QASC   61 rows share 29 normalized stems")
    with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
        folder = Path(tmp).resolve()
        engine, adapter = r.frozen(args.archive, folder)
        rows, patches, goals, roles, native = r.injected(data["csqa0"], adapter, "replace")
        rng = random.Random(20261214)
        rng.shuffle(rows)
        rng.shuffle(patches)
        out, _, _ = r.run(engine, rows, patches, folder)
        mismatches = []
        for row in out:
            i = row["audit"]
            q, options, gold = goals[i]
            restored = adapter.restore(*native[i], row)
            if restored in (goals[i], native[i]):
                continue
            _, choices, key = restored
            r.check(choices == native[i][1] and key != gold and
                    r.norm(options[gold]) == r.norm(options[key]), "Unexpected failure type")
            mismatches.append(i)
        r.check(len(mismatches) == 6, "Replacement mismatch count")
        print("CommonsenseQA   six rekeys leave injected markers in place, zero-based rows", sorted(mismatches))
    print("Aggregate and mechanism checks passed")


if __name__ == "__main__":
    main()
