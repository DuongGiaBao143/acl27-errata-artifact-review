"""Recompute the fixed-response SVAMP and CMIMC comparisons from binary grades."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


EXPECTED = {
    "svamp": (25, 273, 1, {"chal-850", "chal-566", "chal-907"}, (6663, 6719, 65, 9)),
    "cmimc": (35, 39, 4, {"7"}, (4266, 4238, 10, 38)),
}
COLUMNS = ("benchmark", "model", "item", "trial", "old", "revised", "key_changed")


def verify_external_keys(study_dir):
    panels = {k: defaultdict(dict) for k in EXPECTED}
    with (Path(study_dir) / "external_key_grades.csv").open(encoding="utf8", newline="") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader)) != COLUMNS:
            raise ValueError("Unexpected external-key ledger schema")
        for benchmark, model, item, trial, old, new, changed in reader:
            if benchmark not in panels or any(b not in ("0", "1") for b in (old, new, changed)):
                raise ValueError("Unexpected benchmark or value in a binary column")
            pair = (item, int(trial))
            rows = panels[benchmark][model]
            if pair in rows:
                raise ValueError("Duplicate benchmark, model, item and trial")
            rows[pair] = tuple(map(int, (old, new, changed)))

    summary = {}
    for bench, (models, questions, trials, changed_keys, expected) in EXPECTED.items():
        panel = panels[bench]
        if len(panel) != models:
            raise ValueError(f"{bench}: model count differs")
        item_set = {item for item, _ in next(iter(panel.values()))}
        if len(item_set) != questions or (bench == "cmimc" and item_set != {str(i) for i in range(1, 41)} - {"23"}):
            raise ValueError(f"{bench}: unexpected question set")
        pairs = {(q, t) for q in item_set for t in range(trials)}
        totals = Counter()
        deltas = []
        for rows in panel.values():
            if set(rows) != pairs:
                raise ValueError(f"{bench}: item or trial coverage differs across models")
            net = 0
            for (q, t), (old, new, changed) in rows.items():
                if changed != (q in changed_keys) or (not changed and old != new):
                    raise ValueError(f"{bench}: changed tag or unchanged-key verdict mismatch on {q}")
                totals.update({"old": old, "new": new, "plus": int(new > old), "minus": int(old > new)})
                net += new - old
            deltas.append(net)
        if tuple(totals[k] for k in ("old", "new", "plus", "minus")) != expected:
            raise ValueError(f"{bench}: aggregate gains and losses differ")
        n = models * questions * trials
        summary[bench] = {
            "models": models, "questions": questions, "trials_per_question": trials,
            "replaced_keys": len(changed_keys), "responses": n,
            "old_correct": totals["old"], "revised_correct": totals["new"],
            "gained": totals["plus"], "lost": totals["minus"],
            "old_pct": 100 * totals["old"] / n, "revised_pct": 100 * totals["new"] / n,
            "mean_delta_pp": 100 * sum(deltas) / n,
            "max_abs_delta_pp": 100 * max(map(abs, deltas)) / (questions * trials),
        }
    return summary


if __name__ == "__main__":
    study = Path(__file__).resolve().parent.parent / "study"
    print(json.dumps(verify_external_keys(study), indent=2))
