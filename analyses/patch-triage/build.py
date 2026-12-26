"""Rebuild every aggregate in results/ from the private ledgers and forms.

Private inputs are read into memory only. Outputs hold counts, rates, dates and
public correction IDs, never benchmark text, reviewer codes or item-level labels.
Run from the repository root (Windows, the account that made the backup):

  uv run --no-project --python 3.12 --with pandas --with pyarrow --with scipy \
      python analyses/patch-triage/build.py --files <artifacts> --archive <snapshot>/artifact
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
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "analyses/human-validation")]
import compare as C
from provenance import STATUS, audit, check, table
from triage import COLUMNS, METHODS, NATURAL, OUTCOMES, decide, edit, flat, number, tally

STRESS = ("shuffle", "subset", "permuted")


# ---------------------------------------------------------------- ledgers
def ledgers(path):
    """{(config, method, policy): {uid: row}} for ID, V1 and the missing-ID control."""
    data = defaultdict(dict)
    with zipfile.ZipFile(path) as z:
        hashes = json.loads(z.read("audit/audit.json"))["hashes"]
        manifest = json.loads(z.read("comparison/manifest.json"))
        configs = (*NATURAL, "zh", "ko", *(f"{c}_{s}" for c in ("zh", "ko") for s in STRESS))
        for cfg in configs:
            blob = z.read(f"comparison/{cfg}.csv")
            check(C.digest(blob) == hashes[cfg + ".csv"], f"Ledger {cfg} changed since the audit")
            for r in table(blob):
                name = {"id": "id", "id_missing": "missing"}.get(r["method"])
                if r["method"] == "v1" and r["setting"] in ("frozen", "shipped"):
                    name = "v1@" + r["tau"]
                if name is None:
                    continue
                row = dict(uid=r["uid"], outcome=r["outcome"], status=r["status"], action=r["action"],
                           edited=r["edited"] == "True", known=r["known"] == "True",
                           **{k: number(r[k]) for k in ("row", "old", "new", "expected", "key")})
                edit(row)
                group = data[cfg, name, r["policy"]]
                check(r["uid"] not in group, "Duplicate request")
                group[r["uid"]] = row
    primary = set(data["bn", "id", "primary"])
    full = set(data["bn", "id", "full"])
    check(len(primary) == 341 and len(full) == 373 and primary < full, "Unexpected request sets")
    for (cfg, name, policy), rows in data.items():
        check(set(rows) == (primary if policy == "primary" else full), "Missing requests")
        used = [r["row"] for r in rows.values() if r["row"] is not None]
        check(len(used) == len(set(used)), f"Two requests share a row in {cfg}/{name}")
    return data, manifest


def stale_rows(data, manifest, archive, cfg, condition):
    """Replay a join by row numbers recorded before the copy was reordered.

    The ledgers move IDs together with their rows, so they never test a stale
    position. This repeats the audited seeds and applies the V1 write rule.
    """
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(ROOT / "artifact/code"))
    import errata_lint

    used = {k.replace("\\", "/").split("artifact/")[-1]: v for k, v in manifest["snapshot"].items()}

    def read(name):
        blob = (archive / name).read_bytes()
        check(C.digest(blob) == used[name], f"{name} does not match the audited snapshot")
        return pd.read_parquet(io.BytesIO(blob))

    position = {u: i for i, u in enumerate(read("data/items/canonical.parquet").uid)}
    d = errata_lint.detect(read(f"data/raw/CohereForAI__Global-MMLU/{cfg}/test-00000-of-00001.parquet"))
    d["choices"] = d.choices.map(lambda options: list(map(str, options)))
    order = np.random.RandomState(421).permutation(len(d))
    if condition == "subset":
        order = order[np.random.RandomState(422).rand(len(order)) >= .2]
    out = d.iloc[order].reset_index(drop=True)
    text = out[["subject", "question", "choices", "answer_idx"]].to_json(orient="values", force_ascii=False)
    check(C.digest(text.encode()) == manifest["content"][f"{cfg}_{condition}"], "Perturbed copy differs")
    answers = [int(a) for a in out.answer_idx]
    result = {}
    for uid, r in data[cfg, "id", "full"].items():
        check(r["edited"], "The natural ID join must supply every English key")
        truth = data[f"{cfg}_{condition}", "id", "full"][uid]
        j = position[uid] if position[uid] < len(answers) else None
        key = new = answers[j] if j is not None else None
        status = "absent" if j is None else "changed"
        if j is not None and key == r["old"]:
            status, new = "UNFORWARDED", r["new"]
        elif j is not None and r["action"] == "relabel" and key == r["new"]:
            status = "forwarded"
        edited = status == "UNFORWARDED"
        if not edited:
            outcome = "absent_ok" if truth["known"] and truth["expected"] is None else "skipped"
        elif not truth["known"]:
            outcome = "unresolved"
        elif j != truth["expected"]:
            outcome = "wrong_question"
        else:
            outcome = "correct" if new == truth["key"] else "wrong_option"
        result[uid] = dict(truth, row=j, old=key, new=new, status=status, edited=edited, outcome=outcome)
    return result


def pairs(v1, direct, action="all"):
    return [(v1[u], direct[u]) for u in sorted(v1) if action in ("all", v1[u]["action"])]


def cohorts(data, stale):
    """Yield (cohort, copy, request policy, paired rows)."""
    names = {"shuffle": "shuffled_ids_kept", "subset": "shuffled_20pct_removed_ids_kept",
             "permuted": "subset_options_permuted_ids_kept"}
    for policy in ("primary", "full"):
        for cfg in NATURAL:
            yield "natural_7", cfg, policy, pairs(data[cfg, "v1@0.65", policy], data[cfg, "id", policy])
        for cfg in ("zh", "ko"):
            yield "zh_ko_natural", cfg, policy, pairs(data[cfg, "v1@0.65", policy], data[cfg, "id", policy])
            for s in STRESS:
                v1 = data[f"{cfg}_{s}", "v1@0.65", policy]
                yield names[s], cfg, policy, pairs(v1, data[f"{cfg}_{s}", "id", policy])
                yield f"ids_missing_{s}", cfg, policy, pairs(v1, data[f"{cfg}_{s}", "missing", policy])
                if (cfg, s) in stale:
                    yield f"stale_row_numbers_{s}", cfg, policy, pairs(v1, {u: stale[cfg, s][u] for u in v1})


def policy_tables(data, stale):
    pooled = {}
    for cohort, cfg, policy, rows in cohorts(data, stale):
        for scope in ("ALL", cfg):
            pooled.setdefault((cohort, scope, policy), []).extend(rows)
    summary, detail = [], []
    for (cohort, scope, policy), rows in pooled.items():
        if scope == "ALL" or cohort != "natural_7":
            counts = tally(rows)
            summary += [dict(cohort=cohort, copy=scope, request_policy=policy, method=m, **flat(counts[m], m))
                        for m in METHODS]
        if cohort == "natural_7":
            for action in ("all", "drop", "relabel"):
                counts = tally([p for p in rows if action in ("all", p[0]["action"])])
                detail += [dict(copy=scope, request_policy=policy, action=action, method=m, **flat(counts[m], m))
                           for m in METHODS]
    return summary, detail


def thresholds(data):
    rows, moves = [], {}
    for policy in ("primary", "full"):
        for tau in ("0.62", "0.65"):
            for scope in ("ALL", *NATURAL):
                for action in ("all", "drop", "relabel"):
                    joined = [p for c in (NATURAL if scope == "ALL" else (scope,)) for p in
                              pairs(data[c, "v1@" + tau, policy], data[c, "id", policy], action)]
                    counts = tally(joined)
                    c, g = counts["v1_0.65"], counts["consensus"]  # V1 slot, at this tau
                    status = Counter(a["status"] for a, _ in joined if not a["edited"])
                    rows.append(dict(
                        v1_setting="shipped" if tau == "0.62" else "frozen", tau=tau, request_policy=policy,
                        copy=scope, action=action, requests=c["requests"], edits=c["auto"], not_edited=c["skip"],
                        **{k: c[k] for k in OUTCOMES}, not_edited_absent=status["absent"],
                        not_edited_forwarded=status["forwarded"], not_edited_changed=status["changed"],
                        gate_auto=g["auto"], gate_review=g["review"], gate_skip=g["skip"],
                        gate_review_disagree=g["review_disagree_row_or_key"],
                        **{f"gate_auto_{k}": g[k] for k in OUTCOMES}))
        c = Counter()
        for cfg in NATURAL:
            for u, r in data[cfg, "v1@0.62", policy].items():
                low, high = edit(r), edit(data[cfg, "v1@0.65", policy][u])
                name = ("edited_at_neither" if not low and not high else
                        "edited_only_at_0.62" if not high else "edited_only_at_0.65" if not low else
                        "edited_at_both_same" if low == high else "edited_at_both_different")
                c[name] += 1
                if name == "edited_only_at_0.62":
                    c["edited_only_at_0.62:" + r["outcome"]] += 1
        moves[policy] = dict(sorted(c.items()))
    return rows, moves


def case(data, cfg, uid, policy):
    """Trace a correction that the tracked reports already name."""
    out = dict(copy=cfg, correction=uid, request_policy=policy)
    direct = data[cfg, "id", policy].get(uid)
    if direct is None:
        return dict(out, requested=False)
    letter = lambda k: None if k is None else "ABCD"[k]
    for name in ("id", "v1@0.65", "v1@0.62"):
        r = data[cfg, name, policy][uid]
        out[name] = dict(status=r["status"], edited=r["edited"], row=r["row"], before=letter(r["old"]),
                         after="dropped" if r["edited"] and r["new"] is None else letter(r["new"]),
                         reference_verdict=r["outcome"])
    for tau in ("0.65", "0.62"):
        out["gate@" + tau] = "/".join(decide(data[cfg, "v1@" + tau, policy][uid], direct))
    return out


# ---------------------------------------------------------------- forms
def unprotect(blob):
    """Windows DPAPI, CurrentUser scope, no UI. Nothing is written to disk."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(blob, len(blob))
    source, target = Blob(len(blob), buffer), Blob()
    call = ctypes.WinDLL("crypt32", use_last_error=True).CryptUnprotectData
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise ctypes.WinError(ctypes.get_last_error())
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        free(ctypes.cast(target.data, ctypes.c_void_p))


class Member(io.BytesIO):
    """One archive entry with the few Path methods compare.py calls."""

    def __init__(self, archive, name):
        self.archive, self.key = archive, name
        super().__init__(archive.read(name) if name in archive.namelist() else b"")

    def read_bytes(self):
        return self.getvalue()

    def read_text(self):
        return self.getvalue().decode("utf-8")

    def rglob(self, pattern):
        return [Member(self.archive, n) for n in self.archive.namelist()
                if n.startswith(self.key + "/") and PurePosixPath(n).match(pattern)]

    def relative_to(self, base):
        return PurePosixPath(self.key)


class Snapshot:
    def __init__(self, archive):
        self.archive = archive

    def __truediv__(self, name):
        return Member(self.archive, name)


def judged(snapshot, data):
    """Reuse compare.py on the forms, then apply the same rule to the direct join's edit."""
    records = list(C.analyze(snapshot))
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows(C.summary(records))
    tracked = (ROOT / "analyses/human-validation/results/comparison.csv").read_bytes()
    check(text.getvalue().encode() == tracked.replace(b"\r\n", b"\n"), "compare.py no longer reproduces")
    forms = defaultdict(list)
    for member in (snapshot / "returns").rglob("*.csv"):
        for r in table(member.read_bytes()):
            forms[r["ID"]].append(r)
    for key, outcome in records:
        if "uid" in key:
            continue
        cfg, uid = key["config"], key["correction_id"]
        v1, direct = data[cfg, "v1@0.65", "primary"][uid], data[cfg, "id", "primary"][uid]
        check(v1["edited"] == (key["verdict"] != "skipped"), "V1 ledger and form key differ")
        item = dict(stratum=key["stratum"], action=key["action"], copy=cfg, gate=decide(v1, direct)[0],
                    reference=key["verdict"], candidate=outcome)
        for side, row in (("v1", v1), ("id", direct)):
            if not row["edited"]:
                item[side] = "not_edited"
            elif row["row"] != int(key["shown_index0"]):
                item[side] = "uninspected_row"
            else:
                before, after = (None if k is None else "ABCD"[k] for k in (row["old"], row["new"]))
                change = "drop" if after is None else f"{before}->{after}"
                item[side] = C.compare(dict(key, verdict="scored_edit", observed_change=change), forms[key["ID"]])
        check(item["v1"] in ("not_edited", outcome), "V1 edit scored differently")
        yield item


def strata():
    """Sampling stratum of every eligible primary request, using compare.py's rule."""
    out = {}
    for r in table((ROOT / "analyses/patch-precision/results/heldout_ledger.csv").read_bytes()):
        if r["config"] in NATURAL and r["policy"] == "primary" and r["threshold"] == "0.65":
            kind = r["verdict"]
            if kind == "correct":
                kind += "_" + r["action"]
            elif kind == "skipped":
                kind = "skip_absent" if r["lint_status"] == "absent" else "skip_key"
            out[r["config"], r["correction_id"]] = f"W2/{r['config']}/{kind}"
    return out


GROUPS = {"id_position_edits": ("id", lambda g, v, i: i),
          "v1_0.65_edits": ("v1", lambda g, v, i: v),
          "consensus_auto_edits": ("v1", lambda g, v, i: g == "AUTO"),
          "consensus_review_id_candidates": ("id", lambda g, v, i: g == "REVIEW" and i)}


def form_table(data, items):
    """Counts and stratified ranges for the edits each policy writes, and for REVIEW."""
    place = strata()
    requests = [(c, u, v, data[c, "id", "primary"][u]) for c in NATURAL
                for u, v in data[c, "v1@0.65", "primary"].items()]
    for name, (side, member) in GROUPS.items():
        for action in ("all", "drop", "relabel"):
            # The hash ranking is a simple random sample within each stratum, so
            # it is also one within an action cell, given that cell's sampled count.
            cell = (lambda s, a: s) if action == "all" else (lambda s, a: (s, a))
            size, seen = Counter(), defaultdict(Counter)
            for c, u, v, i in requests:
                if action in ("all", v["action"]) and member(decide(v, i)[0], v["edited"], i["edited"]):
                    size[cell(place.get((c, u)), v["action"])] += 1
            for x in items:
                if action in ("all", x["action"]) and member(x["gate"], x["v1"] != "not_edited", x["id"] != "not_edited"):
                    seen[cell(x["stratum"], x["action"])][x[side]] += 1
            total = sum(size.values())
            sampled = sum(N for s, N in size.items() if seen[s])
            raw, weight, variance = Counter(), Counter(), Fraction(0)
            for s, N in size.items():
                n = sum(seen[s].values())
                raw.update(seen[s])
                for label, k in seen[s].items():
                    weight[label] += Fraction(N * k, n)
                if 0 < n < N:  # p(1-p) <= 1/4, as in compare.py
                    variance += Fraction(N, sampled) ** 2 * Fraction(N - n, 4 * n * (N - 1))
            count = sum(action in ("all", v["action"]) for _, _, v, _ in requests)
            rate = lambda x, base, unit=100: f"{float(unit * Fraction(x) / base):.2f}"
            low = weight["support"]
            high = low + weight["split"] + weight["unclear"] + weight["uninspected_row"] + total - sampled
            yield dict(evidence_status=STATUS, edits=name, action=action, requests=count, census_edits=total,
                       edits_in_sampled_strata=sampled, n_checked=sum(raw.values()), support=raw["support"],
                       changed_meaning=raw["changed_meaning"], wrong_key=raw["wrong_key"],
                       open=raw["split"] + raw["unclear"], uninspected_row=raw["uninspected_row"],
                       support_low_pct=rate(low, total), support_high_pct=rate(high, total),
                       max_design_se_pp=f"{math.ceil(math.sqrt(variance) * 10000) / 100:.2f}",
                       changed_meaning_pct=rate(weight["changed_meaning"], total),
                       support_low_per_100_requests=rate(low, count),
                       support_high_per_100_requests=rate(high, count),
                       changed_meaning_per_1000_requests=rate(weight["changed_meaning"], count, 1000))


# ---------------------------------------------------------------- output
def lf_csv(rows):
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue().encode()


def lf_json(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def numbers(data, summary, moves, items):
    pooled = {(r["cohort"], r["request_policy"], r["method"]): r for r in summary if r["copy"] == "ALL"}
    gates = {(c, u): decide(v, data[c, "id", "primary"][u]) for c in NATURAL
             for u, v in data[c, "v1@0.65", "primary"].items()}
    auto = sorted(f"{c}|{u}" for (c, u), g in gates.items() if g[0] == "AUTO")
    rest = sorted(f"{c}|{u}|{'/'.join(g)}" for (c, u), g in gates.items() if g[0] != "AUTO")
    state = Counter()
    for (c, u), g in gates.items():
        if g[1] == "only_id_edits":
            v, i = data[c, "v1@0.65", "primary"][u], data[c, "id", "primary"][u]
            state["v1_found_no_row" if v["row"] is None else "v1_same_row_key_not_matched"
                  if v["row"] == i["row"] else "v1_linked_another_row"] += 1
    effect = {}
    for p in ("primary", "full"):
        before, kept = (pooled["natural_7", p, m]["auto"] for m in ("v1_0.65", "consensus"))
        effect[p] = dict(v1_edits=before, kept_as_auto=kept, moved_to_review=before - kept)
    changed = Counter((x["gate"], x["copy"], x["action"], x["reference"]) for x in items
                      if x["candidate"] == "changed_meaning")
    return {
        "source_run": "e4165ff2-2127-4c62-8af1-0207cd1edee3",
        "requests": {"copies": list(NATURAL), "primary": 7 * 341, "full": 7 * 373},
        "natural_primary": {m: {k: pooled["natural_7", "primary", m][k] for k in COLUMNS} for m in METHODS},
        "natural_full": {m: {k: pooled["natural_7", "full", m][k] for k in COLUMNS} for m in METHODS},
        "gate_effect_on_v1_edits": effect,
        "only_id_review_by_v1_state": dict(sorted(state.items())),
        "skip_reconciliation": {
            "v1_not_edited": pooled["natural_7", "primary", "v1_0.65"]["skip"],
            "heldout_ledger_skips": sum("/skip_" in s for s in strata().values()),
            "omitted_from_ledger": sorted("/".join(k) for k in gates.keys() - strata().keys())},
        "threshold_moves_0.65_to_0.62": moves,
        "named_cases": [case(data, "HI-IN", "logical_fallacies/93", "primary"),
                        case(data, "yo", "abstract_algebra/24", "primary"),
                        case(data, "yo", "abstract_algebra/24", "full"),
                        *(case(data, "yo", f"business_ethics/{n}", "primary") for n in (69, 92, 94))],
        "form_join": {
            "pairs": len(items), "by_gate": dict(sorted(Counter(x["gate"] for x in items).items())),
            "id_edits_the_shown_row": sum(x["id"] not in ("uninspected_row", "not_edited") for x in items),
            "id_edits_another_row": sum(x["id"] == "uninspected_row" for x in items),
            "id_does_not_edit": sum(x["id"] == "not_edited" for x in items),
            "note": "The three id_ counts compare row indices only and use no rating."},
        "recorded_labels": {
            "evidence_status": STATUS,
            "three_flagged_yoruba_drops": dict(Counter(f"{x['gate']}:{x['candidate']}" for x in items
                                                       if x["reference"] == "incorrect")),
            "changed_meaning": [dict(gate=g, copy=c, action=a, automated_verdict=v, count=n)
                                for (g, c, a, v), n in sorted(changed.items())]},
        "v2_frames": {
            "A_auto": {"size": len(auto), "sha256": C.digest("\n".join(auto).encode())},
            "B_not_auto": {"size": len(rest), "sha256": C.digest("\n".join(rest).encode()),
                           "strata": dict(sorted(Counter(x.split("|")[2] for x in rest).items()))},
            "encoding": "Sorted UTF-8 lines joined by LF: config|correction_id, plus |decision/reason for B"}}


def build(files, archive_dir):
    data, manifest = ledgers(files / "blackwell-v1-e4165ff2/PRIVATE-B04.zip")
    stale = {(c, s): stale_rows(data, manifest, archive_dir, c, s)
             for c in ("zh", "ko") for s in ("shuffle", "subset")}
    summary, detail = policy_tables(data, stale)
    tau, moves = thresholds(data)
    blob = (files / "private-validation-backup/validation-20261214.zip.dpapi").read_bytes()
    with zipfile.ZipFile(io.BytesIO(unprotect(blob))) as archive:
        items = list(judged(Snapshot(archive), data))
        record = audit(archive, files / "validation-5b6ea49")
    return {"policy_comparison_summary.csv": lf_csv(summary), "policy_by_action_and_lang.csv": lf_csv(detail),
            "threshold_062_vs_065.csv": lf_csv(tau), "human_policy_evaluation.csv": lf_csv(list(form_table(data, items))),
            "provenance_audit.json": lf_json(record),
            "triage_numbers.json": lf_json(numbers(data, summary, moves, items))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--files", type=Path, required=True, help="project artifacts directory with the private inputs")
    parser.add_argument("--archive", type=Path, required=True, help="artifact/ directory of the pinned snapshot")
    parser.add_argument("--check", action="store_true", help="compare with results/ and write nothing")
    args = parser.parse_args()
    for name, blob in build(args.files, args.archive).items():
        path = HERE / "results" / name
        if args.check:
            check(path.read_bytes().replace(b"\r\n", b"\n") == blob, f"{name} differs")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(blob)
        print(name, hashlib.sha256(blob).hexdigest()[:16], "matches" if args.check else "written")
