"""Global-MMLU-Lite (R2-W1): does Lite's omission of flagged MMLU items trace to MMLU-Redux? CPU only, saved snapshots only.

1. Verifies the saved removal-test numbers for Lite (results/removal_tests.csv, results/final_consolidation.json).
2. Overlap with Redux 1.0 vs 2.0: one retained/removed status per uid, then the 5,703 audited items reconciled by scope:
   (a) uids shared by Redux 1.0 and 2.0 (data/errata/redux1_vs_redux2.parquet) split into flagged by both / only 1.0
   (withdrawn in 2.0) / only 2.0 / `ok` by both; (b) Redux 2.0 items in the 30 Redux-1.0 subjects without a joined
   Redux 1.0 row; (c) the 27 subjects audited only by Redux 2.0 (flagged / ok); (d) the 3 Platinum rejects.
   Only an explicit `ok` counts as unflagged.
3. Released metadata: Lite and full Global-MMLU English splits (cultural-sensitivity annotation pool, CS/CA label,
   subject coverage, time_sensitive, required_knowledge); for each field, its association with omission of flagged items.

Two UID aggregation rules, kept distinct (as in the paper):
- all 373 flags (and ok items): a uid is REMOVED if it is absent from more than half of Lite's configurations
  (status in {removed, absent-ok}; the per-item majority of removal_tests.py);
- the 100 wrong-key items: a uid is RETAINED if it is present in at least one configuration (status != removed;
  final_consolidation.py).
Outputs: results/lite_overlap.csv, results/lite_overlap.json, and results/lite_subject_coverage.csv (English split)."""
import os, json, ast
import numpy as np, pandas as pd
from scipy.stats import fisher_exact
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
LITE = "CohereForAI/Global-MMLU-Lite"

def main():
    out = {}
    it = pd.read_parquet(P("results/propagation_items.parquet")); L = it[it["copy"] == LITE].copy()
    n_cfg = int(L.config.nunique())
    L["rm"] = L.status.isin(["removed", "absent-ok"])
    U = L.groupby("uid").agg(error_type=("error_type", "first"), fix_action=("fix_action", "first"), rm_share=("rm", "mean"),
                             any_present=("status", lambda s: bool((s != "removed").any())))
    U["flag"] = U.error_type != "ok"; U["removed"] = U.rm_share > 0.5; U["subject"] = U.index.str.split("/").str[0]
    assert len(U) == 5703 and int(U.flag.sum()) == 373 and int((U.fix_action == "relabel").sum()) == 100
    fk, fr = int((U.flag & ~U.removed).sum()), int((U.flag & U.removed).sum())
    ok_k, ok_r = int((~U.flag & ~U.removed).sum()), int((~U.flag & U.removed).sum())
    wk = U[U.fix_action == "relabel"]; wk_kept = int(wk.any_present.sum())
    rate = ok_k / (ok_k + ok_r)
    # ---- 1. verification against the saved results
    rt = pd.read_csv(P("results/removal_tests.csv"), float_precision="round_trip").set_index("copy").loc[LITE]
    fc = [x for x in json.load(open(P("results/final_consolidation.json")))["removal_only_carriers"] if x["copy"] == LITE][0]
    assert (fk, fr, ok_k, ok_r) == (int(rt.flagged_kept), int(rt.flagged_removed), int(rt.ok_kept), int(rt.ok_removed)) == (1, 372, 198, 5132)
    assert wk_kept == fc["wrongkey_kept_any_config"] == 0
    exp_all, exp_wk = 373 * rate, 100 * rate
    assert abs(exp_all - fc["pooled_expected_kept"]) < 1e-9 and abs(exp_wk - fc["expected_kept_if_untargeted"]) < 1e-9
    assert round(exp_all, 1) == 13.9 and round(exp_wk, 1) == 3.7
    tests = {k: dict(OR=float(rt[o]), p_holm_joint=float(rt[p])) for k, o, p in
             [("overall", "OR", "p_holm_joint"), ("difficulty", "OR_MH_difficulty", "p_MH_difficulty_holm_joint"),
              ("subject", "OR_MH_subject", "p_MH_subject_holm_joint"), ("subject_x_difficulty", "OR_MH_subjdiff", "p_MH_subjdiff_holm_joint")]}
    want = dict(overall=(14.35, .002), difficulty=(13.12, .080), subject=(15.08, .014), subject_x_difficulty=(16.12, .042))
    for k, (o, p) in want.items(): assert round(tests[k]["OR"], 2) == o and round(tests[k]["p_holm_joint"], 3) == p, (k, tests[k])
    out["verification"] = dict(configs=n_cfg, flagged_kept=fk, flagged_removed=fr, ok_kept=ok_k, ok_removed=ok_r, ok_retention=rate,
                               expected_kept_all373=exp_all, expected_kept_wrongkey100=exp_wk, wrongkey_kept_any_config=wk_kept,
                               tests_74_family=tests, n_tests_joint_family=int(rt.n_tests_joint_family),
                               context_OR_MH_diffcorr=dict(OR=float(rt.OR_MH_diffcorr), p_unadjusted=float(rt.p_MH_diffcorr)))
    # ---- 2. overlap with Redux 1.0 vs 2.0
    r12 = pd.read_parquet(P("data/errata/redux1_vs_redux2.parquet")).set_index("uid")
    assert r12.index.is_unique and r12.index.isin(U.index).all()
    s1 = set(r12.index.str.split("/").str[0]); assert len(s1) == 30
    plat = U.error_type == "platinum_rejected"; assert int(plat.sum()) == 3
    ok1 = r12.error_type_r1.reindex(U.index) == "ok"; ok2 = r12.error_type_r2.reindex(U.index) == "ok"
    sh = U.index.isin(r12.index); in1 = U.subject.isin(s1)
    rows_def = [
        ("a", "Shared uid: flagged by 1.0 and 2.0", sh & ~ok1 & ~ok2),
        ("a", "Shared uid: flagged only by 1.0 (withdrawn in 2.0)", sh & ~ok1 & ok2),
        ("a", "Shared uid: flagged only by 2.0", sh & ok1 & ~ok2),
        ("a", "Shared uid: ok in both", sh & ok1 & ok2),
        ("b", "Redux-1.0 subject, no joined 1.0 row: flagged by 2.0", ~sh & in1 & ~plat & U.flag),
        ("b", "Redux-1.0 subject, no joined 1.0 row: ok in 2.0", ~sh & in1 & ~plat & ~U.flag),
        ("c", "Redux-2.0-only subject: flagged", ~sh & ~in1 & ~plat & U.flag),
        ("c", "Redux-2.0-only subject: ok", ~sh & ~in1 & ~plat & ~U.flag),
        ("d", "Platinum reject (outside Redux)", plat)]
    T = []
    for scope, lab, m in rows_def:
        m = np.asarray(m); g = U[m]; w = g[g.fix_action == "relabel"]
        T.append(dict(scope=scope, row=lab, n=int(len(g)), flagged_in_paper=int(g.flag.sum()), retained=int((~g.removed).sum()), removed=int(g.removed.sum()),
                      expected_retained=float(len(g) * rate), wrongkey_n=int(len(w)), wrongkey_retained=int(w.any_present.sum()),
                      wrongkey_removed=int((~w.any_present).sum())))
    T = pd.DataFrame(T)
    cover = np.zeros(len(U), int)
    for _, _, m in rows_def: cover += np.asarray(m, int)
    assert (cover == 1).all(), "overlap rows must partition the 5,703 audited items"
    assert T.n.sum() == 5703 and T.flagged_in_paper.sum() == 373 and T.wrongkey_n.sum() == 100
    T.to_csv(P("results/lite_overlap.csv"), index=False)
    # the 4 withdrawn 1.0 flags are ok in 2.0, so they count as ok items in the removal tests; check that
    assert T.loc[1, "flagged_in_paper"] == 0 and T.loc[1, "n"] == 4
    # removal of shared 1.0 flags vs flags in subjects Redux 1.0 never audited (both are 2.0 flags)
    a, c = T.iloc[0], T.iloc[6]
    tb = [[int(a.retained), int(a.removed)], [int(c.retained), int(c.removed)]]
    okin1 = U[~U.flag & in1]; okout = U[~U.flag & ~in1 & ~plat]
    n_s2 = int(U[~plat].subject.nunique()); assert n_s2 == 57
    out["overlap"] = dict(rows=T.to_dict("records"), redux1_subjects=sorted(s1), n_redux1_subjects=len(s1), n_redux2_subjects=n_s2,
                          redux1_rows_raw=3000, redux1_rows_joined=int(len(r12)),
                          redux1_residual_rows=3000 - int(len(r12)),
                          shared_vs_redux2_only_flags=dict(table_retained_removed=tb, fisher_p_two_sided=float(fisher_exact(tb)[1])),
                          ok_retention_in_redux1_subjects=float((~okin1.removed).mean()), ok_retention_in_redux2_only_subjects=float((~okout.removed).mean()))
    # ---- 3. released metadata
    lite = pd.read_parquet(P("data/raw/CohereForAI__Global-MMLU-Lite/en/test-00000-of-00001.parquet"))
    gm = pd.read_parquet(P("data/raw/CohereForAI__Global-MMLU/en/test-00000-of-00001.parquet"))
    can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
    to_uid = lambda s: s.replace("/test/", "/")
    gm["uid"] = gm.sample_id.map(to_uid); lite["uid"] = lite.sample_id.map(to_uid)
    assert gm.uid.isin(can.index).all() and lite.uid.isin(gm.uid).all()
    norm = lambda x: " ".join(str(x).split()).lower()
    q_agree = float(np.mean([norm(q) == norm(can.at[u, "question"]) for u, q in zip(gm.uid, gm.question)]))
    gm = gm.set_index("uid"); A = U.join(gm[["is_annotated", "cultural_sensitivity_label", "time_sensitive", "required_knowledge"]], how="left")
    A["in_lite_en"] = A.index.isin(set(lite.uid))
    # Count English items by UID. The multilingual majority rule is used only in the removal tests above.
    assert gm.index.is_unique and lite.uid.is_unique and A.index.isin(gm.index).all()
    assert (gm.loc[lite.uid, "subject"].to_numpy() == lite.subject.to_numpy()).all()
    assert (gm.loc[A.index, "subject"].to_numpy() == A.subject.to_numpy()).all()
    subjects = gm.groupby("subject").agg(full_en=("subject", "size"), annotated_en=("is_annotated", "sum"))
    subjects["lite_en"] = lite.groupby("subject").size().reindex(subjects.index, fill_value=0)
    audited = A.assign(flagged_kept=A.flag & A.in_lite_en).groupby("subject").agg(
        audited=("flag", "size"), flagged=("flag", "sum"),
        audited_kept=("in_lite_en", "sum"), flagged_kept=("flagged_kept", "sum"))
    subjects = subjects.join(audited, validate="one_to_one")
    assert not subjects.isna().any().any()
    assert subjects.lite_en.sum() == len(lite) and subjects.flagged.sum() == int(U.flag.sum())
    subjects["lite_share_of_full_en"] = subjects.lite_en / subjects.full_en
    subjects["flag_share_of_audited"] = subjects.flagged / subjects.audited
    subjects.to_csv(P("results/lite_subject_coverage.csv"), float_format="%.8f")
    represented = subjects.loc[subjects.lite_en > 0, "lite_en"]
    agree = float(((~A.removed) == A.in_lite_en).mean())
    def fisher(x, y):
        t = [[int((x & y).sum()), int((x & ~y).sum())], [int((~x & y).sum()), int((~x & ~y).sum())]]
        o, p = fisher_exact(t); return dict(table=t, OR=float(o), p_two_sided=float(p))
    vote = lambda s, v: (lambda l: sum(x == v for x in l) > len(l) / 2 if l else False)(ast.literal_eval(s) if isinstance(s, str) else [])
    A["time_sensitive_yes"] = A.time_sensitive.map(lambda s: vote(s, "Yes"))
    A["knowledge_none"] = A.required_knowledge.map(lambda s: vote(s, "none"))
    ann = A[A.is_annotated == True]
    ls = set(lite.subject); A["lite_subject"] = A.subject.isin(ls)
    meta = dict(
        lite_en_rows=int(len(lite)), lite_en_all_annotated=bool(lite.is_annotated.all()), lite_en_labels=lite.cultural_sensitivity_label.value_counts().to_dict(),
        lite_en_subjects=int(len(ls)), global_mmlu_en_rows=int(len(gm)), global_mmlu_en_annotated=int(gm.is_annotated.sum()),
        min_lite_items_in_represented_subject=int(represented.min()),
        max_lite_items_in_represented_subject=int(represented.max()),
        global_mmlu_en_labels=gm.cultural_sensitivity_label.value_counts().to_dict(),
        global_mmlu_question_matches_canonical=q_agree,
        lite_en_membership_vs_majority_status_agreement=agree,
        audited_annotated=int((A.is_annotated == True).sum()),
        flagged_annotated=int((A.flag & (A.is_annotated == True)).sum()),
        # (i) is a flagged item less likely to enter the annotation pool from which Lite was drawn?
        flag_vs_annotated=fisher(A.flag, A.is_annotated == True),
        # (ii) within the annotation pool, is a flagged item less likely to be chosen for Lite?
        within_pool_flag_vs_in_lite=fisher(ann.flag, ann.in_lite_en),
        within_pool_expected_flagged_in_lite=float(ann.flag.sum() * ann[~ann.flag].in_lite_en.mean()),
        within_pool_by_label={lab: dict(fisher(g.flag, g.in_lite_en), n=int(len(g)), flagged=int(g.flag.sum()))
                              for lab, g in ann.groupby("cultural_sensitivity_label")},
        # (iii) subject coverage
        flagged_in_subjects_absent_from_lite=int((A.flag & ~A.lite_subject).sum()),
        ok_in_subjects_absent_from_lite=int((~A.flag & ~A.lite_subject).sum()),
        flag_vs_lite_subject=fisher(A.flag, A.lite_subject),
        # (iv) other annotation fields within the pool
        within_pool_flag_vs_time_sensitive=fisher(ann.flag, ann.time_sensitive_yes),
        within_pool_flag_vs_knowledge_none=fisher(ann.flag, ann.knowledge_none),
        within_pool_label_CS_vs_flag=fisher(ann.cultural_sensitivity_label == "CS", ann.flag),
        lite_card_mentions_redux=("redux" in open(P("data/raw/CohereForAI__Global-MMLU-Lite/README.txt")).read().lower()),
        global_mmlu_card_mentions_redux=("redux" in open(P("data/raw/CohereForAI__Global-MMLU/README.txt")).read().lower()))
    out["metadata"] = meta
    json.dump(out, open(P("results/lite_overlap.json"), "w"), indent=1, default=str)
    print(T.to_string()); print(json.dumps({k: v for k, v in out.items() if k != "overlap"}, indent=1, default=str))
    print(json.dumps({k: v for k, v in out["overlap"].items() if k != "rows"}, indent=1, default=str))

if __name__ == "__main__":
    main()
