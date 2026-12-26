"""Reconcile aggregate counts against the declared splits and paired comparisons."""
import csv
import sys
from collections import Counter
from cases import HERE, get_data, legacy_check, scenarios, verify_freeze


def require(test, detail):
    if not test:
        raise ValueError(detail)


def table(split, kind, field):
    records = {}
    with (HERE / f"{split}_{kind}.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["case"], row[field])
            require(key not in records, key)
            records[key] = row
    return records


def check(split):
    data = get_data(split)
    results = table(split, "results", "method")
    curve = table(split, "curve", "threshold")
    counts = Counter()
    for tag, cases in scenarios(data):
        roles = Counter(t[-1] for t in cases)
        n, m = roles["eligible"], len(cases)-roles["eligible"]
        methods = {"V1", "V4", "V5", "no_encoder", "lookup", "aligned", "id", "fuzzy", "embedding"}
        if "choices" in cases[0][0]:
            methods.add("option_set")
        if tag.endswith(("_rekey", "_drift", "_mixed")):
            methods.add("guarded")
        if tag == "unsafe":
            methods.add("unapproved")
        v = results[tag, "V5"]
        require(int(v["AUTO"]) == int(v["edits"]), tag)
        require(sum(int(v[x]) for x in ("AUTO","REVIEW","SKIP")) == len(cases)-roles["unchanged"], tag)
        for method in methods:
            row = results[tag, method]
            c, w, h, miss = [int(row[x]) for x in ("complete","wrong","harm","miss")]
            require(c+w+miss == n == int(row["eligible"]) and h <= m == int(row["protected"]), (tag,method))
            require(int(row["edits"]) == c+w+h, (tag,method))
            require(c+int(row["v5_wins"])-int(row["v5_losses"]) == int(v["complete"]), (tag,method))
            for field, num, den in [("precision", c, c+w+h), ("rate", c, n), ("coverage", c+w, n),
                                    ("false_edit", h, m)]:
                require(row[field] == (str(round(100*num/den,3)) if den else ""), (tag,field))
        edits = int(v["edits"])
        for t in ["0.84", "0.9", "0.95", "0.99", "1.0"]:
            r = curve[tag,t]
            require(int(r["edits"]) <= edits, tag)
            if t == "0.84":
                require(all(r[k] == v[k] for k in r if k != "threshold"), tag)
            edits = int(r["edits"])
        counts.update(runs=len(methods), cohorts=1, repeated=int(v["repeat_edits"]))
    require(counts["runs"] == len(results) and counts["cohorts"]*5 == len(curve), split)
    print(split, dict(counts))


if __name__ == "__main__":
    legacy_check()
    if (HERE/"freeze.json").exists():
        verify_freeze()
    for part in sys.argv[1:] or ("dev","validation"):
        check(part)
