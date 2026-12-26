"""Measure errata-lint patch precision on translated MMLU copies held out from development.

Held-out rule (fixed before any output was inspected): every MMMLU language, with its Global-MMLU copy, that no earlier
step used for threshold choice, matcher evaluation, linter demonstrations, model evaluation or archived embeddings.
That excludes AR, DE, FR, JA, KO, SW, ZH (lineage, patch and model evaluations), ES (EU-MMLU vectors) and RU (vectors),
leaving BN, HI, ID, IT, PT and YO.

The reference never uses the linter's links. It takes the documented Global-MMLU sample_id, or for MMMLU the row at the
canonical position, accepted when the copy keeps the canonical key on at least 99% of the subject's non-erratum items
(which also fixes the option order). In high_school_world_history, whose rows MMMLU reordered, and in any subject below
99%, a row counts only if literal anchors (numbers and capitalized Latin-script names shared with the English item)
single it out among the subject's rows. Disagreements without such evidence stay unresolved and go to the review queue.

The shipped CLI runs with --embed --fix-mode clean --fix at the paper's two thresholds (0.62 shipped, 0.65 frozen) and
both policies (--joint-only primary, full inventory). Links come from the shipped lineage.link sweep on BGE-M3 at a
pinned revision. Patched copies are diffed against the input and deleted."""

import argparse
import json
import os
import pickle
import platform
import re
import tempfile
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from common import PROJECT_ROOT, RESULTS, ROW, Snapshot, diff, lint, sha256, write_csv

import errata_lint as L
import lineage as LN

MODEL, REVISION = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"
LANGS = [("bn", "BN-BD"), ("hi", "HI-IN"), ("id", "ID-ID"), ("it", "IT-IT"), ("pt", "PT-BR"), ("yo", "YO-NG")]
TAUS = (0.62, 0.65)
LETTERS = "ABCD"
REORDERED = "high_school_world_history"
LEDGER = ["dataset", "config", "threshold", "policy", "correction_id", "action", "lint_status", "lint_stage", "lint_score",
          "observed_row", "reference_row", "reference_basis", "expected_change", "observed_change", "verdict", "note"]


def pinned_encoder(name):
    if name not in LN._enc:
        import torch
        from sentence_transformers import SentenceTransformer
        device = "cuda" if torch.cuda.is_available() else "cpu"
        LN._enc[name] = SentenceTransformer(MODEL, revision=REVISION, device=device)
        LN._enc[name].max_seq_length = 256
    return LN._enc[name]


ANCHOR = re.compile(r"\d+(?:[.,]\d+)?|\b[A-Z][A-Za-z]+\b")


def anchors(question, choices):
    return set(ANCHOR.findall(" ".join([str(question), *map(str, choices)])))


def build_reference(can, tgt, records, id_rows):
    """Reference row and basis for every record in one copy (row ids are original row indices).
    id_rows maps a canonical uid to the copy row its documented id (or canonical position) names."""
    pos = {u: i for i, u in enumerate(can.uid)}
    erratum = set(records.uid)
    agree = {}
    for subject, g in can.assign(row=range(len(can))).groupby("subject"):
        ok = [tgt.answer_idx[id_rows[u]] == a for a, u in zip(g.answer, g.uid) if u not in erratum and u in id_rows]
        agree[subject] = float(np.mean(ok))
    by_subject = tgt.groupby("subject").tid.apply(list).to_dict()
    ref = {}
    for r in records.itertuples():
        c = can.iloc[pos[r.uid]]
        row = id_rows.get(r.uid)
        if row is None or tgt.subject[row] != c.subject:
            ref[r.uid] = (None, "unresolved", "row subject differs")
            continue
        if c.subject != REORDERED and agree[c.subject] >= 0.99:
            ref[r.uid] = (row, "id", f"subject key agreement {agree[c.subject]:.4f}")
            continue
        en = anchors(c.question, c.choices)
        scores = {j: len(en & anchors(tgt.question[j], tgt.choices[j])) / max(1, len(en | anchors(tgt.question[j], tgt.choices[j])))
                  for j in by_subject[c.subject]} if en else {}
        best = sorted(scores.items(), key=lambda kv: -kv[1])[:2]
        if best and best[0][1] > 0 and (len(best) == 1 or best[0][1] > best[1][1]):
            ref[r.uid] = (best[0][0], "anchor", f"unique anchor match {best[0][1]:.3f} (id row {row})")
        else:
            ref[r.uid] = (None, "unresolved", "no unique anchor match" + ("" if en else " (no anchors)"))
    return ref, agree, scores_fn(tgt)


def scores_fn(tgt):
    cache = {}

    def score(question, choices, j):
        key = (question, j)
        if key not in cache:
            en = anchors(question, choices)
            a = anchors(tgt.question[j], tgt.choices[j])
            cache[key] = len(en & a) / max(1, len(en | a)) if en else None
        return cache[key]
    return score


def save_english(cache_dir, en_texts):
    path = cache_dir / f"english_{REVISION[:12]}.npz"
    keys = sorted(t for (name, t) in LN._mem if name == "bge-m3" and t in en_texts)
    if not path.exists() and keys:
        np.savez(path, texts=np.array(keys, dtype=object), E=np.stack([LN._mem[("bge-m3", t)] for t in keys]))


def load_english(cache_dir):
    path = cache_dir / f"english_{REVISION[:12]}.npz"
    if path.exists():
        with np.load(path, allow_pickle=True) as z:  # local cache written by this script
            LN._mem.update({("bge-m3", t): e for t, e in zip(z["texts"], z["E"])})


def score_run(dataset, config, tau, policy, report, changes, links, raw_keys, can, records, ref, agree, anchor_score):
    pos = {u: i for i, u in enumerate(can.uid)}
    link = links.set_index("sid")
    rec = records.set_index("uid")
    rows, queue, claimed = [], [], set()
    for r in report:
        uid, status = r["uid"], r["status"]
        c = can.iloc[pos[uid]]
        published, fixed = LETTERS[int(c.answer)], (None if pd.isna(rec.at[uid, "fixed_answer"]) else LETTERS[int(rec.at[uid, "fixed_answer"])])
        ref_row, basis, why = ref[uid]
        option_known = agree[c.subject] >= 0.99
        target = r["row"]
        observed = target if target is not None and target in changes else None
        lk = link.loc[uid] if uid in link.index else None
        if observed is not None:
            claimed.add(observed)
            ch = changes[observed]
            change = "drop" if ch is None else (f"{ch[k][0]}->{ch[k][1]}" if len(ch) == 1 and (k := next(iter(ch))) in ("answer", "Answer") else "fields:" + ",".join(sorted(ch)))
        else:
            change = ""
        # What the reference says should happen at its row.
        if ref_row is None:
            expected = "unknown"
        elif r["fix"] == "drop":
            expected = "drop" if raw_keys[ref_row] == published else "no edit (key changed in copy)"
        elif raw_keys[ref_row] == fixed:
            expected = "no edit (already corrected)"
        elif raw_keys[ref_row] == published:
            expected = f"{published}->{fixed}" if option_known else f"{published}->? (option order unverified)"
        else:
            expected = "no edit (key changed in copy)"
        note = why
        if observed is None:
            if expected == "unknown" or not expected.startswith(("drop", f"{published}->")):
                continue  # no edit and none required (or unknowable): not part of the ledger
            verdict = "skipped"
            note = f"linter status {status}" + (" (corrected option missing)" if status == "UNFORWARDED" else "")
        elif ref_row is None:
            verdict = "unresolved"
        elif observed != ref_row:
            s_ref, s_obs = anchor_score(c.question, c.choices, ref_row), anchor_score(c.question, c.choices, observed)
            if s_ref is not None and s_ref > (s_obs or 0):
                verdict, note = "incorrect", f"wrong question: anchors favour reference ({s_ref:.3f} vs {s_obs or 0:.3f})"
            else:
                verdict, note = "unresolved", f"row disagreement; anchors ref {s_ref} vs linter {s_obs}"
        elif r["fix"] == "drop":
            verdict = "correct" if change == "drop" else "incorrect"
        elif not option_known:
            verdict = "unresolved"
        else:
            verdict = "correct" if change == expected else "incorrect"
        entry = dict(zip(LEDGER, [dataset, config, tau, policy, uid, r["fix"], status, None if lk is None else lk["stage"],
                                  None if lk is None else round(float(lk["score"]), 6), "" if observed is None else observed,
                                  "" if ref_row is None else ref_row, basis, expected, change, verdict, note]))
        rows.append(entry)
        if verdict == "unresolved":
            queue.append(entry)
    for i, ch in changes.items():
        if i not in claimed:
            rows.append(dict(zip(LEDGER, [dataset, config, tau, policy, "", "unattributed", "", "", "", i, "", "", "no change",
                                          "drop" if ch is None else "fields:" + ",".join(sorted(ch)), "incorrect", "edit outside every record"])))
    return rows, queue


def summarize(rows):
    out = []
    frame = pd.DataFrame(rows, columns=LEDGER)
    for key, g in frame.groupby(["dataset", "config", "threshold", "policy"], sort=False):
        n = Counter(g.verdict)
        edits = n["correct"] + n["incorrect"] + n["unresolved"]
        verified = n["correct"] + n["incorrect"]
        out.append(dict(zip(["dataset", "config", "threshold", "policy"], key), edits=edits, correct=n["correct"],
                        incorrect=n["incorrect"], unresolved=n["unresolved"], skipped=n["skipped"],
                        precision=round(n["correct"] / verified, 4) if verified else "undefined",
                        range_low=round(n["correct"] / edits, 4) if edits else "undefined",
                        range_high=round((n["correct"] + n["unresolved"]) / edits, 4) if edits else "undefined"))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True, help="links cache (local, never committed)")
    parser.add_argument("--output-dir", type=Path, default=RESULTS)
    parser.add_argument("--langs", default=",".join(l for l, _ in LANGS))
    args = parser.parse_args()
    started = time.perf_counter()
    snap = Snapshot(args.artifact_dir)
    L.ROOT = str(snap.artifact)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    can = pd.read_parquet(snap.file("data/items/canonical.parquet"))
    snap.file("results/adjudication.csv")
    src = can.rename(columns={"uid": "sid"})[["sid", "subject", "question", "choices"]]
    full = L.records(str(snap.file("results/errata_records.jsonl")), can, False, False)
    ledger, queue, references, timings, agreements = [], [], [], {}, {}
    en_texts = {LN.item_text(q, c) for q, c in zip(src.question, src.choices)} | {str(o) for c in src.choices for o in c}
    load_english(args.cache_dir)
    wanted = args.langs.split(",")
    langs = [x for x in LANGS if x[0] in wanted]
    print(f"::orx:: {json.dumps({'phase': 'heldout', 'step': 0, 'of': len(langs), 'unit': 'languages'})}", flush=True)
    with tempfile.TemporaryDirectory(prefix="heldout-") as work, patch.object(LN, "encoder", pinned_encoder):
        tmp = Path(work)
        for done, (lang, region) in enumerate(langs, 1):
            copies = [("CohereForAI/Global-MMLU", lang, f"data/raw/CohereForAI__Global-MMLU/{lang}/test-00000-of-00001.parquet"),
                      ("openai/MMMLU", region, f"data/raw/openai__MMMLU/test/mmlu_{region}.csv")]
            previous = None
            for dataset, config, name in copies:
                path = snap.file(name)
                raw = pd.read_parquet(path) if name.endswith(".parquet") else pd.read_csv(path, keep_default_na=False)
                raw[ROW] = np.arange(len(raw))
                if "Subject" in raw:  # upstream MMMLU YO-NG labels college_mathematics as "college_mathematics_test.csv_YO-NG.csv"
                    raw["Subject"] = raw.Subject.str.replace(r"_test\.csv_.*\.csv$", "", regex=True)
                d = L.detect(raw)
                tgt = d.assign(tid=raw.index)[["tid", "subject", "question", "choices"]]
                if len(raw) != len(can) or set(tgt.subject) != set(src.subject):
                    raise ValueError(f"{dataset} {config}: unexpected size or subjects")
                if previous is None or not previous[0].equals(tgt):
                    cache = args.cache_dir / f"links_{dataset.replace('/', '__')}_{config}.pkl"
                    if cache.exists():
                        links = pickle.loads(cache.read_bytes())
                    else:
                        t = time.perf_counter()
                        print(f"Linking {dataset} {config}", flush=True)
                        links = LN.link(src, tgt, dict(use_embed=True, mh_question_only=True, taus=TAUS))
                        timings[f"{dataset} {config}"] = round(time.perf_counter() - t, 1)
                        cache.write_bytes(pickle.dumps(links))
                        save_english(args.cache_dir, en_texts)
                        for k in [k for k in LN._mem if k[1] not in en_texts]:
                            del LN._mem[k]  # translated vectors are not reused across languages
                    previous = (tgt, links)
                links = previous[1]
                tgt = tgt.assign(answer_idx=d.answer_idx.values)
                if "sample_id" in raw:  # documented Global-MMLU id: subject/test/index -> canonical subject/index
                    id_rows = {re.sub(r"/test/", "/", str(x)): i for i, x in enumerate(raw.sample_id)}
                else:  # MMMLU has no id: the row at the canonical position
                    id_rows = {u: i for i, u in enumerate(can.uid)}
                ref, agree, anchor_score = build_reference(can, tgt, full, id_rows)
                agreements[f"{dataset} {config}"] = {s: round(a, 4) for s, a in agree.items() if a < 0.99}
                references += [dict(dataset=dataset, config=config, correction_id=u, reference_row="" if v[0] is None else v[0],
                                    basis=v[1], evidence=v[2]) for u, v in ref.items()]
                input_path = tmp / "input.parquet"
                raw.to_parquet(input_path, index=False)
                raw_keys = [LETTERS[x] if x is not None and not pd.isna(x) else None for x in d.answer_idx]
                for policy in ("primary", "full"):
                    for tau in TAUS:
                        rep, out = tmp / "report.json", tmp / "patched.jsonl"

                        def fixed_link(s, t, cfg, _links=links[tau]):
                            pd.testing.assert_frame_equal(t[["tid", "subject", "question", "choices"]].reset_index(drop=True),
                                                          previous[0].reset_index(drop=True), check_dtype=False)
                            return _links
                        argv = ["--file", input_path, "--embed", "--fix-mode", "clean", "--json", rep, "--fix", out]
                        if policy == "primary":
                            argv.append("--joint-only")
                        with patch.object(L.LN, "link", fixed_link):
                            lint(L, argv)
                        report = json.loads(rep.read_text(encoding="utf-8"))
                        changes = diff(raw, out)
                        out.unlink()
                        rows, q = score_run(dataset, config, tau, policy, report, changes, links[tau], raw_keys, can, full,
                                            ref, agree, anchor_score)
                        ledger += rows
                        queue += q
            print(f"::orx:: {json.dumps({'step': done})}", flush=True)
    summary = summarize(ledger)
    for s in summary:
        print("::orx:: " + json.dumps({"row": "heldout", "m": {"copy": f"{s['config']}", "tau": s["threshold"], "policy": s["policy"],
                                                                  "edits": s["edits"], "precision": s["precision"] if s["precision"] != "undefined" else -1}}), flush=True)
    write_csv(args.output_dir / "heldout_ledger.csv", ledger, LEDGER)
    write_csv(args.output_dir / "heldout_summary.csv", summary)
    write_csv(args.output_dir / "heldout_review_queue.csv", queue, LEDGER)
    write_csv(args.output_dir / "heldout_reference.csv", references)
    import importlib.metadata as md
    meta = dict(command="python analyses/patch-precision/scripts/heldout_precision.py --artifact-dir <snapshot>/artifact --cache-dir <cache>",
                held_out_rule=__doc__.split("\n\n")[1], model=MODEL, revision=REVISION, thresholds=TAUS,
                code_sha256={p: sha256(PROJECT_ROOT / "artifact/code" / p) for p in ("errata_lint.py", "lineage.py")},
                inputs_sha256=snap.used, subjects_below_99pct_key_agreement=agreements, link_seconds=timings,
                packages={p: md.version(p) for p in ("torch", "sentence-transformers", "transformers", "numpy", "pandas", "rapidfuzz", "datasketch", "scipy")},
                python=platform.python_version(), hash_seed=os.getenv("PYTHONHASHSEED"), seconds=round(time.perf_counter() - started, 1))
    (args.output_dir / "heldout_run.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    main()
