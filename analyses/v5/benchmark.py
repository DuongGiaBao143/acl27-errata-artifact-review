"""Paired replay. Every metric uses order-preserving native outputs."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import random
import sys
import tempfile

import numpy as np
from rapidfuzz import process, fuzz
from cases import WORK, HERE, LEGACY, ARCHIVE, SEED, get_data, legacy_check, scenarios
from vectors import load_cache
from encoder import matrix
import v5

sys.path.insert(0, str(LEGACY))
import replay as old


def project(adapter, row):
    if "choices" in row:
        return adapter.project(row["question"], row["choices"], row["gold"])
    return old.qa(row["question"], row["answer"])


def legacy(adapter, script, temp, rows, edits, method):
    feed = [dict(project(adapter, row), audit=j) for j, row in enumerate(rows)]
    ledger = [old.record(j, old.qa(p["before"]["question"], v5.answer(p["before"])),
                         old.qa(p["after"]["question"], v5.answer(p["after"]))) for j, p in enumerate(edits)]
    if method in ("lookup", "guarded"):
        res = old.baseline(feed, ledger, method == "guarded")
    else:
        res, _, _ = old.run(script, feed, ledger, temp)
    if sorted(r["audit"] for r in res) != list(range(len(rows))):
        raise ValueError("Legacy row addition, deletion or collision")
    out = list(rows)
    for r in res:
        j = r["audit"]
        before = rows[j]
        if "choices" in before:
            try:
                q, c, g = adapter.restore(before["question"], before["choices"], before["gold"], r)
                out[j] = dict(question=q, choices=c, gold=g)
            except ValueError:
                out[j] = None
        elif r["correct_answers"] != [r["best_answer"]] or r["incorrect_answers"] != []:
            out[j] = None
        else:
            out[j] = dict(question=r["question"], answer=r["best_answer"])
    return out


def native_base(rows, edits, ids, method, embeddings):
    # Stable ID is available only to the ID baseline. Other methods link on text.
    texts = [r["question"] for r in rows]
    queries = [p["before"]["question"] for p in edits]
    if method == "option_set":
        by_values = defaultdict(list)
        for j, row in enumerate(rows):
            by_values[tuple(sorted(row["choices"]))].append(j)
        winners = []
        for edit in edits:
            matches = by_values[tuple(sorted(edit["before"]["choices"]))]
            winners.append(matches[0] if len(matches) == 1 else -1)
    elif method == "id":
        pos = {k: i for i, k in enumerate(ids)}
        winners = [pos[p["id"]] for p in edits]
    else:
        if method == "fuzzy":
            sims = process.cdist(list(map(old.norm, queries)), list(map(old.norm, texts)),
                                 scorer=fuzz.ratio) / 100
        else:
            sims = matrix(embeddings, queries, texts)
        winners = [int(row.argmax()) if row.max() >= .80 else -1 for row in sims]
    out = list(rows)
    claims = Counter(winners)
    for p, j in zip(edits, winners):
        if j == -1 or claims[j] != 1:
            continue
        a, b, row = p["before"], p["after"], rows[j]
        q = b["question"] if b["question"] != a["question"] else row["question"]
        if "choices" not in b:
            out[j] = dict(question=q, answer=b["answer"])
        elif method in ("aligned", "option_set"):
            options = list(row["choices"])
            if (v5.answer(row) != v5.answer(a) or sorted(options) != sorted(a["choices"]) or
                    len(set(map(old.norm, options))) != len(options)):
                continue
            if a["choices"] == b["choices"]:
                out[j] = dict(row, question=q, gold=options.index(v5.answer(b)))
            else:
                options[row["gold"]] = v5.answer(b)
                out[j] = dict(row, question=q, choices=options)
        elif a["choices"] == b["choices"]:
            out[j] = dict(row, question=q, gold=b["gold"])
        else:
            opts = list(row["choices"])
            opts[b["gold"]] = v5.answer(b)
            out[j] = dict(row, question=q, choices=opts)
    return out


def evaluate(rows, result, truth, roles):
    if len(result) != len(rows):
        raise ValueError("Different output length")
    m = Counter()
    flags = []
    for x, y, target, role in zip(rows, result, truth, roles, strict=True):
        eligible = role == "eligible"
        changed = x != y
        m["eligible" if eligible else "protected"] += 1
        m["edits"] += changed
        m["invalid"] += y is None
        m["harm"] += not eligible and changed
        m["wrong"] += eligible and changed and y != target
        m["complete"] += eligible and y == target and changed
        m["miss"] += eligible and not changed
        flags.append(int(eligible and y == target and changed))
    if m["complete"] + m["miss"] + m["wrong"] != m["eligible"]:
        raise ValueError("Invalid counts")
    div = lambda n, d: round(100*n/d, 3) if d else ""
    stats = {k: m[k] for k in ["eligible", "complete", "miss", "wrong", "invalid", "protected", "harm", "edits"]}
    stats.update(rate=div(m["complete"], m["eligible"]), precision=div(m["complete"], m["edits"]),
                 coverage=div(m["eligible"]-m["miss"], m["eligible"]), false_edit=div(m["harm"], m["protected"]))
    return stats, flags


def run(name, cases, embeddings, temp, script, adapter):
    shuffle = random.Random(SEED)
    indexed = list(enumerate(cases))
    shuffle.shuffle(indexed)
    ids = [str(i) for i, _ in indexed]
    rows, _, _, truth, roles = zip(*(z for i, z in indexed))
    rows = list(rows)
    edits = [dict(id=str(i), before=a, after=b) for i, (_, a, b, _, role) in enumerate(cases) if role != "unchanged"]
    shuffle.shuffle(edits)
    methods = ["V5", "no_encoder", "V1", "V4", "lookup", "id", "fuzzy", "embedding", "aligned"]
    if "choices" in rows[0]:
        methods.append("option_set")
    if name.endswith(("_rekey", "_mixed", "_drift")):
        methods.append("guarded")
    if name == "unsafe":
        methods.append("unapproved")
    v5flags = []
    for method in methods:
        details = {}
        if method in ("V5", "no_encoder", "unapproved"):
            vec = None if method == "no_encoder" else embeddings
            result, report = v5.apply(rows, edits, approved=method != "unapproved", vectors=vec)
            decisions = Counter(r["action"] for r in report)
            details = {k: decisions[k] for k in ("AUTO", "REVIEW", "SKIP")}
            if method == "V5":
                again, _ = v5.apply(result, edits, approved=True, vectors=embeddings)
                details["repeat_edits"] = sum(x != y for x, y in zip(again, result))
                details["reasons"] = json.dumps(Counter(r["reason"] for r in report), sort_keys=True)
                for cutoff in (.84, .90, .95, .99, 1.):
                    filtered = list(rows)
                    for d in report:
                        if d["action"] == "AUTO" and d["score"] >= cutoff:
                            filtered[d["row"]] = result[d["row"]]
                    sm, _ = evaluate(rows, filtered, truth, roles)
                    yield "curve", dict(case=name, threshold=cutoff, **sm)
        elif method in ("V1", "V4", "lookup", "guarded"):
            result = legacy(adapter, old.V1 if method == "V1" else script, temp, rows, edits, method)
        else:
            result = native_base(rows, edits, ids, method, embeddings)
        stats, flags = evaluate(rows, result, truth, roles)
        if method == "V5":
            v5flags = flags
            print(name, stats, details, flush=True)
        stats.update(v5_wins=sum(a>b for a,b in zip(v5flags,flags)),
                     v5_losses=sum(a<b for a,b in zip(v5flags,flags)))
        yield "results", dict(case=name, method=method, **stats, **details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=["dev", "validation", "test"])
    choice = p.parse_args().split
    legacy_check()
    data = get_data(choice)
    embeddings = load_cache(choice, data)
    tables = defaultdict(list)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        from pathlib import Path
        folder = Path(tmp)
        script, adapter = old.frozen(ARCHIVE, folder)
        for name, cases in scenarios(data):
            for key, row in run(name, cases, embeddings, folder, script, adapter):
                tables[key].append(row)
    legacy_check()
    for key, rows in tables.items():
        with (HERE/f"{choice}_{key}.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r)), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
