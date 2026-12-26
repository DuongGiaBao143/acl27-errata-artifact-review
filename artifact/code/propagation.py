"""Trace every MMLU-Redux 2.0 item (5,700, of which 370 are known errata) + 3 Platinum rejects into every copy.
For each (copy, config, uid) decide: absent / present; copy label mapped back to canonical option space;
status for errata = forwarded / preserved / changed / removed; for ok items = consistent / divergent.
Link method per copy: documented id > validated row position > lineage cascade (exact->norm->minhash->embedding).
Outputs results/propagation_items.parquet, results/propagation_summary.csv, results/propagation_by_type.csv"""
import os, sys, json
import numpy as np, pandas as pd
from rapidfuzz import fuzz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lineage as LN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = lambda f: pd.read_parquet(os.path.join(ROOT, "data/copies", f))
REG = json.load(open(os.path.join(ROOT, "data/copies/registry.json")))

def canon_and_errata():
    can = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    rx = pd.read_parquet(os.path.join(ROOT, "data/errata/redux2_all.parquet"))
    er = pd.read_parquet(os.path.join(ROOT, "data/errata/errata.parquet"))
    lab = rx[["uid", "error_type", "fix_action", "fixed_answer"]].copy()
    extra = er[er.source_set == "platinum"][["uid", "error_type", "fix_action", "fixed_answer"]]
    lab = pd.concat([lab, extra], ignore_index=True)
    return can, lab

_OVR = None
def overrides():
    """Content-verified re-links for rows whose documented id / position is wrong (results/misalignment.csv):
    language -> {claimed uid: true uid}."""
    global _OVR
    if _OVR is None:
        _OVR = {}
        fp = os.path.join(ROOT, "results/misalignment.csv")
        if os.path.exists(fp):
            M = pd.read_csv(fp)
            for L, g in M.groupby("config"):
                _OVR[L.split("-")[0].lower()] = dict(zip(g.tid, g.sid))
    return _OVR

def apply_override(lk, lang, can):
    o = overrides().get(str(lang).split("_")[0].split("-")[0].lower())
    if not o: return lk
    sub = "high_school_world_history/"
    bad = lk.uid.str.startswith(sub)
    lk = lk.copy()
    lk.loc[bad, "uid"] = lk.loc[bad, "uid"].map(lambda u: o.get(u))
    lk.loc[bad, "method"] = lk.loc[bad, "method"] + "+content-relinked"
    return lk.dropna(subset=["uid"])

FLAGGED_UNRELINKED = {("EC-DGT-AI/EU-MMLU", "ES_ES"): "high_school_european_history/"}

# The zh/ko high_school_world_history reordering is a defect of openai/MMMLU's row order. Only copies in MMMLU's lineage
# inherit it (their documented ids / row positions / exact-text links point at MMMLU's rows). Independent translation
# pipelines (e.g. Okapi zh and its verbatim re-upload alexandrainst/m_mmlu, whose documented ids pass the key audit at 100%)
# must NOT be remapped with MMMLU's permutation (round-3 R3-W1 bug fix, 2026-11-18).
MMMLU_LINEAGE = {"openai/MMMLU", "CohereForAI/Global-MMLU", "CohereForAI/Global-MMLU-Lite", "baber/multilingual_mmlu",
                 "giuliolovisotto/openai_multilingual_mmlu", "khalidalt/openai_mmlu_arabic", "simple-evals CSVs (openaipublic)"}

def link_copy(copy, cfgname, d, can, src):
    lk = _link_copy(copy, cfgname, d, can, src)
    fl = FLAGGED_UNRELINKED.get((copy, cfgname))
    if fl: lk = lk[~lk.uid.astype(str).str.startswith(fl)]  # failed the key-agreement audit and not re-linked: excluded
    if copy in MMMLU_LINEAGE and "method" in lk and lk.method.astype(str).str.contains("documented|row-position|cascade:exact|cascade:norm").any() and str(d.lang.iloc[0])[:2] in ("zh", "ko"):
        # positional / documented links inherit MMMLU's reordering of this subject
        doc = lk.method.astype(str).str.contains("documented|row-position") | (copy == "giuliolovisotto/openai_multilingual_mmlu")
        lk = pd.concat([apply_override(lk[doc], d.lang.iloc[0], can), lk[~doc]], ignore_index=True)
    return lk[lk.uid.isin(set(src.uid))]

def _link_copy(copy, cfgname, d, can, src):
    """Return DataFrame uid -> (row, method, perm, qsim)."""
    d = d.reset_index(drop=True)
    if d.doc_uid.notna().mean() > 0.9:
        m = d[d.doc_uid.notna()].drop_duplicates("doc_uid")  # filtered to the traced items after content re-linking
        return pd.DataFrame(dict(uid=m.doc_uid, rowi=m.index, method="documented-id", perm=[list(range(len(c))) for c in m.choices]))
    if copy == "NiniCat/MMLU-SR":
        # validated per-subject row position (subject file order = canonical; key agreement 100% in all 3 variants)
        dd = d.assign(uid=d.subject + "/" + d.groupby("subject").cumcount().astype(str))
        m = dd[dd.uid.isin(set(src.uid))]
        return pd.DataFrame(dict(uid=m.uid, rowi=m.index, method="row-position(subject)", perm=[list(range(4))] * len(m)))
    if copy == "openai/MMMLU" and len(d) == len(can):
        idx = can.index
        return pd.DataFrame(dict(uid=can.uid.values[idx], rowi=idx, method="row-position", perm=[list(range(4))] * len(idx)))
    # link against the FULL canonical set so that near-duplicate siblings claim their own rows first
    s = can.rename(columns={"uid": "sid"})[["sid", "subject", "question", "choices"]]
    if copy == "giuliolovisotto/openai_multilingual_mmlu":
        # undocumented mirror of a translation: link copy -> openai/MMMLU (same language, exact text), then MMMLU -> canonical by row
        M = C("openai__MMMLU.parquet"); M = M[M.config == cfgname.replace("_", "-")].reset_index(drop=True)
        if len(M) == len(can):
            s = M.assign(sid=can.uid.values, subject=can.subject.values)[["sid", "subject", "question", "choices"]]
    t = d.assign(tid=d.index)[["tid", "subject", "question", "choices"]].copy()
    cfg = dict(use_embed=False)
    if copy in ("TIGER-Lab/MMLU-Pro",):
        t["subject"] = None; s = s.assign(subject=None)
        cfg.update(mh_question_only=True)
    via_en = isinstance(d.meta.iloc[0], str) and "english_source_field" in d.meta.iloc[0]
    if d.lang.iloc[0] not in ("en", None) and not via_en:
        cfg = dict(use_embed=True)
        tp = os.path.join(ROOT, "results/lineage_tau.json")
        if os.path.exists(tp): cfg["tau"] = json.load(open(tp))["full"]  # tau frozen on the dev config
    # no usable subject column: NYTK/hu-mmlu files 6,953 of its 7,047 rows under a single 'all' subject
    # (likewise CIIRC-NLP/mmlu-cs uses 14 coarse subject labels): ignore subjects unless >=90% of rows carry a canonical name
    bad_subj = d.subject.isin(set(can.subject)).mean() < 0.9
    if copy in ("TIGER-Lab/MMLU-STEM", "tinyBenchmarks/tinyMMLU", "NiniCat/MMLU-SR", "NYTK/hu-mmlu") or d.subject.isna().any() or bad_subj:
        t["subject"] = None; s = s.assign(subject=None)
    l = LN.link(s, t, cfg)
    return pd.DataFrame(dict(uid=l.sid, rowi=l.tid, method="cascade:" + l.stage, perm=l.perm, lscore=l.score))

def classify(r):
    if pd.isna(r.rowi):
        return "removed" if r.error_type != "ok" else "absent-ok"
    m = r.mapped
    if r.error_type == "ok":
        return "consistent" if m == r.answer else "divergent"
    if r.fix_action == "relabel":
        if m == r.fixed_answer: return "forwarded"
        if m == r.answer: return "preserved"
        return "changed"
    # drop-type errata (no single correct key): still present = preserved unless label changed
    return "preserved" if m == r.answer else "changed"

def main(only=None):
    can, lab = canon_and_errata()
    src = can[can.uid.isin(set(lab.uid))].reset_index(drop=True)
    out_items = []
    parts = os.path.join(ROOT, "results/prop_parts"); os.makedirs(parts, exist_ok=True)
    # undocumented translations NOT linked for lack of shared-GPU time (reported in the paper, not silently dropped)
    SKIP = {"FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "sarvamai/mmlu-indic (hi)"}
    if os.environ.get("PROP_NOSKIP"): SKIP = set()  # round-2: GPU time became available for these three
    done_parts = {os.path.basename(f) for f in __import__("glob").glob(os.path.join(parts, "*.parquet"))}
    still = sorted(c for c in {"FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "sarvamai/mmlu-indic (hi)"}
                   if c.replace("/", "__").replace(" ", "_") + ".parquet" not in done_parts and c in SKIP)
    json.dump(still, open(os.path.join(ROOT, "results/skipped_copies.json"), "w"))
    for copy, info in REG.items():
        if only and copy not in only: continue
        if copy in SKIP: print("skipped (compute budget)", copy, flush=True); continue
        pf = os.path.join(parts, copy.replace("/", "__").replace(" ", "_") + ".parquet")
        if os.path.exists(pf) and not os.environ.get("FORCE"):
            out_items.append(pd.read_parquet(pf)); print("cached", copy, flush=True); continue
        df = pd.read_parquet(os.path.join(ROOT, info["file"]))
        n_before = len(out_items)
        # copies whose configs are just subject shards are linked as one table
        if info["kind"] in ("original", "mirror", "mirror-shuffled", "redux-derivative") and df.lang.eq("en").all():
            df = df.assign(config="all")
        for cfgname, d in df.groupby("config", sort=True):
            d = d.reset_index(drop=True)
            if copy == "li-lab/MMLU-ProX" or copy == "li-lab/MMLU-ProX-Lite":
                continue  # handled transitively below
            lk = link_copy(copy, cfgname, d, can, src)
            m = src[["uid", "subject", "question", "choices", "answer"]].merge(lab, on="uid").merge(lk, on="uid", how="left")
            def mapped(r):
                if pd.isna(r.rowi): return None
                return LN.map_answer(r.perm, d.at[int(r.rowi), "answer_idx"])
            m["mapped"] = m.apply(mapped, axis=1)
            # duplicated option texts make alignment ambiguous: if the copy's key TEXT equals the canonical key text, it is the same key
            def same_text(r):
                if pd.isna(r.rowi) or r.mapped == r.answer: return r.mapped
                ca = d.at[int(r.rowi), "answer_idx"]; ch = d.at[int(r.rowi), "choices"]
                if ca is not None and 0 <= int(ca) < len(ch) and LN.norm(ch[int(ca)]) == LN.norm(r.choices[int(r.answer)]): return r.answer
                return r.mapped
            m["mapped"] = m.apply(same_text, axis=1)
            m["copy_answer_raw"] = m.rowi.map(lambda i: None if pd.isna(i) else d.at[int(i), "answer_idx"])
            if d.lang.iloc[0] == "en" or (isinstance(d.meta.iloc[0], str) and "english_source_field" in d.meta.iloc[0]):
                m["qsim"] = [None if pd.isna(i) else fuzz.ratio(LN.norm(q), LN.norm(d.at[int(i), "question"])) / 100
                             for q, i in zip(m.question, m.rowi)]
            else:
                m["qsim"] = None
            m["status"] = m.apply(classify, axis=1)
            m["copy"] = copy; m["config"] = cfgname; m["kind"] = info["kind"]; m["lang"] = str(d.lang.iloc[0])
            m["copy_n"] = len(d)
            out_items.append(m.drop(columns=["question", "choices"]))
            print(copy, cfgname, m.status.value_counts().to_dict(), flush=True)
        if len(out_items) > n_before:
            part = pd.concat(out_items[n_before:], ignore_index=True)
            part["perm"] = part.perm.map(lambda p: None if not isinstance(p, (list, np.ndarray)) else list(map(int, p)))
            part.to_parquet(pf)
    # transitive: MMLU-ProX(config) -> MMLU-Pro (question_id) -> canonical
    items = pd.concat(out_items, ignore_index=True)
    pro = items[items["copy"] == "TIGER-Lab/MMLU-Pro"]
    if len(pro) and (not only or "li-lab/MMLU-ProX" in only):
        P = C("TIGER-Lab__MMLU-Pro.parquet")
        P["qid"] = P.meta.map(lambda m: json.loads(m)["question_id"])
        pro_l = pro.dropna(subset=["rowi"]).copy()
        pro_l["qid"] = pro_l.rowi.map(lambda i: P.at[int(i), "qid"])
        for cp in ["li-lab/MMLU-ProX", "li-lab/MMLU-ProX-Lite"]:
            prox_parts = []
            X = pd.read_parquet(os.path.join(ROOT, REG[cp]["file"]))
            X["qid"] = X.meta.map(lambda m: int(json.loads(m)["question_id_src"]))  # = MMLU-Pro question_id
            for cfgname, d in X.groupby("config"):
                d = d.reset_index(drop=True); qmap = dict(zip(d.qid, d.index))
                m = src[["uid", "subject", "answer"]].merge(lab, on="uid").merge(
                    pro_l[["uid", "qid", "perm", "mapped", "copy_answer_raw"]].rename(columns={"mapped": "pro_mapped", "copy_answer_raw": "pro_raw"}), on="uid", how="left")
                m["rowi"] = m.qid.map(lambda q: qmap.get(q) if not pd.isna(q) else None)
                m["method"] = "transitive:MMLU-Pro+question_id"
                def mapped(r):
                    if pd.isna(r.rowi): return None
                    return LN.map_answer(r.perm, d.at[int(r.rowi), "answer_idx"])  # ProX keeps MMLU-Pro option order
                m["mapped"] = m.apply(mapped, axis=1)
                m["copy_answer_raw"] = m.rowi.map(lambda i: None if pd.isna(i) else d.at[int(i), "answer_idx"])
                # same option order as MMLU-Pro: if ProX keeps MMLU-Pro's key, it inherits MMLU-Pro's mapped key
                # (incl. the duplicated-option-text resolution applied there)
                same = m.rowi.notna() & m.pro_raw.notna() & (m.copy_answer_raw == m.pro_raw)
                m.loc[same, "mapped"] = m.loc[same, "pro_mapped"]
                m = m.drop(columns=["pro_mapped", "pro_raw"])
                m["qsim"] = None
                m["status"] = m.apply(classify, axis=1)
                m["copy"] = cp; m["config"] = cfgname; m["kind"] = REG[cp]["kind"]; m["lang"] = cfgname; m["copy_n"] = len(d)
                items = pd.concat([items, m.drop(columns=["qid"])], ignore_index=True)
                prox_parts.append(m.drop(columns=["qid"]))
                print(cp, cfgname, m.status.value_counts().to_dict(), flush=True)
            pp = pd.concat(prox_parts, ignore_index=True)
            pp["perm"] = pp.perm.map(lambda p: None if not isinstance(p, (list, np.ndarray)) else list(map(int, p)))
            pp.to_parquet(os.path.join(parts, cp.replace("/", "__") + ".parquet"))
    items["perm"] = items.perm.map(lambda p: None if not isinstance(p, (list, np.ndarray)) else list(map(int, p)))
    fp = os.path.join(ROOT, "results/propagation_items.parquet")
    # the full result is always the union of all per-copy part files (stale copies cannot leak in)
    import glob as _g
    items = pd.concat([pd.read_parquet(f) for f in sorted(_g.glob(os.path.join(parts, "*.parquet")))], ignore_index=True)
    items.to_parquet(fp)
    summarize(items)

def summarize(items):
    e = items[items.error_type != "ok"]; o = items[items.error_type == "ok"]
    g = []
    for (cp, cfg), d in items.groupby(["copy", "config"]):
        de = d[d.error_type != "ok"]; do = d[d.error_type == "ok"]
        rel = de[de.fix_action == "relabel"]; drp = de[de.fix_action == "drop"]
        n_present_e = (de.status != "removed").sum()
        g.append(dict(copy=cp, config=cfg, kind=d.kind.iloc[0], lang=d.lang.iloc[0], copy_n=d.copy_n.iloc[0],
                      redux_items_present=int(d.rowi.notna().sum()),
                      errata_present=int(n_present_e), errata_total=int(len(de)),
                      live_rate=float((de.status.isin(["preserved", "changed"])).mean()),
                      relabel_present=int((rel.status != "removed").sum()),
                      relabel_forwarded=int((rel.status == "forwarded").sum()),
                      relabel_preserved=int((rel.status == "preserved").sum()),
                      relabel_changed=int((rel.status == "changed").sum()),
                      relabel_removed=int((rel.status == "removed").sum()),
                      drop_present=int((drp.status != "removed").sum()), drop_removed=int((drp.status == "removed").sum()),
                      ok_present=int((do.status != "absent-ok").sum()), ok_divergent=int((do.status == "divergent").sum()),
                      errata_removal_rate=float((de.status == "removed").mean()),
                      ok_removal_rate=float((do.status == "absent-ok").mean()),
                      methods=";".join(sorted(set(d.method.dropna())))))
    S = pd.DataFrame(g)
    S.to_csv(os.path.join(ROOT, "results/propagation_summary.csv"), index=False)
    T = (e.groupby(["kind", "error_type", "status"]).size().unstack(fill_value=0))
    T.to_csv(os.path.join(ROOT, "results/propagation_by_type.csv"))
    print(S.groupby("copy")[["errata_present", "errata_total", "relabel_forwarded", "relabel_preserved", "relabel_changed", "relabel_removed", "drop_removed", "ok_divergent"]].sum())

if __name__ == "__main__":
    main(sys.argv[1:] or None)
