"""Cross-benchmark summary (round 5): one table and one figure over MMLU and the five families of xfam_census.py, with the
same definitions for every family.
Per copy (configurations pooled): in-scope fixes = fix records whose item the copy's source contained; carried = forwarded
(relabel / tests / answers / question) or removed by an excess-removal gate. Other families use Holm-adjusted
greater-tail Fisher tests within family; the MMLU lineage frame uses OR > 1 and the two-sided Fisher p_holm_joint
from the 74-test family in removal_tests.py. The MMLU supplement adjusts greater-tail tests within its configurations. A copy CARRIES the correction if it carries > 50% of its in-scope fixes. Edge types are pooled into: mirror/re-upload,
subset, translation (natural language), translation (programming language), derivation, harness file, default harness task,
correction-specific harness task, built on the correction. One dating rule: a copy could have adopted the correction iff its
Hub repository was created after the correction's release date.
Exposure: 30-day Hub downloads of copies (and the original) that do not carry the correction, their share of the family's
traced downloads, and the download-weighted share of a downloaded copy's items that carry a live fix.
Outputs results/xfam_summary.json, results/xfam_table.csv, results/xfam_by_edge.csv, (figures/xfam_edges.pdf: code/plot_xfam_edges.py)"""
import os, json, sys, re
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REL = {"mmlu": "2024-08-17", "gsm8k": "2025-03-06", "humaneval": "2023-05-02", "mbpp": "2023-11-24", "hellaswag": "2025-04-10",
       "truthfulqa": "2025-01-15", "bbh": "2025-02-05"}
SRC = {"mmlu": ("MMLU-Redux 2.0", "fork (annotation layer)"), "gsm8k": ("GSM8K-Platinum", "fork"), "humaneval": ("HumanEval+ (EvalPlus)", "fork"),
       "mbpp": ("MBPP+ (EvalPlus)", "fork, then in place"), "hellaswag": ("GoldenSwag", "fork"), "truthfulqa": ("TruthfulQA 2025 update", "in place (GitHub)"),
       "bbh": ("Platinum BBH", "fork")}
EDGE_GROUP = {"mirror": "mirror / re-upload", "re-upload": "mirror / re-upload", "subset": "subset", "translation": "translation",
              "translation (PL)": "translation (code)", "derivation": "derivation", "harness file": "harness file",
              "harness task (default)": "harness task (default)", "harness task (correction)": "harness task (correction)",
              "built on correction": "built on correction", "built on correction set": "built on correction"}
def cp(k, n): return [0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))]

def mmlu_copies():
    """MMLU in the same per-copy form: relabel = 100 Redux wrong keys, drop = 273 no-key flags."""
    import lineage_loss as LL
    it = pd.read_parquet(P("results/propagation_items.parquet")); it = it[it.fix_action.isin(["relabel", "drop"])]
    rm = pd.read_csv(P("results/removal_tests.csv")).set_index("copy")
    tg = lambda c: c in rm.index and rm.at[c, "OR"] > 1 and rm.at[c, "p_holm_joint"] < 0.05
    dl = pd.read_csv(P("results/copy_dates.csv")).set_index("repo"); rows = []
    reg = json.load(open(P("data/copies/registry.json")))
    for c, g in it.groupby("copy"):
        if c == LL.MMLU: par, et = "", "original"
        else: par, et = LL.PARENT.get(c, (LL.MMLU, "translation"))
        repo = LL.DL_NAME.get(c, c)
        # targeted removal counts only in excess of the copy's removal rate for non-flagged items (same rule as xfam)
        exc = 0.0
        if tg(c):
            rf, ro = rm.at[c, "rate_flagged"], rm.at[c, "rate_ok"]; exc = max(0.0, (rf - ro) / (1 - ro)) if ro < 1 else 0.0
        # MMLU's removal tests pool wrong-key and no-key flags (Redux's card recommends filtering), so removal of either
        # is credited at the excess rate
        rem = (g.status == "removed"); rf_fix = max(float(rem.mean()), 1e-9)
        car = ((g.fix_action == "relabel") & (g.status == "forwarded")).astype(float) + rem.astype(float) * min(1.0, exc / rf_fix)
        n_items = reg[c]["n"] / max(1, len(reg[c]["langs"])) if c in reg else np.nan
        live = ((~rem) & (car < 1)).groupby(g.config).sum().mean()
        et = {"built on correction set": "built on correction", "correction (annotation layer)": "correction"}.get(et, et)
        isrel = (g.fix_action == "relabel").values
        rows.append(dict(family="mmlu", copy=c, repo=repo, edge=et, harness="file" if c in ("HELM source (berkeley data.tar)", "OpenCompass mmlu.zip", "simple-evals CSVs (openaipublic)") else "",
                         created=str(dl.created_at.get(repo, ""))[:10] if repo in dl.index else "", downloads_30d=dl.downloads.get(repo, np.nan),
                         n_fix=int(len(g) / g.config.nunique()), carried=float(car.sum() / g.config.nunique()), live_fix=float(live), n_items=n_items,
                         n_fix_rel=float(isrel.sum() / g.config.nunique()), carried_rel=float(car[isrel].sum() / g.config.nunique())))
    from evalscope_runtime import load_scope
    ev = load_scope()
    for task, k in [("lighteval mmlu_redux_2 (task)", 0), ("EvalScope mmlu_redux (task)", ev["inventory_relabels_applied"]),
                    ("lm-eval mmlu_redux (task)", "fxmarty/mmlu-redux-2.0-ok"), ("lm-eval mmlu_redux_spanish (task)", "amias-mx/mmlu-redux-2.0-spanish")]:
        if isinstance(k, str):  # loads a Hub copy built on Redux: inherits its status (lm-eval mmlu_redux_spanish added in round 6)
            r = [x for x in rows if x["copy"] == k][0].copy(); r.update(copy=task, repo="", edge="harness task (correction)", harness="lm-eval", created="", downloads_30d=np.nan)
        else:  # lighteval grades on `answer` (0 corrections applied); EvalScope uses native targets, not the raw Arrow replay
            r = dict(family="mmlu", copy=task, edge="harness task (correction)", harness=task.split()[0], created="", downloads_30d=np.nan, n_fix=373, carried=float(k),
                     live_fix=float(373 - k), n_items=5700, n_fix_rel=100.0, carried_rel=float(k))
        rows.append(r)
    for task in ["lm-eval mmlu (task)", "lighteval mmlu (task)", "EvalScope mmlu (task)", "OpenCompass mmlu (task)", "HELM mmlu (task)", "simple-evals mmlu (task)"]:
        rows.append(dict(family="mmlu", copy=task, edge="harness task (default)", harness=task.split()[0], created="", downloads_30d=np.nan, n_fix=373, carried=0.0, live_fix=373.0, n_items=14042,
                         n_fix_rel=100.0, carried_rel=0.0))
    # the correction itself (exposure denominator only)
    rows.append(dict(family="mmlu", copy=LL.REDUX, repo=LL.REDUX, edge="correction", harness="", created=str(dl.created_at.get(LL.REDUX, ""))[:10],
                     downloads_30d=dl.downloads.get(LL.REDUX, np.nan), n_fix=373, carried=373.0, live_fix=0.0, n_items=5700, n_fix_rel=100.0, carried_rel=100.0))
    return pd.DataFrame(rows)

def xfam_copies():
    I = pd.read_parquet(P("results/xfam_items.parquet")); C = pd.read_csv(P("results/xfam_copies.csv"))
    I = I[~I.status.isin(["out_of_scope", "undetermined"])].copy()
    # drop fixes: a targeted removal is credited only in excess of the copy's removal rate for other items
    rm_rate = I[I.fix_type == "drop"].groupby(["family", "copy", "config"]).status.apply(lambda s: (s == "removed").mean()).rename("rf")
    I = I.join(rm_rate, on=["family", "copy", "config"])
    I["carried"] = np.where(I.fix_type == "drop", ((I.status == "removed") & (I.p_targeted < 0.05)) * (I.excess / I.rf.clip(lower=1e-9)).fillna(0), (I.status == "forwarded").astype(float))
    # a copy whose configurations have different edge types (e.g. bigcode/humanevalpack: python = mirror, other languages =
    # programming-language translations) is split into one row per edge type (round 6); configurations of the original
    # repository stay with the original
    ce = C.set_index(["family", "copy", "config"]).edge
    I["edge_cfg"] = [ce.get((f, c, str(k)), "") for f, c, k in zip(I.family, I["copy"], I.config.astype(str))]
    C["config"] = C.config.astype(str)
    multi = C[~C.edge.isin(["original"])].groupby(["family", "copy"]).edge.nunique()
    I["copy_row"] = [f"{c} [{e}]" if multi.get((f, c), 1) > 1 and e != "original" else c for f, c, e in zip(I.family, I["copy"], I.edge_cfg)]
    rows = []
    for (fam, cr), g in I.groupby(["family", "copy_row"]):
        c = g["copy"].iloc[0]; e0 = g.edge_cfg.iloc[0]
        cc = C[(C.family == fam) & (C["copy"] == c) & ((C.edge == e0) | (cr == c))]; ncf = g.config.nunique()
        live = ((g.status != "removed") & (g.carried < 1)).groupby(g.config).sum().mean()
        rows.append(dict(family=fam, copy=cr, repo=str(cc.repo.iloc[0]) if pd.notna(cc.repo.iloc[0]) else "", edge=cc.edge.iloc[0], harness=str(cc.harness.iloc[0]) if pd.notna(cc.harness.iloc[0]) else "",
                         created=str(cc.created.iloc[0]) if pd.notna(cc.created.iloc[0]) else "", downloads_30d=cc.downloads_30d.iloc[0],
                         n_fix=len(g) / ncf, carried=float(g.carried.sum() / ncf), live_fix=float(live), n_items=float(cc.n_rows.mean()),
                         n_fix_rel=len(g) / ncf, carried_rel=float(g.carried.sum() / ncf)))
    return pd.DataFrame(rows)

KIND = {"mmlu": "error fix", "gsm8k": "error fix", "truthfulqa": "error fix", "bbh": "error fix",
        "humaneval": "re-version", "mbpp": "re-version", "hellaswag": "re-version"}
THRESH = 300
# census copies whose carrying is not attributable to the correction (decisions.py: card does not mention Redux; curated
# May-Aug 2024, concurrently with Redux 2.0)
NOT_ATTRIBUTABLE = {"CohereForAI/Global-MMLU-Lite": "selection not attributable to Redux (card does not mention it; curated concurrently)"}
# repos a harness task references (inclusion rule's second clause); checked against the pinned harness snapshots
HARNESS_REF = {"giovanivaldrighi/mmlu": "data/harness/EleutherAI_lm-evaluation-harness/lm_eval/tasks/e2lmc/mmlu_early_training/mmlu_early_training.yaml",
               "amias-mx/mmlu-redux-2.0-spanish": "data/harness/EleutherAI_lm-evaluation-harness/lm_eval/tasks/mmlu-redux-spanish/mmlu-redux-2.0-spanish.yaml",
               "fxmarty/mmlu-redux-2.0-ok": "data/harness/EleutherAI_lm-evaluation-harness/lm_eval/tasks/mmlu-redux/generative/_default_template_yaml"}
# default harness tasks: does the task config declare a task version, or pin its data file by commit? (evidence file, regex)
H = "data/harness/"; LMT = H + "EleutherAI_lm-evaluation-harness/lm_eval/tasks/"
MMLU_TASK_FILES = {"lm-eval mmlu (task)": LMT + "mmlu/default/_default_template_yaml", "lighteval mmlu (task)": H + "huggingface_lighteval/src/lighteval/tasks/tasks/mmlu.py",
                   "EvalScope mmlu (task)": H + "modelscope_evalscope/evalscope/benchmarks/mmlu/mmlu_adapter.py",
                   "OpenCompass mmlu (task)": H + "open-compass_opencompass/opencompass/configs/datasets/mmlu/mmlu_gen_4d595a.py",
                   "HELM mmlu (task)": H + "stanford-crfm_helm/src/helm/benchmark/scenarios/mmlu_scenario.py", "simple-evals mmlu (task)": H + "openai_simple-evals/mmlu_eval.py"}
import re
VERSION_RE = re.compile(r"^\s*version:\s*[\d.]+\s*$|\bversion=\d|evaluation_version=|/[0-9a-f]{40}/", re.M)

def task_versioned(task):
    import xfam_census as XC
    f = MMLU_TASK_FILES.get(task)
    if f is None:
        for fam, h, t, src, cfg, ov, ef, es in XC.HARNESS:
            if f"{h} {t} (task)" == task: f = ef
    if f is None or not os.path.exists(P(f)): return None, ""
    txt = open(P(f), errors="ignore").read(); m = VERSION_RE.search(txt)
    return bool(m), (m.group(0).strip()[:60] if m else "")

def main():
    import mmlu_supplement as MS  # round 6: eligible MMLU repositories outside the lineage frame, light linkers only
    D = pd.concat([mmlu_copies(), MS.census_rows(), xfam_copies()], ignore_index=True)
    D["supplement"] = D.get("supplement", pd.Series(False, index=D.index)).fillna(False).astype(bool)
    D["carry_rate_all"] = D.carried / D.n_fix; D["carries_all"] = D.carry_rate_all > 0.5      # all fix records (Redux no-key flags as drops)
    D["carry_rate"] = D.carried_rel / D.n_fix_rel; D["carries"] = D.carry_rate > 0.5           # primary: Redux wrong-key fixes only
    D["edge_group"] = D.edge.map(EDGE_GROUP).fillna(D.edge)
    D["kind"] = D.family.map(KIND)
    D["post_release"] = [bool(c) and c > REL[f] for c, f in zip(D.created.fillna(""), D.family)]
    D["applicable"] = D.edge != "translation (PL)"   # programming-language translations cannot carry Python tests
    D["harness_ref"] = D.repo.fillna("").map(lambda r: r in HARNESS_REF)
    D["rule_ok"] = (D.harness == "file") | (D.downloads_30d >= THRESH) | D.harness_ref | D.edge.str.startswith("harness task")
    D["attributable"] = D.carries & ~D["copy"].isin(list(NOT_ATTRIBUTABLE))
    ver = [task_versioned(c) if e == "harness task (default)" else (None, "") for c, e in zip(D["copy"], D.edge)]
    D["task_versioned"] = [v for v, _ in ver]; D["task_version_evidence"] = [e for _, e in ver]
    D.to_csv(P("results/xfam_table_copies.csv"), index=False)
    LB = json.load(open(P("results/leaderboard_counts.json")))
    nonc = ~D.edge.isin(["original", "correction", "correction (annotation layer)"]) & ~D.edge.str.startswith("harness task")
    IT = pd.read_parquet(P("results/xfam_items.parquet")); NREC = IT.groupby("family").uid.nunique().to_dict(); NREC["mmlu"] = 373
    T = []
    for fam in REL:
        g = D[D.family == fam]; cop = g[nonc[g.index]]
        elig = cop[cop.rule_ok]; other = elig[(elig.edge != "built on correction") & elig.applicable]; built = elig[elig.edge == "built on correction"]
        post = other[other.post_release]; ht = g[g.edge.str.startswith("harness task")]; dt = ht[ht.edge == "harness task (default)"]; ct = ht[ht.edge == "harness task (correction)"]
        hub = g[g.downloads_30d.notna()].sort_values("carries").drop_duplicates("repo", keep="last")  # one repo counted once; a repo carries if any config does
        w = hub.downloads_30d.sum(); nc = hub[~hub.carries].downloads_30d.sum(); orig = hub[hub.edge == "original"].downloads_30d.sum()
        hub_nc = hub[hub.edge != "correction"]
        T.append(dict(family=fam, kind=KIND[fam], correction=SRC[fam][0], release=REL[fam], mode=SRC[fam][1],
                      n_fix=int(NREC[fam]), n_fix_orig_scope=int(g[g.edge == "original"].n_fix.min()) if (g.edge == "original").any() else None,
                      n_fix_rel=int(g[g.edge == "original"].n_fix_rel.max()) if (g.edge == "original").any() else int(g.n_fix_rel.max()),
                      n_built=len(built), n_built_carry=int(built.carries.sum()), n_built_carry_all=int(built.carries_all.sum()),
                      n_other=len(other), n_other_carry=int(other.carries.sum()), n_other_attr=int(other.attributable.sum()), n_other_carry_all=int(other.carries_all.sum()),
                      n_post=len(post), n_post_carry=int(post.carries.sum()), n_post_attr=int(post.attributable.sum()),
                      n_inapplicable=int((cop.rule_ok & ~cop.applicable).sum()), n_below=int((~cop.rule_ok).sum()),
                      n_below_carry=int(cop[~cop.rule_ok].carries.sum()),
                      n_tasks_default=len(dt), n_tasks_default_carry=int(dt.carries.sum()), n_tasks_default_versioned=int((dt.task_versioned == True).sum()),
                      n_tasks_corr=len(ct), n_tasks_corr_carry=int(ct.carries.sum()), n_tasks_corr_carry_all=int(ct.carries_all.sum()),
                      dl_total=float(w), dl_not_carrying=float(nc), share_dl_not_carrying=float(nc / w), dl_original=float(orig),
                      share_dl_original=float(orig / w), dl_corrections=float(hub[hub.edge == "correction"].downloads_30d.sum()),
                      share_dl_not_carrying_excl_corr=float(hub_nc[~hub_nc.carries].downloads_30d.sum() / hub_nc.downloads_30d.sum()),
                      leaderboard_entries=LB["olb1_details_datasets"] if fam in ("mmlu", "gsm8k", "hellaswag", "truthfulqa") else (LB["olb2_entries"] if fam == "bbh" else 0)))
    T = pd.DataFrame(T); T.to_csv(P("results/xfam_table.csv"), index=False)
    E = D[nonc & D.rule_ok].groupby("edge_group").agg(n=("copy", "size"), n_carry=("carries", "sum"), mean_rate=("carry_rate", "mean"), families=("family", "nunique")).reset_index()
    E.to_csv(P("results/xfam_by_edge.csv"), index=False)
    # ---- summary: pooled over families, separately for error fixes and re-versions
    def pool(mask):
        A = D[nonc & mask]; el = A[A.rule_ok]; oth = el[(el.edge != "built on correction") & el.applicable]; bl = el[el.edge == "built on correction"]
        po = oth[oth.post_release]; dt = D[mask & (D.edge == "harness task (default)")]; ct = D[mask & (D.edge == "harness task (correction)")]
        return dict(n_copies_all=int(len(A)), n_eligible=int(len(el)), n_below=int((~A.rule_ok).sum()), n_inapplicable=int((A.rule_ok & ~A.applicable).sum()),
                    other=[int(oth.carries.sum()), int(len(oth))], other_attr=int(oth.attributable.sum()), other_all_rule=[int(oth.carries_all.sum()), int(len(oth))],
                    post=[int(po.carries.sum()), int(len(po))], post_attr=int(po.attributable.sum()), pre=int(len(oth) - len(po)),
                    built=[int(bl.carries.sum()), int(len(bl))], built_all_rule=[int(bl.carries_all.sum()), int(len(bl))],
                    default_tasks=[int(dt.carries.sum()), int(len(dt))], default_versioned=int((dt.task_versioned == True).sum()),
                    corr_tasks=[int(ct.carries.sum()), int(len(ct))], corr_tasks_all_rule=[int(ct.carries_all.sum()), int(len(ct))],
                    other_carrying=list(oth[oth.carries]["copy"]), below_carrying=list(A[~A.rule_ok & A.carries]["copy"]),
                    below=list(A[~A.rule_ok]["copy"]))
    S = dict(n_families=len(REL), n_new_families=len(REL) - 1, n_tasks=int(D.edge.str.startswith("harness task").sum()),
             all=pool(D.family.notna()), error_fix=pool(D.kind == "error fix"), re_version=pool(D.kind == "re-version"),
             families_with_correction_task=list(T[T.n_tasks_corr > 0].family), not_attributable=NOT_ATTRIBUTABLE, threshold=THRESH)
    S["n_copies"] = S["all"]["n_copies_all"]; S["n_copies_eligible"] = S["all"]["n_eligible"]
    S["n_copies_mmlu"] = int((nonc & (D.family == "mmlu")).sum())
    # ---- exposure (Hub downloads in 30 days; repository-level counts, all splits, so training use is included)
    hub = D[D.downloads_30d.notna()].copy()
    hub = hub.sort_values("carries").drop_duplicates("repo", keep="last")   # pooled: each repo once (nuprl/MultiPL-E is in two families)
    info = json.load(open(P("data/xfam/candidates_info.json"))) if os.path.exists(P("data/xfam/candidates_info.json")) else {}
    rid = lambda r: {"hendrycks-tar (Stevross/mmlu)": "Stevross/mmlu", "sarvamai/mmlu-indic (en)": "sarvamai/mmlu-indic"}.get(r, r)
    hub["train_split"] = [any(re.search(r"(^|[/_\-.])(auxiliary_)?train([/_\-.]|$)", f) for f in info.get(rid(r), {}).get("files", [])) if rid(r) in info else None for r in hub.repo]
    # round-5 definition, reproduced for comparison: within-family dedupe (MultiPL-E counted in two families), corrections
    # excluded from the denominator, all-fix-record rule
    h5 = D[D.downloads_30d.notna() & (D.edge != "correction")].sort_values("carries_all").drop_duplicates(["family", "repo"], keep="first")
    h5 = h5[h5.rule_ok | True]
    r5 = dict(share=float(h5[~h5.carries_all].downloads_30d.sum() / h5.downloads_30d.sum()), dl=float(h5.downloads_30d.sum()))
    def share(h): return dict(dl=float(h.downloads_30d.sum()), not_carrying=float(h[~h.carries].downloads_30d.sum()),
                              share_not_carrying=float(h[~h.carries].downloads_30d.sum() / h.downloads_30d.sum()) if len(h) else float("nan"), n_repos=int(len(h)))
    X = dict(all=share(hub), excl_corrections=share(hub[hub.edge != "correction"]), excl_originals=share(hub[hub.edge != "original"]),
             no_train_split=share(hub[hub.train_split == False]), with_train_split=share(hub[hub.train_split == True]),
             excl_originals_and_mmlu_pro=share(hub[(hub.edge != "original") & (hub.repo != "TIGER-Lab/MMLU-Pro")]),
             error_fix=share(hub[hub.kind == "error fix"]), re_version=share(hub[hub.kind == "re-version"]),
             original_share=float(hub[hub.edge == "original"].downloads_30d.sum() / hub.downloads_30d.sum()),
             top_repo=hub.sort_values("downloads_30d").iloc[-1].repo, top_repo_share=float(hub.downloads_30d.max() / hub.downloads_30d.sum()),
             n_double_counted_repos=int(D[D.downloads_30d.notna()].groupby("repo").family.nunique().gt(1).sum()),
             per_family_min=float(T.share_dl_not_carrying.min()), per_family_max=float(T.share_dl_not_carrying.max()),
             per_family_min_excl_corr=float(T.share_dl_not_carrying_excl_corr.min()),
             round5_definition=r5)
    hub[["family", "repo", "edge", "downloads_30d", "carries", "train_split"]].to_csv(P("results/xfam_exposure_repos.csv"), index=False)
    S["exposure"] = X
    json.dump(dict(summary=S, table=T.to_dict("records"), by_edge=E.to_dict("records")), open(P("results/xfam_summary.json"), "w"), indent=1, default=float)
    print(T.to_string()); print(json.dumps(S, indent=1, default=float))
    # ---- figure fig:xfam: drawn by code/plot_xfam_edges.py from results/xfam_table_copies.csv (shared paper style, 2026-11-20)

if __name__ == "__main__":
    main()
