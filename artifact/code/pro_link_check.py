"""Round 4 (R1 round 3): a check of the English MMLU -> MMLU-Pro links, which have no documented ids.
Two signals independent of our cascade:
  (a) MMLU-Pro's own `src` field ("ori_mmlu-<subject>") names the MMLU subject of every MMLU-derived row; a linked row must
      carry the subject of the canonical item it is linked to;
  (b) an independent reconstruction by normalised exact question-stem match (the method of the concurrent
      benchmark-lineage-maintenance note: lower case, collapsed whitespace), restricted to unique stems within the subject.
We report, for the census links (results/propagation_items.parquet, copy TIGER-Lab/MMLU-Pro), subject consistency and
agreement with (b), overall and for the wrong-key items. Output: results/pro_link_check.json"""
import os, re, json
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
norm = lambda s: re.sub(r"\s+", " ", str(s).strip().lower())

def main():
    pro = pd.read_parquet(P("data/copies/TIGER-Lab__MMLU-Pro.parquet")).reset_index(drop=True)
    pro["src"] = pro.meta.map(lambda m: json.loads(m).get("src", ""))
    pro["src_subj"] = pro.src.map(lambda s: s[len("ori_mmlu-"):] if s.startswith("ori_mmlu-") else None)
    can = pd.read_parquet(P("data/items/canonical.parquet"))
    it = pd.read_parquet(P("results/propagation_items.parquet"))
    L = it[(it["copy"] == "TIGER-Lab/MMLU-Pro") & (it.rowi.notna())][["uid", "subject", "fix_action", "rowi", "method"]].copy()
    L["rowi"] = L.rowi.astype(int)
    L["pro_src_subj"] = pro.src_subj.values[L.rowi.values]
    L["subject_ok"] = L.pro_src_subj == L.subject
    # independent stem match: unique (subject, stem) on both sides
    c = can.assign(k=can.subject + "\x1f" + can.question.map(norm)); c = c[~c.k.duplicated(keep=False)]
    p = pro[pro.src_subj.notna()].assign(k=lambda d: d.src_subj + "\x1f" + d.question.map(norm)); p = p[~p.k.duplicated(keep=False)]
    stem = dict(zip(c.uid, c.k)); prow = dict(zip(p.k, p.index))
    L["stem_row"] = L.uid.map(lambda u: prow.get(stem.get(u)))
    has = L.stem_row.notna()
    L["agree"] = has & (L.stem_row == L.rowi)
    def summ(d):
        h = d.stem_row.notna()
        return dict(n_links=int(len(d)), subject_consistent=float(d.subject_ok.mean()), n_with_stem_match=int(h.sum()),
                    agree_with_stem_match=float(d.agree[h].mean()) if h.any() else None)
    out = dict(all=summ(L), wrongkey=summ(L[L.fix_action == "relabel"]), errata=summ(L[L.fix_action.isin(["relabel", "drop"])]),
               by_method=L.groupby("method").apply(lambda d: summ(d)).to_dict(),
               pro_rows_from_mmlu=int(pro.src_subj.notna().sum()), pro_rows=int(len(pro)))
    json.dump(out, open(P("results/pro_link_check.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
