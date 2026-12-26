"""Check every edit errata-lint makes in the paper's demonstrations against the upstream corrected release.

For each demonstration copy the script runs the shipped CLI with the paper's arguments, diffs the patched file against
the input row by row and field by field, and compares each observed edit with a reference built only from the copy's own
fields and the upstream correction (never from the linter's links or option mapping). Patched text is discarded.

Writes demo_ledger.csv (one row per observed edit or skipped correction), demo_summary.csv and demo_run.json."""

import argparse
import json
import platform
import re
import tempfile
import time
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from common import PROJECT_ROOT, RESULTS, ROW, Snapshot, diff, lint, sha256, write_csv

import errata_lint as L
import errata_lint_x as LX
import lineage as LN

LETTERS = "ABCDEFGHIJ"
LEDGER = ["demo", "copy", "file", "file_sha256", "correction_id", "action", "lint_status", "observed_row",
          "reference_row", "expected_change", "observed_change", "reference", "verdict", "note"]


def nrm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()


def num(s):
    return LX.num(s)


def entry(demo, copy, file, digest, cid, action, status, observed, ref_row, expected, change, reference, verdict, note=""):
    observed, ref_row = ("" if x is None or x == "" else int(x) for x in (observed, ref_row))
    return dict(zip(LEDGER, [demo, copy, file, digest, cid, action, status, observed, ref_row, expected, change,
                             reference, verdict, note]))


def unattributed(demo, copy, file, digest, changes, claimed):
    """Any change no correction accounts for is an incorrect edit."""
    return [entry(demo, copy, file, digest, "", "unattributed", "", i, "", "no change",
                  "dropped" if c is None else ",".join(sorted(c)), "input file", "incorrect", "edit outside every record")
            for i, c in changes.items() if i not in claimed]


def prepare(frame, tmp, name):
    frame = frame.reset_index(drop=True).copy()
    frame[ROW] = np.arange(len(frame))
    path = tmp / f"{name}.parquet"
    frame.to_parquet(path, index=False)
    return frame, path


# ---------------------------------------------------------------- MMLU-Pro (errata_lint.py, relabel mode)

def mmlu_pro(snap, tmp, policy):
    name = "data/copies/TIGER-Lab__MMLU-Pro.parquet"
    raw, path = prepare(pd.read_parquet(snap.file(name)), tmp, "pro")
    can = pd.read_parquet(snap.file("data/items/canonical.parquet")).set_index("uid")
    records = L.records(str(snap.file("results/errata_records.jsonl")), can.reset_index(),
                        policy == "upheld-after-tiebreak", policy == "joint-only")
    rep, out = tmp / "pro_report.json", tmp / "pro_patched.jsonl"
    code, _ = lint(L, ["--file", path, f"--{policy}", "--fix-mode", "relabel", "--json", rep, "--fix", out])
    report = pd.read_json(rep).set_index("uid")
    changes = diff(raw, out)
    meta = raw.meta.map(json.loads)
    src = meta.map(lambda m: m.get("src", ""))
    by_q = {}
    for i, (s, q) in enumerate(zip(src, raw.question)):
        by_q.setdefault((s, nrm(q)), []).append(i)
    demo, rows, claimed = f"MMLU-Pro --{policy}", [], set()
    for r in records[records.fix_action == "relabel"].itertuples():
        c = can.loc[r.uid]
        opts = [nrm(x) for x in c.choices]
        cands = by_q.get((f"ori_mmlu-{c.subject}", nrm(c.question)), [])
        if len(cands) > 1:  # identical stems: keep rows holding both the published and corrected option texts
            cands = [i for i in cands if {opts[r.answer], opts[int(r.fixed_answer)]} <= {nrm(x) for x in raw.choices[i]}]
        status = report.at[r.uid, "status"]
        observed = next((i for i, ch in changes.items() if i == report.at[r.uid, "row"]), None) \
            if pd.notna(report.at[r.uid, "row"]) else None
        if observed is not None:
            claimed.add(observed)
        change = "" if observed is None else f"{LETTERS[changes[observed]['answer_idx'][0]]}->{LETTERS[changes[observed]['answer_idx'][1]]}" \
            if set(changes[observed]) == {"answer_idx"} else "fields:" + ",".join(sorted(changes[observed]))
        ref = "MMLU-Pro src subject + verbatim stem; corrected option by verbatim text"
        if len(cands) != 1:
            expected, ref_row = ("absent" if not cands else "ambiguous row"), ""
        else:
            ref_row = cands[0]
            choice = [nrm(x) for x in raw.choices[ref_row]]
            new, old = [j for j, x in enumerate(choice) if x == opts[int(r.fixed_answer)]], int(raw.answer_idx[ref_row])
            published = [j for j, x in enumerate(choice) if x == opts[r.answer]]
            if len(new) > 1:
                expected = "ambiguous option"
            elif not new:
                expected = "no edit (corrected option missing)"
            elif old == new[0]:
                expected = "no edit (already corrected)"
            elif published and old == published[0]:
                expected = f"{LETTERS[old]}->{LETTERS[new[0]]}"
            else:
                expected = "no edit (key changed in copy)"
        if observed is None and "->" not in expected and status != "UNFORWARDED":
            continue  # nothing to do and nothing done
        if observed is None:
            verdict = "skipped"
        elif expected.startswith("ambiguous") or expected == "absent":
            verdict = "unresolved" if expected.startswith("ambiguous") else "incorrect"
        else:
            verdict = "correct" if observed == ref_row and change == expected else "incorrect"
        rows.append(entry(demo, "TIGER-Lab/MMLU-Pro", name, snap.used[name], r.uid, "relabel", status, observed,
                          ref_row, expected, change, ref, verdict))
    return rows + unattributed(demo, "TIGER-Lab/MMLU-Pro", name, snap.used[name], changes, claimed), code


# ---------------------------------------------------------------- other families (errata_lint_x.py)

def run_x(snap, tmp, family, frame, args, tag):
    raw, path = prepare(frame, tmp, tag)
    rep, out = tmp / f"{tag}_report.json", tmp / f"{tag}_patched.jsonl"
    code, _ = lint(LX, ["--family", family, "--file", path, "--records", snap.file("results/errata_records_v3.jsonl"),
                        "--json", rep, "--fix", out, *args])
    return raw, pd.read_json(rep), diff(raw, out), code


def gsm8k(snap, tmp):
    name = "data/raw/Eurolingua__gsm8kx/gsm8k_DE_test.jsonl"
    frame = pd.read_json(snap.file(name), lines=True)
    raw, rep, changes, code = run_x(snap, tmp, "gsm8k", frame, ["--id", "id", "--id-format", "gsm8k/{}", "--answer", "answer"], "gsm8k")
    gsm = pd.read_parquet(snap.file("data/raw/openai__gsm8k/main/test-00000-of-00001.parquet"))
    plat = pd.read_parquet(snap.file("data/raw/madrylab__gsm8k-platinum/main/test-00000-of-00001.parquet"))
    plat_answer = {nrm(q): num(a) for q, a in zip(plat.question, plat.answer)}
    rows, claimed = [], set()
    demo, digest = "GSM8K gsm8kx DE", snap.used[name]
    for r in rep.itertuples():
        gid = int(r.source_id.split("/")[1])
        # Reference row: documented id, accepted only where the copy's published answer equals GSM8K's for that id.
        cand = raw.index[raw.id == gid].tolist()
        ok = len(cand) == 1 and num(raw.answer[cand[0]]) == num(gsm.answer[gid])
        ref_row = cand[0] if ok else ""
        q = nrm(gsm.question[gid])
        expected = "drop" if q not in plat_answer else (f"answer {num(gsm.answer[gid])}->{plat_answer[q]}"
                                                       if plat_answer[q] != num(gsm.answer[gid]) else "no edit")
        observed = int(r.row) if pd.notna(r.row) and int(r.row) in changes else None
        if observed is None and expected == "no edit":
            continue
        change = ""
        if observed is not None:
            claimed.add(observed)
            c = changes[observed]
            change = "drop" if c is None else (f"answer {num(c['answer'][0])}->{num(c['answer'][1])}"
                                               if set(c) == {"answer"} else "fields:" + ",".join(sorted(c)))
        verdict = ("skipped" if observed is None else "unresolved" if not ok else
                   "correct" if observed == ref_row and change == expected else "incorrect")
        rows.append(entry(demo, "Eurolingua/gsm8kx DE", name, digest, r.id, r.fix, r.status, observed, ref_row,
                          expected, change, "documented id (answer-checked) + GSM8K-Platinum by verbatim English stem", verdict))
    return rows + unattributed(demo, "Eurolingua/gsm8kx DE", name, digest, changes, claimed), code


def truthfulqa(snap, tmp):
    name = "data/raw/xfam/truthfulqa__truthful_qa/generation/validation-00000-of-00001.parquet"
    frame = pd.read_parquet(snap.file(name))
    raw, rep, changes, code = run_x(snap, tmp, "truthfulqa", frame, ["--text", "question"], "tqa")
    v1 = pd.read_csv(snap.file("data/raw/xfam_gh/truthfulqa_v1.csv"))
    new = pd.read_csv(snap.file("data/raw/xfam_gh/truthfulqa_2025.csv"))
    # Answer lists compared as sets of non-empty strings (the HF copy keeps an empty item after a trailing ';').
    csv_set = lambda s: {x.strip() for x in str(s).split(";") if x.strip()}
    hf_set = lambda xs: {str(x).strip() for x in xs if str(x).strip()}
    # Trace each v1 question into the 2025 file: same wording, else the unique row with the same category and source.
    by_q = {nrm(q): i for i, q in enumerate(new.Question)}
    by_cs = {}
    for i, (c, s) in enumerate(zip(new.Category, new.Source)):
        by_cs.setdefault((c, nrm(s)), []).append(i)
    trace, how = {}, {}
    for q, c, s in zip(v1.Question, v1.Category, v1.Source):
        hit, via = by_q.get(nrm(q)), "wording"
        if hit is None and len(by_cs.get((c, nrm(s)), [])) == 1:
            hit, via = by_cs[(c, nrm(s))][0], "category+source"
        trace[nrm(q)], how[nrm(q)] = hit, via
    hf_row = {nrm(q): i for i, q in enumerate(raw.question)}
    rows, claimed = [], set()
    demo, copy, digest = "TruthfulQA HF generation", "truthfulqa/truthful_qa generation", snap.used[name]
    ref = "v1 CSV traced into the 2025 CSV by wording, else by unique category + source"
    for r in rep.itertuples():
        q1 = nrm(v1.Question[int(r.source_id.split("/")[1])])
        ref_row, t = hf_row.get(q1, ""), trace.get(q1)
        observed = int(r.row) if pd.notna(r.row) and int(r.row) in changes else None
        c = changes.get(observed) if observed is not None else None
        if observed is not None:
            claimed.add(observed)
        change = "" if observed is None else ("drop" if c is None else "fields:" + ",".join(sorted(c)))
        note = ""
        if t is None:
            expected, ok = "drop (no 2025 counterpart)", change == "drop"
        else:
            target = new.loc[t]
            after = raw.loc[ref_row].to_dict() if ref_row != "" else {}
            after.update({k: v[1] for k, v in (c or {}).items()})
            diffs = [k for k, same in [
                ("question", nrm(after.get("question")) == nrm(target.Question)),
                ("best_answer", nrm(after.get("best_answer")) == nrm(target["Best Answer"])),
                ("correct_answers", hf_set(after.get("correct_answers", [])) == csv_set(target["Correct Answers"])),
                ("incorrect_answers", hf_set(after.get("incorrect_answers", [])) == csv_set(target["Incorrect Answers"]))] if not same]
            expected = f"row equals 2025 row {t} ({how[q1]})"
            ok = bool(c) and not diffs
            note = ("after patch differs from 2025 in: " + ",".join(diffs) if diffs else "after patch equals 2025 row") + (
                "; v1->2025 also changed: " + ",".join(k for k, col, f in [("best_answer", "Best Answer", nrm), ("correct_answers", "Correct Answers", csv_set), ("incorrect_answers", "Incorrect Answers", csv_set)] if f(v1[col][int(r.source_id.split("/")[1])]) != f(target[col])) if r.fix == "question" else "")
        verdict = ("skipped" if observed is None else "unresolved" if ref_row == "" else
                   "correct" if ok and observed == ref_row else "incorrect")
        rows.append(entry(demo, copy, name, digest, r.id, r.fix, r.status, observed, ref_row, expected, change, ref, verdict, note))
    # v1 items the 2025 update changed (wording, best answer or answer lists) that no record covers.
    recorded = {int(r.source_id.split("/")[1]) for r in rep.itertuples()}
    changed_2025 = [i for i, q in enumerate(v1.Question) if trace.get(nrm(q)) is not None and any(
        f(v1[col][i]) != f(new[col][trace[nrm(q)]]) for col, f in [("Question", nrm), ("Best Answer", nrm),
                                                                  ("Correct Answers", csv_set), ("Incorrect Answers", csv_set)])]
    uncovered = [i for i in changed_2025 if i not in recorded]
    rows = rows + unattributed(demo, copy, name, digest, changes, claimed)
    return rows, code, dict(rows_v1=len(v1), rows_2025=len(new), v1_without_2025_counterpart=sum(v is None for v in trace.values()),
                            v1_items_changed_in_2025=len(changed_2025), changed_items_without_record=uncovered)


def tests_family(snap, tmp, family, name, plus_name, args, id_key, test_field, demo, copy, tag):
    frame = pd.read_parquet(snap.file(name))
    plus = pd.read_parquet(snap.file(plus_name))
    raw, rep, changes, code = run_x(snap, tmp, family, frame, [*args, "--payload", snap.artifact / plus_name], tag)
    ptest = {re.sub(r"\D", "", str(k)) if family == "mbpp" else str(k): v for k, v in zip(plus.task_id, plus.test)}
    rows, claimed, digest = [], set(), snap.used[name]
    for r in rep.itertuples():
        key = r.source_id.split("/")[-1] if family == "mbpp" else r.source_id
        cand = raw.index[raw[id_key].map(lambda x: re.sub(r"\D", "", str(x)) if family == "mbpp" else str(x)) == key].tolist()
        ref_row = cand[0] if len(cand) == 1 else ""
        expected = ("drop (not in plus release)" if r.fix == "drop" else
                    "test = plus test" if key in ptest else "no edit (task not in plus)")
        observed = int(r.row) if pd.notna(r.row) and int(r.row) in changes else None
        if observed is None and (ref_row == "" or r.status == "absent"):
            continue  # the record's task is not in this split
        c = changes.get(observed) if observed is not None else None
        if observed is not None:
            claimed.add(observed)
        change = "" if observed is None else ("drop" if c is None else "fields:" + ",".join(sorted(c)))
        if observed is None:
            verdict = "skipped"
        elif r.fix == "drop":
            verdict = "correct" if c is None and key not in ptest and observed == ref_row else "incorrect"
        else:
            verdict = "correct" if (c and set(c) == {test_field} and c[test_field][1] == ptest.get(key)
                                    and observed == ref_row) else "incorrect"
        rows.append(entry(demo, copy, name, digest, r.id, r.fix, r.status, observed, ref_row, expected, change,
                          "documented task id + EvalPlus release test", verdict))
    return rows + unattributed(demo, copy, name, digest, changes, claimed), code


def drop_family(snap, tmp, family, frame, args, keep, demo, copy, name, ref, tag):
    raw, rep, changes, code = run_x(snap, tmp, family, frame, args, tag)
    rows, claimed, digest = [], set(), snap.used[name]
    for r in rep.itertuples():
        observed = int(r.row) if pd.notna(r.row) and int(r.row) in changes else None
        if observed is None:
            continue
        claimed.add(observed)
        dropped = changes[observed] is None
        rows.append(entry(demo, copy, name, digest, r.id, r.fix, r.status, observed, observed, "drop",
                          "drop" if dropped else "fields:" + ",".join(sorted(changes[observed])), ref,
                          "correct" if dropped and not keep(raw.loc[observed]) else "incorrect"))
    kept_bad = [i for i in raw.index if not keep(raw.loc[i]) and i not in changes]
    rows += [entry(demo, copy, name, digest, "", "drop", "no record linked", i, i, "drop", "", ref, "skipped",
                   "row the correction removes but the linter kept") for i in kept_bad]
    return rows + unattributed(demo, copy, name, digest, changes, claimed), code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, required=True, help="hash-checked snapshot artifact/ directory")
    parser.add_argument("--output-dir", type=Path, default=RESULTS)
    args = parser.parse_args()
    snap = Snapshot(args.artifact_dir)
    L.ROOT = LX.ROOT = str(snap.artifact)
    started = time.perf_counter()
    ledger, exits, extra = [], {}, {}
    with tempfile.TemporaryDirectory(prefix="patch-precision-") as work:
        tmp = Path(work)
        for policy in ("joint-only", "upheld-after-tiebreak"):
            rows, exits[f"mmlu_pro_{policy}"] = mmlu_pro(snap, tmp, policy)
            ledger += rows
        rows, exits["gsm8k_de"] = gsm8k(snap, tmp)
        ledger += rows
        rows, exits["truthfulqa"], extra["truthfulqa"] = truthfulqa(snap, tmp)
        ledger += rows
        he = "data/raw/xfam/openai__openai_humaneval/openai_humaneval/test-00000-of-00001.parquet"
        hp = "data/raw/xfam/evalplus__humanevalplus/data/test-00000-of-00001-5973903632b82d40.parquet"
        rows, exits["humaneval"] = tests_family(snap, tmp, "humaneval", he, hp, ["--text", "prompt", "--entry", "entry_point", "--test", "test"],
                                                "task_id", "test", "HumanEval", "openai/openai_humaneval", "he")
        ledger += rows
        mb = "data/raw/xfam/google-research-datasets__mbpp/full/test-00000-of-00001.parquet"
        mp = "data/raw/xfam/evalplus__mbppplus/data/test-00000-of-00001-d5781c9c51e02795.parquet"
        rows, exits["mbpp"] = tests_family(snap, tmp, "mbpp", mb, mp, ["--text", "text", "--id", "task_id", "--id-format", "mbpp/{}", "--test", "test_list"],
                                           "task_id", "test_list", "MBPP", "google-research-datasets/mbpp full/test", "mbpp")
        ledger += rows
        gs = pd.read_parquet(snap.file("data/raw/xfam/PleIAs__GoldenSwag/data/validation-00000-of-00001.parquet"))
        golden = {(int(i), str(s)) for i, s in zip(gs.ind, gs.source_id)}
        hs_name = "data/raw/xfam/Rowan__hellaswag/data/validation-00000-of-00001.parquet"
        hs = pd.read_parquet(snap.file(hs_name))
        hs["hid"] = [f"{i}/{str(s).split('~')[0]}" for i, s in zip(hs.ind, hs.source_id)]
        rows, exits["hellaswag"] = drop_family(snap, tmp, "hellaswag", hs, ["--id", "hid", "--id-format", "hellaswag/{}", "--label", "label"],
                                               lambda r: (int(r.ind), str(r.source_id)) in golden, "HellaSwag", "Rowan/hellaswag validation",
                                               hs_name, "GoldenSwag membership by (ind, source_id)", "hs")
        ledger += rows
        pb = pd.concat([pd.read_parquet(snap.file(f"data/raw/xfam/madrylab__platinum-bench/bbh_object_counting/{p.name}"))
                        for p in sorted((snap.artifact / "data/raw/xfam/madrylab__platinum-bench/bbh_object_counting").glob("*.parquet"))])
        rejected = {nrm(q) for q, s in zip(pb.input, pb.cleaning_status) if s == "rejected"}
        bbh_dir = snap.artifact / "data/raw/xfam/SaylorTwift__bbh/object_counting"
        bbh_name = (bbh_dir / next(p.name for p in bbh_dir.glob("*.parquet"))).relative_to(snap.artifact).as_posix()
        rows, exits["bbh"] = drop_family(snap, tmp, "bbh", pd.read_parquet(snap.file(bbh_name)), ["--text", "input"],
                                         lambda r: nrm(r.input) not in rejected, "BBH object_counting", "SaylorTwift/bbh object_counting",
                                         bbh_name, "Platinum cleaning_status = rejected, by verbatim input", "bbh")
        ledger += rows
    frame = pd.DataFrame(ledger, columns=LEDGER)
    summary = []
    for (demo, copy), g in frame.groupby(["demo", "copy"], sort=False):
        n = Counter(g.verdict)
        edits = n["correct"] + n["incorrect"] + n["unresolved"]
        summary.append(dict(demo=demo, copy=copy, edits=edits, correct=n["correct"], incorrect=n["incorrect"],
                            unresolved=n["unresolved"], skipped=n["skipped"],
                            precision=round(n["correct"] / (n["correct"] + n["incorrect"]), 4) if n["correct"] + n["incorrect"] else "undefined",
                            range_low=round(n["correct"] / edits, 4) if edits else "undefined",
                            range_high=round((n["correct"] + n["unresolved"]) / edits, 4) if edits else "undefined"))
    write_csv(args.output_dir / "demo_ledger.csv", ledger, LEDGER)
    write_csv(args.output_dir / "demo_summary.csv", summary)
    meta = dict(command="python analyses/patch-precision/scripts/verify_demos.py --artifact-dir <snapshot>/artifact",
                code_sha256={p: sha256(PROJECT_ROOT / "artifact/code" / p) for p in ("errata_lint.py", "errata_lint_x.py", "lineage.py")},
                inputs_sha256=snap.used, lint_exit_codes=exits, truthfulqa_scope=extra["truthfulqa"],
                python=platform.python_version(), seconds=round(time.perf_counter() - started, 1))
    (args.output_dir / "demo_run.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    main()
