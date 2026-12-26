"""Round 4: where along the lineage graph are corrections lost?
Each copy (and each harness task with its own label logic) is a node with one parent edge; the edge type and parent come
from the census (results/lineage_roots.json for verbatim re-uploads; dataset cards for the rest; see PARENT below).
For every edge and every wrong-key item present in both endpoints we compare the key STATE of the item in the child with
its state in the parent: published key, corrected key, or another key (per-item majority over configurations).
  * key fidelity        = share of shared items whose state the edge keeps (a faithful edge passes on fixes and errors alike);
  * fix available       = the parent carries the corrected key (as a key) or, for MMLU-Redux, as an annotation;
  * carried             = fixes available at the parent that arrive in the child (relabel, or targeted removal for Redux edges).
Exposure: Hub downloads in the last 30 days (results/copy_dates.csv) of nodes that still serve upheld wrong keys
(LLM adjudication, results/adjudication.csv), and leaderboard entries scored on such copies (results/leaderboard_counts.json).
Outputs results/lineage_edges.csv, results/lineage_loss.json"""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
MMLU, REDUX, PRO = "cais/mmlu", "edinburgh-dawg/mmlu-redux-2.0", "TIGER-Lab/MMLU-Pro"
PARENT = {  # child: (parent, edge type)
    "hails/mmlu_no_train": (MMLU, "mirror"), "tasksource/mmlu": (MMLU, "mirror"), "lighteval/mmlu": (MMLU, "mirror"),
    "hendrycks-tar (Stevross/mmlu)": (MMLU, "mirror"), "jadeyang12/mmlu": (MMLU, "mirror"), "navitrix/mmlu": (MMLU, "mirror"),
    "nthngdy/mmlu_shuffled": (MMLU, "mirror"), "sarvamai/mmlu-indic (en)": (MMLU, "mirror"),
    "HELM source (berkeley data.tar)": (MMLU, "harness file"), "OpenCompass mmlu.zip": (MMLU, "harness file"),
    "TIGER-Lab/MMLU-STEM": (MMLU, "subset"), "giovanivaldrighi/mmlu": (MMLU, "subset"), "tinyBenchmarks/tinyMMLU": (MMLU, "subset"),
    PRO: (MMLU, "derivation"), "NiniCat/MMLU-SR": (MMLU, "derivation"),
    "openai/MMMLU": (MMLU, "translation"), "CohereForAI/Global-MMLU": (MMLU, "translation"), "jon-tow/okapi_mmlu": (MMLU, "translation"),
    "Eurolingua/mmlux": (MMLU, "translation"), "LeoLM/MMLU_de": (MMLU, "translation"), "ilsp/mmlu_greek": (MMLU, "translation"),
    "sapienzanlp/mmlu_italian": (MMLU, "translation"), "EC-DGT-AI/EU-MMLU": (MMLU, "translation"),
    "FreedomIntelligence/MMLU_Arabic": (MMLU, "translation"), "FreedomIntelligence/MMLU_Chinese": (MMLU, "translation"),
    "FreedomIntelligence/MMLU_Hindi": (MMLU, "translation"), "MBZUAI/human_translated_arabic_mmlu": (MMLU, "translation"),
    "OVHaiLLM/MMLU_ru": (MMLU, "translation"),
    "baber/multilingual_mmlu": ("openai/MMMLU", "re-upload"), "giuliolovisotto/openai_multilingual_mmlu": ("openai/MMMLU", "re-upload"),
    "khalidalt/openai_mmlu_arabic": ("openai/MMMLU", "re-upload"), "simple-evals CSVs (openaipublic)": ("openai/MMMLU", "harness file"),
    "alexandrainst/m_mmlu": ("jon-tow/okapi_mmlu", "re-upload"), "OpenLLM-Ro/ro_mmlu": ("jon-tow/okapi_mmlu", "re-upload"),
    "CohereForAI/Global-MMLU-Lite": ("CohereForAI/Global-MMLU", "subset"),
    "li-lab/MMLU-ProX": (PRO, "translation"), "li-lab/MMLU-ProX-Lite": ("li-lab/MMLU-ProX", "subset"),
    "fxmarty/mmlu-redux-2.0-ok": (REDUX, "built on correction set"), "Green-Sky/mmlu-redux-2.0-for-llama.cpp": (REDUX, "built on correction set"),
    "HuggingFaceFW/MMLU-Redux-2.0-Generative": (REDUX, "built on correction set"), "amias-mx/mmlu-redux-2.0-spanish": (REDUX, "built on correction set"),
    "lighteval mmlu_redux_2 (task)": (REDUX, "built on correction set"), "EvalScope mmlu_redux (task)": (REDUX, "built on correction set"),
    REDUX: (MMLU, "correction (annotation layer)")}
UNDOC = {"FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Hindi",
         "MBZUAI/human_translated_arabic_mmlu", "OVHaiLLM/MMLU_ru"}
DL_NAME = {"hendrycks-tar (Stevross/mmlu)": "Stevross/mmlu", "sarvamai/mmlu-indic (en)": "sarvamai/mmlu-indic"}

def main():
    it = pd.read_parquet(P("results/propagation_items.parquet")); rel = it[it.fix_action == "relabel"]
    ui = pd.read_csv(P("results/undoc_inspection.csv"))
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid"); up = set(A.index[A.final == "corrected"])
    st = rel.groupby(["copy", "uid"]).status.agg(lambda s: s.value_counts().idxmax()).unstack(0)  # uid x copy
    for r in ui.itertuples():  # inspected undocumented pairs: identity alignment (results/undoc_inspection.csv)
        if r.copy in st.columns and r.uid in st.index and st.at[r.uid, r.copy] != "removed": st.at[r.uid, r.copy] = r.identity_status
    from evalscope_runtime import TASK, load_scope
    # The paired native audit verified the replacement on every inventory relabel.
    inventory = pd.read_parquet(P("data/errata/redux2_all.parquet"), columns=["uid", "fix_action"])
    ids = inventory.loc[inventory.fix_action == "relabel", "uid"]
    if len(ids) != load_scope()["inventory_relabels_applied"] or set(ids) != set(st.index):
        raise ValueError("EvalScope native audit and lineage inventory differ")
    st[TASK] = "forwarded"
    st["lighteval mmlu_redux_2 (task)"] = "preserved"
    st[REDUX] = "annotated"
    rm = pd.read_csv(P("results/removal_tests.csv")).set_index("copy")
    targeted = lambda c: c in rm.index and rm.at[c, "OR"] > 1 and rm.at[c, "p_holm_joint"] < 0.05
    dl = pd.read_csv(P("results/copy_dates.csv")).set_index("repo").downloads
    rows = []
    for child, (par, et) in PARENT.items():
        if child not in st.columns or par not in st.columns: continue
        c, p = st[child], st[par]
        both = c.notna() & p.notna() & (c != "removed") & (p != "removed")
        if child == REDUX:  # the correction set itself: the fix exists only as an annotation; key field unchanged by design
            rows.append(dict(child=child, parent=par, edge=et, undocumented=False, n_shared=int(p.notna().sum()), key_fidelity=np.nan,
                             fix_available=0, fix_carried=0, introduced=0, live_upheld_items=0, downloads_30d=float(dl.get(REDUX, np.nan))))
            continue
        if par == REDUX:  # fix available as annotation on all 100 items
            avail = p.notna(); carried = ((c == "forwarded") | ((c == "removed") & targeted(child))) & avail
            fid = np.nan
        else:
            avail = (p == "forwarded") & c.notna() & (c != "removed"); carried = avail & (c == "forwarded")  # fixes the child kept the item for
            fid = float((c[both] == p[both]).mean()) if both.any() else np.nan
        present = c.notna() & (c != "removed")
        live_up = int((present & (c == "preserved") & c.index.isin(up)).sum())
        rows.append(dict(child=child, parent=par, edge=et, undocumented=child in UNDOC, n_shared=int(both.sum()), key_fidelity=fid,
                         fix_available=int(avail.sum()), fix_carried=int(carried.sum()), introduced=int(((c == "forwarded") & ~avail).sum()),
                         live_upheld_items=live_up, downloads_30d=float(dl.get(DL_NAME.get(child, child), np.nan))))
    E = pd.DataFrame(rows); E.to_csv(P("results/lineage_edges.csv"), index=False)
    D = E[~E.undocumented]
    by = D.groupby("edge").agg(n_edges=("child", "size"), n_shared=("n_shared", "sum"), fix_available=("fix_available", "sum"),
                               fix_carried=("fix_carried", "sum"), introduced=("introduced", "sum"),
                               min_fidelity=("key_fidelity", "min"), downloads_30d=("downloads_30d", "sum")).reset_index()
    # pooled fidelity over shared (edge, item) pairs for documented edges with a key-carrying parent
    K = D[D.key_fidelity.notna()]
    pooled = float((K.key_fidelity * K.n_shared).sum() / K.n_shared.sum())
    # exposure by downloads: nodes on the Hub serving >= 1 upheld wrong key vs none
    H = E[E.downloads_30d.notna() & (E.child != REDUX)]  # Hub copies; the correction set itself is reported separately
    out = dict(by_edge=by.to_dict("records"), n_edges=int(len(D)), n_edges_undoc=int(E.undocumented.sum()),
               pooled_key_fidelity_documented=pooled, n_pairs_fidelity=int(K.n_shared.sum()), n_edges_fidelity=int(len(K)),
               fixes_entering_keys_upstream=int(D[D.edge == "derivation"].introduced.sum()),
               redux_edges=int((D.edge == "built on correction set").sum()),
               redux_edges_carrying=int((D[D.edge == "built on correction set"].fix_carried > 50).sum()),
               redux_fix_available=int(D[D.edge == "built on correction set"].fix_available.sum()),
               redux_fix_carried=int(D[D.edge == "built on correction set"].fix_carried.sum()),
               keyed_fix_available=int(D[(D.edge != "built on correction set")].fix_available.sum()),
               keyed_fix_carried=int(D[(D.edge != "built on correction set")].fix_carried.sum()),
               dl_total=float(H.downloads_30d.sum()), dl_live_upheld=float(H[H.live_upheld_items > 0].downloads_30d.sum()),
               dl_redux=float(dl.get(REDUX, np.nan)),
               dl_redux_consumers=float(E[E.parent == REDUX].downloads_30d.sum()),
               dl_redux_consumers_carrying=float(E[(E.parent == REDUX) & (E.fix_carried > 50)].downloads_30d.sum()))
    out["dl_live_upheld_share"] = out["dl_live_upheld"] / out["dl_total"]
    # leaderboards: entries scored on copies that serve upheld wrong keys
    LB = json.load(open(P("results/leaderboard_counts.json")))
    pro_live_up = int(((st[PRO] == "preserved") & st.index.isin(up)).sum()); pro_live = int((st[PRO] == "preserved").sum())
    pro_n = 12032  # MMLU-Pro test items
    out.update(olb1_entries=LB["olb1_details_datasets"], olb2_entries=LB["olb2_with_mmlu_pro"], pro_live_wrongkeys=pro_live,
               pro_live_upheld=pro_live_up, pro_max_effect_pts=100 * pro_live_up / pro_n,
               olb1_live_upheld=int(((st["hails/mmlu_no_train"] == "preserved") & st.index.isin(up)).sum()))
    # Round 5 (R1-W3c, R2-W2, R3-W6): exact denominators and a per-item, download-weighted exposure.
    # share_* : downloads of Hub copies serving >= 1 upheld wrong key / downloads of all traced Hub copies, (i) as in round 4
    # (copies only), (ii) including the root cais/mmlu and the correction set itself (whose answer field keeps the published
    # keys), (iii) excluding MMLU-Pro. per_item: sum_c dl_c * (live upheld wrong keys in c / items per evaluation of c) / sum_c dl_c,
    # i.e. the expected share of a downloaded copy's items that carry an upheld wrong key (consensus-68 set as well).
    reg = json.load(open(P("data/copies/registry.json")))
    cons = set(A.index[(A.haiku == "corrected") & (A.codex == "corrected")])
    def items_per_eval(c):
        r = reg.get(c); return (r["n"] / max(1, len(r["langs"]))) if r else np.nan
    X = E[E.downloads_30d.notna() & (E.child != REDUX)][["child", "downloads_30d", "live_upheld_items"]].copy()
    X["live_cons"] = [int(((st[c] == "preserved") & st.index.isin(cons)).sum()) for c in X.child]
    root = pd.DataFrame([dict(child=MMLU, downloads_30d=float(dl.get(MMLU)), live_upheld_items=len(up), live_cons=len(cons)),
                         dict(child=REDUX, downloads_30d=float(dl.get(REDUX)), live_upheld_items=len(up), live_cons=len(cons))])
    XA = pd.concat([X, root], ignore_index=True)
    XA["n_items"] = [5700.0 if c == REDUX else items_per_eval(c) for c in XA.child]
    sh = lambda Z: float(Z[Z.live_upheld_items > 0].downloads_30d.sum() / Z.downloads_30d.sum())
    out["exposure"] = dict(dl_copies=float(X.downloads_30d.sum()), dl_with_root_and_redux=float(XA.downloads_30d.sum()),
        share_copies=sh(X), share_with_root_and_redux=sh(XA), share_with_root_and_redux_excl_pro=sh(XA[XA.child != PRO]),
        dl_root=float(dl.get(MMLU)),
        per_item_upheld_pct=float(100 * (XA.downloads_30d * XA.live_upheld_items / XA.n_items).sum() / XA.downloads_30d.sum()),
        per_item_consensus_pct=float(100 * (XA.downloads_30d * XA.live_cons / XA.n_items).sum() / XA.downloads_30d.sum()),
        per_item_upheld_pct_excl_pro=float(100 * (XA[XA.child != PRO].downloads_30d * XA[XA.child != PRO].live_upheld_items / XA[XA.child != PRO].n_items).sum() / XA[XA.child != PRO].downloads_30d.sum()))
    XA.to_csv(P("results/exposure_mmlu.csv"), index=False)
    json.dump(out, open(P("results/lineage_loss.json"), "w"), indent=1, default=float)
    print(E.drop(columns=["parent"]).to_string()); print(json.dumps({k: v for k, v in out.items() if k != "by_edge"}, indent=1, default=float))
    print(by.to_string())

if __name__ == "__main__":
    main()
