"""EvalScope's MMLU-Redux adapter (round-3 R2-W2): does it apply Redux's corrections?
We copy the adapter's `record_to_sample` target logic verbatim from the pinned EvalScope snapshot
(data/harness/modelscope_evalscope, file evalscope/benchmarks/mmlu_redux/mmlu_redux_adapter.py; HEAD and the commit that introduced
the logic, e2c6caf4, 2025-08-25; the first version 1b29584b, 2025-03-28, graded on `answer`) and run it on the raw Redux 2.0 records
(the HF release, `edinburgh-dawg/mmlu-redux-2.0`; EvalScope's default source is a ModelScope mirror of it, which we did not download).
No model is run. For our 100 wrong-key items we check whether the adapter's gold equals our parsed corrected key.
Output: results/evalscope_redux.json, results/evalscope_items.csv (per wrong-key item: corrected key applied?)"""
import os, glob, json, subprocess
import pandas as pd
from datasets import Dataset
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
REPO = P("data/harness/modelscope_evalscope"); F = "evalscope/benchmarks/mmlu_redux/mmlu_redux_adapter.py"

def evalscope_targets(record):
    """Verbatim copy of the target logic of MMLUReduxAdapter.record_to_sample (EvalScope HEAD fb61a8dd)."""
    error_type = record['error_type']
    choices = list(record['choices'])
    target_index_list = [int(record['answer'])]
    correct_answer = record['correct_answer']
    if error_type == 'no_correct_answer' and correct_answer:
        choices[target_index_list[0]] = correct_answer
    elif error_type == 'wrong_groundtruth' and correct_answer:
        try:
            target_index_list = [int(correct_answer)]
        except ValueError:
            choice_index = ord(correct_answer) - ord('A')
            target_index_list = [choice_index]
    elif error_type == 'multiple_correct_answers' and correct_answer:
        correct_answer = correct_answer.strip('()')
        try:
            correct_answer = correct_answer.replace(' and ', ',').replace(' or ', ',')
            target_index_list = list(map(int, correct_answer.replace(',', ' ').split()))
        except ValueError:
            try:
                target_index_list = [ord(c) - ord('A') for c in correct_answer.split(',')]
            except TypeError:
                target_index_list = [choices.index(c) for c in correct_answer.split(',') if c in choices]
    return target_index_list, choices

def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True).stdout.strip()

def main():
    head = git("rev-parse", "HEAD"); head_date = git("log", "-1", "--format=%ci", "HEAD")
    hist = git("log", "--format=%h %ci %s", "--follow", "--", F).splitlines()
    src_head = git("show", f"HEAD:{F}"); src_first = git("show", f"1b29584b:{F}"); src_v1 = git("show", f"e2c6caf4:{F}")
    rows = []
    for f in sorted(glob.glob(P("data/raw/edinburgh-dawg__mmlu-redux-2.0/*/data-*.arrow"))):
        subj = f.split("/")[-2]
        for i, r in enumerate(Dataset.from_file(f)):
            r["subject"] = subj; r["redux_idx"] = i; rows.append(r)
    rx = pd.DataFrame(rows)
    ours = pd.read_parquet(P("data/errata/redux2_all.parquet"))[["subject", "redux_idx", "uid", "fix_action", "fixed_answer"]]
    rx = rx.merge(ours, on=["subject", "redux_idx"], how="left")
    out_t, err = [], []
    for r in rx.itertuples():
        try:
            t, _ = evalscope_targets(dict(error_type=r.error_type, choices=r.choices, answer=r.answer, correct_answer=r.correct_answer)); out_t.append(t); err.append(None)
        except Exception as ex:
            out_t.append(None); err.append(type(ex).__name__)
    rx["es_target"] = out_t; rx["es_error"] = err
    rewritten = (rx.error_type == "no_correct_answer") & rx.correct_answer.map(lambda v: bool(v) if v is not None else False)
    nonok = rx.error_type != "ok"
    # an erratum is still graded on the published key alone if gold == [answer] and the option text was not rewritten
    pub_only = nonok & rx.apply(lambda r: r.es_target == [int(r.answer)], axis=1) & ~rewritten
    rel = rx[rx.fix_action == "relabel"]
    applied = rel.apply(lambda r: r.es_target is not None and r.es_target == [int(r.fixed_answer)], axis=1)
    raised = rel.es_error.notna()
    S = dict(evalscope_head=head, evalscope_head_date=head_date, adapter_history=hist,
             head_uses_correct_answer="target_index_list = [int(correct_answer)]" in src_head,
             first_version_1b29584b_grades_on_answer=("int(input_d['answer'])" in src_first) and ("correct_answer" not in src_first),
             e2c6caf4_uses_correct_answer="target_index_list = [int(correct_answer)]" in src_v1,
             default_dataset_id="AI-ModelScope/mmlu-redux-2.0" if "AI-ModelScope/mmlu-redux-2.0" in src_head else None,
             n_records=int(len(rx)), n_wrong_groundtruth=int((rx.error_type == "wrong_groundtruth").sum()),
             n_relabel=int(len(rel)), relabel_applied=int(applied.sum()), relabel_raises=int(raised.sum()),
             relabel_raise_examples=rel[raised].correct_answer.astype(str).value_counts().to_dict(),
             relabel_other=int(len(rel) - applied.sum() - raised.sum()),
             # per-subject files store correct_answer as string, int64 or float64; a numeric 0 / 0.0 (corrected key = option A)
             # is falsy, so `if ... and correct_answer` skips it and the item keeps the original key
             relabel_skipped_numeric_zero=int(rel[~applied].correct_answer.map(lambda v: isinstance(v, (int, float)) and v == 0).sum()),
             all_raises=int(rx.es_error.notna().sum()), all_raises_by_type=rx[rx.es_error.notna()].error_type.value_counts().to_dict(),
             no_correct_answer_rewritten=int(rewritten.sum()), n_nonok=int(nonok.sum()),
             multiple_answers_accepted=int((nonok & rx.es_target.map(lambda t: t is not None and len(t) > 1)).sum()),
             errata_graded_on_published_key_only=int(pub_only.sum()),
             wrongkey_graded_on_published_key=int((pub_only & (rx.fix_action == "relabel")).sum()))
    pd.DataFrame({"uid": rel.uid.values, "applied": applied.values}).to_csv(P("results/evalscope_items.csv"), index=False)  # round 4: per item
    json.dump(S, open(P("results/evalscope_redux.json"), "w"), indent=1)
    print(json.dumps(S, indent=1))

if __name__ == "__main__":
    main()
