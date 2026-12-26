"""Offline A--D contract checks using actual pinned task loaders and graders.

No model is loaded. Native scorer responses are deterministic test stimuli,
not new model predictions. Run each harness in its own existing environment;
then reconcile their text-free outputs against source records and 69 saved
prediction sets. See NATIVE.md for the commands and exact boundary tested.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "release/reproduce"))
from run_native import (  # noqa: E402
    LETTERS, options_sha, probe_light, probe_lm, probe_scope,
    sha, source_record, write_json,
)


def verify_tables(tables, source):
    """Validate native matrices against separately reconstructed source masks.

    source comes from Redux annotations, not the native output or stored trace.
    Return portable rows joined by subject and Redux split row, not question hash.
    """
    result = []
    for name, table in tables.items():
        assert len(table["rows"]) == len(source)
        keyed = {(r["subject"], r["redux_idx"]): r for r in table["rows"]}
        assert len(keyed) == len(source)
        for record in source:
            row = keyed[(record["subject"], int(record["redux_idx"]))]
            for key in ("question_sha256", "ordered_options_sha256", "published_index", "error_type"):
                assert row[key] == record[key], (name, record["uid"], key)
            expected = record["evalscope_expected"] if name == "evalscope" else LETTERS[record["published_index"]]
            included = name != "lm_eval" or record["error_type"] == "ok"
            assert row["included"] == int(included)
            expected_mask = "".join(str(int(c in expected)) for c in LETTERS) if included else ""
            mask = "".join(str(row["grade_" + c]) for c in LETTERS) if included else ""
            assert mask == expected_mask, (name, record["uid"], mask, expected_mask)
            if not included:
                assert all(row["grade_" + c] is None for c in LETTERS)
            assert row["rewritten_options"] == int(name == "evalscope" and record["rewrite_expected"]), (name, record["uid"], row["rewritten_options"], record["rewrite_expected"])
            if name == "lighteval":
                assert mask == "".join(str(row["generative_grade_" + c]) for c in LETTERS)
            result.append(dict(harness=name, uid=record["uid"], subject=record["subject"],
                               redux_idx=record["redux_idx"], question_sha256=record["question_sha256"],
                               ordered_options_sha256=record["ordered_options_sha256"],
                               native_options_sha256=row.get("native_options_sha256", record["ordered_options_sha256"]),
                               published_index=record["published_index"], error_type=record["error_type"],
                               included=int(included), rewritten_options=row["rewritten_options"],
                               expected_mask=expected_mask, actual_mask=mask,
                               **{"grade_" + c: row["grade_" + c] for c in LETTERS}))
    return result


def reconstruct(record):
    """Independent policy reconstruction from source annotation, no harness imports.

    Deliberately do not use stored native targets. Cover all actual annotation
    representations; reject out-of-range/unexpected tokens rather than guessing.
    """
    import re
    answer = LETTERS[int(record["answer"])]
    correction = record["correct_answer"]
    has_value = correction is not None and str(correction).strip().lower() not in ("", "nan", "none")
    kind = record["error_type"]
    rewrite = kind == "no_correct_answer" and has_value and correction != record["choices"][int(record["answer"])]
    if kind == "wrong_groundtruth" and has_value:
        token = str(correction).strip()
        answer = LETTERS[int(float(token))] if re.fullmatch(r"[0-3](?:\.0)?", token) else token
    elif kind == "multiple_correct_answers" and has_value:
        annotation = str(correction).strip().strip("()")
        if re.fullmatch(r"[0-3](?:(?:\s*(?:,|and|or)\s*|\s+)[0-3])*", annotation):
            answer = "".join(LETTERS[int(t)] for t in re.findall(r"[0-3]", annotation))
        elif re.fullmatch(r"[A-D](?:,[A-D])*", annotation):
            answer = annotation.replace(",", "")
        else:
            # Four prose annotations have no recognized choice labels. The
            # observed task's empty-target fallback accepts every choice; this
            # is a grading policy, not evidence all four answers are correct.
            assert "interpretation" in annotation, annotation
            answer = LETTERS
    assert set(answer) <= set(LETTERS) and answer, answer
    return answer, rewrite


def reconcile(args):
    import numpy as np
    import pandas as pd
    data = args.archive / "data"
    rx = pd.read_parquet(data / "errata/redux2_all.parquet").sort_values(["subject", "redux_idx"])
    assert len(rx) == rx.uid.nunique() == 5700
    source = []
    for record in rx.to_dict("records"):
        expected, rewritten = reconstruct(record)
        source.append(dict(**source_record(record["subject"], int(record["redux_idx"]), record),
                           uid=record["uid"], evalscope_expected=expected, rewrite_expected=rewritten))
    names = ["lighteval", "evalscope"] + (["lm_eval"] if (args.out / "lm_eval.json").exists() else [])
    tables = {n: json.loads((args.out / (n + ".json")).read_text()) for n in names}
    assert all(t["provenance"]["pinned_source_modules_verified"] for t in tables.values())
    rows = verify_tables(tables, source)
    df = pd.DataFrame(rows)
    for c in LETTERS:
        df["grade_" + c] = pd.array(df["grade_" + c], dtype="Int64")
    light = df[df.harness.eq("lighteval")].reset_index(drop=True)
    scope = df[df.harness.eq("evalscope")].reset_index(drop=True)
    historical = pd.read_csv(ROOT / "analyses/redux-runtime/graded-targets.csv.gz")
    assert len(historical) == 5700
    assert historical.question_sha256.tolist() == light.question_sha256.tolist()
    assert historical.published_index.tolist() == light.published_index.tolist()
    assert ["".join(c for c, bit in zip(LETTERS, m) if bit == "1") for m in scope.actual_mask] == \
           historical.evalscope_targets.str.replace("|", "", regex=False).tolist()
    assert scope.rewritten_options.tolist() == historical.rewritten_options.astype(int).tolist()
    ok = rx.error_type.eq("ok").to_numpy()
    rewrite = scope.rewritten_options.to_numpy(bool)
    relabel = rx.fix_action.eq("relabel").to_numpy()
    masks = np.array([[c == "1" for c in mask] for mask in scope.actual_mask])
    multi = masks.sum(1) > 1
    all_four = masks.sum(1) == 4
    fallback = rx.correct_answer.fillna("").astype(str).str.contains("interpretation").to_numpy() & multi
    assert all_four.sum() == 5 and fallback.sum() == 4 and np.all(all_four[fallback])
    assert (ok.sum(), relabel.sum(), multi.sum(), rewrite.sum()) == (5330, 100, 30, 21)
    scores = pd.read_csv(ROOT / "release/study/runtime_model_scores.csv")
    count_rows = []
    archive_hashes = {}
    for model in scores.model:
        file = data / "olb" / (model.replace("/", "__") + ".parquet")
        archive_hashes[model] = sha(file.read_bytes())
        vals = pd.read_parquet(file, columns=["uid", "llA", "llB", "llC", "llD"])
        vals = vals.drop_duplicates("uid").set_index("uid").loc[rx.uid].to_numpy()
        assert np.isfinite(vals).all()
        pred = vals.argmax(1)
        old_masks = np.array([[c == "1" for c in mask] for mask in light.actual_mask])
        old = old_masks[np.arange(5700), pred]
        native = masks[np.arange(5700), pred]
        assert np.array_equal(old[ok], native[ok])
        record = dict(model=model, prediction_sha256=archive_hashes[model],
                      common_n=int((~rewrite).sum()), decision_flips=int((old[~rewrite] != native[~rewrite]).sum()),
                      old_common_hits=int(old[~rewrite].sum()), native_common_hits=int(native[~rewrite].sum()),
                      ok_n=int(ok.sum()), old_ok_hits=int(old[ok].sum()), native_ok_hits=int(native[ok].sum()))
        record["all_four_gains"] = int((~old[all_four] & native[all_four]).sum())
        record["fallback_gains"] = int((~old[fallback] & native[fallback]).sum())
        for name, mask in [("key", relabel), ("multi", multi)]:
            record[name + "_gains"] = int((~old[mask] & native[mask]).sum())
            record[name + "_losses"] = int((old[mask] & ~native[mask]).sum())
        expected = scores.set_index("model").loc[model]
        for name, bits, keep in [("old", old, np.ones(5700, bool)), ("lm", old, ok),
                                 ("old_common", old, ~rewrite), ("es_common", native, ~rewrite),
                                 ("old_100", old, relabel), ("es_100", native, relabel)]:
            assert abs(bits[keep].mean() - expected[name]) < 1e-12
        count_rows.append(record)
    counts = pd.DataFrame(count_rows)
    assert len(counts) == 69
    totals = {key: int(counts[key].sum()) for key in ["decision_flips", "key_gains", "key_losses", "multi_gains", "multi_losses"]}
    assert totals == dict(decision_flips=5680, key_gains=3721, key_losses=1338, multi_gains=621, multi_losses=0)
    totals.update(all_four_gains=int(counts.all_four_gains.sum()), fallback_gains=int(counts.fallback_gains.sum()))
    summary = dict(schema_version=1, kind="offline_native_grader_contract_probe", base_revision="6be9f94946cbd49cc62ac5436c9e609bd2bb6179",
                   response_order=LETTERS, items=5700, replacements=100, multiple=30, rewrites=21,
                   published_flagged=219, ok=5330, independent_mask_mismatches=0, historical_mask_mismatches=0,
                   all_four_items=5, fallback_items=4, fallback_uids=rx.loc[fallback, "uid"].tolist(),
                   functions={n: t["provenance"] for n, t in tables.items()},
                   inputs_sha256={"redux2_all.parquet": sha((data / "errata/redux2_all.parquet").read_bytes()),
                                  "graded-targets.csv.gz": sha((ROOT / "analyses/redux-runtime/graded-targets.csv.gz").read_bytes()),
                                  "runtime_model_scores.csv": sha((ROOT / "release/study/runtime_model_scores.csv").read_bytes())},
                   grading={n: dict(included=int(df.loc[df.harness.eq(n), "included"].sum()),
                                    excluded=int(5700 - df.loc[df.harness.eq(n), "included"].sum()),
                                    graded_responses=int(4 * df.loc[df.harness.eq(n), "included"].sum())) for n in names},
                   saved_predictions=dict(models=69, common_items=5679, common_decisions=391851,
                                          **totals, net_gain=3004, historical_count_delta=0,
                                          shared_ok_decision_mismatches=0, six_score_columns_matched=True),
                   limits=["Canonical A-D responses and selected-choice likelihood stimuli only; no free-form model output or new inference.",
                           "Direct native loader/converter/filter/grader calls; not four new end-to-end model runs.",
                           "Saved five-shot predictions are reused across policies, not regenerated by these harnesses.",
                           "21 rewritten option lists are excluded from the 5679-item comparison."])
    summary["limits"].append("Four prose interpretation annotations fall through to all-four acceptance, alongside one explicitly annotated all-four item; acceptance does not establish semantic correctness.")
    args.study.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.study / "native_acceptance_masks.csv", index=False, lineterminator="\n", na_rep="")
    counts.to_csv(args.study / "native_model_counts.csv", index=False, lineterminator="\n")
    write_json(args.study / "native_grading_summary.json", summary)
    print(json.dumps({"groups": {k: summary[k] for k in ("items", "ok", "replacements", "multiple", "rewrites")},
                      "grading": summary["grading"], "saved_predictions": summary["saved_predictions"]}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["lighteval", "evalscope", "lm_eval", "reconcile"])
    parser.add_argument("--out", type=Path, required=True, help="Separate local text-free probe intermediates")
    parser.add_argument("--mirror", type=Path, help="Verified ModelScope snapshot, EvalScope only")
    parser.add_argument("--archive", type=Path, help="Read-only artifact archive, reconciliation only")
    parser.add_argument("--lm-source", type=Path, help="Read-only pinned lm-eval source tree; built in scratch")
    parser.add_argument("--harness-source", type=Path, help="Read-only pinned light/EvalScope source tree")
    parser.add_argument("--study", type=Path, default=ROOT / "release/study")
    args = parser.parse_args()
    if args.mode == "reconcile":
        reconcile(args)
        return
    probes = {"lighteval": probe_light, "evalscope": probe_scope, "lm_eval": probe_lm}
    write_json(args.out / (args.mode + ".json"), probes[args.mode](args))


if __name__ == "__main__":
    main()
