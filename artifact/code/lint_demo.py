"""Round 4: the patch-record format and errata-lint end to end on a real copy, MMLU-Pro (10 options, rewritten distractors,
4,576 Open LLM Leaderboard v2 entries scored on it).
 1) errata-lint reads the patch records (results/errata_records.jsonl; content hashes checked), links them to the pinned
    MMLU-Pro snapshot by content and reports which upheld wrong keys are live;
 2) --fix --fix-mode relabel --upheld-after-tiebreak writes a patched copy (keys only; the item set is unchanged, so scores stay comparable);
 3) checks: every changed row's new key option has the text of the record's corrected option (key_text), no other row changed,
    and re-linting the patched copy finds no live upheld wrong key; the lint's statuses agree with the census
    (results/propagation_items.parquet, MMLU-Pro);
 4) id joins: what an id-based patch would do on Global-MMLU zh/ko, whose high_school_world_history ids are reordered.
Outputs results/lint_demo/*.json|jsonl, results/lint_demo.json"""
import os, sys, json, subprocess
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
OUT = "results/lint_demo"; os.makedirs(P(OUT), exist_ok=True)  # relative paths only (cwd = artifact/), so no machine path is logged
L = "ABCDEFGHIJ"

def lint(*args):
    r = subprocess.run([sys.executable, P("code/errata_lint.py"), *args], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, r.stdout

def main():
    src = "data/copies/TIGER-Lab__MMLU-Pro.parquet"
    rc1, o1 = lint("--file", src, "--upheld-after-tiebreak", "--json", os.path.join(OUT, "pro_report.json"), "--fix-mode", "relabel", "--fix", os.path.join(OUT, "pro_patched.jsonl"))
    rep = pd.read_json(P(OUT, "pro_report.json"))
    rc2, o2 = lint("--file", os.path.join(OUT, "pro_patched.jsonl"), "--upheld-after-tiebreak", "--json", os.path.join(OUT, "pro_patched_report.json"))
    rep2 = pd.read_json(P(OUT, "pro_patched_report.json"))
    a = pd.read_parquet(P(src)); b = pd.read_json(P(OUT, "pro_patched.jsonl"), lines=True)
    changed = [i for i in range(len(a)) if int(a.answer_idx.iloc[i]) != int(b.answer_idx.iloc[i])]
    rec = pd.read_json(P("results/errata_records.jsonl"), lines=True).set_index("source_id")
    rr = rep[rep.status == "UNFORWARDED"].set_index("row")
    text_ok = sum(str(list(b.choices.iloc[i])[int(b.answer_idx.iloc[i])]).strip() == str(rec.at[rr.at[i, "uid"], "key_text"]).strip()
                  for i in changed if i in rr.index)
    # agreement with the census for MMLU-Pro (relabel items present in the copy)
    it = pd.read_parquet(P("results/propagation_items.parquet")); cen = it[(it["copy"] == "TIGER-Lab/MMLU-Pro") & (it.fix_action == "relabel")].set_index("uid").status
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid"); up = set(A.index[A.final == "corrected"])
    lr = rep[rep.fix == "relabel"].set_index("uid").status.map({"UNFORWARDED": "preserved", "forwarded": "forwarded", "changed": "changed", "absent": "removed"})
    cu = cen.reindex(sorted(up)); lu = lr.reindex(sorted(up))
    # id joins on Global-MMLU zh/ko (sample_id inherits MMMLU's reordered high_school_world_history rows)
    mis = pd.read_csv(P("results/misalignment.csv"))
    hsw = [u for u in rec.index if u.startswith("high_school_world_history/")]
    idj = {}
    for cfg, g in mis.groupby("config"):
        moved = g[g.sid != g.tid]; t2s = dict(zip(g.tid, g.sid))
        idj[cfg] = dict(rows_moved=int(len(moved)), records_in_subject=len(hsw),
                        records_patching_wrong_question=int(sum(1 for u in hsw if u in t2s and t2s[u] != u)))
    out = dict(lint_exit=rc1, lint_stdout=o1.strip().splitlines(), relint_exit=rc2, relint_stdout=o2.strip().splitlines(),
               pro_rows=int(len(a)), errata_found=int((rep.status != "absent").sum()),
               relabel_found=int(((rep.fix == "relabel") & (rep.status != "absent")).sum()),
               upheld_live_before=int(((rep.fix == "relabel") & (rep.status == "UNFORWARDED")).sum()),
               upheld_forwarded_before=int(((rep.fix == "relabel") & (rep.status == "forwarded")).sum()),
               rows_changed=len(changed), rows_changed_key_text_ok=int(text_ok),
               upheld_live_after=int(((rep2.fix == "relabel") & (rep2.status == "UNFORWARDED")).sum()),
               upheld_forwarded_after=int(((rep2.fix == "relabel") & (rep2.status == "forwarded")).sum()),
               nokey_live=int(((rep.fix == "drop") & (rep.status == "UNFORWARDED")).sum()),
               census_agreement_upheld=float((cu.fillna("removed") == lu.fillna("removed")).mean()),
               id_join_global_mmlu=idj)
    json.dump(out, open(P("results/lint_demo.json"), "w"), indent=1)
    # we redistribute no benchmark text: keep only the key diff (row, old key, new key, record id) and delete the patched copy
    pd.DataFrame([dict(row=i, uid=rr.at[i, "uid"] if i in rr.index else None, old_key=L[int(a.answer_idx.iloc[i])], new_key=L[int(b.answer_idx.iloc[i])])
                  for i in changed]).to_csv(P(OUT, "pro_patch_diff.csv"), index=False)
    os.remove(P(OUT, "pro_patched.jsonl"))
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
