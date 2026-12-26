"""Decision-level view of forwarding (round 3, consensus item 1). One row per maintainer decision that could have carried
the wrong-key corrections, instead of (item, configuration) pairs.

Populations (round 4: by EDITORIAL date and source, not Hub upload date; R2 round 3):
  post  = documented copies whose MMLU content was curated after MMLU-Redux 2.0 (2024-08-17) from MMLU itself: EU-MMLU (2026).
  post_undoc = translations uploaded after Redux 2.0 that have no usable ids (linked by the cascade; status after the
          inspection in results/undoc_inspection.csv, i.e. identity option alignment): MBZUAI ar, OVHaiLLM ru. Their editorial
          dates are unknown (Hub dates only). (sarvamai hi, also uploaded after Redux 2.0, is not linked.)
  concurrent = Global-MMLU (card: "Dates of Collection: May 2024 - Aug 2024", i.e. before or during Redux 2.0) and its Lite
          subset; reported, but NOT a test of adoption.
  inherits = MMLU-ProX (+Lite): its source is MMLU-Pro, not MMLU; it carries MMLU-Pro's 3 fixes (inheritance, not uptake).
  redux = artefacts built on the correction set itself: the four Redux copies on the Hub and the two harness Redux tasks
          that apply their own label logic (lighteval mmlu_redux_2, EvalScope mmlu_redux). lm-evaluation-harness's two
          Redux tasks load fxmarty/mmlu-redux-2.0-ok and amias-mx/mmlu-redux-2.0-spanish and inherit their outcome.
  The informative population ("could have adopted Redux") = post + post_undoc + redux.
Outcome per decision: share of the wrong-key items it inherits from its source that it fixes, either by carrying the corrected
key (beyond what its source already carried) or by removing them, where removal counts only if the copy's removal is targeted
(Fisher OR > 1 with joint-Holm p < 0.05, results/removal_tests.csv; section 3.4). A decision "forwards" if this share is > 50%.
Configurations are pooled by per-item majority. 95% CIs: exact Clopper-Pearson.
Outputs results/decisions.csv, results/decisions_summary.json"""
import os, json
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

def cp(k, n):
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)); hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return [lo, hi]

it = pd.read_parquet(P("results/propagation_items.parquet"))
RT = pd.read_csv(P("results/removal_tests.csv")).set_index("copy")
from evalscope_runtime import load_scope
applied = load_scope()["inventory_relabels_applied"]
UI = pd.read_csv(P("results/undoc_inspection.csv"))
rel = it[it.fix_action == "relabel"]

def majority(copies):
    d = rel[rel["copy"].isin(copies)]
    return d.groupby("uid").status.agg(lambda s: s.value_counts().idxmax())

def targeted(copies):
    for c in copies:
        if c in RT.index and RT.at[c, "OR"] > 1 and RT.at[c, "p_holm_joint"] < 0.05: return True
    return False

src_pro = majority(["TIGER-Lab/MMLU-Pro"]); pro_kept = src_pro[src_pro != "removed"]; pro_fwd = set(src_pro[src_pro == "forwarded"].index)
rows = []
def hub(name, pop, copies, source_items=None, source_fwd=frozenset(), note=""):
    st = majority(copies)
    if source_items is not None: st = st.reindex(source_items).fillna("removed")
    n = len(st); fwd = int(((st == "forwarded") & ~st.index.isin(list(source_fwd))).sum()); rm = int((st == "removed").sum())
    tg = targeted(copies); fixed = fwd + (rm if tg else 0)
    rows.append(dict(decision=name, population=pop, n_wrongkey_from_source=n, fwd_beyond_source=fwd, inherited_fwd=int(st.index.isin(list(source_fwd)).sum() if source_fwd else 0),
                     removed=rm, removal_targeted=tg, published_key_kept=int((st == "preserved").sum()), fixed=fixed, share_fixed=fixed / n,
                     forwards=fixed / n > 0.5, note=note))

hub("MMLU-ProX (+Lite)", "inherits", ["li-lab/MMLU-ProX"], source_items=list(pro_kept.index), source_fwd=pro_fwd,
    note="source = the 53 wrong-key items MMLU-Pro kept; its 3 MMLU-Pro fixes are inherited; ProX-Lite is a subset by the same maintainer")
hub("Global-MMLU", "concurrent", ["CohereForAI/Global-MMLU"], note="collection May-Aug 2024 (card), overlapping Redux 2.0")
hub("Global-MMLU-Lite", "concurrent", ["CohereForAI/Global-MMLU-Lite"], note="all 100 wrong-key items absent; removal targeted; selection not attributable to Redux (card does not mention it)")
hub("EU-MMLU", "post", ["EC-DGT-AI/EU-MMLU"], note="removes 87% of all items, untargeted")
for c, nm in [("MBZUAI/human_translated_arabic_mmlu", "MBZUAI Arabic (undoc.)"), ("OVHaiLLM/MMLU_ru", "OVHaiLLM Russian (undoc.)")]:
    st = majority([c]); ui = UI[UI["copy"] == c]
    st = st.copy()
    for r in ui.itertuples(): st[r.uid] = "preserved" if r.identity_status == "preserved" else st[r.uid]  # inspected pairs
    n = len(st); fwd = int((st == "forwarded").sum()); rm = int((st == "removed").sum()); tg = targeted([c]); fixed = fwd + (rm if tg else 0)
    rows.append(dict(decision=nm, population="post_undoc", n_wrongkey_from_source=n, fwd_beyond_source=fwd, inherited_fwd=0, removed=rm, removal_targeted=tg,
                     published_key_kept=int((st == "preserved").sum()), fixed=fixed, share_fixed=fixed / n, forwards=fixed / n > 0.5,
                     note="linked by the cascade; non-preserved pairs inspected"))
hub("fxmarty/mmlu-redux-2.0-ok (Hub; lm-eval mmlu_redux)", "redux", ["fxmarty/mmlu-redux-2.0-ok"], note="keeps ok items only")
hub("Green-Sky/mmlu-redux-2.0-for-llama.cpp (Hub)", "redux", ["Green-Sky/mmlu-redux-2.0-for-llama.cpp"])
hub("HuggingFaceFW/MMLU-Redux-2.0-Generative (Hub)", "redux", ["HuggingFaceFW/MMLU-Redux-2.0-Generative"], note="removes most no-key flags, keeps all wrong keys")
hub("amias-mx/mmlu-redux-2.0-spanish (Hub; lm-eval Spanish task)", "redux", ["amias-mx/mmlu-redux-2.0-spanish"], note="carries error_type/correct_answer, grades on answer")
rows.append(dict(decision="lighteval mmlu_redux_2 (harness)", population="redux", n_wrongkey_from_source=100, fwd_beyond_source=0, inherited_fwd=0, removed=0,
                 removal_targeted=False, published_key_kept=100, fixed=0, share_fixed=0.0, forwards=False, note="gold = answer (original key)"))
rows.append(dict(decision="EvalScope mmlu_redux (harness)", population="redux", n_wrongkey_from_source=100, fwd_beyond_source=applied,
                 inherited_fwd=0, removed=0, removal_targeted=False, published_key_kept=100 - applied, fixed=applied,
                 share_fixed=applied / 100, forwards=applied > 50,
                 note="native loader applies correct_answer including five string-zero corrections"))
D = pd.DataFrame(rows); D.to_csv(P("results/decisions.csv"), index=False)
S = {}
for name, pops in [("post", ["post"]), ("post_all", ["post", "post_undoc"]), ("redux", ["redux"]), ("informative", ["post", "post_undoc", "redux"]),
                   ("concurrent", ["concurrent"]), ("inherits", ["inherits"])]:
    g = D[D.population.isin(pops)]; k, n = int(g.forwards.sum()), len(g)
    S[name] = dict(n=n, k_forward=k, ci=cp(k, n), forwarding=list(g[g.forwards].decision),
                   k_key_forward=int((g.fwd_beyond_source / g.n_wrongkey_from_source > 0.5).sum()), ci_key=cp(int((g.fwd_beyond_source / g.n_wrongkey_from_source > 0.5).sum()), n))
json.dump(S, open(P("results/decisions_summary.json"), "w"), indent=1)
print(D.drop(columns=["note"]).to_string()); print(json.dumps(S, indent=1))

# ---- Round 5 (R2-W1, R3-W2): separate, unpooled populations and ONE dating rule applied to every copy.
# Rule U (primary, uniform): a copy is a decision that could have adopted Redux 2.0 iff its Hub repository was created after
#   2024-08-17 (results/copy_dates.csv). Applied to every Hub copy in the census, whatever its edge type; harness tasks are dated
#   by the commit that introduced them (lighteval mmlu_redux_2 and EvalScope mmlu_redux both post-date Redux by construction).
# Rule E (sensitivity): editorial dates where a card states them (Global-MMLU: collected May-Aug 2024 -> excluded), upload
#   dates otherwise (the round-4 population).
# Outcome as above (fixes > 50% of inherited wrong-key items, by key or targeted removal); "uses the annotation" additionally
# counts a Redux-built artefact that carries error_type/correct_answer forward or removes Redux's no-key flags in a targeted way.
DATES = pd.read_csv(P("results/copy_dates.csv")).set_index("repo").created_at
RDATE = pd.Timestamp("2024-08-17", tz="UTC")
NAME2REPO = {"hendrycks-tar (Stevross/mmlu)": "Stevross/mmlu", "sarvamai/mmlu-indic (en)": "sarvamai/mmlu-indic"}
EDGE = {"jadeyang12/mmlu": "mirror", "navitrix/mmlu": "mirror", "nthngdy/mmlu_shuffled": "mirror", "giovanivaldrighi/mmlu": "subset",
        "baber/multilingual_mmlu": "re-upload", "giuliolovisotto/openai_multilingual_mmlu": "re-upload", "khalidalt/openai_mmlu_arabic": "re-upload",
        "openai/MMMLU": "translation", "CohereForAI/Global-MMLU": "translation", "CohereForAI/Global-MMLU-Lite": "subset",
        "EC-DGT-AI/EU-MMLU": "translation", "MBZUAI/human_translated_arabic_mmlu": "translation", "OVHaiLLM/MMLU_ru": "translation",
        "sarvamai/mmlu-indic (en)": "mirror", "li-lab/MMLU-ProX": "translation (of MMLU-Pro)", "li-lab/MMLU-ProX-Lite": "subset (of MMLU-Pro)",
        "fxmarty/mmlu-redux-2.0-ok": "built on correction", "Green-Sky/mmlu-redux-2.0-for-llama.cpp": "built on correction",
        "HuggingFaceFW/MMLU-Redux-2.0-Generative": "built on correction", "amias-mx/mmlu-redux-2.0-spanish": "built on correction"}
U = []
for c in sorted(set(it["copy"])):
    d = DATES.get(NAME2REPO.get(c, c))
    if pd.isna(d) or pd.Timestamp(d) <= RDATE: continue
    st = majority([c])
    if c in set(UI["copy"]):
        st = st.copy()
        for r in UI[UI["copy"] == c].itertuples(): st[r.uid] = "preserved" if r.identity_status == "preserved" else st[r.uid]
    n = len(st); fwd = int((st == "forwarded").sum()); rm = int((st == "removed").sum()); tg = targeted([c])
    inh = 3 if c.startswith("li-lab/MMLU-ProX") else 0
    fixed = max(fwd - inh, 0) + (rm if tg else 0)
    U.append(dict(decision=c, edge=EDGE.get(c, "other"), created=str(d)[:10], n=n, fixed=fixed, forwards=fixed / n > 0.5,
                  uses_annotation=c in ("fxmarty/mmlu-redux-2.0-ok", "HuggingFaceFW/MMLU-Redux-2.0-Generative", "amias-mx/mmlu-redux-2.0-spanish")))
for nm, fx_ in [("lighteval mmlu_redux_2 (harness)", 0), ("EvalScope mmlu_redux (harness)", applied)]:
    U.append(dict(decision=nm, edge="built on correction", created="harness", n=100, fixed=fx_, forwards=fx_ > 50, uses_annotation=fx_ > 50))
UD = pd.DataFrame(U); UD.to_csv(P("results/decisions_uniform.csv"), index=False)
R5 = {}
for lab, sel in [("uniform_all", UD.edge.notna()), ("uniform_built_on_correction", UD.edge == "built on correction"),
                 ("uniform_mmlu_derived", ~UD.edge.isin(["built on correction", "translation (of MMLU-Pro)", "subset (of MMLU-Pro)"])),
                 ("uniform_new_translations", UD.edge == "translation")]:
    g = UD[sel]; k, n = int(g.forwards.sum()), len(g)
    R5[lab] = dict(n=n, k=k, ci=cp(k, n), forwarding=list(g[g.forwards].decision))
g = UD[UD.edge == "built on correction"]; R5["uses_annotation_built_on_correction"] = dict(n=len(g), k=int(g.uses_annotation.sum()))
# sensitivity alternatives for the round-4 editorial population (R1-W5, R3-W2)
inf = D[D.population.isin(["post", "post_undoc", "redux"])]
k = int(inf.forwards.sum()); n = len(inf)
R5["editorial_new_translations"] = dict(n=int(D.population.isin(["post", "post_undoc"]).sum()), k=int(D[D.population.isin(["post", "post_undoc"])].forwards.sum()))
R5["editorial_new_translations"]["ci"] = cp(R5["editorial_new_translations"]["k"], R5["editorial_new_translations"]["n"])
R5["sens_drop_mbzuai"] = dict(n=n - 1, k=k, ci=cp(k, n - 1))
R5["sens_add_global_lite"] = dict(n=n + 2, k=k + 1, ci=cp(k + 1, n + 2))
kk = int((inf.fwd_beyond_source / inf.n_wrongkey_from_source > 0.5).sum()); R5["sens_key_only"] = dict(n=n, k=kk, ci=cp(kk, n))
S["round5"] = R5
json.dump(S, open(P("results/decisions_summary.json"), "w"), indent=1)
print(UD.to_string()); print(json.dumps(R5, indent=1))
