"""Read the two private exports once per packet and publish anonymous counts only."""
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import intake as x

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RELEASE = ROOT / "release"
sys.path.insert(0, str(RELEASE / "reproduce"))
from verify_human import summarize


def read_packets(home):
    freeze = json.loads((home / "freeze.json").read_text(encoding="utf-8"))
    for name, key in [("manifest.csv", "manifest"), ("key.csv", "key"), ("paired.csv", "ledger")]:
        x.require(x.sha((home / name).read_bytes()) == freeze[key], "Frozen file changed")
    x.require(x.sha((HERE / "protocol.md").read_bytes()) == freeze["protocol"], "Protocol changed")
    manifest = x.unique([(r["code"], r) for r in x.csvrows(home / "manifest.csv")])
    keys = defaultdict(dict)
    for k in x.csvrows(home / "key.csv"):
        group = keys[k["code"]]
        x.require(k["blind"] not in group, "Duplicate assignment")
        group[k["blind"]] = k
    x.require(set(keys) == set(manifest), "Unexpected packets")
    pairs = set()
    for row in manifest.values():
        page = (home.parent / row["file"]).read_bytes()
        x.require(x.sha(page) == row["sha256"], "Packet changed")
        packet = json.loads(page.decode("utf-8").split('id="packet">')[1].split("</script>")[0])
        x.require({r["id"] for r in packet["items"]} == set(keys[row["code"]]), "Packet IDs changed")
        if row["phase"] == "T1":
            pairs.update(json.dumps([r["en"], r["target"]]) for r in packet["items"])
    versions = defaultdict(list)
    for p in sorted((home / "locked").glob("*.json")):
        blob = p.read_bytes()
        x.require(x.sha(blob) == p.stem, "Archived file changed")
        d = x.validate(blob, manifest, keys)
        versions[d["code"]].append(d)
    inbox = [x.validate(p.read_bytes(), manifest, keys) for p in (home / "inbox").glob("*.json")]
    selected = x.unique([(d["code"], d) for d in inbox])
    x.require(set(versions) == set(selected) == set(keys), "Incomplete archive")
    changes = Counter()
    units = defaultdict(dict)
    for code, pair in versions.items():
        x.require(len(pair) == 2 and selected[code] in pair, "Expected matching archived export")
        for bid, k in keys[code].items():
            a, b = [d["answers"][bid] for d in pair]
            scored = lambda r: {n: v for n, v in r.items() if n != "reason"}
            x.require(scored(a) == scored(b), "Conflicting coded responses")
            phase = k["phase"]
            changes[phase] += int(a["reason"] != b["reason"])
            slot = phase + k["reader"]
            unit = units[k["unit"]]
            x.require(slot not in unit and manifest[code]["phase"] == phase, "Invalid slot")
            unit[slot] = k, a
    return units, dict(forms=Counter(m["phase"] for m in manifest.values()), reason_changes=changes), len(pairs)


def aggregate(home=x.HOME):
    units, audit, distinct_pairs = read_packets(home)
    frame = {(p["config"], p["uid"]): p for p in x.csvrows(home / "paired.csv")}
    population = Counter((p["pattern"], p["action"]) for p in frame.values())
    source, transfer = {}, []
    slots = {s: Counter() for s in "AB"}
    by_group = defaultdict(Counter)
    for group in units.values():
        if "KA" in group:
            x.require(set(group) == {"KA", "KB"}, "Incomplete key pair")
            k = group["KA"][0]
            votes = [group[slot][1]["answer"] for slot in ("KA", "KB")]
            codes = {k["proposed"]: "proposal", k["source_key"]: "published", "NONE": "none"}
            outcome = sorted(codes.get(v, "other") for v in votes)
            x.require(k["uid"] not in source, "Duplicate source")
            source[k["uid"]] = "_".join(outcome)
            continue
        order = ("T1A", "T1B", "T2A", "T2B")
        x.require(set(group) == set(order), "Incomplete transfer")
        k = group["T1A"][0]
        for field in ("cfg", "uid", "pattern", "source_key", "target_key", "proposed", "old_wave"):
            x.require(all(r[field] == k[field] for r, _ in group.values()), "Inconsistent assignment")
        p = frame[k["cfg"], k["uid"]]
        x.require(p["pattern"] == k["pattern"] and (k["proposed"] == "DROP") == (p["action"] == "drop"),
                  "Frame mismatch")
        a, b, c, d = [group[s][1] for s in order]
        status, t1, t2 = x.pair_status(k, a, b, c, d)
        for side, vote in zip("AB", (c, d)):
            slots[side][vote["apply"]] += 1
        counts = by_group[p["pattern"], p["action"]]
        counts[status] += 1
        counts.update(dict(t1_match=int(t1), t2_match=int(t2),
                           both_apply=int(c["apply"] == d["apply"] == "APPLY")))
        transfer.append((k, status))
    overlap = [(k, result) for k, result in transfer if k["uid"] in source]
    auto = [(k, r) for k, r in overlap if k["pattern"] == "agree"]
    cross = dict(edits=len(overlap), sources=len({k["uid"] for k, _ in overlap}),
                 auto_transfer=Counter(r for _, r in auto),
                 auto_source=Counter(source[k["uid"]] for k, _ in auto))
    groups = {}
    for (pattern, action), N in sorted(population.items()):
        counts = by_group[pattern, action]
        groups.setdefault(pattern, {})[action] = dict(N=N, **{s: counts[s] for s in
            ("support", "adverse", "open", "t1_match", "t2_match", "both_apply")})
    prior = x.csvrows(HERE.parent / "human-validation/results/comparison.csv")
    first = {r["group"]: {k: int(r[k]) for k in ("sample", "support", "changed_meaning", "wrong_key",
             "published", "other", "split", "unclear")} for r in prior}
    weighted = {r["group"]: [int(100 * Decimal(r[k])) for k in
                ("weighted_support_pct", "if_all_open_support_pct", "max_design_se_pp")]
                for r in prior if r["group"] in ("W2_edits", "W2_candidates", "W5_keys")}
    return dict(first=first, first_weighted_bp=weighted, distinct_pairs=distinct_pairs,
                archive=audit, transfer=groups, source=Counter(source.values()),
                overlap=cross, decisions=slots, sampled_sources=len({k["uid"] for k, _ in transfer}),
                prior_requests=sum(k["old_wave"] == "True" for k, _ in transfer))


if __name__ == "__main__":
    data = aggregate()
    summarize(data)
    (RELEASE / "study/human_validation.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
