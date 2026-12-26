"""Final consolidation (answers the round-6 reviews; CPU only, no network, no API).
Reads only existing result and metadata files and writes results/final_consolidation.json. No earlier number changes.

1. Global-MMLU-Lite's "carrying" credit (R1-W2, R2-W7, meta item 3): the copy is a 400-item subset whose carry credit
   comes from the excess-removal formula. Expected number of the 100 wrong-key items it would keep if its removal were
   untargeted = 100 x (1 - its removal rate for ok items); observed = wrong-key items present in any configuration;
   Poisson P(0 | expected). Subset-aware rule: a copy whose carried fixes come only from removal is "uninformative"
   (neither carrying nor not) if fewer than MIN_EXPECTED flagged items would be expected to survive untargeted removal.
2. Opportunity: copies created OR last modified (pinned snapshot metadata) after their correction's release (R1-W1,
   R2-W4, meta item 4). Dates: results/copy_dates.csv (MMLU lineage frame), data/xfam/manifest.json (other families),
   data/xfam/discover*.json (Hub search metadata) in that order; harness files have no Hub date and count as not post.
3. Evaluation copies vs training-format GSM8K derivations (R3-W1, meta item 4): explicit list below, each with the
   evidence read from the repository's file list and size tag (data/xfam/candidates_info.json).
4. Patch records without GoldenSwag's validity-filter drops (R2-W2, meta item 4).
5. Distinct maintainers (Hub owner, or harness name for harness files) behind the 120 / 47 copies (R1-W1, R2-W6).
6. lighteval tasks whose version evidence is the never-bumped `version=0` (R3 #10).
7. Census breakdown (R1-W1): the 47 Post entries by what adoption required (annotation-only MMLU / GSM8K training-format
   derivations / downloadable corrected release), the planned error-fix vs successor split, the 52-copy post-release view
   (Post + post-release Built), and the embedding-only sensitivity (R4-W4). Per-entry list: results/census_breakdown.csv."""
import os, json, math
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
REL = {"mmlu": "2024-08-17", "gsm8k": "2025-03-06", "humaneval": "2023-05-02", "mbpp": "2023-11-24", "hellaswag": "2025-04-10",
       "truthfulqa": "2025-01-15", "bbh": "2025-02-05"}   # same as xfam_analysis.REL
MIN_EXPECTED = 5
# GSM8K derivations that package a training set (augmented chain-of-thought data or an RL-trainer format) next to the test
# split; evidence from candidates_info.json (file list, size_categories tag)
TRAINING_FORMAT = {
    "whynlp/gsm8k-aug": "augmented train split (size_categories 100K<n<1M); test split kept as in GSM8K",
    "whynlp/gsm8k-aug-nl": "augmented train split (size_categories 100K<n<1M), natural-language variant",
    "zen-E/GSM8k-Aug": "gsm8k_aug_train.json (size_categories 100K<n<1M) next to gsm8k_test.json",
    "cs-giung/clean-gsm8k-aug": "augmented train split (size_categories 100K<n<1M)",
    "cs-giung/clean-gsm8k-aug-nl": "augmented train split (size_categories 100K<n<1M), natural-language variant",
    "verl-team/gsm8k-v0.4.1": "train/test parquet in the verl RL-trainer format",
}

# Copies linked to MMLU only by embedding similarity (no documented lineage); must equal make_numbers.EMBED_COPIES
# (make_numbers.py asserts this). Matched on the census `copy` key.
EMBED_COPIES = ["FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "CIIRC-NLP/mmlu-cs",
                "MBZUAI/human_translated_arabic_mmlu", "sarvamai/mmlu-indic (hi)", "OVHaiLLM/MMLU_ru", "NYTK/hu-mmlu"]
ERROR_FIX = ["mmlu", "gsm8k", "truthfulqa", "bbh"]; SUCCESSOR = ["humaneval", "mbpp", "hellaswag"]   # = xfam_analysis.KIND

def census_breakdown(D, nonc, el, oth, unin):
    """R1-W1: assign each of the 47 Post entries to exactly one group by what adopting the update would have required.
    annotation_only: MMLU (Redux keeps the published key in `answer`; carrying needs a loader that applies `correct_answer`
    or removes flagged items); training_format: the six TRAINING_FORMAT GSM8K derivations; downloadable_release: every
    other Post entry, whose family released a corrected dataset that could have been copied. Also the 52-copy view
    (Post + post-release eligible Built) and the embedding-only sensitivity (R4-W4)."""
    k_n = lambda g: [int(g.carries.sum()), int(len(g))]
    post = oth[oth.post_release].copy()
    post["group"] = ["annotation_only" if f == "mmlu" else "training_format" if r in TRAINING_FORMAT else "downloadable_release"
                     for f, r in zip(post.family, post.repo)]
    g = {k: post[post.group == k] for k in ["annotation_only", "training_format", "downloadable_release"]}
    assert len(post) == 47 and sum(len(v) for v in g.values()) == 47, len(post)
    assert set(g["training_format"].repo) == set(TRAINING_FORMAT) and (g["training_format"].family == "gsm8k").all()
    dl = g["downloadable_release"]
    built = el[el.edge == "built on correction"]
    built_chk = [dict(copy=c, family=f, created=cr, reference_date=REL[f], post_release=bool(isinstance(cr, str) and cr > REL[f]))
                 for c, f, cr in zip(built["copy"], built.family, built.created)]
    assert len(built) == 5 and all(x["post_release"] for x in built_chk) and built.post_release.all()
    gx = D[nonc & (D.edge == "built on correction") & ~D.rule_ok]
    assert list(gx["copy"]) == ["LumiOpen/opengpt-x_goldenswagx"], list(gx["copy"])   # stays outside (rule_ok false)
    bpost = built[built.post_release]; all52 = pd.concat([post, bpost])
    assert len(all52) == 52 and len(post) + len(bpost) == 52
    # embedding-only sensitivity: drop copies linked only by embeddings from Other and Post
    emb_o = oth[oth["copy"].isin(EMBED_COPIES)]; emb_p = post[post["copy"].isin(EMBED_COPIES)]
    assert len(emb_o) == 5 and len(emb_p) == 2, (list(emb_o["copy"]), list(emb_p["copy"]))
    o2 = oth[~oth["copy"].isin(EMBED_COPIES)]; p2 = post[~post["copy"].isin(EMBED_COPIES)]
    nonc_sa = lambda x: int(len(x) - (x.carries & ~x["copy"].isin(unin)).sum() - x["copy"].isin(unin).sum())  # subset-aware non-carriers
    res = dict(
        groups={k: k_n(v) for k, v in g.items()},
        downloadable_by_family={f: int(n) for f, n in dl.family.value_counts().sort_index().items()},
        downloadable_gsm8k=int((dl.family == "gsm8k").sum()), downloadable_successor=int(dl.family.isin(SUCCESSOR).sum()),
        post=k_n(post), post_error_fix=k_n(post[post.family.isin(ERROR_FIX)]), post_successor=k_n(post[post.family.isin(SUCCESSOR)]),
        other=k_n(oth), other_error_fix=k_n(oth[oth.family.isin(ERROR_FIX)]), other_successor=k_n(oth[oth.family.isin(SUCCESSOR)]),
        post_mmlu_gsm8k=int(post.family.isin(["mmlu", "gsm8k"]).sum()),
        post_excl_training_format=k_n(post[post.group != "training_format"]),
        built=k_n(built), built_all_rule=[int(built.carries_all.sum()), int(len(built))], built_post=k_n(bpost), built_check=built_chk,
        combined_post_release=dict(n=int(len(all52)), built_n=int(len(bpost)), built_carry=int(bpost.carries.sum()),
                                   post=k_n(post), carry=int(all52.carries.sum())),
        subset_aware_noncarriers=dict(other=nonc_sa(oth), post=nonc_sa(post)),
        embedding_only=dict(copies=EMBED_COPIES, removed_other=sorted(emb_o["copy"]), removed_post=sorted(emb_p["copy"]),
                            other=k_n(o2), post=k_n(p2), other_noncarriers_subset_aware=nonc_sa(o2), post_noncarriers_subset_aware=nonc_sa(p2)))
    exp = dict(groups={"annotation_only": [1, 27], "training_format": [0, 6], "downloadable_release": [0, 14]},
               downloadable_by_family={"gsm8k": 5, "hellaswag": 1, "humaneval": 3, "mbpp": 4, "truthfulqa": 1},
               post_error_fix=[1, 39], post_successor=[0, 8], other_error_fix=[1, 97], other_successor=[0, 23],
               post_excl_training_format=[1, 41], built=[2, 5], built_all_rule=[3, 5])
    for k, v in exp.items(): assert res[k] == v, (k, res[k], v)
    c = res["combined_post_release"]; assert (c["n"], c["built_n"], c["built_carry"], c["carry"]) == (52, 5, 2, 3), c
    e = res["embedding_only"]; assert (e["other"], e["post"]) == ([1, 115], [1, 45]), e
    assert (e["other_noncarriers_subset_aware"], e["post_noncarriers_subset_aware"]) == (114, 44), e
    assert res["subset_aware_noncarriers"] == dict(other=119, post=46), res["subset_aware_noncarriers"]
    # per-entry assignment (47 Post + the 5 post-release Built entries of the 52-copy view)
    bp = bpost.copy(); bp["group"] = "built_on_update"
    cols = ["copy", "repo", "family", "edge", "created", "post_release", "group", "carries", "carries_all"]
    pd.concat([post, bp])[cols].sort_values(["group", "family", "copy"]).to_csv(P("results/census_breakdown.csv"), index=False)
    return res

def main():
    D = pd.read_csv(P("results/xfam_table_copies.csv"))
    nonc = ~D.edge.isin(["original", "correction", "correction (annotation layer)"]) & ~D.edge.str.startswith("harness task")
    el = D[nonc & D.rule_ok]; oth = el[(el.edge != "built on correction") & el.applicable].copy()
    assert len(oth) == 120, len(oth)
    out = {}
    # ---- 1. Global-MMLU-Lite and the subset-aware rule
    rm = pd.read_csv(P("results/removal_tests.csv")).set_index("copy")
    it = pd.read_parquet(P("results/propagation_items.parquet"))
    rows = []
    for _, r in oth[oth.carries].iterrows():
        c = r["copy"]
        if r.family == "mmlu" and c in rm.index:
            ro = float(rm.at[c, "rate_ok"]); g = it[(it["copy"] == c) & (it.fix_action == "relabel")]
            n_rel = int(g.uid.nunique()); kept = int(g[g.status != "removed"].uid.nunique())
            fwd = int(g[g.status == "forwarded"].uid.nunique())
            exp_kept = n_rel * (1 - ro)
            rows.append(dict(copy=c, n_items=float(r.n_items), carried_rel=float(r.carried_rel), rate_ok_removed=ro,
                             wrongkey_n=n_rel, wrongkey_kept_any_config=kept, wrongkey_forwarded=fwd,
                             expected_kept_if_untargeted=exp_kept, poisson_p0=math.exp(-exp_kept),
                             pooled_flagged_kept=int(rm.at[c, "flagged_kept"]), pooled_flagged_n=int(rm.at[c, "flagged_kept"] + rm.at[c, "flagged_removed"]),
                             pooled_expected_kept=float((rm.at[c, "flagged_kept"] + rm.at[c, "flagged_removed"]) * (1 - ro)),
                             p_holm_joint=float(rm.at[c, "p_holm_joint"]), p_MH_difficulty_holm_joint=float(rm.at[c, "p_MH_difficulty_holm_joint"]),
                             uninformative=bool(fwd == 0 and exp_kept < MIN_EXPECTED)))
    out["removal_only_carriers"] = rows
    unin = {x["copy"] for x in rows if x["uninformative"]}
    real = oth[oth.carries & ~oth["copy"].isin(unin)]
    post = oth[oth.post_release]
    out["subset_aware"] = dict(min_expected=MIN_EXPECTED, uninformative=sorted(unin),
                               other=[int(len(real)), int(len(oth))], other_informative_n=int(len(oth) - len(unin)),
                               post=[int((post.carries & ~post["copy"].isin(unin)).sum()), int(len(post))])
    # ---- 2. created or modified after the correction
    mod = {}
    cdd = pd.read_csv(P("results/copy_dates.csv"))
    for _, r in cdd.iterrows():
        if isinstance(r.last_modified, str): mod[r.repo] = r.last_modified[:10]
    man = json.load(open(P("data/xfam/manifest.json")))
    for k, v in man.items():
        if isinstance(v, dict) and v.get("modified") and v.get("repo"): mod.setdefault(v["repo"], v["modified"][:10])
    for fn in ["data/xfam/discover.json", "data/xfam/discover_mmlu.json"]:
        for k, v in json.load(open(P(fn))).items():
            if k.startswith("_"): continue
            for h in v:
                if h.get("modified"): mod.setdefault(h["id"], h["modified"][:10])
    rid = lambda r: {"hendrycks-tar (Stevross/mmlu)": "Stevross/mmlu", "sarvamai/mmlu-indic (en)": "sarvamai/mmlu-indic"}.get(r, r)
    oth["repo_id"] = [rid(str(r)) if isinstance(r, str) else "" for r in oth.repo]
    oth["modified"] = [mod.get(r, "") for r in oth.repo_id]
    oth["modified_after"] = [bool(m) and m > REL[f] for m, f in zip(oth.modified, oth.family)]
    hub = oth[oth.downloads_30d.notna()]
    opp = oth[oth.post_release | oth.modified_after]; pre_mod = oth[~oth.post_release & oth.modified_after]
    out["modified_after"] = dict(n_hub=int(len(hub)), n_hub_with_date=int((hub.modified != "").sum()),
                                 pre_release_modified_after=int(len(pre_mod)), pre_release=int((~oth.post_release).sum()),
                                 created_or_modified_after=[int(opp.carries.sum()), int(len(opp))],
                                 created_or_modified_after_informative=[int((opp.carries & ~opp["copy"].isin(unin)).sum()), int(len(opp))],
                                 pre_modified_examples=list(pre_mod.repo_id)[:40])
    # ---- 3. training-format GSM8K derivations
    info = json.load(open(P("data/xfam/candidates_info.json")))
    for r in TRAINING_FORMAT: assert r in set(oth.repo_id), r
    tf = oth.repo_id.isin(list(TRAINING_FORMAT)); ev = post[~post.repo.isin(list(TRAINING_FORMAT))]
    out["training_format"] = dict(repos=TRAINING_FORMAT, evidence={r: dict(files=info.get(r, {}).get("files", [])[:8],
                                  size=[t for t in info.get(r, {}).get("tags", []) if t.startswith("size_categories")]) for r in TRAINING_FORMAT},
                                  n=int(tf.sum()), n_post=int(post.repo.isin(list(TRAINING_FORMAT)).sum()),
                                  post_eval=[int(ev.carries.sum()), int(len(ev))],
                                  post_eval_informative=[int((ev.carries & ~ev["copy"].isin(unin)).sum()), int(len(ev))],
                                  post_eval_gsm8k=int((ev.family == "gsm8k").sum()), other_eval_n=int((~tf).sum()))
    # ---- 4. patch records without GoldenSwag
    RV = json.load(open(P("results/errata_records_v3_summary.json")))
    out["records"] = dict(n=RV["n_records"], goldenswag=RV["by_family"]["hellaswag"], without_goldenswag=RV["n_records"] - RV["by_family"]["hellaswag"],
                          share_goldenswag=RV["by_family"]["hellaswag"] / RV["n_records"])
    # ---- 5. maintainers
    owner = lambda r, c: (r.split("/")[0] if isinstance(r, str) and "/" in r else str(c).split()[0])
    oth["owner"] = [owner(rid(r) if isinstance(r, str) else r, c) for r, c in zip(oth.repo, oth["copy"])]
    post = oth[oth.post_release]
    out["maintainers"] = dict(other=int(oth.owner.nunique()), post=int(post.owner.nunique()),
                              top=oth.owner.value_counts().head(5).to_dict())
    # ---- 6. default tasks whose version evidence is lighteval's version=0
    dt = D[D.edge == "harness task (default)"]
    out["default_versioned"] = dict(n=int((dt.task_versioned == True).sum()),
                                    version_zero=int((dt.task_version_evidence.astype(str).str.strip() == "version=0").sum()))
    # ---- 7. census breakdown by what adoption required (R1-W1) and embedding-only sensitivity (R4-W4)
    out["census_breakdown"] = census_breakdown(D, nonc, el, oth, unin)
    json.dump(out, open(P("results/final_consolidation.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != "training_format"}, indent=1, default=str))
    print(json.dumps({k: v for k, v in out["training_format"].items() if k != "evidence"}, indent=1))

if __name__ == "__main__":
    main()
