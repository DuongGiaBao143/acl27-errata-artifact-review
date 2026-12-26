"""Build the canonical MMLU test table (cais/mmlu) with stable uids, and the
errata table from MMLU-Redux 2.0 (+ Redux 1.0 and Platinum mmlu_math as secondary sources).
Outputs: data/items/canonical.parquet, data/errata/errata.parquet, results/errata_summary.json"""
import os, re, glob, json, unicodedata
import pandas as pd, numpy as np
from datasets import Dataset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s

def key(q, ch):
    return norm(q) + " || " + " | ".join(norm(c) for c in ch)

def parse_letters(x, n=4):
    """Parse Redux 'correct_answer' into a set of option indices; None if unparsable."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = str(x).strip()
    if re.fullmatch(r"[0-3](\.0)?", s):
        return {int(float(s))}
    if re.fullmatch(r"[A-Da-d]", s):
        return {"abcd".index(s.lower())}
    toks = re.split(r"\s*(?:,|and|&|/|or)\s*", s)
    out = set()
    for t in toks:
        t = t.strip().strip(".")
        if re.fullmatch(r"[0-3](\.0)?", t): out.add(int(float(t)))
        elif re.fullmatch(r"[A-Da-d]", t): out.add("abcd".index(t.lower()))
        else: return None
    return out or None

def main():
    can = pd.read_parquet(os.path.join(RAW, "cais__mmlu/all/test-00000-of-00001.parquet"))
    can["idx"] = can.groupby("subject").cumcount()
    can["uid"] = can["subject"] + "/" + can["idx"].astype(str)
    can["key"] = [key(q, c) for q, c in zip(can.question, can.choices)]
    can["choices"] = can["choices"].map(list)
    can[["uid", "subject", "idx", "question", "choices", "answer", "key"]].to_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    keymap = {}
    for u, k in zip(can.uid, can.key):
        keymap.setdefault(k, []).append(u)
    dup_keys = sum(1 for v in keymap.values() if len(v) > 1)

    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "edinburgh-dawg__mmlu-redux-2.0/*/data-*.arrow"))):
        subj = f.split("/")[-2]
        for i, r in enumerate(Dataset.from_file(f)):
            r["subject"] = subj; r["redux_idx"] = i; rows.append(r)
    rx = pd.DataFrame(rows)
    rx["key"] = [key(q, c) for q, c in zip(rx.question, rx.choices)]
    # match to canonical: same subject + exact normalized key
    def match(r):
        c = [u for u in keymap.get(r.key, []) if u.startswith(r.subject + "/")]
        return c[0] if len(c) >= 1 else None
    used = set()
    def match_unique(r):
        c = [u for u in keymap.get(r.key, []) if u.startswith(r.subject + "/")]
        for u in c:
            if u not in used:
                used.add(u); return u
        return c[0] if c else None
    rx["uid"] = rx.apply(match_unique, axis=1)
    rx["n_match"] = rx.apply(lambda r: len([u for u in keymap.get(r.key, []) if u.startswith(r.subject + "/")]), axis=1)
    unmatched = rx[rx.uid.isna()]
    # fallback: question-only match within subject
    qmap = {}
    for u, q, s in zip(can.uid, can.question, can.subject):
        qmap.setdefault((s, norm(q)), []).append(u)
    for i in unmatched.index:
        c = qmap.get((rx.at[i, "subject"], norm(rx.at[i, "question"])), [])
        if len(c) == 1:
            rx.at[i, "uid"] = c[0]; rx.at[i, "n_match"] = -1
    # fuzzy fallback (Redux 2.0 contains a few edited / mojibake'd questions)
    from rapidfuzz import process, fuzz
    for i in rx[rx.uid.isna()].index:
        c = can[can.subject == rx.at[i, "subject"]]
        m = process.extractOne(rx.at[i, "key"], c.key.tolist(), scorer=fuzz.ratio)
        chm = [j for j, ch in enumerate(c.choices) if [norm(x) for x in ch] == [norm(x) for x in rx.at[i, "choices"]]]
        if m[1] >= 85:
            rx.at[i, "uid"] = c.iloc[m[2]].uid; rx.at[i, "n_match"] = -2
        elif len(chm) == 1:
            rx.at[i, "uid"] = c.iloc[chm[0]].uid; rx.at[i, "n_match"] = -3
    canon_ans = dict(zip(can.uid, can.answer))
    rx["canon_answer"] = rx.uid.map(canon_ans)
    rx["answer_matches_canon"] = rx.answer == rx.canon_answer
    rx["corr_set"] = rx.correct_answer.map(parse_letters)

    def fix(r):
        et = r.error_type
        if et == "ok":
            return "none", None
        if et == "wrong_groundtruth":
            cs = r.corr_set
            if cs and len(cs) == 1 and list(cs)[0] != r.answer:
                return "relabel", list(cs)[0]
            if cs and len(cs) > 1:
                return "multi", None
            return "drop", None   # wrong label but no single parsable fix
        return "drop", None
    fx = rx.apply(fix, axis=1, result_type="expand")
    rx["fix_action"], rx["fixed_answer"] = fx[0], fx[1]
    rx["source_set"] = "redux2"
    keep = ["uid", "subject", "redux_idx", "question", "choices", "answer", "canon_answer", "answer_matches_canon",
            "error_type", "correct_answer", "fix_action", "fixed_answer", "n_match"]
    rx["choices"] = rx["choices"].map(list)
    rx["correct_answer"] = rx["correct_answer"].astype(str)
    rx[keep].to_parquet(os.path.join(ROOT, "data/errata/redux2_all.parquet"))

    # Redux 1.0 (secondary): agreement of error flags with 2.0
    r1 = []
    for f in sorted(glob.glob(os.path.join(RAW, "edinburgh-dawg__mmlu-redux/*/data-*.arrow"))):
        subj = f.split("/")[-2]
        for r in Dataset.from_file(f):
            r["subject"] = subj; r1.append(r)
    r1 = pd.DataFrame(r1)
    r1["key"] = [key(q, c) for q, c in zip(r1.question, r1.choices)]
    r1["uid"] = r1.apply(match, axis=1)

    # Platinum mmlu_math
    pl = pd.read_parquet(os.path.join(RAW, "madrylab__platinum-bench/mmlu_math/test-00000-of-00001.parquet"))
    pl["key"] = [key(q, c) for q, c in zip(pl.question, pl.choices)]
    pl["uid"] = pl.apply(match, axis=1)

    summ = {
        "canonical_n": int(len(can)), "canonical_duplicate_keys": int(dup_keys),
        "redux2_n": int(len(rx)), "redux2_matched": int(rx.uid.notna().sum()),
        "redux2_matched_question_only": int((rx.n_match == -1).sum()),
        "redux2_matched_fuzzy": int((rx.n_match == -2).sum()), "redux2_matched_choices_only": int((rx.n_match == -3).sum()),
        "redux2_question_differs_from_canonical": int((rx.n_match < 0).sum()),
        "redux2_answer_equals_canonical": int(rx.answer_matches_canon.sum()),
        "redux2_error_types": rx.error_type.value_counts().to_dict(),
        "redux2_fix_actions": rx.fix_action.value_counts().to_dict(),
        "redux2_nonok": int((rx.error_type != "ok").sum()),
        "redux1_n": int(len(r1)), "redux1_matched": int(r1.uid.notna().sum()),
        "redux1_error_types": r1.error_type.value_counts().to_dict(),
        "platinum_mmlu_math_n": int(len(pl)), "platinum_matched": int(pl.uid.notna().sum()),
        "platinum_status": pl.cleaning_status.value_counts().to_dict(),
    }
    # redux1 vs redux2 flag agreement on overlapping uids
    m = r1.dropna(subset=["uid"]).drop_duplicates("uid").merge(rx.dropna(subset=["uid"]).drop_duplicates("uid")[["uid", "error_type"]], on="uid", suffixes=("_r1", "_r2"))
    summ["redux1_redux2_overlap"] = int(len(m))
    summ["redux1_redux2_nonok_agree"] = float(((m.error_type_r1 != "ok") == (m.error_type_r2 != "ok")).mean()) if len(m) else None
    summ["redux1_nonok_r2_ok"] = int(((m.error_type_r1 != "ok") & (m.error_type_r2 == "ok")).sum())
    summ["redux1_ok_r2_nonok"] = int(((m.error_type_r1 == "ok") & (m.error_type_r2 != "ok")).sum())
    m[["uid", "error_type_r1", "error_type_r2"]].to_parquet(os.path.join(ROOT, "data/errata/redux1_vs_redux2.parquet"))  # round 5: withdrawn records
    pr = pl[pl.cleaning_status == "rejected"]
    summ["platinum_rejected_uids"] = pr.uid.tolist()
    summ["platinum_rejected_redux2_type"] = [rx.set_index("uid").error_type.get(u) if u else None for u in pr.uid]

    # final errata table = all non-ok Redux-2 items (+ platinum rejected not already flagged)
    er = rx[rx.error_type != "ok"][keep].copy()
    extra = []
    for u in pr.uid:
        if u is not None and u not in set(er.uid):
            c = can.set_index("uid").loc[u]
            extra.append({"uid": u, "subject": c.subject, "redux_idx": -1, "question": c.question, "choices": list(c.choices),
                          "answer": int(c.answer), "canon_answer": int(c.answer), "answer_matches_canon": True,
                          "error_type": "platinum_rejected", "correct_answer": "None", "fix_action": "drop",
                          "fixed_answer": None, "n_match": 1})
    if extra:
        er = pd.concat([er, pd.DataFrame(extra)], ignore_index=True)
    er["source_set"] = np.where(er.error_type == "platinum_rejected", "platinum", "redux2")
    er.to_parquet(os.path.join(ROOT, "data/errata/errata.parquet"))
    summ["errata_total"] = int(len(er))
    summ["errata_by_action"] = er.fix_action.value_counts().to_dict()
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(summ, open(os.path.join(ROOT, "results/errata_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))
    print(rx[rx.uid.isna()][["subject", "question"]].head())
    print(rx[(~rx.answer_matches_canon) & rx.uid.notna()][["uid", "answer", "canon_answer", "error_type"]].head(20))

if __name__ == "__main__":
    main()
