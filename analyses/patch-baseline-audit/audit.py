"""Offline audit of private Blackwell ledgers. No embedding model or network needed."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")
root, data, log, out = map(Path, sys.argv[1:])
sys.path.insert(0, str(root / "analyses/patch_baselines"))
import cases

out.mkdir(exist_ok=True)
meta = json.loads((data / "manifest.json").read_text())
raw = log.read_bytes().replace(b"\r\n", b"\n")
assert b'"copies": 22, "rows": 2148' in raw


def sha(path, text=False):
    blob = path.read_bytes()
    return hashlib.sha256(blob.replace(b"\r\n", b"\n") if text else blob).hexdigest()


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def num(s):
    if s == "":
        return None
    assert float(s).is_integer()
    return int(float(s))


def save(name, rows):
    with (out / name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


for file in ["development.csv", "summary.csv"]:
    name = file.encode()
    h, body = raw.split(b"TABLE " + name + b" ")[1].split(b"END_TABLE " + name)[0].split(b"\n", 1)
    assert sha(data / file) == h.decode() and body == (data / file).read_bytes()
assert json.loads(raw.split(b"GERMAN ")[1].splitlines()[0]) == meta["thresholds"]
pins = json.loads((root / "analyses/blackwell_probe/pins.json").read_text())
assert set(meta["models"]) == set(pins)
for name, info in meta["models"].items():
    pin = pins[name]
    assert info["revision"] == pin["rev"] and info["files"] == pin["files"]
    assert info["repo"] == pin["repo"].replace("/", "--")
    assert info["recipe"] == sha(root / "analyses/patch_baselines/vectors.py", True)
assert sha(cases.REF, True) == meta["review"]
snap, can, full, primary = cases.inputs()
cases.read_copy(snap, can, "de")
copies = cases.prepare(snap, can, full)
assert meta["snapshot"] == snap.used and len(snap.used) == 20
assert meta["content"] == {k: cases.content_hash(v[0]) for k, v in copies.items()}
assert len(copies) == 22
print("Inputs and model provenance verified", flush=True)

old = {(r["config"], r["threshold"], r["policy"], r["correction_id"]): r
       for r in read(root / "analyses/patch-precision/results/heldout_ledger.csv")}
summary = list(read(data / "summary.csv"))
group = lambda r: (r["config"], r["method"], r["setting"], r["policy"])
pending = {(*group(r), r["action"]): r for r in summary}
assert len(pending) == len(summary) == 2148
diffs, flags, counts, discord = [], [], Counter(), []
for cfg, (d, ids, truth) in copies.items():
    seen = defaultdict(set)
    destinations = defaultdict(set)
    stats = defaultdict(Counter)
    result = defaultdict(dict)
    answers = list(d.answer_idx)
    for r in read(data / (cfg + ".csv")):
        assert r["config"] == cfg
        g = group(r)
        _, method, setting, policy = g
        u = r["uid"]
        assert u not in seen[g]
        seen[g].add(u)
        t = truth[u]
        assert (r["known"], r["basis"], r["action"], num(r["expected"]), num(r["key"])) == (
            str(t["known"]), t["basis"], t["action"], t["row"], t["key"])
        row, new, old_key = map(num, [r["row"], r["new"], r["old"]])
        if row is not None:
            assert 0 <= row < len(d) and row not in destinations[g]
            destinations[g].add(row)
            assert old_key == answers[row]
        else:
            assert old_key is None and new is None
        if method == "id":
            assert row == ids.get(u)
        if method == "id_missing":
            assert row is None
        if r["tau"]:
            assert float(r["tau"]) == meta["thresholds"][method.removesuffix("_aligned")][setting]
        edited = old_key != new
        assert str(edited) == r["edited"] and edited == (r["status"] == "UNFORWARDED")
        wrong = t["known"] and row is not None and t["row"] != row
        assert r["wrong_link"] == (str(wrong) if t["known"] and row is not None else "")
        if not edited:
            verdict = "absent_ok" if t["known"] and t["row"] is None else "skipped"
        elif not t["known"]:
            verdict = "unresolved"
        elif wrong:
            verdict = "wrong_question"
        else:
            verdict = "correct" if new == t["key"] else "wrong_option"
        assert verdict == r["outcome"], r
        assert not edited or (new is None) == (r["action"] == "drop")
        if wrong or verdict in ("wrong_option", "unresolved"):
            flags.append(r)
        counts[policy] += 1
        counts["wrong_link_no_edit"] += int(wrong and not edited)
        for act in ("all", r["action"]):
            k = (*g, act)
            assert r["tau"] == pending[k]["tau"] and meta["content"][cfg] == pending[k]["content"]
            c = stats[k]
            c.update(requests=1, edits=edited, wrong_links=wrong, unknown=not t["known"])
            c[verdict] += 1
            c[r["status"]] += 1
        result[method, setting, policy][u] = (verdict, row, new, r["status"])
        if method == "v1" and setting in ("shipped", "frozen") and cfg in {x for pair in cases.H.LANGS for x in pair}:
            prev = old.pop((cfg, r["tau"], policy, u), None)
            before = prev["verdict"] if prev else "omitted"
            if prev and edited:
                assert num(prev["observed_row"]) == row, (prev,r)
            if before != ("incorrect" if verdict.startswith("wrong_") else verdict):
                diffs.append(dict(config=cfg, threshold=r["tau"], policy=policy, uid=u, prior=before,
                                  current=verdict, observed=row, reference=t["row"], previous_note=prev["note"] if prev else ""))
    for g, uids in seen.items():
        assert uids == (primary if g[-1] == "primary" else set(truth))
    for (m, s, p), items in result.items():
        if p == "primary":
            assert all(result[m,s,"full"][u] == v for u,v in items.items())
        if m.endswith("_aligned"):
            assert all(result[m[:-8],s,p][u][1] == v[1] for u,v in items.items())
        if m == "v1" or s not in ("fixed","frozen"):
            continue
        for u, v in items.items():
            w = result["v1","frozen",p][u]
            if v[:3] != w[:3]:
                discord.append(dict(config=cfg, policy=p, uid=u, method=m, action=truth[u]["action"],
                                    reference=truth[u]["row"], baseline=v[0], baseline_row=v[1], baseline_key=v[2],
                                    v1=w[0], v1_row=w[1], v1_key=w[2]))
    for k, c in stats.items():
        expected = pending.pop(k)
        resolved = c["edits"] - c["unresolved"]
        for key, val in list(expected.items())[7:]:
            if key == "precision":
                assert (float(val) if val else None) == (c["correct"]/resolved if resolved else None)
            elif key == "correct_per_request":
                assert float(val) == c["correct"]/c["requests"]
            else:
                assert int(val) == c[key], (k,key,val,c)
assert not pending and not old
save("legacy-differences.csv", diffs)
save("flagged.csv", flags)
save("pairwise.csv", discord)
# Compare original-file edits to the earlier paired audit separately from verdicts.
paired = list(read(root / "analyses/translated-patches/results/paired_ledger.csv"))
changes = []
pairs = Counter()
for cfg in ("zh","ZH-CN","ko","KO-KR"):
    curr = {(r["uid"],r["policy"],r["method"],r["tau"]): r
            for r in read(data / (cfg+".csv")) if r["setting"] in ("fixed","frozen","shipped")}
    for orig in paired:
        if orig["config"] != cfg:
            continue
        for method, prefix, tau in [("v1","lint_",orig["threshold"]), ("id","id_only_","")]:
            r = curr[orig["source_id"],orig["policy"],method,tau]
            old_op = orig[prefix+"observed_edit"]
            new_op = r["action"] if r["edited"] == "True" else "none"
            if old_op == "relabel":
                assert "ABCD"[num(r["new"])] == orig[prefix+"new_key"]
            same = (old_op == new_op and num(orig[prefix+"row_0based"]) == num(r["row"]))
            pair = (orig[prefix+"outcome"], r["outcome"],same)
            pairs[pair] += 1
            if not same or (pair[0]=="correct_edit" and pair[1]!="correct"):
                changes.append(dict(config=cfg,policy=r["policy"],threshold=orig["threshold"],
                                    method=method,uid=r["uid"],prior=pair[0],current=pair[1],
                                    same_row_and_action=same, basis=r["basis"]))
assert all(same for (_, _, same) in pairs)
assert len(changes) == 166 and all(r["basis"] == "disputed" and r["current"] == "unresolved" for r in changes)
assert len(paired)==5712
save("paired-differences.csv", changes)
report = dict(paired_checks=sum(pairs.values()), paired_changes=len(changes), rows=dict(counts), summary=len(summary), flagged=len(flags), legacy_differences=len(diffs),
              pairwise=len(discord), hashes={f.name: sha(f) for f in sorted(data.iterdir())})
(out / "audit.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
print(pairs)
print(counts, len(flags), len(diffs), len(discord))
