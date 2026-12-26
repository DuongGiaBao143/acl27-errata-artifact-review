"""Generate the manuscript result macros in sections/numbers.tex (LaTeX macros).
Sources include the private results archive and the analysis summaries in this checkout."""
import os, json, glob
import numpy as np, pandas as pd
from scipy.stats import fisher_exact
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTERNAL_ARCHIVE = os.environ.get("ERRATA_ARCHIVE")
ARCHIVE = EXTERNAL_ARCHIVE or ROOT


def P(*parts):
    # Only inputs live in the optional, read-only private snapshot.
    base = ARCHIVE if parts[0].replace("\\", "/").split("/")[0] in ("results", "data") else ROOT
    return os.path.join(base, *parts)


_hp_path = P("results/harness_policy_comparison.json")
if not os.path.exists(_hp_path):
    raise FileNotFoundError(
        "Missing results/harness_policy_comparison.json; run `python code/harness_compare.py` from artifact/ before `make_numbers.py`."
    )
M = {}
def put(k, v, fmt=None):
    M[k] = (fmt.format(v) if fmt else str(v))

# --- errata
es = json.load(open(P("results/errata_summary.json")))
put("ErrNonOk", es["redux2_nonok"]); put("ErrNonOkPct", 100 * es["redux2_nonok"] / es["redux2_n"], "{:.1f}")
put("ErrRelabel", es["redux2_fix_actions"]["relabel"]); put("ErrDropRedux", es["redux2_fix_actions"]["drop"])
put("ErrPlatinum", es["errata_total"] - es["redux2_nonok"]); put("ErrTotal", es["errata_total"])
put("ErrMatchedFuzzy", es["redux2_question_differs_from_canonical"]); put("ErrMatchedExact", es["redux2_n"] - es["redux2_question_differs_from_canonical"])
put("ErrReduxFlagDiff", es["redux1_nonok_r2_ok"] + es["redux1_ok_r2_nonok"])
put("ErrReduxAgree", 100 * es["redux1_redux2_nonok_agree"], "{:.1f}")
put("ErrWG", es["redux2_error_types"]["wrong_groundtruth"]); put("ErrNonRel", es["errata_total"] - es["redux2_fix_actions"]["relabel"])

# --- propagation
EMBED_COPIES = ["FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "CIIRC-NLP/mmlu-cs",
                "MBZUAI/human_translated_arabic_mmlu", "sarvamai/mmlu-indic (hi)", "OVHaiLLM/MMLU_ru", "NYTK/hu-mmlu"]
it = pd.read_parquet(P("results/propagation_items.parquet"))
reg = json.load(open(P("data/copies/registry.json")))
cp = sorted(it["copy"].unique())
put("NCopies", len(cp)); put("NConfigs", it.groupby(["copy", "config"]).ngroups)
put("NCopyRows", "{:,}".format(sum(reg[c]["n"] for c in cp if c in reg)))
e = it[it.error_type != "ok"]; pres = e[e.status != "removed"]
put("NPairsPresent", "{:,}".format(len(pres))); put("PctLive", 100 * pres.status.isin(["preserved", "changed"]).mean(), "{:.1f}")
ed = e[~e["copy"].isin(EMBED_COPIES)]  # documented / audited lineage only; undocumented copies are reported separately
put("NPairsForwarded", int((ed.status == "forwarded").sum()))
put("NDistinctForwarded", ed[ed.status == "forwarded"].uid.nunique())
g = e.groupby(["copy", "config"]).apply(lambda d: d.status.isin(["preserved", "changed"]).sum())
put("NConfigsLive", int((g > 0).sum())); put("NConfigsNoLive", int((g == 0).sum()))
rel = e[(e.fix_action == "relabel") & (e.status != "removed")]
put("NRelPairs", "{:,}".format(len(rel))); put("NRelFwd", int((rel.status == "forwarded").sum()))
put("RelPctLive", 100 * rel.status.isin(["preserved", "changed"]).mean(), "{:.1f}")
put("RelPctPub", 100 * (rel.status == "preserved").mean(), "{:.1f}")  # literally keep the published key (R1-W7, R3-W7)
put("RelPctNotFwd", 100 * (rel.status != "forwarded").mean(), "{:.1f}")
put("NRelTransl", "{:,}".format(int(rel.kind.isin(["translation", "derived-translation"]).sum()))); put("PctRelTransl", 100 * rel.kind.isin(["translation", "derived-translation"]).mean(), "{:.0f}")
# --- round 3: decision-level counts with exact (Clopper-Pearson) CIs (code/decisions.py)
if os.path.exists(P("results/decisions_summary.json")):
    DS = json.load(open(P("results/decisions_summary.json")))
    for k, tag in [("post", "Post"), ("post_all", "PostAll"), ("redux", "Redux"), ("informative", "Inf"), ("concurrent", "Conc")]:
        put(f"Dec{tag}N", DS[k]["n"]); put(f"Dec{tag}K", DS[k]["k_forward"])
        put(f"Dec{tag}Lo", DS[k]["ci"][0], "{:.3f}" if DS[k]["ci"][0] < 0.01 else "{:.2f}"); put(f"Dec{tag}Hi", DS[k]["ci"][1], "{:.2f}")
        put(f"Dec{tag}KeyK", DS[k]["k_key_forward"]); put(f"Dec{tag}KeyHi", DS[k]["ci_key"][1], "{:.2f}")
if os.path.exists(P("results/evalscope_redux.json")):
    EV = json.load(open(P("results/evalscope_redux.json")))
    put("EvRelApplied", EV["relabel_applied"]); put("EvRelN", EV["n_relabel"]); put("EvZero", EV["relabel_skipped_numeric_zero"])
    put("EvMulti", EV["multiple_answers_accepted"]); put("EvRewrite", EV["no_correct_answer_rewritten"]); put("EvPubOnly", EV["errata_graded_on_published_key_only"])
    put("EvRaises", EV["all_raises"])
if os.path.exists(P("results/undoc_identity.json")):
    UI = json.load(open(P("results/undoc_identity.json"))); UN = pd.read_csv(P("results/undoc_inspection.csv"))
    put("UndocNonPres", len(UN)); put("UndocAlign", int(UN.verdict.str.startswith("option-alignment").sum())); put("UndocSib", int((UN.verdict == "sibling-swap link").sum()))
    put("UndocIdPres", UI["identity"].get("preserved", 0)); put("UndocIdFwd", UI["identity"].get("forwarded", 0)); put("UndocIdChg", UI["identity"].get("changed", 0))
    put("UndocHungChg", UI["hungarian"].get("changed", 0)); put("UndocNonPresPct", 100 * len(UN) / UI["n_pairs"], "{:.1f}")
cl = ed.groupby("copy").apply(lambda d: pd.Series({"rel_present": int(((d.fix_action == "relabel") & (d.status != "removed")).sum()),
                                                   "rel_fwd": int((d.status == "forwarded").sum()),
                                                   "rel_live": int(((d.fix_action == "relabel") & d.status.isin(["preserved", "changed"])).sum())}))
put("NCopiesWithRel", int((cl.rel_present > 0).sum())); put("NCopiesAnyFwd", int((cl.rel_fwd > 0).sum()))
put("NCopiesAllLive", int(((cl.rel_present > 0) & (cl.rel_fwd == 0)).sum()))
# --- round-2 additions: separate no-key figures, lineage roots, census link methods, undocumented copies
drp = e[(e.fix_action == "drop") & (e.status != "removed")]
put("NDropPairs", "{:,}".format(len(drp))); put("DropPctKept", 100 * (drp.status == "preserved").mean(), "{:.1f}")
drpd = drp[~drp["copy"].isin(EMBED_COPIES)]
put("NDropChanged", int((drpd.status == "changed").sum())); put("NDropChangedItems", drpd[drpd.status == "changed"].uid.nunique())
put("NRelChanged", int((rel.status == "changed").sum()))
put("PctPubKeyAll", 100 * (pres.status == "preserved").mean(), "{:.1f}")
roots = json.load(open(P("results/lineage_roots.json"))); root = lambda c: roots.get(c, c)
cl2 = cl.copy(); cl2["root"] = [root(c) for c in cl2.index]
rg = cl2.groupby("root").agg(rel_present=("rel_present", "sum"), rel_fwd=("rel_fwd", "sum"))
put("NRootsWithRel", int((rg.rel_present > 0).sum())); put("NRootsAnyFwd", int((rg.rel_fwd > 0).sum()))
# lineages: MMLU-Pro and ProX form one forwarding lineage (ProX translates MMLU-Pro and inherits its keys)
fw_roots = set(rg[rg.rel_fwd > 0].index); fw_lin = {("TIGER-Lab/MMLU-Pro" if r in ("li-lab/MMLU-ProX",) else r) for r in fw_roots}
put("NLinAnyFwd", len(fw_lin))
meth = it.method.dropna().str.split("+").str[0]
mc = meth.value_counts(); tot_l = mc.sum()
put("PctDocumented", 100 * mc.get("documented-id", 0) / tot_l, "{:.0f}")
put("PctRowPos", 100 * (mc.get("row-position", 0) + mc.get("row-position(subject)", 0)) / tot_l, "{:.0f}")
put("PctTransitive", 100 * mc.get("transitive:MMLU-Pro", 0) / tot_l, "{:.0f}")
put("PctCascadeText", 100 * sum(v for k, v in mc.items() if k in ("cascade:exact", "cascade:norm", "cascade:minhash")) / tot_l, "{:.0f}")
put("PctEmbed", 100 * mc.get("cascade:embed", 0) / tot_l, "{:.1f}")
emb_in = [c for c in EMBED_COPIES if c in set(it["copy"])]
put("NEmbedCopies", len(emb_in)); put("NEmbedMissing", len(EMBED_COPIES) - len(emb_in))
missing = sorted(set(EMBED_COPIES) - set(emb_in))
if not EXTERNAL_ARCHIVE:
    with open(P("results/skipped_copies.json"), "w", encoding="utf-8", newline="\n") as output:
        json.dump(missing, output)
put("EmbMissingNote", "" if not missing else f" {len(missing)} more ({', '.join(m.replace('_', chr(92) + '_') for m in missing)}) were not linked (NYTK and CIIRC label rows with non-MMLU subjects, which our first linking run used for blocking; the re-link was not run).")
if emb_in:
    ee = e[e["copy"].isin(emb_in)]; er_ = ee[(ee.fix_action == "relabel") & (ee.status != "removed")]
    put("EmbRelPairs", len(er_)); put("EmbRelLive", int(er_.status.isin(["preserved", "changed"]).sum()))
    put("EmbRelFwd", int((er_.status == "forwarded").sum()))
    put("EmbErrRm", 100 * (ee.status == "removed").mean(), "{:.1f}")
    oo = it[(it.error_type == "ok") & it["copy"].isin(emb_in)]
    put("EmbOkRm", 100 * (oo.status == "absent-ok").mean(), "{:.1f}"); put("EmbOkDiv", 100 * (oo.status == "divergent").mean() / max(1e-9, (oo.status != "absent-ok").mean()), "{:.1f}")
    put("EmbPctLinked", 100 * it[it["copy"].isin(emb_in)].rowi.notna().mean(), "{:.1f}")
# headline without the undocumented (embedding-linked) copies: robustness of the headline to matcher error
rel_doc = rel[~rel["copy"].isin(EMBED_COPIES)]
put("RelPctLiveDoc", 100 * rel_doc.status.isin(["preserved", "changed"]).mean(), "{:.1f}"); put("NRelPairsDoc", "{:,}".format(len(rel_doc)))
# population that SHOULD change under the opt-in norm: copies edited/curated after Redux 2.0
POST = ["li-lab/MMLU-ProX", "li-lab/MMLU-ProX-Lite", "CohereForAI/Global-MMLU", "CohereForAI/Global-MMLU-Lite", "EC-DGT-AI/EU-MMLU"]
rp = rel[rel["copy"].isin(POST)]
put("PostRelPairs", "{:,}".format(len(rp))); put("PostRelFwd", int((rp.status == "forwarded").sum()))
put("PostRelFwdDistinct", rp[rp.status == "forwarded"].uid.nunique())
# key changes introduced by translations (on errata and ok items), distinct items
tr = it[(it.kind == "translation") & ~it["copy"].isin(EMBED_COPIES)]
put("TrErrChangedItems", tr[(tr.error_type != "ok") & (tr.status == "changed")].uid.nunique())
mm = it[it["copy"] == "openai/MMMLU"]
put("MMMLUKeyChanges", int(((mm.error_type == "ok") & (mm.status == "divergent")).sum() + ((mm.error_type != "ok") & (mm.status == "changed")).sum()))
ok_mirror = it[(it.error_type == "ok") & (it.kind.isin(["mirror", "mirror-shuffled", "mirror-reordered"]))]
put("MirrorOkDiv", int((ok_mirror.status == "divergent").sum()))
if os.path.exists(P("results/key_audit_summary.json")):
    ka = json.load(open(P("results/key_audit_summary.json")))
    put("AuditThresh", int(100 * ka["threshold"])); put("AuditNMin", ka["n_min"]); put("AuditConfigs", ka["n_configs"])
    put("AuditCells", "{:,}".format(ka["n_subject_cells"])); put("AuditFlagged", ka["n_flagged_cells"])
if os.path.exists(P("results/italian_removed_check.json")):
    ic = json.load(open(P("results/italian_removed_check.json")))
    put("ItaNearFlag", 100 * ic["flagged"]["share_near_match_ge90"], "{:.0f}"); put("ItaNearOk", 100 * ic["ok"]["share_near_match_ge90"], "{:.0f}")
if os.path.exists(P("results/olb_verify_summary.json")):
    ov = json.load(open(P("results/olb_verify_summary.json")))
    put("OLBVerified", ov["n_exact"]); put("OLBDupErrata", ov["n_errata_in_dup_groups"])
ok = it[it.error_type == "ok"]
put("NOkDivergentPairs", int((ok.status == "divergent").sum())); put("NOkPresentPairs", "{:,}".format(int((ok.status != "absent-ok").sum())))
# MMLU-Pro targeted removal test
pro = it[it["copy"] == "TIGER-Lab/MMLU-Pro"]
pe = pro[pro.error_type != "ok"]; po = pro[pro.error_type == "ok"]
t = [[(pe.status == "removed").sum(), (pe.status != "removed").sum()], [(po.status == "absent-ok").sum(), (po.status != "absent-ok").sum()]]
OR, p = fisher_exact(t)
put("ProErrRemoved", 100 * (pe.status == "removed").mean(), "{:.1f}"); put("ProOkRemoved", 100 * (po.status == "absent-ok").mean(), "{:.1f}")
put("ProFisherP", p, "{:.2f}"); put("ProFisherOR", OR, "{:.2f}")
# power sanity check for the null: minimum detectable difference in removal rate (two-proportion z, alpha=.05, power=.8)
n1, n2 = len(pe), len(po); pp = (pe.status == "removed").mean() * n1 / (n1 + n2) + (po.status == "absent-ok").mean() * n2 / (n1 + n2)
put("ProMDE", 100 * (1.96 + 0.8416) * np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)), "{:.1f}")
prl = pe[pe.fix_action == "relabel"]
put("ProRelPresent", int((prl.status != "removed").sum())); put("ProRelFwd", int((prl.status == "forwarded").sum()))
put("ProRelPres", int((prl.status == "preserved").sum()))
from scipy.stats.contingency import odds_ratio as _odr
po_kept = po[po.status != "absent-ok"]; tE = [[int((prl.status == "forwarded").sum()), int((prl.status == "preserved").sum())],
                                             [int((po_kept.status == "divergent").sum()), int((po_kept.status == "consistent").sum())]]
_o = _odr(tE); _ci = _o.confidence_interval(0.95)
put("ProEnrA", tE[0][0]); put("ProEnrN", tE[0][0] + tE[0][1]); put("ProEnrB", tE[1][0]); put("ProEnrM", "{:,}".format(tE[1][0] + tE[1][1]))
put("ProEnrOR", _o.statistic, "{:.1f}"); put("ProEnrLo", _ci.low, "{:.1f}"); put("ProEnrHi", _ci.high, "{:.1f}"); put("ProEnrP", fisher_exact(tE)[1], "{:.3f}")
# ProX edits keys itself (relative to MMLU-Pro, English configuration): ok items whose status differs
_px = it[(it["copy"] == "li-lab/MMLU-ProX") & (it.config == "en") & (it.error_type == "ok")].set_index("uid").status
_pp = po.set_index("uid").status
_c = _px.index.intersection(_pp.index)
put("ProXRevert", int(((_pp.reindex(_c) == "divergent") & (_px.reindex(_c) == "consistent")).sum()))
put("ProXOwn", int(((_pp.reindex(_c) == "consistent") & (_px.reindex(_c) == "divergent")).sum()))
put("ProMaxImpact", 100 * int((prl.status == "preserved").sum()) / reg["TIGER-Lab/MMLU-Pro"]["n"], "{:.1f}")  # upper bound: every kept wrong key costs one item
# --- per-copy removal tests
if os.path.exists(P("results/removal_tests.csv")):
    RT = pd.read_csv(P("results/removal_tests.csv")).set_index("copy")
    nonredux = [c for c in RT.index if not any(x in c for x in ["redux", "Redux"])]
    sig = RT.loc[nonredux]; sig = sig[(sig.p_holm_joint < 0.05) & (sig.OR > 1)]
    put("RemFamily", int(RT.n_tests_joint_family.iloc[0]))
    fp = lambda v: "{<}0.001" if v < 0.001 else (f"{v:.3f}" if v < 0.01 else f"{v:.2f}")
    for c, tag in [("TIGER-Lab/MMLU-Pro", "Pro"), ("sapienzanlp/mmlu_italian", "Ita"), ("CohereForAI/Global-MMLU-Lite", "Lite")]:
        r_ = RT.loc[c]
        for col, pc, t2 in [("OR", "p_holm_joint", "F"), ("OR_MH_difficulty", "p_MH_difficulty_holm_joint", "D"), ("OR_MH_subject", "p_MH_subject_holm_joint", "S"),
                            ("OR_MH_subjdiff", "p_MH_subjdiff_holm_joint", "SD"), ("OR_MH_diffcorr", "p_MH_diffcorr", "DC")]:
            put(f"{tag}J{t2}", r_[col], "{:.2f}"); put(f"{tag}J{t2}p", fp(r_[pc]))
            put(f"{tag}J{t2}pr", ("{<}0.001" if r_[pc] < 0.001 else "{=}" + fp(r_[pc])))  # relation form for $p_{Holm}...$
    put("ItaMinPJ", fp(min(RT.loc["sapienzanlp/mmlu_italian", c] for c in ["p_holm_joint", "p_MH_difficulty_holm_joint", "p_MH_subject_holm_joint", "p_MH_subjdiff_holm_joint"])))
    put("NRemTested", len(nonredux)); put("NRemTargeted", len(sig))
    put("LiteKeptFlag", int(RT.flagged_kept["CohereForAI/Global-MMLU-Lite"])); put("LiteKeptOk", int(RT.ok_kept["CohereForAI/Global-MMLU-Lite"]))
    put("LiteOR", RT.OR["CohereForAI/Global-MMLU-Lite"], "{:.0f}")
    put("StemOR", RT.OR["TIGER-Lab/MMLU-STEM"], "{:.1f}"); put("ProMH", RT.OR_MH_difficulty["TIGER-Lab/MMLU-Pro"], "{:.1f}")
    pr_ = RT.loc["TIGER-Lab/MMLU-Pro"]
    put("ProMHLo", pr_.OR_MH_difficulty_lo, "{:.1f}"); put("ProMHHi", pr_.OR_MH_difficulty_hi, "{:.1f}")
    put("ProMHSubj", pr_.OR_MH_subject, "{:.2f}"); put("ProMHSD", pr_.OR_MH_subjdiff, "{:.1f}")
    put("ProMHSDLo", pr_.OR_MH_subjdiff_lo, "{:.1f}"); put("ProMHSDHi", pr_.OR_MH_subjdiff_hi, "{:.1f}"); put("ProMHSDp", pr_.p_MH_subjdiff_holm, "{:.2f}")
    it_ = RT.loc["sapienzanlp/mmlu_italian"]
    put("ItaOR", it_.OR_MH_subject, "{:.1f}")
    put("ItaErrRm", 100 * it_.rate_flagged, "{:.1f}"); put("ItaOkRm", 100 * it_.rate_ok, "{:.1f}")
    lt_ = RT.loc["CohereForAI/Global-MMLU-Lite"]; put("LiteORSubj", lt_.OR_MH_subject, "{:.0f}")
# misalignment
mis = json.load(open(P("results/misalignment_summary.json")))
# final consolidation (R3 #25): rows moved among the rows linked by text (zh: 1 of 237 rows is not linked)
put("MisZhMoved", mis["ZH-CN"]["n_linked"] - mis["ZH-CN"]["same_position"]); put("MisKoMoved", mis["KO-KR"]["n_linked"] - mis["KO-KR"]["same_position"])
put("MisZhLinked", mis["ZH-CN"]["n_linked"]); put("MisKoLinked", mis["KO-KR"]["n_linked"])
put("MisZhPos", 100 * mis["ZH-CN"]["key_agrees_positional"], "{:.1f}"); put("MisZhRelink", 100 * mis["ZH-CN"]["key_agrees_after_relink"], "{:.1f}")
put("MisKoPos", 100 * mis["KO-KR"]["key_agrees_positional"], "{:.1f}"); put("MisKoRelink", 100 * mis["KO-KR"]["key_agrees_after_relink"], "{:.1f}")

pass

# --- OLB
if os.path.exists(P("results/olb_rank.json")):
    o = json.load(open(P("results/olb_rank.json")))
    f = o["full/acc_clean"]; r = o["full/acc_relabel"]
    put("NOLBModels", f["n_models"]); put("OLBSwaps", f["n_swaps"]); put("OLBPairs", f["n_pairs"]); put("OLBTau", f["kendall_tau"], "{:.3f}")
    put("OLBMaxShift", f["max_rank_shift"]); put("OLBMoved", f["n_models_moved"])
    put("OLBMeanDelta", f["mean_delta_pts"], "{:.2f}"); put("OLBMinDelta", f["min_delta_pts"], "{:.2f}"); put("OLBMaxDelta", f["max_delta_pts"], "{:.2f}")
    put("OLBRelSwaps", r["n_swaps"]); put("OLBRelMeanDelta", r["mean_delta_pts"], "{:.2f}")
    put("OLBSpearman", f["spearman_delta_vs_acc"], "{:.2f}")
    put("OLBPicksFixed", o["picks_fixed_total"]); put("OLBPicksOrig", o["picks_orig_total"]); put("OLBPreferFixed", o["n_models_prefer_fixed"])
    rr = o["redux/acc_clean"]; put("OLBReduxSwaps", rr["n_swaps"]); put("OLBReduxPairs", rr["n_pairs"]); put("OLBReduxMaxDelta", rr["max_delta_pts"], "{:.2f}")
    put("OLBReduxMeanDelta", rr["mean_delta_pts"], "{:.2f}"); put("OLBReduxSpearman", rr["spearman_delta_vs_acc"], "{:.2f}"); put("OLBReduxTau", rr["kendall_tau"], "{:.3f}")
    if "rho_extra" in o:
        rx_ = o["rho_extra"]
        put("RhoRelabel", rx_["relabel_all"], "{:.2f}"); put("RhoRelabelLo", rx_["relabel_all_ci"][0], "{:.2f}"); put("RhoRelabelHi", rx_["relabel_all_ci"][1], "{:.2f}")
        put("RhoCleanLo", rx_["clean_all_ci"][0], "{:.2f}"); put("RhoCleanHi", rx_["clean_all_ci"][1], "{:.2f}")
        put("NAbove", rx_["n_above"]); put("NChance", rx_["n_chance"]); put("RhoAbove", rx_["clean_above"], "{:.2f}")
        put("RhoAboveLo", rx_["clean_above_ci"][0], "{:.2f}"); put("RhoRelabelAbove", rx_["relabel_above"], "{:.2f}")
        put("LvoDelta", o["leave_virology_out"]["mean_delta_pts"], "{:.2f}"); put("LvoRho", o["leave_virology_out"]["rho"], "{:.2f}")
        put("RhoRelClLo", o["rho_cluster_ci"]["relabel"][0], "{:.2f}"); put("RhoRelClHi", o["rho_cluster_ci"]["relabel"][1], "{:.2f}")
        put("RhoCleanClLo", o["rho_cluster_ci"]["clean"][0], "{:.2f}"); put("RhoCleanClHi", o["rho_cluster_ci"]["clean"][1], "{:.2f}")
        put("PlaceboRelRho", o["placebo_relabel"]["rho_mean"], "{:.2f}"); put("PlaceboRelRhoHi", o["placebo_relabel"]["rho_p95"], "{:.2f}")
        put("LvoRelDelta", o["leave_virology_out_relabel"]["mean_delta_pts"], "{:.2f}"); put("LvoRelRho", o["leave_virology_out_relabel"]["rho"], "{:.2f}")
        put("OLBReduxRelMeanDelta", 100 * float(S[S.universe == "redux"].d_relabel.mean()) if False else o["redux/acc_relabel"]["mean_delta_pts"], "{:.2f}")
        put("OLBRelMeanDeltaFull", o["full/acc_relabel"]["mean_delta_pts"], "{:.2f}"); put("OLBRelMaxDeltaFull", o["full/acc_relabel"]["max_delta_pts"], "{:.2f}")
        pm = o["placebo_matched_redux"]; put("MatchedRho", pm["rho_mean"], "{:.2f}"); put("MatchedRhoHi", pm["rho_p95"], "{:.2f}")
        put("MatchedSwapsP", pm.get("p_swaps_ge_observed", float("nan")), "{:.2f}")
        put("RhoRelabelAboveLo", rx_["relabel_above_ci"][0], "{:.2f}"); put("RhoRelabelAboveHi", rx_["relabel_above_ci"][1], "{:.2f}")
        put("OLBReduxRelMaxDelta", o["redux/acc_relabel"]["max_delta_pts"], "{:.2f}")
        for un, tg in [("redux", "Redux"), ("full", "Full")]:
            q = o[f"placebo_relabel_swaps_{un}"]; put(f"RelSw{tg}", q["observed"]); put(f"RelSwPl{tg}", q["swaps_mean"], "{:.1f}")
            put(f"RelSwPl{tg}Hi", q["swaps_p95"], "{:.0f}"); put(f"RelSwPl{tg}P", q["p_swaps_ge_observed"], "{:.2f}")
        put("RhoJkMin", o["rho_relabel_jackknife"]["min"], "{:.2f}"); put("RhoJkMax", o["rho_relabel_jackknife"]["max"], "{:.2f}")
        put("RwMean", o["full_relabel_reweighted"]["mean_pts"], "{:.2f}"); put("RwMax", o["full_relabel_reweighted"]["max_pts"], "{:.2f}")
        put("ReduxCoverage", 100 * o["full_relabel_reweighted"]["coverage"], "{:.1f}")
        mc = o["placebo_matched_redux_corrkey"]; put("MatchedCkRho", mc["rho_mean"], "{:.2f}"); put("MatchedCkRhoHi", mc["rho_p95"], "{:.2f}")
        put("MatchedCkSwaps", mc["swaps_mean"], "{:.1f}"); put("MatchedCkP", mc["p_swaps_ge_observed"], "{:.2f}")
        put("OLBRelTau", min(o["redux/acc_relabel"]["kendall_tau"], o["full/acc_relabel"]["kendall_tau"]), "{:.3f}")
        put("OLBMinTau", min(o[k]["kendall_tau"] for k in ["redux/acc_relabel", "full/acc_relabel", "redux/acc_clean", "full/acc_clean"]), "{:.2f}")
        put("OLBMaxTau", max(o[k]["kendall_tau"] for k in ["redux/acc_relabel", "full/acc_relabel", "redux/acc_clean", "full/acc_clean"]), "{:.3f}")
        put("MatchedSwaps", pm["swaps_mean"], "{:.1f}"); put("MatchedSwapsHi", pm["swaps_p95"], "{:.0f}"); put("MatchedP", pm["p_rho_ge_observed"], "{:.3f}")
    for un, tag in [("full", ""), ("redux", "Redux")]:
        pl_ = o.get(f"placebo_{un}", {})
        if pl_:
            put(f"Placebo{tag}Swaps", pl_["swaps_mean"], "{:.1f}"); put(f"Placebo{tag}SwapsHi", pl_["swaps_p95"], "{:.0f}")
            put(f"Placebo{tag}P", pl_["p_swaps_ge_observed"], "{:.2f}")
            put(f"Placebo{tag}Rho", pl_["rho_mean"], "{:.2f}"); put(f"Placebo{tag}RhoHi", pl_["rho_p95"], "{:.2f}")
    pr = pd.read_csv(P("results/olb_pairs.csv")) if os.path.getsize(P("results/olb_pairs.csv")) > 5 else pd.DataFrame()
    if len(pr):
        put("OLBSwapNoiseMed", 100 * pr.boot_flip_rate.median(), "{:.0f}"); put("OLBSwapGapMax", pr.gap_orig_pts.abs().max(), "{:.2f}")
    pass

# --- local models
if os.path.exists(P("results/consequences_scores.csv")):
    S = pd.read_csv(P("results/consequences_scores.csv"))
    en = S[(S.set == "en_t1") & (S.universe == "redux")]
    put("NLocalModels", en.model.nunique())
    put("LocMinDClean", 100 * en.d_clean.min(), "{:.2f}"); put("LocMaxDClean", 100 * en.d_clean.max(), "{:.2f}")
    put("LocMinDRel", 100 * en.d_relabel.min(), "{:.2f}"); put("LocMaxDRel", 100 * en.d_relabel.max(), "{:.2f}")
    put("LocSigModels", int((en.p_holm < 0.05).sum()))
    ms = set(en.model)
    inst = [x for x in ["0.5", "1.5", "3", "7"] if f"Qwen2.5-{x}B-Instruct" in ms]; base = [x for x in ["0.5", "1.5"] if f"Qwen2.5-{x}B" in ms]
    put("LocModelList", "Qwen2.5 \\{" + ", ".join(inst) + "\\}B-Instruct and \\{" + ", ".join(base) + "\\}B base \\citep{qwen2025qwen25} and SmolLM2-1.7B-Instruct \\citep{allal2025smollm2}")
    put("LocMaxSize", "7" if "Qwen2.5-7B-Instruct" in ms else "3")
    put("LocSevenStatus", "")  # round 3: unrun models are listed as not run in Limitations, not as pending markers
    # round 4: hardware (MPS bs16 vs CUDA bs16) and batch-size (CUDA bs16 vs bs4) determinism, Qwen2.5-0.5B-Instruct, English t1
    fc, fd = P("results/preds_cuda/Qwen2.5-0.5B-Instruct/en_t1.parquet"), P("results/preds_determinism/Qwen2.5-0.5B-Instruct/en_t1.parquet")
    if os.path.exists(fc) and os.path.exists(fd):
        a_ = pd.read_parquet(P("results/preds/Qwen2.5-0.5B-Instruct/en_t1.parquet")).set_index("uid").pred
        c_ = pd.read_parquet(fc).set_index("uid").pred.reindex(a_.index); d2 = pd.read_parquet(fd).set_index("uid").pred.reindex(a_.index)
        put("DetFlipHw", int((a_ != c_).sum())); put("DetFlipPct", 100 * (a_ != c_).mean(), "{:.0f}"); put("DetFlip", int((c_ != d2).sum())); put("DetN", "{:,}".format(len(a_)))
        # does the flip noise move the quantities we report? Clean - Orig and accuracy under the three runs
        er2 = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid"); kk = pd.read_parquet(P("data/items/key_en.parquet")).set_index("uid").answer_idx.reindex(a_.index)
        fx2 = kk.copy(); dr2 = pd.Series(False, index=a_.index)
        for u_, r_ in er2.iterrows():
            if u_ in fx2.index:
                if r_.fix_action == "relabel": fx2[u_] = int(r_.fixed_answer)
                else: dr2[u_] = True
        dcl = [100 * ((p_ == fx2)[~dr2].mean() - (p_ == kk).mean()) for p_ in (a_, c_, d2)]
        acc3 = [100 * (p_ == kk).mean() for p_ in (a_, c_, d2)]
        put("DetDCleanMin", min(dcl), "{:.2f}"); put("DetDCleanMax", max(dcl), "{:.2f}"); put("DetAccRange", max(acc3) - min(acc3), "{:.2f}")
    ml_ = S[(S.universe == "redux") & S.set.str.startswith("mmmlu")]
    if len(ml_): put("LocMLRelMin", 100 * ml_.d_relabel.min(), "{:.2f}"); put("LocMLRelMax", 100 * ml_.d_relabel.max(), "{:.2f}"); put("LocMLN", ml_.model.nunique())
    gh = 0.0  # GPU-hours of this revision's CUDA runs (eval_mcq metadata)
    for jf in glob.glob(P("results/preds*/*/*.json")):
        mj = json.load(open(jf))
        if mj.get("device") == "cuda": gh += mj["seconds"] / 3600
    gh += json.load(open(P("results/runtime_summary.json")))["prox_embedding_seconds"] / 3600
    put("GpuHours", gh, "{:.1f}")
    if "d_relabel_cl_lo" in en:
        put("LocRelClZero", int((en.d_relabel_cl_lo <= 0).sum())); put("LocCleanClPos", int((en.d_clean_cl_lo > 0).sum()))
        put("LocSigLP", int((en.p_letter_prior_holm < 0.05).sum()))

# --- GSM8K case study
if os.path.exists(P("results/gsm8k_summary.json")):
    gs = json.load(open(P("results/gsm8k_summary.json")))
    put("GsmRejected", gs["n_rejected"]); put("GsmRevised", gs["n_revised"]); put("GsmCopies", gs["n_copies"]); put("GsmConfigs", gs["n_configs"])
    put("GsmPairs", "{:,}".format(gs["pairs_present"])); put("GsmPctLive", gs["pct_live"], "{:.1f}"); put("GsmEllaPresent", gs["ellamind_present"])
    GI = pd.read_csv(P("results/gsm8k_items.csv")); mg = GI[(GI["copy"] == "juletxara/mgsm") & (GI.config == "en")]
    put("MgsmErrata", int((mg.status != "removed").sum()))
    put("GsmRelPairs", gs["rel_pairs_nonpl"]); put("GsmRelLive", gs["rel_live_nonpl"]); put("GsmDropPairs", "{:,}".format(gs["drop_pairs_nonpl"]))
    put("GsmEllaFwd", gs["ella_rel_fwd"])
if os.path.exists(P("results/mgsm_rev2_summary.json")):
    mr = json.load(open(P("results/mgsm_rev2_summary.json")))
    put("RevItems", mr["n_items_changed"]); put("RevLangs", mr["n_langs"]); put("RevSE", mr["simpleevals_rev"]); put("RevEn", mr["per_lang"].get("en", 0))
# --- copy dates vs correction release
if os.path.exists(P("results/copy_dates_summary.json")):
    cd = json.load(open(P("results/copy_dates_summary.json")))
    put("NHubCopies", cd["n_hub_copies"]); put("NAfterReduxTwo", cd["n_created_after_redux2"]); put("NModAfterReduxTwo", cd["n_modified_after_redux2"])
    put("LiveAfterReduxTwo", 100 * cd["live_share_created_after"], "{:.1f}")
# --- error-type / subject analysis
if os.path.exists(P("results/analysis_errtype.csv")):
    A = pd.read_csv(P("results/analysis_errtype.csv")).set_index(["etype", "tier"])
    put("AnaWGStrongKey", 100 * A.p_key[("wrong_groundtruth", "strong")], "{:.0f}"); put("AnaWGStrongFix", 100 * A.p_fixed[("wrong_groundtruth", "strong")], "{:.0f}")
    put("AnaWGWeakKey", 100 * A.p_key[("wrong_groundtruth", "weak")], "{:.0f}"); put("AnaWGWeakFix", 100 * A.p_fixed[("wrong_groundtruth", "weak")], "{:.0f}")
    put("AnaOkWeak", 100 * A.p_key[("ok", "weak")], "{:.0f}"); put("AnaOkStrong", 100 * A.p_key[("ok", "strong")], "{:.0f}")
    put("AnaMCStrong", 100 * A.p_key[("multiple_correct_answers", "strong")], "{:.0f}")
if os.path.exists(P("results/analysis_subject.csv")):
    B = pd.read_csv(P("results/analysis_subject.csv")).set_index("subject")
    put("AnaVirFlagged", int(B.n_errata["virology"]))
    put("AnaVirology", B.mean_gain_pts["virology"], "{:.1f}"); put("AnaBusEth", B.mean_gain_pts["business_ethics"], "{:.1f}")
    put("AnaColChem", B.mean_gain_pts["college_chemistry"], "{:.1f}")
# --- local robustness
if os.path.exists(P("results/consequences_scores.csv")):
    C = S[S.universe == "redux"]
    t2 = C[C.set == "en_t2"]; ml = C[C.set.str.startswith("mmmlu")]
    if len(t2): put("LocTwoMin", 100 * t2.d_clean.min(), "{:.2f}"); put("LocTwoMax", 100 * t2.d_clean.max(), "{:.2f}")
    if len(ml): put("LocMLMin", 100 * ml.d_clean.min(), "{:.2f}"); put("LocMLMax", 100 * ml.d_clean.max(), "{:.2f}")
# --- translation repair probe: key-pick gap (ok minus no-key flags), same models, English vs MMMLU zh/fr
ML = ["Qwen2.5-0.5B-Instruct", "Qwen2.5-1.5B-Instruct", "SmolLM2-1.7B-Instruct", "Qwen2.5-3B-Instruct", "Qwen2.5-7B-Instruct"]  # round 4: all five run on MMMLU zh/fr
er_ = pd.read_parquet(P("data/errata/errata.parquet")); rx_ = pd.read_parquet(P("data/errata/redux2_all.parquet"))
nokey = set(er_[er_.fix_action == "drop"].uid); okset = set(rx_[rx_.error_type == "ok"].uid)
def gap(model, tag):
    f = P(f"results/preds/{model}/{tag}.parquet"); kf = P(f"data/items/key_{tag.rsplit('_', 1)[0]}.parquet")
    if not (os.path.exists(f) and os.path.exists(kf)): return None
    pr = pd.read_parquet(f).set_index("uid").pred; k = pd.read_parquet(kf).set_index("uid").answer_idx
    c = (pr == k.reindex(pr.index))
    return 100 * (c[c.index.isin(okset)].mean() - c[c.index.isin(nokey)].mean())
ge = [gap(m, "en_t1") for m in ML]; gm = [gap(m, t) for m in ML for t in ["mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"]]
if all(v is not None for v in ge + gm):
    put("TrGapEn", float(np.mean(ge)), "{:.1f}"); put("TrGapML", float(np.mean(gm)), "{:.1f}")
    # pre-specified (2026-11-18, before the MMMLU runs existed): repair would SHRINK the gap in translation;
    # equivalence margin +-5 points on (gap_ML - gap_EN); 95% CI by bootstrap over items (ok and no-key items resampled,
    # the same items in every language and model, so the comparison stays paired)
    def corr(model, tag):
        pr = pd.read_parquet(P(f"results/preds/{model}/{tag}.parquet")).set_index("uid").pred
        k = pd.read_parquet(P(f"data/items/key_{tag.rsplit('_', 1)[0]}.parquet")).set_index("uid").answer_idx
        return (pr == k.reindex(pr.index)).astype(float)
    tags_ml = ["mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"]
    CE = pd.concat({m: corr(m, "en_t1") for m in ML}, axis=1)
    CM = pd.concat({(m, t): corr(m, t) for m in ML for t in tags_ml}, axis=1)
    common = CE.dropna().index.intersection(CM.dropna().index)
    okI = np.array([u for u in common if u in okset]); nkI = np.array([u for u in common if u in nokey])
    CEo, CEn, CMo, CMn = CE.loc[okI].values, CE.loc[nkI].values, CM.loc[okI].values, CM.loc[nkI].values
    dd = lambda io, ik: 100 * ((CMo[io].mean() - CMn[ik].mean()) - (CEo[io].mean() - CEn[ik].mean()))
    rb = np.random.RandomState(0); B_ = [dd(rb.randint(0, len(okI), len(okI)), rb.randint(0, len(nkI), len(nkI))) for _ in range(2000)]
    d0 = dd(np.arange(len(okI)), np.arange(len(nkI)))
    lo_, hi_ = np.percentile(B_, [2.5, 97.5])
    put("TrGapDiff", d0, "{:.1f}"); put("TrGapDiffLo", lo_, "{:.1f}"); put("TrGapDiffHi", hi_, "{:.1f}")
    put("TrEquiv", "inside" if (lo_ > -5 and hi_ < 5) else "not inside")
    # post hoc (round 4): translated copies are harder, which compresses every accuracy gap. Rescale each translated gap by
    # (ok accuracy - 0.25) / (English ok accuracy - 0.25) of the same model before comparing (same bootstrap draws).
    def dd_adj(io, ik):
        ge_ = CEo[io].mean(0) - CEn[ik].mean(0); gm_ = CMo[io].mean(0) - CMn[ik].mean(0)
        sc = (CMo[io].mean(0) - 0.25) / (np.repeat(CEo[io].mean(0), len(tags_ml)) - 0.25)
        return 100 * (np.mean(gm_ / sc) - np.mean(ge_))
    rb2 = np.random.RandomState(0); B2 = [dd_adj(rb2.randint(0, len(okI), len(okI)), rb2.randint(0, len(nkI), len(nkI))) for _ in range(2000)]
    put("TrGapAdj", dd_adj(np.arange(len(okI)), np.arange(len(nkI))), "{:.1f}")
    put("TrGapAdjLo", np.percentile(B2, 2.5), "{:.1f}"); put("TrGapAdjHi", np.percentile(B2, 97.5), "{:.1f}")
    # round 5 (R1-W2, R3-W7): the PRE-SPECIFIED result is primary. Per (model, language) cells; subject-cluster bootstrap;
    # the post-hoc rescaling without the near-chance model (SmolLM2-1.7B: MMMLU ok accuracy close to 25%).
    cells = [100 * ((CMo[:, j].mean() - CMn[:, j].mean()) - (CEo[:, j // len(tags_ml)].mean() - CEn[:, j // len(tags_ml)].mean())) for j in range(CMo.shape[1])]
    put("TrCellN", len(cells)); put("TrCellShrink", int(sum(c < 0 for c in cells))); put("TrCellMin", min(cells), "{:.1f}"); put("TrCellMax", max(cells), "{:.1f}")
    subjO = np.array([u.split("/")[0] for u in okI]); subjN = np.array([u.split("/")[0] for u in nkI]); SU = np.unique(np.concatenate([subjO, subjN]))
    io_by = {s_: np.where(subjO == s_)[0] for s_ in SU}; ik_by = {s_: np.where(subjN == s_)[0] for s_ in SU}; rb3 = np.random.RandomState(1); B3 = []
    for _ in range(2000):
        ss = rb3.choice(SU, len(SU), replace=True); io = np.concatenate([io_by[x] for x in ss]); ik = np.concatenate([ik_by[x] for x in ss])
        if len(io) and len(ik): B3.append(dd(io, ik))
    put("TrGapDiffClLo", np.percentile(B3, 2.5), "{:.1f}"); put("TrGapDiffClHi", np.percentile(B3, 97.5), "{:.1f}")
    keepm = [i for i, m in enumerate(ML) if not m.startswith("SmolLM2")]
    def dd_adj2(io, ik):
        ge_ = CEo[io].mean(0) - CEn[ik].mean(0); gm_ = CMo[io].mean(0) - CMn[ik].mean(0)
        sc = (CMo[io].mean(0) - 0.25) / (np.repeat(CEo[io].mean(0), len(tags_ml)) - 0.25)
        jj = [j for j in range(len(gm_)) if j // len(tags_ml) in keepm]
        return 100 * (np.mean((gm_ / sc)[jj]) - np.mean(ge_[keepm]))
    rb4 = np.random.RandomState(0); B4 = [dd_adj2(rb4.randint(0, len(okI), len(okI)), rb4.randint(0, len(nkI), len(nkI))) for _ in range(2000)]
    # hardware confound (R1): the same model's English ok-minus-no-key gap on the two GPU types
    _hw = []
    for _m in sorted(os.listdir(P("results/preds_cuda"))):
        _f = P(f"results/preds_cuda/{_m}/en_t1.parquet")
        if os.path.exists(_f) and os.path.exists(P(f"results/preds/{_m}/en_t1.parquet")):
            _k = pd.read_parquet(P("data/items/key_en.parquet")).set_index("uid").answer_idx
            _g = lambda pf: (lambda c: 100 * (c[c.index.isin(okset)].mean() - c[c.index.isin(nokey)].mean()))(pd.read_parquet(pf).set_index("uid").pred.pipe(lambda pr: pr == _k.reindex(pr.index)))
            _hw.append(abs(_g(_f) - _g(P(f"results/preds/{_m}/en_t1.parquet"))))
    if _hw: put("TrHwDelta", max(_hw), "{:.1f}")
    put("TrGapAdjNoSmol", dd_adj2(np.arange(len(okI)), np.arange(len(nkI))), "{:.1f}")
    put("TrGapAdjNoSmolLo", np.percentile(B4, 2.5), "{:.1f}"); put("TrGapAdjNoSmolHi", np.percentile(B4, 97.5), "{:.1f}")
# --- lineage
if os.path.exists(P("results/table_lineage.csv")):
    Lt = pd.read_csv(P("results/table_lineage.csv")).set_index("key")
    put("LinFullF", 100 * Lt.F1["full"], "{:.1f}"); put("LinNNF", 100 * Lt.F1["embed-nn"], "{:.1f}")
    put("LinFullFL", 100 * Lt.FL["full"], "{:.1f}"); put("LinFullMiss", 100 * (1 - Lt.R["full"]), "{:.0f}"); put("LinNNFL", 100 * Lt.FL["embed-nn"], "{:.1f}")
    D = pd.read_csv(P("results/lineage_eval.csv")); sh = D[D.shuffle == True].groupby("method").ans_map_acc.mean()
    if "full" in sh: put("LinShufFull", 100 * sh["full"], "{:.1f}")
    if "-optalign" in sh: put("LinShufNoOpt", 100 * sh["-optalign"], "{:.1f}")
    # ProX transfer-row macros: see the round-4 block (\\ProXFull*)
    ab = D[(D["copy"] == "global") & (D.config == "sw") & (D.seed == 0) & (D.shuffle == False)].set_index("method")
    for k, tag in [("full", "Ref"), ("-optalign", "NoOpt"), ("-anchor", "NoAnchor"), ("-block", "NoBlock"), ("-1to1", "NoOne")]:
        if k in ab.index:
            put(f"Abl{tag}F", 100 * ab.F1[k], "{:.1f}"); put(f"Abl{tag}FL", 100 * ab.false_link_rate_on_deleted[k], "{:.1f}")
    e5 = D[(D.method == "full(e5)") & (D.shuffle == False)]
    if len(e5): put("LinEFiveF", 100 * e5.F1.mean(), "{:.1f}"); put("LinEFiveFL", 100 * e5.false_link_rate_on_deleted.mean(), "{:.1f}")
    ful = D[(D.method == "full") & (D.shuffle == False) & (D["copy"] != "prox")]
    put("LintEmbedMin", ful.secs.median() / 60, "{:.0f}")

# --- lineage sweeps (code/lineage_sweep.py --analyze)
if os.path.exists(P("results/lineage_sweep_summary.json")):
    sw = json.load(open(P("results/lineage_sweep_summary.json")))
    op = pd.DataFrame(sw.get("operating_points", []))
    for v, tag in [("full", "Full"), ("-anchor", "NoAnchor"), ("-1to1", "NoOne"), ("embed-nn", "NN")]:
        g = op[op.variant == v] if len(op) else op
        if len(g): put(f"Sw{tag}R", 100 * g.R_at_fl5.fillna(0).mean(), "{:.1f}")
    if len(op):
        fr = op[op.variant == "full"].FL_frozen; put("FLFrozenMin", 100 * fr.min(), "{:.1f}"); put("FLFrozenMax", 100 * fr.max(), "{:.1f}")
    if os.path.exists(P("results/lineage_deletion.csv")):
        Dl = pd.read_csv(P("results/lineage_deletion.csv")); f_ = Dl[Dl.variant == "full"]
        mx = f_[(f_["copy"] == "Eurolingua__mmlux") & (f_.regime == "random20")]
        if len(mx): put("SwMmluxF", 100 * mx.F1.mean(), "{:.1f}")
        for reg_, tag in [("random50", "Fifty"), ("random90", "Ninety"), ("subject20", "Subj")]:
            g = f_[f_.regime == reg_]
            if len(g):
                put(f"Del{tag}P", 100 * g.n_tp.sum() / max(1, g.n_pred.sum()), "{:.1f}"); put(f"Del{tag}FL", 100 * g.false_link.mean(), "{:.1f}")
    if os.path.exists(P("results/lineage_census_check.csv")):
        Cc = pd.read_csv(P("results/lineage_census_check.csv")); d_ = Cc[Cc.documented & Cc.linked_to.notna()]
        put("CenAgree", 100 * d_.agree.mean(), "{:.1f}"); put("CenN", "{:,}".format(len(d_)))
        dd_ = Cc[Cc.documented]; put("CenLinkPct", 100 * len(d_) / len(dd_), "{:.0f}")  # final consolidation (R3 #26): linkage rate
        put("CenLinkMin", 100 * dd_.assign(l=dd_.linked_to.notna()).groupby(["copy", "config"]).l.mean().min(), "{:.0f}")
        zk = d_[d_.config.isin(["zh", "ko"]) & (d_["copy"] == "CohereForAI__Global-MMLU")]
        dis = zk[~zk.agree]
        if len(dis): put("CenZhKoHswh", 100 * (dis.subject == "high_school_world_history").mean(), "{:.0f}"); put("CenZhKoDis", len(dis))
        ot = d_[~(d_.config.isin(["zh", "ko"]) & (d_["copy"] == "CohereForAI__Global-MMLU"))]
        if len(ot): put("CenAgreeOther", 100 * ot.agree.mean(), "{:.1f}")
if os.path.exists(P("results/table_lineage.csv")):
    Lt2 = pd.read_csv(P("results/table_lineage.csv")).set_index("key")
    put("LinFullFmin", 100 * Lt2.F1_cfg_min["full"], "{:.1f}"); put("LinFullFmax", 100 * Lt2.F1_cfg_max["full"], "{:.1f}")
for k in ["SwFullR", "SwNoAnchorR", "SwNoOneR", "SwNNR", "SwMmluxF", "DelFiftyP", "DelNinetyP", "DelSubjP", "DelNinetyFL", "DelSubjFL", "CenAgree", "CenN",
          "CenZhKoHswh", "CenZhKoDis", "CenAgreeOther", "LinFullFmin", "LinFullFmax", "EmbRelPairs", "EmbRelFwd", "EmbErrRm", "EmbOkRm", "EmbOkDiv"]:
    if k not in M: M[k] = "\\pending{" + k + "}"


# --- round 4: LLM adjudication (code/adjudicate.py), upheld-only consequences (code/upheld.py), lineage loss
#     (code/lineage_loss.py), errata-lint end to end on MMLU-Pro (code/lint_demo.py)
if os.path.exists(P("results/adjudication_summary.json")):
    AJ = json.load(open(P("results/adjudication_summary.json"))); W_ = pd.read_csv(P("results/adjudication.csv"))
    put("AdjKappa", AJ["kappa_haiku_codex_wrongkey"], "{:.2f}"); put("AdjAgree", 100 * AJ["agree_haiku_codex_wrongkey"], "{:.0f}")
    put("AdjDisagree", AJ["n_disagree_wrongkey"]); put("AdjSonnetCalls", AJ["n_sonnet_calls"]); put("AdjUpheld", AJ["n_upheld"])
    put("AdjUpheldLo", 100 * AJ["share_upheld_ci"][0], "{:.0f}"); put("AdjUpheldHi", 100 * AJ["share_upheld_ci"][1], "{:.0f}")
    put("AdjRejected", AJ["n_rejected"]); put("AdjNeither", AJ["n_neither"]); put("AdjUnres", AJ["n_unresolved"])
    put("AdjHaikuUp", AJ["haiku_counts"].get("corrected", 0)); put("AdjCodexUp", AJ["codex_counts"].get("corrected", 0))
    put("AdjCtlHaiku", 100 * AJ["control_haiku_published"], "{:.0f}"); put("AdjCtlCodex", 100 * AJ["control_codex_published"], "{:.0f}")
    put("AdjCtlFinal", 100 * AJ["control_final_published"], "{:.0f}"); put("AdjCtlAgree", 100 * AJ["agree_haiku_codex_control"], "{:.0f}")
    put("AdjVirRej", int(((W_.final != "corrected") & W_.uid.str.startswith("virology/")).sum()))
    put("AdjVirN", int(W_.uid.str.startswith("virology/").sum()))
    put("AdjIntlLaw", W_.set_index("uid").final.get("international_law/61", "n/a"))
    U_ = AJ["usage"]; cost = sum(v["cost_usd"] or 0 for v in U_.values())
    put("AdjCost", cost, "{:.2f}"); put("AdjCodexTok", "{:,}".format(U_["gpt-5.3-codex"]["input_tokens"] + U_["gpt-5.3-codex"]["output_tokens"]))
    put("AdjSonnetCost", U_["claude-sonnet-5-5"]["cost_usd"], "{:.2f}")
    pass
if os.path.exists(P("results/upheld_consequences.json")):
    UC = json.load(open(P("results/upheld_consequences.json"))); u_ = UC["upheld"]
    put("UpRelRedux", u_["redux"]["relabel_mean_pts"], "{:.2f}"); put("UpRelReduxMax", u_["redux"]["relabel_max_pts"], "{:.2f}")
    put("UpRelFull", u_["full"]["relabel_mean_pts"], "{:.2f}"); put("UpRelFullMax", u_["full"]["relabel_max_pts"], "{:.2f}")
    put("UpCleanRedux", u_["redux"]["clean_mean_pts"], "{:.2f}"); put("UpCleanReduxMax", u_["redux"]["clean_max_pts"], "{:.2f}")
    put("UpCleanFull", u_["full"]["clean_mean_pts"], "{:.2f}")
    put("UpRw", u_["full_relabel_reweighted"]["mean_pts"], "{:.2f}"); put("UpRwMax", u_["full_relabel_reweighted"]["max_pts"], "{:.2f}")
    put("UpRho", u_["redux"]["rho_relabel"], "{:.2f}"); put("UpRhoLo", u_["rho_relabel_ci_models"][0], "{:.2f}"); put("UpRhoHi", u_["rho_relabel_ci_models"][1], "{:.2f}")
    put("UpRhoClLo", u_["rho_relabel_ci_subjects"][0], "{:.2f}"); put("UpRhoClHi", u_["rho_relabel_ci_subjects"][1], "{:.2f}")
    put("UpRelSwRedux", u_["redux"]["relabel_swaps"]); put("UpRelSwFull", u_["full"]["relabel_swaps"])
    put("UpRelSwPl", u_["placebo_relabel_swaps_redux"]["mean"], "{:.1f}"); put("UpRelSwP", u_["placebo_relabel_swaps_redux"]["p"], "{:.2f}")
    put("UpRelSwPlHi", u_["placebo_relabel_swaps_redux"]["p95"], "{:.0f}")
    put("UpCleanSwPl", u_["placebo_matched_clean_swaps_redux"]["mean"], "{:.1f}"); put("UpCleanSwP", u_["placebo_matched_clean_swaps_redux"]["p"], "{:.2f}")
    put("UpCleanSwPlHi", u_["placebo_matched_clean_swaps_redux"]["p95"], "{:.0f}")
    put("UpCleanSwRedux", u_["redux"]["clean_swaps"]); put("UpCleanSwFull", u_["full"]["clean_swaps"]); put("UpTauMin", min(u_["redux"]["kendall_min"], u_["full"]["kendall_min"]), "{:.3f}")
    put("UpPicksFixed", "{:,}".format(u_["picks_fixed"])); put("UpPicksOrig", u_["picks_orig"])
    put("RejPicksFixed", UC["rejected_picks_fixed"]); put("RejPicksOrig", UC["rejected_picks_orig"])
    put("UpLocRelMin", UC["local_upheld_relabel_range"][0], "{:.2f}"); put("UpLocRelMax", UC["local_upheld_relabel_range"][1], "{:.2f}")
    put("UpLocCleanMin", UC["local_upheld_clean_range"][0], "{:.2f}"); put("UpLocCleanMax", UC["local_upheld_clean_range"][1], "{:.2f}")
    put("UpLocRelClZero", UC["local_upheld_relabel_ci_incl0"])
    put("EvUpheld", UC["evalscope_applied_upheld"]); put("EvRejected", UC["evalscope_applied_rejected"]); put("EvBad", UC["evalscope_applied_bad"])
    put("UpPairs", "{:,}".format(UC["upheld_pairs"])); put("UpPairsPub", UC["upheld_pairs_pub_pct"], "{:.1f}")
    put("UpFwdUpheld", sum(v == "corrected" for v in UC["forwarded_uids"].values())); put("UpFwdN", len(UC["forwarded_uids"]))
    pass; pass
if os.path.exists(P("results/lineage_loss.json")):
    LL = json.load(open(P("results/lineage_loss.json")))
    put("LossFid", 100 * LL["pooled_key_fidelity_documented"], "{:.1f}"); put("LossFidN", "{:,}".format(LL["n_pairs_fidelity"])); put("LossFidEdges", LL["n_edges_fidelity"])
    put("LossEdges", LL["n_edges"]); put("LossReduxEdges", LL["redux_edges"]); put("LossReduxCarry", LL["redux_edges_carrying"])
    put("LossKeyedAvail", LL["keyed_fix_available"]); put("LossKeyedCarried", LL["keyed_fix_carried"]); put("LossUpstream", LL["fixes_entering_keys_upstream"])
    put("LossDlShare", 100 * LL["dl_live_upheld_share"], "{:.0f}"); put("LossDlTotal", "{:,.0f}".format(LL["dl_total"] / 1000) + "k")
    put("LossDlRedux", "{:,.0f}".format(LL["dl_redux"] / 1000) + "k"); put("LossDlReduxCons", "{:.1f}".format(LL["dl_redux_consumers"] / 1000) + "k")
    put("OLBOneEntries", "{:,}".format(LL["olb1_entries"])); put("OLBTwoEntries", "{:,}".format(LL["olb2_entries"]))
    put("ProLiveUp", LL["pro_live_upheld"]); put("ProMaxUp", LL["pro_max_effect_pts"], "{:.2f}")
    E_ = pd.read_csv(P("results/lineage_edges.csv")); put("LossDlPro", "{:,.0f}".format(E_.set_index("child").downloads_30d["TIGER-Lab/MMLU-Pro"] / 1000) + "k")
if os.path.exists(P("results/lint_demo.json")):
    LD = json.load(open(P("results/lint_demo.json")))
    put("LintRelFound", LD["relabel_found"]); put("LintUpLive", LD["upheld_live_before"]); put("LintUpFwd", LD["upheld_forwarded_before"])
    put("LintPatched", LD["rows_changed"]); put("LintTextOK", LD["rows_changed_key_text_ok"]); put("LintUnpatch", LD["upheld_live_after"])
    put("LintAgree", 100 * LD["census_agreement_upheld"], "{:.0f}"); put("LintNoKeyLive", LD["nokey_live"])
    put("LintIdWrongZh", LD["id_join_global_mmlu"]["ZH-CN"]["records_patching_wrong_question"])
if os.path.exists(P("results/pro_link_check.json")):
    PL = json.load(open(P("results/pro_link_check.json")))
    put("ProLinkAgree", 100 * PL["all"]["agree_with_stem_match"], "{:.0f}"); put("ProLinkN", "{:,}".format(PL["all"]["n_with_stem_match"]))
    put("ProLinkLinks", "{:,}".format(PL["all"]["n_links"])); put("ProLinkSubj", 100 * PL["all"]["subject_consistent"], "{:.1f}"); put("ProLinkWkSubj", 100 * PL["wrongkey"]["subject_consistent"], "{:.0f}")
if os.path.exists(P("results/table_lineage_prox.csv")):
    PX = pd.read_csv(P("results/table_lineage_prox.csv")).set_index("method")
    if "full" in PX.index:
        put("ProXFullF", 100 * PX.F1["full"], "{:.1f}"); put("ProXFullFL", 100 * PX.false_link_rate_on_deleted["full"], "{:.1f}")
        put("ProXFullP", 100 * PX.P["full"], "{:.1f}"); put("ProXFullR", 100 * PX.R["full"], "{:.1f}")
    if "embed-nn" in PX.index: put("ProXNNF", 100 * PX.F1["embed-nn"], "{:.1f}")
# ===================== round 5
AJs = json.load(open(P("results/adjudication_summary.json"))); A5 = pd.read_csv(P("results/adjudication.csv"))
cons = int(((A5.haiku == "corrected") & (A5.codex == "corrected")).sum()); from scipy.stats import beta as _b
def _cp(k, n): return (0.0 if k == 0 else _b.ppf(0.025, k, n - k + 1), 1.0 if k == n else _b.ppf(0.975, k + 1, n - k))
put("AdjCons", cons); lo, hi = _cp(cons, 100); put("AdjConsLo", 100 * lo, "{:.0f}"); put("AdjConsHi", 100 * hi, "{:.0f}")
put("AdjTie", AJs["n_upheld"] - cons); put("AdjCtlKappa", AJs["kappa_haiku_codex_control"], "{:.2f}")
put("AdjSonnetUp", int(((A5.final == "corrected") & (A5.haiku != A5.codex)).sum())); put("AdjBothRej", int(((A5.haiku == "original") & (A5.codex == "original")).sum()))
CT = json.load(open(P("results/adjudication_controls_summary.json")))
put("HardN", CT["n_hard"]); put("HardStrongShare", 100 * CT["hard_strong_share_mean"], "{:.0f}")
put("HardHaikuPub", CT["hard_haiku_published"]); put("HardCodexPub", CT["hard_codex_published"])
put("HardHaikuDis", CT["hard_haiku_distractor"]); put("HardCodexDis", CT["hard_codex_distractor"])
put("HardBothDis", CT["hard_both_distractor"]); put("HardBothDisHi", 100 * CT["hard_both_distractor_ci"][1], "{:.1f}")
put("HardKappa", CT["hard_kappa"], "{:.2f}")
Hm, Xm = CT["claude-haiku-5-5"], CT["gpt-5.3-codex"]
for tag, d_ in [("H", Hm), ("X", Xm)]:
    put(f"Memo{tag}OrigPub", d_["wrongkey_orig_pub"]); put(f"Memo{tag}PermPub", d_["wrongkey_perm_pub"])
    put(f"Memo{tag}OrigCor", d_["wrongkey_orig_cor"]); put(f"Memo{tag}PermCor", d_["wrongkey_perm_cor"])
    put(f"Memo{tag}Same", d_["wrongkey_same_source_option"]); put(f"Memo{tag}HardSame", d_["hard_same_source_option"])
    put(f"Memo{tag}FreeCons", d_["free_perm_upheld68_cor"]); put(f"Memo{tag}FreeConsPub", d_["free_perm_upheld68_pub"])
    put(f"Memo{tag}FreeRejPub", d_["free_perm_rejected_pub"]); put(f"Memo{tag}HardPermPub", d_["hard_perm_pub"])
put("MemoRejN", Hm["free_perm_rejected_n"])
_ev = pd.read_csv(P("results/evalscope_items.csv")).set_index("uid"); _ap = set(_ev.index[_ev.applied.astype(bool)]); _A = A5.set_index("uid").final
put("EvNeither", int(sum(_A.get(u) == "neither" for u in _ap))); put("EvUnres", int(sum(_A.get(u) == "unresolved" for u in _ap)))
# API cost (all rounds; Codex at OpenAI's list price US$1.75 / 14 per 1M input/output tokens, from public price listings)
use4 = AJs["usage"]; use5 = CT["usage"]
cost_ant = use4["claude-haiku-5-5"]["cost_usd"] + use4["claude-sonnet-5-5"]["cost_usd"] + use5["claude-haiku-5-5"]["cost_usd"]
ctok_in = use4["gpt-5.3-codex"]["input_tokens"] + use5["gpt-5.3-codex"]["input_tokens"]; ctok_out = use4["gpt-5.3-codex"]["output_tokens"] + use5["gpt-5.3-codex"]["output_tokens"]
cost_cdx = 1.75 * ctok_in / 1e6 + 14.0 * ctok_out / 1e6
put("CostAnthropic", cost_ant, "{:.2f}"); put("CostCodex", cost_cdx, "{:.2f}"); put("CostTotal", cost_ant + cost_cdx, "{:.2f}")
put("CallsTotal", use4["claude-haiku-5-5"]["calls"] + use4["gpt-5.3-codex"]["calls"] + use4["claude-sonnet-5-5"]["calls"] + use5["claude-haiku-5-5"]["calls"] + use5["gpt-5.3-codex"]["calls"])
if not EXTERNAL_ARCHIVE:
    with open(P("results/api_cost.json"), "w", encoding="utf-8", newline="\n") as output:
        json.dump(dict(anthropic_usd=cost_ant, codex_usd_list_price=cost_cdx, codex_input_tokens=ctok_in,
                       codex_output_tokens=ctok_out, total_usd=cost_ant + cost_cdx,
                       note="Anthropic at claude-haiku-5-5 $0.10/$0.50 and claude-sonnet-5-5 $2/$10 per 1M tokens; "
                            "gpt-5.3-codex at $1.75/$14 per 1M (list price; output tokens include reasoning tokens)"),
                  output, indent=1)
UP5 = json.load(open(P("results/upheld_consequences.json")))
for nm, tag in [("consensus", "Cs"), ("upheld", "Up")]:
    o = UP5[nm]
    put(f"{tag}RelFullMin", o["full"]["relabel_mean_pts"], "{:.2f}"); put(f"{tag}RelFullMaxX", o["full"]["relabel_max_pts"], "{:.2f}")
    put(f"{tag}CleanFullMax", o["full"]["clean_max_pts"], "{:.2f}"); put(f"{tag}CleanFullMean", o["full"]["clean_mean_pts"], "{:.2f}")
    put(f"{tag}RwMaxX", o["full_relabel_reweighted"]["max_pts"], "{:.2f}"); put(f"{tag}RelReduxX", o["redux"]["relabel_mean_pts"], "{:.2f}")
    put(f"{tag}CleanRedux", o["redux"]["clean_mean_pts"], "{:.2f}"); put(f"{tag}RhoX", o["redux"]["rho_relabel"], "{:.2f}")
    put(f"{tag}RelReduxMax", o["redux"]["relabel_max_pts"], "{:.2f}")
    put(f"{tag}RelSw", o["redux"]["relabel_swaps"]); put(f"{tag}CleanSw", o["redux"]["clean_swaps"])
    put(f"{tag}RelSwPl", o["placebo_relabel_swaps_redux"]["mean"], "{:.1f}"); put(f"{tag}CleanSwPl", o["placebo_matched_clean_swaps_redux"]["mean"], "{:.1f}")
    put(f"{tag}PicksFix", "{:,}".format(o["picks_fixed"])); put(f"{tag}PicksOrig", "{:,}".format(o["picks_orig"]))
put("CsLocRelMin", UP5["local_consensus_relabel_range"][0], "{:.2f}"); put("CsLocRelMax", UP5["local_consensus_relabel_range"][1], "{:.2f}")
EQ = json.load(open(P("results/equivalence.json")))
put("EqMargin", "{:.0f}".format(EQ["margin_pts"])); put("EqSwMargin", EQ["margin_swaps"]); put("EqPairs", "{:,}".format(EQ["n_pairs"]))
for nm, tag in [("consensus", "Cs"), ("upheld", "Up")]:
    e_ = EQ[nm]
    put(f"{tag}EqRel", e_["relabel"]["n_equivalent"]); put(f"{tag}EqClean", e_["clean"]["n_equivalent"])
    put(f"{tag}EqRelHi", e_["relabel"]["ci90_upper_max"], "{:.2f}"); put(f"{tag}EqCleanHi", e_["clean"]["ci90_upper_max"], "{:.2f}")
    put(f"{tag}ExcRel", e_["swaps_relabel"]["excess"], "{:.1f}"); put(f"{tag}ExcRelHi", e_["swaps_relabel"]["excess_ci90"][1], "{:.1f}")
    put(f"{tag}ExcClean", e_["swaps_clean"]["excess"], "{:.1f}"); put(f"{tag}ExcCleanHi", e_["swaps_clean"]["excess_ci90"][1], "{:.1f}")
    put(f"{tag}ExcCleanLo", e_["swaps_clean"]["excess_ci90"][0], "{:.1f}")
LL5 = json.load(open(P("results/lineage_loss.json")))["exposure"]
put("ExpDlAll", "{:,.0f}k".format(LL5["dl_with_root_and_redux"] / 1000)); put("ExpShareAll", 100 * LL5["share_with_root_and_redux"], "{:.0f}")
put("ExpShareNoPro", 100 * LL5["share_with_root_and_redux_excl_pro"], "{:.0f}"); put("ExpPerItem", LL5["per_item_upheld_pct"], "{:.2f}")
put("ExpPerItemCs", LL5["per_item_consensus_pct"], "{:.2f}"); put("ExpDlRoot", "{:,.0f}k".format(LL5["dl_root"] / 1000))
DS5 = json.load(open(P("results/decisions_summary.json")))["round5"]
for k_, tag in [("uniform_all", "UAll"), ("uniform_built_on_correction", "UBuilt"), ("uniform_mmlu_derived", "UDer"), ("uniform_new_translations", "UTr"),
                ("editorial_new_translations", "ETr"), ("sens_drop_mbzuai", "SNoMb"), ("sens_add_global_lite", "SLite"), ("sens_key_only", "SKey")]:
    v_ = DS5[k_]; put(f"Dec{tag}K", v_["k"]); put(f"Dec{tag}N", v_["n"])
    if "ci" in v_: put(f"Dec{tag}Lo", 100 * v_["ci"][0], "{:.0f}"); put(f"Dec{tag}Hi", 100 * v_["ci"][1], "{:.0f}")
put("DecAnnotUse", DS5["uses_annotation_built_on_correction"]["k"])
# cross-benchmark census
XS = json.load(open(P("results/xfam_summary.json"))); S5 = XS["summary"]; T5 = pd.DataFrame(XS["table"]).set_index("family")
# round 6: applicability-aware census (xfam_analysis.py); primary rule = Redux wrong-key fixes only; eligible = inclusion rule met
put("XFam", S5["n_families"]); put("XNewFam", S5["n_new_families"]); put("XCopies", S5["n_copies"]); put("XTasks", S5["n_tasks"])
put("XCopiesElig", S5["n_copies_eligible"]); put("XCopiesMMLU", S5["n_copies_mmlu"]); put("XThresh", S5["threshold"])
SA, SE, SR = S5["all"], S5["error_fix"], S5["re_version"]
for tag, d_ in [("", SA), ("E", SE), ("R", SR)]:
    put(f"X{tag}OtherK", d_["other"][0]); put(f"X{tag}OtherN", d_["other"][1]); put(f"X{tag}OtherAttr", d_["other_attr"])
    put(f"X{tag}PostK", d_["post"][0]); put(f"X{tag}PostN", d_["post"][1]); put(f"X{tag}PostAttr", d_["post_attr"]); put(f"X{tag}Pre", d_["pre"])
    put(f"X{tag}BuiltK", d_["built"][0]); put(f"X{tag}BuiltN", d_["built"][1]); put(f"X{tag}BuiltAllK", d_["built_all_rule"][0])
    put(f"X{tag}DefK", d_["default_tasks"][0]); put(f"X{tag}DefN", d_["default_tasks"][1]); put(f"X{tag}DefVer", d_["default_versioned"])
    put(f"X{tag}CorrK", d_["corr_tasks"][0]); put(f"X{tag}CorrN", d_["corr_tasks"][1]); put(f"X{tag}CorrAllK", d_["corr_tasks_all_rule"][0])
    put(f"X{tag}Below", d_["n_below"]); put(f"X{tag}BelowCarry", len(d_["below_carrying"])); put(f"X{tag}Inapp", d_["n_inapplicable"])
EX = S5["exposure"]
put("XPostMMLU", int(T5.n_post["mmlu"])); put("XPostGsm", int(T5.n_post["gsm8k"])); put("XOtherMMLU", int(T5.n_other["mmlu"]))
put("XDlTotal", "{:.2f}M".format(EX["all"]["dl"] / 1e6)); put("XDlShare", 100 * EX["all"]["share_not_carrying"], "{:.1f}")
put("XDlShareExCorr", 100 * EX["excl_corrections"]["share_not_carrying"], "{:.1f}"); put("XDlTotalExCorr", "{:.2f}M".format(EX["excl_corrections"]["dl"] / 1e6))
put("XDlShareExOrig", 100 * EX["excl_originals"]["share_not_carrying"], "{:.0f}"); put("XDlShareExOrigPro", 100 * EX["excl_originals_and_mmlu_pro"]["share_not_carrying"], "{:.0f}")
put("XDlShareNoTrain", 100 * EX["no_train_split"]["share_not_carrying"], "{:.0f}"); put("XDlNoTrainRepos", EX["no_train_split"]["n_repos"])
put("XDlOrigShare", 100 * EX["original_share"], "{:.0f}"); put("XDlTopShare", 100 * EX["top_repo_share"], "{:.0f}")
put("XDlShareErr", 100 * EX["error_fix"]["share_not_carrying"], "{:.0f}"); put("XDlShareRev", 100 * EX["re_version"]["share_not_carrying"], "{:.0f}")
put("XDlShareMin", 100 * EX["per_family_min"], "{:.0f}"); put("XDlShareMax", 100 * EX["per_family_max"], "{:.0f}")
put("XDlShareRFive", 100 * EX["round5_definition"]["share"], "{:.1f}"); put("XDlRepos", EX["all"]["n_repos"])
CAND = pd.read_csv(P("results/xfam_candidates.csv"))
put("CandNotLinked", (CAND.decision == "not linked").sum())
put("CandFurtherPro", CAND.reason.str.startswith("copy of MMLU-Pro (").sum())
put("CandEarlier", CAND.reason.str.startswith("earlier release of the correction itself").sum())
put("CandN", len(CAND)); put("CandIncl", int((CAND.decision == "included").sum())); put("CandExcl", int((CAND.decision == "excluded").sum()))
put("CandAdded", int(CAND.added_round6.sum())); put("CandMMLUN", int((CAND.family == "mmlu").sum()))
put("XFamCorrTask", len(S5["families_with_correction_task"]))
I5 = pd.read_parquet(P("results/xfam_items.parquet")); C5 = pd.read_csv(P("results/xfam_copies.csv"))
put("XConfigs", int(len(C5[~C5.edge.str.startswith("harness task")])));
put("XTrCodeConfigs", int(len(C5[C5.family.isin(["humaneval", "mbpp"]) & C5.edge.isin(["translation", "translation (PL)"])])))
_fx = I5[["family", "uid", "fix_type"]].drop_duplicates().groupby(["family", "fix_type"]).size()
for (_f, _t), _n in _fx.items(): put("Fx" + {"gsm8k": "Gsm", "humaneval": "He", "mbpp": "Mb", "hellaswag": "Hs", "truthfulqa": "Tqa", "bbh": "Bbh"}[_f] + _t.capitalize(), "{:,}".format(int(_n)))
_hs = C5[(C5.family == "hellaswag") & (C5["copy"] == "PleIAs/GoldenSwag")].n_rows.iloc[0]; put("HsKept", "{:,}".format(int(_hs)))
put("HsTotal", "{:,}".format(int(C5[(C5.family == "hellaswag") & (C5["copy"] == "Rowan/hellaswag")].n_rows.iloc[0])))
put("TqaHfRows", int(C5[(C5.family == "truthfulqa") & (C5["copy"] == "truthfulqa/truthful_qa")].n_rows.iloc[0]))
put("XFixes", "{:,}".format(int(T5.n_fix.drop("mmlu").sum()))); put("XFixMbpp", int(T5.n_fix["mbpp"])); _mb = I5[(I5.family == "mbpp") & (I5["copy"] == "google-research-datasets/mbpp") & (I5.config.astype(str) == "full/test")]
put("XFixMbppScope", int((_mb.status != "out_of_scope").sum()))
LD = json.load(open(P("results/lint_demo_x.json"))); RV = json.load(open(P("results/errata_records_v3_summary.json")))
put("RecN", "{:,}".format(RV["n_records"])); put("RecDisputed", RV["n_disputed"]); put("RecWithdrawn", RV["n_withdrawn"]); put("RecSupersedes", RV["n_supersedes"])
put("LxGsmLinked", LD["gsm8k_de"]["linked"]); put("LxGsmRows", "{:,}".format(LD["gsm8k_de"]["rows_after"])); put("LxGsmEq", LD["gsm8k_de"]["relabels_equal_platinum"])
put("LxTqaLinked", LD["truthfulqa_hf"]["linked"]); put("LxTqaRows", LD["truthfulqa_hf"]["rows_after"]); put("LxTqaIn", LD["truthfulqa_hf"]["rows_in_2025_file"])
put("LxHeEq", LD["humaneval"]["tests_equal_humanevalplus"]); put("LxMbEq", LD["mbpp"]["tests_equal_mbppplus"]); put("LxMbN", LD["mbpp"]["n_plus_in_split"])
pass
put("LxMbRefused", 1 if "1 hash links refused" in LD["mbpp"]["stdout"][0] else 0); put("LxMbWrong", LD["mbpp"].get("tests_wrong_task", -1))
put("LxTqaNew", LD["truthfulqa_hf"]["rows_2025"]); put("LxTqaNotPatch", LD["truthfulqa_hf"]["new_questions_not_patchable"])
put("LxHsRows", LD["hellaswag"]["rows_after"]); put("LxHsEq", "{:,}".format(LD["hellaswag"]["rows_equal_goldenswag"])); put("LxBbhLeft", LD["bbh"]["rejected_left"])
OX = json.load(open(P("results/olb_xfam.json"))); og, ot = OX["gsm8k"], OX["truthfulqa"]
put("OxGsmN", og["n_models"]); put("OxGsmDmax", og["delta_max"], "{:.1f}"); put("OxGsmDmean", og["delta_mean"], "{:.1f}"); put("OxGsmDmin", og["delta_min"], "{:.1f}")
put("OxGsmSw", og["swaps"]); put("OxGsmPairs", "{:,}".format(og["pairs"])); put("OxGsmPl", og["placebo_swaps_mean"], "{:.1f}"); put("OxGsmAgree", 100 * og["extraction_agrees_with_archived"], "{:.0f}")
put("OxTqaN", ot["n_models"]); put("OxTqaDmin", ot["delta_min"], "{:.1f}"); put("OxTqaDmax", ot["delta_max"], "{:.1f}"); put("OxTqaSw", ot["swaps"]); put("OxTqaQ", ot["n_dropped_matched"])
# round 6: arithmetic ceilings, joint placebo bootstrap, primary-set figures, hard control in the strong regime
BD = json.load(open(P("results/bounds_r6.json")))
for nm, tag in [("consensus", "Cs"), ("upheld", "Up")]:
    b_ = BD[nm]
    put(f"{tag}CeilRel", b_["ceiling"]["relabel_pts"], "{:.2f}"); put(f"{tag}CeilClean", b_["ceiling"]["clean_pts_max"], "{:.1f}")
    put(f"{tag}CeilCleanMin", b_["ceiling"]["clean_pts_min"], "{:.1f}"); put(f"{tag}NDrop", b_["ceiling"]["n_drop"])
    for lab, L_ in [("relabel", "Rel"), ("clean", "Clean")]:
        w_ = b_["swaps"][lab]
        put(f"{tag}JExc{L_}", w_["excess_mean"], "{:.1f}"); put(f"{tag}JExc{L_}Lo", w_["excess_ci95"][0], "{:.0f}"); put(f"{tag}JExc{L_}Hi", w_["excess_ci95"][1], "{:.0f}")
        put(f"{tag}Pl{L_}P", w_["placebo_p"], "{:.2f}")
    put(f"{tag}Virology", b_["subject_clean_gain"]["virology"], "{:.1f}"); put(f"{tag}VirologyFlag", b_["subject_clean_gain"]["n_virology_flagged"])
put("CsJExcCleanHiPct", 100 * BD["consensus"]["swaps"]["clean"]["excess_ci95"][1] / 2346, "{:.1f}")
put("EvBothRej", BD["evalscope"]["both_reject"]); put("EvBothUp", BD["evalscope"]["both_uphold"])
put("LintCsFound", BD["mmlu_pro_lint"]["found"]); put("LintCsLive", BD["mmlu_pro_lint"]["live"]); put("LintCsPatched", BD["mmlu_pro_lint"]["patched"])
put("LintCsLiveAfter", BD["mmlu_pro_lint"]["live_after"]); put("LintNoKeyLiveAfter", BD["mmlu_pro_lint"]["nokey_live_after"])
HC = BD["hard_control_strong"]
put("HardStrongN", HC["n"]); put("HardStrongBoth", HC["both_distractor"]); put("HardStrongBothHi", 100 * HC["both_distractor_ci"][1], "{:.0f}")
put("HardStrongHaiku", HC["haiku_distractor"]); put("HardStrongCodex", HC["codex_distractor"]); put("HardStrongMedian", 100 * HC["strong_share_median"], "{:.0f}")
TP = json.load(open(P("results/translation_placebo.json")))
put("TpPl", TP["placebo_dd_mean"], "{:.1f}"); put("TpPlLo", TP["placebo_dd_ci95"][0], "{:.1f}"); put("TpPlHi", TP["placebo_dd_ci95"][1], "{:.1f}")
put("TpExc", TP["excess"], "{:.1f}"); put("TpExcLo", TP["excess_ci95"][0], "{:.1f}"); put("TpExcHi", TP["excess_ci95"][1], "{:.1f}")
put("TpRatio", TP["observed_ratio"], "{:.2f}"); put("TpPlRatio", TP["placebo_ratio_mean"], "{:.2f}"); put("TpPlRatioLo", TP["placebo_ratio_ci95"][0], "{:.2f}"); put("TpPlRatioHi", TP["placebo_ratio_ci95"][1], "{:.2f}")
put("TpCellNeg", TP["n_cells_excess_negative"]); put("TpCellMin", TP["cell_excess_min"], "{:.1f}"); put("TpCellMax", TP["cell_excess_max"], "{:.1f}")
put("TpShareLe", 100 * TP["share_placebo_le_observed"], "{:.0f}")
# final consolidation (answers the round-6 reviews): code/final_consolidation.py
FC = json.load(open(P("results/final_consolidation.json")))
_lt = [x for x in FC["removal_only_carriers"] if x["copy"] == "CohereForAI/Global-MMLU-Lite"][0]
put("LiteItems", int(_lt["n_items"])); put("LiteExpKept", _lt["expected_kept_if_untargeted"], "{:.1f}"); put("LiteKept", _lt["wrongkey_kept_any_config"])
put("LitePZero", _lt["poisson_p0"], "{:.3f}"); put("LiteCarried", _lt["carried_rel"], "{:.0f}"); put("LiteOkRm", 100 * _lt["rate_ok_removed"], "{:.1f}")
put("LiteMHDp", _lt["p_MH_difficulty_holm_joint"], "{:.2f}"); put("SaMinExp", FC["subset_aware"]["min_expected"])
put("SaOtherK", FC["subset_aware"]["other"][0]); put("SaPostK", FC["subset_aware"]["post"][0])
MA = FC["modified_after"]; put("ModPreAfter", MA["pre_release_modified_after"]); put("ModOppK", MA["created_or_modified_after"][0]); put("ModOppN", MA["created_or_modified_after"][1])
put("ModOppInfK", MA["created_or_modified_after_informative"][0])
TF = FC["training_format"]; put("TfN", TF["n"]); put("TfPostEvalN", TF["post_eval"][1]); put("TfPostEvalK", TF["post_eval"][0]); put("TfPostEvalInfK", TF["post_eval_informative"][0])
put("TfPostEvalGsm", TF["post_eval_gsm8k"])
put("RecNoHs", "{:,}".format(FC["records"]["without_goldenswag"])); put("RecHs", "{:,}".format(FC["records"]["goldenswag"])); put("RecHsPct", 100 * FC["records"]["share_goldenswag"], "{:.0f}")
put("MaintOther", FC["maintainers"]["other"]); put("MaintPost", FC["maintainers"]["post"])
put("XDefVerZero", FC["default_versioned"]["version_zero"])
put("XBuiltMMLUK", int(T5.n_built_carry["mmlu"])); put("XBuiltMMLUN", int(T5.n_built["mmlu"]))
put("XCorrMMLUK", int(T5.n_tasks_corr_carry["mmlu"])); put("XCorrMMLUN", int(T5.n_tasks_corr["mmlu"]))
put("CandKnown", int(CAND[CAND.reason.str.startswith("meets the rule (known derivative")].repo.nunique()))
put("TpCells", len(TP["cells"])); put("TpP", TP["share_placebo_le_observed"], "{:.2f}")
HP = json.load(open(_hp_path)); HC_ = HP["comparisons"]
put("HpOkN", "{:,}".format(HP["denominators"]["lm_eval_ok_only"]))
put("HpEvN", "{:,}".format(HP["denominators"]["evalscope_non_raising"]))
put("HpComN", "{:,}".format(HP["denominators"]["common_lighteval_evalscope_unchanged_options"]))
put("HpEvFbN", HP["item_breakdown"]["evalscope_multi_fallback_all4"])
put("HpLeLmMean", HC_["lighteval_vs_lm_eval_native"]["mean_signed_pts"], "{:.2f}")
put("HpLeLmMax", HC_["lighteval_vs_lm_eval_native"]["max_abs_pts"], "{:.2f}")
put("HpLeLmSw", HC_["lighteval_vs_lm_eval_native"]["n_swaps"])
put("HpLeEvMean", HC_["lighteval_vs_evalscope_5699"]["mean_signed_pts"], "{:.2f}")
put("HpLeEvMax", HC_["lighteval_vs_evalscope_5699"]["max_abs_pts"], "{:.2f}")
put("HpLeEvSw", HC_["lighteval_vs_evalscope_5699"]["n_swaps"])
put("HpEvLmMean", HC_["evalscope_5699_vs_lm_eval_native"]["mean_signed_pts"], "{:.2f}")
put("HpEvLmMax", HC_["evalscope_5699_vs_lm_eval_native"]["max_abs_pts"], "{:.2f}")
put("HpEvLmSw", HC_["evalscope_5699_vs_lm_eval_native"]["n_swaps"])
put("HpComMean", HC_["common_5677_lighteval_vs_evalscope"]["mean_signed_pts"], "{:.2f}")
put("HpComMax", HC_["common_5677_lighteval_vs_evalscope"]["max_abs_pts"], "{:.2f}")
put("HpComSw", HC_["common_5677_lighteval_vs_evalscope"]["n_swaps"])
put("HpMeanSpread", HP["three_harness_spread_pts"]["mean"], "{:.2f}")
put("HpMaxSpread", HP["three_harness_spread_pts"]["max"], "{:.2f}")
put("HpEvLoMean", HC_["lighteval_vs_evalscope_5699_lo"]["mean_signed_pts"], "{:.2f}")
put("HpEvHiMean", HC_["lighteval_vs_evalscope_5699_hi"]["mean_signed_pts"], "{:.2f}")
put("HpEvLoMax", HC_["lighteval_vs_evalscope_5699_lo"]["max_abs_pts"], "{:.2f}")
put("HpEvHiMax", HC_["lighteval_vs_evalscope_5699_hi"]["max_abs_pts"], "{:.2f}")
put("HpEvLmLoMax", HC_["evalscope_5699_hi_vs_lm_eval"]["max_abs_pts"], "{:.2f}")
put("HpEvLmHiMax", HC_["evalscope_5699_lo_vs_lm_eval"]["max_abs_pts"], "{:.2f}")
pass
# anything referenced in the text but not (yet) computed is rendered as a visible red pending marker
NEEDED = ["LinFullF", "LinNNF", "LinFullFL", "LinNNFL", "LinShufFull", "LinShufNoOpt", "LintEmbedMin", 
          "NOLBModels", "OLBSwaps", "OLBPairs", "OLBTau", "OLBMaxShift", "OLBMoved", "OLBMeanDelta", "OLBMinDelta",
          "OLBMaxDelta", "OLBSpearman", "OLBPicksFixed", "OLBPicksOrig", "OLBPreferFixed", "OLBReduxMeanDelta", "OLBReduxMaxDelta",
          "OLBSwapNoiseMed", "OLBSwapGapMax", "PlaceboSwaps", "PlaceboSwapsHi", "PlaceboP", "PlaceboReduxSwaps", "PlaceboReduxSwapsHi", "PlaceboReduxP", "PlaceboRho", "PlaceboRhoHi", "PlaceboReduxRho", "PlaceboReduxRhoHi", "OLBReduxSpearman", "OLBReduxSwaps", "OLBReduxPairs", "OLBReduxTau", "NLocalModels", "LocMinDClean", "LocMaxDClean", "LocMinDRel", "LocMaxDRel", "LocSigModels",
          "AnaWGStrongKey", "AnaWGStrongFix", "AnaWGWeakKey", "AnaWGWeakFix", "AnaOkWeak", "AnaOkStrong", "AnaMCStrong", "AnaVirology",
          "AnaBusEth", "AnaColChem", "AblRefF", "AblRefFL", "AblNoOptF", "AblNoAnchorF", "AblNoAnchorFL", "AblNoOneFL", "AblNoBlockFL"]
for k in NEEDED:
    if k not in M: M[k] = "\\pending{" + k + "}"
# R1-W1 census breakdown (final_consolidation.py, key census_breakdown); appended after all earlier macros
# The original private snapshot predates the follow-up audit.
CB = FC.get("census_breakdown")
if CB is None:
    with open(P("..", "analyses", "census-and-lite", "census_breakdown.json"), encoding="utf-8") as source:
        CB = json.load(source)
_g = CB["groups"]; _c = CB["combined_post_release"]; _e = CB["embedding_only"]
assert _e["copies"] == EMBED_COPIES, "EMBED_COPIES differs between make_numbers.py and final_consolidation.py"
put("XPostAnnotK", _g["annotation_only"][0]); put("XPostAnnotN", _g["annotation_only"][1])
put("XPostTfK", _g["training_format"][0]); put("XPostTfN", _g["training_format"][1])
put("XPostDlK", _g["downloadable_release"][0]); put("XPostDlN", _g["downloadable_release"][1])
put("XPostDlGsm", CB["downloadable_gsm8k"]); put("XPostDlTqa", CB["downloadable_by_family"]["truthfulqa"]); put("XPostDlSucc", CB["downloadable_successor"])
put("XPostMMLUGsm", CB["post_mmlu_gsm8k"])
put("XPostAllN", _c["n"]); put("XPostBuiltN", _c["built_n"]); put("XPostAllK", _c["carry"])
put("XSaOtherNonc", CB["subset_aware_noncarriers"]["other"]); put("XSaPostNonc", CB["subset_aware_noncarriers"]["post"])
put("XNoEmbOtherK", _e["other"][0]); put("XNoEmbOtherN", _e["other"][1]); put("XNoEmbPostK", _e["post"][0]); put("XNoEmbPostN", _e["post"][1])
put("XNoEmbOtherNonc", _e["other_noncarriers_subset_aware"]); put("XNoEmbPostNonc", _e["post_noncarriers_subset_aware"])
# R2-W1 Global-MMLU-Lite: expected survivors over all flags, Redux 1.0/2.0 overlap and released metadata (code/lite_overlap.py)
put("LiteExpKeptAll", _lt["pooled_expected_kept"], "{:.1f}")
_lo_path = P("results/lite_overlap.json")
if not os.path.exists(_lo_path):
    _lo_path = P("..", "analyses", "census-and-lite", "lite_overlap.json")
if not os.path.exists(_lo_path):
    raise FileNotFoundError("Missing results/lite_overlap.json; run `python code/lite_overlap.py` from artifact/ before `make_numbers.py`.")
LO = json.load(open(_lo_path)); _v = LO["verification"]; _md = LO["metadata"]
assert abs(_v["expected_kept_all373"] - _lt["pooled_expected_kept"]) < 1e-9
put("LiteAudN", "{:,}".format(sum(r["n"] for r in LO["overlap"]["rows"])))
_tags = ["Both", "OnlyOne", "OnlyTwo", "OkBoth", "SubjFlag", "SubjOk", "TwoFlag", "TwoOk", "Plat"]   # row order of lite_overlap.csv
for _t, _r in zip(_tags, LO["overlap"]["rows"]):
    put(f"LiteOv{_t}N", "{:,}".format(_r["n"])); put(f"LiteOv{_t}Kept", _r["retained"]); put(f"LiteOv{_t}Exp", _r["expected_retained"], "{:.1f}")
    put(f"LiteOv{_t}WkN", _r["wrongkey_n"]); put(f"LiteOv{_t}WkKept", _r["wrongkey_retained"])
put("LiteOkRetOne", 100 * LO["overlap"]["ok_retention_in_redux1_subjects"], "{:.1f}"); put("LiteOkRetTwo", 100 * LO["overlap"]["ok_retention_in_redux2_only_subjects"], "{:.1f}")
_fa = _md["flag_vs_annotated"]["table"]; _wp = _md["within_pool_flag_vs_in_lite"]["table"]
put("LitePoolFlagK", _fa[0][0]); put("LitePoolOkK", "{:,}".format(_fa[1][0])); put("LitePoolP", _md["flag_vs_annotated"]["p_two_sided"], "{:.2f}")
put("LitePoolKeptFlag", _wp[0][0]); put("LitePoolKeptOk", _wp[1][0]); put("LitePoolExp", _md["within_pool_expected_flagged_in_lite"], "{:.1f}")
put("LitePoolLiteP", "{<}0.001" if _md["within_pool_flag_vs_in_lite"]["p_two_sided"] < 0.001 else "{{=}}{:.3f}".format(_md["within_pool_flag_vs_in_lite"]["p_two_sided"]))
put("LiteSubjN", _md["lite_en_subjects"]); put("LiteSubjFlagOut", _md["flagged_in_subjects_absent_from_lite"])
put("LiteSubjMin", _md["min_lite_items_in_represented_subject"])
put("LiteSubjMax", _md["max_lite_items_in_represented_subject"])
put("LitePoolN", "{:,}".format(_md["global_mmlu_en_annotated"]))
put("XNoEmbOtherRm", len(_e["removed_other"])); put("XNoEmbPostRm", len(_e["removed_post"])); put("XSaIndet", len(FC["subset_aware"]["uninformative"]))
put("RemTestsN", _v["n_tests_joint_family"]); put("LiteCfgN", _v["configs"]); put("LiteOkN", "{:,}".format(_v["ok_kept"] + _v["ok_removed"]))
put("LiteROneSubj", LO["overlap"]["n_redux1_subjects"]); put("LiteRTwoSubj", LO["overlap"]["n_redux2_subjects"])
# Translated MMLU patch replay. Each count is per dataset configuration.
_paired_file = P("..", "analyses", "translated-patches", "results", "paired_results.json")
with open(_paired_file, encoding="utf-8") as paired_stream:
    paired_rows = json.load(paired_stream)
paired = {(r["dataset"], r["config"], r["policy"], r["fix"], str(r["threshold"])): r
          for r in paired_rows}
if len(paired) != len(paired_rows) or len(paired) != 48:
    raise ValueError("Expected one paired row per configuration, policy, action and threshold")
edit_fields = ("correct", "wrong_question_edit", "wrong_option_edit", "unresolved_edits", "skipped")
skip_fields = ("wrong_question_joins", "absent", "changed_key_skipped", "already_corrected", "unpatchable")

def patch_cells(row, method, fields):
    return [row[f"{method}_{field}"] for field in fields]

def patch_vector(counts):
    return "/".join(str(n) for n in counts)

for lang, mm_config in (("zh", "ZH-CN"), ("ko", "KO-KR")):
    for policy in ("primary", "full"):
        prefix = "Paired" + lang.capitalize() + policy.capitalize()
        for action in ("all", "relabel", "drop"):
            tag = prefix + action.capitalize()
            outcomes, diagnostics = [], []
            for threshold in ("0.62", "0.65"):
                g = paired["CohereForAI/Global-MMLU", lang, policy, action, threshold]
                m = paired["openai/MMMLU", mm_config, policy, action, threshold]
                for method in ("id_only", "lint"):
                    edits = patch_cells(g, method, edit_fields)
                    reasons = patch_cells(g, method, skip_fields)
                    if (edits != patch_cells(m, method, edit_fields)
                            or reasons != patch_cells(m, method, skip_fields)
                            or g["eligible"] != m["eligible"]):
                        raise ValueError(f"Split the two datasets in the manuscript table for {tag}")
                    if sum(edits) != g["eligible"] or sum(reasons[1:]) != edits[-1]:
                        raise ValueError(f"Unreconciled patch outcomes for {tag} at {threshold}")
                    if threshold == "0.65" and method == "id_only":
                        if edits != outcomes[0] or reasons != diagnostics[0]:
                            raise ValueError("ID-only counts must be independent of matcher threshold")
                        continue
                    outcomes.append(edits)
                    diagnostics.append(reasons)
            put(tag, " & ".join([str(g["eligible"])] + [patch_vector(v) for v in outcomes]))
            if action == "all":
                put(prefix + "Diagnostics", " & ".join(patch_vector(v) for v in diagnostics))
                if policy == "primary":
                    put(prefix + "IdQ", outcomes[0][1])
                    put(prefix + "IdCorrect", outcomes[0][0])
                    put(prefix + "LintCorrect", outcomes[1][0])
                    if lang == "zh":
                        put("PairedPrimaryN", g["eligible"])
put("PairedCliTau", min(str(r["threshold"]) for r in paired_rows))
put("PairedFrozenTau", max(str(r["threshold"]) for r in paired_rows))
with open(P("..", "analyses", "translated-patches", "results", "review_provenance.json"), encoding="utf-8") as source:
    patch_provenance = json.load(source)
put("PairedReviewed", patch_provenance["units"]["queue_entries"])
put("PairedLanguagePairs", patch_provenance["units"]["language_pairs"])
put("PairedSubjects", pd.read_parquet(P("data/items/canonical.parquet"), columns=["subject"])["subject"].nunique())
put("PairedGpuSeconds", patch_provenance["historical_new_vector_seconds"])
put("PairedCpuSeconds", round(patch_provenance["archived_linter_run"]["seconds_including_available_cache"]))


# Native constant-A tasks determine the effective grading policy.
runtime_dir = os.path.join(ROOT, "..", "analyses", "redux-runtime")
runtime = json.load(open(os.path.join(runtime_dir, "runtime-rescoring.json")))
scope = json.load(open(os.path.join(runtime_dir, "evalscope-summary.json")))
put("EvRelApplied", scope["inventory_relabels_applied"])
put("EvMulti", scope["multiple_targets"])
put("EvRewrite", scope["actual_changed_option_text"])
put("EvPubOnly", runtime["published_only_flagged"])
put("EvRaises", 0)
put("EvZero", 0)
put("HpEvN", "{:,}".format(scope["graded"]))
put("HpComN", "{:,}".format(runtime["common_n"]))
for prefix, key in [("HpLeLm", "old_lm"), ("HpLeEv", "old_es"),
                    ("HpEvLm", "es_lm"), ("HpCom", "old_common_es_common")]:
    put(prefix + "Mean", runtime[key]["mean_signed_pts"], "{:.2f}")
    put(prefix + "Max", runtime[key]["max_abs_pts"], "{:.2f}")
    put(prefix + "Sw", runtime[key]["n_swaps"])
put("HpMaxSpread", runtime["max_spread"], "{:.2f}")
for macro, key, index in [
    ("HpEvLoMean", "old_es_bounds", 0), ("HpEvHiMean", "old_es_bounds", 1),
    ("HpEvLoMax", "old_es_bounds", 2), ("HpEvHiMax", "old_es_bounds", 3),
    ("HpEvLmLoMax", "es_lm_bounds", 2), ("HpEvLmHiMax", "es_lm_bounds", 3)]:
    put(macro, runtime[key][index], "{:.2f}")

# R1-W3/R2-W4 evaluation-side check: Swiss AI GSM8K runs in the EEE datastore (code/eee_gsm8k_audit.py)
_ee_path = P("results/eee_gsm8k_summary.json")
if not os.path.exists(_ee_path):
    _ee_path = P("..", "deliverables", "khoi_r1w3", "eee_gsm8k_summary.json")
if not os.path.exists(_ee_path):
    raise FileNotFoundError("Missing results/eee_gsm8k_summary.json; run `python code/eee_gsm8k_audit.py --fetch` (or --extract) first.")
EE = json.load(open(_ee_path)); _mm = EE["mgsm_excluded"]
from datetime import datetime as _dt
_d = lambda s: _dt.fromisoformat(s.replace("Z", "+00:00")).strftime("%d %B %Y").lstrip("0")
assert EE["N"] == EE["X_original"] + EE["Y_platinum"] + EE["Z_unknown"] and EE["sample_log_check"] == "pass"
put("EeeLogs", "{:,}".format(EE["meta"]["objects_read"])); put("EeeModels", EE["models"]); put("EeeBoth", EE["model_pairing"]["both"])
put("EeeN", EE["N"]); put("EeeX", EE["X_original"]); put("EeeY", EE["Y_platinum"]); put("EeeZ", EE["Z_unknown"])
put("EeeDup", EE["merged_duplicates"]); put("EeeUnread", EE["unreadable_logs"]); put("EeeNoDate", EE["runs_missing_time"]); put("EeePre", EE["runs_before_platinum"])
put("EeeFirst", _d(EE["eval_time_range_utc"][0])); put("EeeLast", _d(EE["eval_time_range_utc"][1])); put("EeePlatDate", _d(EE["pinned"]["platinum_created"]))
put("EeeOrigItems", "{:,}".format(EE["expected_samples"]["original"])); put("EeePlatItems", "{:,}".format(EE["expected_samples"]["platinum"]))
assert EE["num_fewshot"]["original"] == ["8"] and EE["num_fewshot"]["platinum"] == ["0"], EE["num_fewshot"]
put("EeeOrigShots", EE["num_fewshot"]["original"][0]); put("EeePlatShots", EE["num_fewshot"]["platinum"][0])
put("EeeMgsmConfigs", _mm["configs"]); put("EeeMgsmItems", _mm["items_per_config"])

with open(P("..", "analyses", "virology.json"), encoding="utf-8") as source:
    virology = json.load(source)
put("VirSample", virology["n_items"])
put("VirRelabel", virology["n_relabel"])
put("VirDrop", virology["n_drop"])
put("VirKept", virology["n_retained"])
put("VirKeyGain", virology["mean_gain_points"]["relabel_minus_orig"], "{:.1f}")
put("VirDropGain", virology["mean_gain_points"]["clean_minus_relabel"], "{:.1f}")

# High-precision values in the worked example use unrounded rates throughout.
r_b = 1 - _lt["pooled_flagged_kept"] / _lt["pooled_flagged_n"]
r_o = _lt["rate_ok_removed"]
excess = max(0, (r_b - r_o) / (1 - r_o))
weight = min(1, excess / r_b)
assert np.isclose(100 * weight, _lt["carried_rel"])
for name, value in [("FlagRate", r_b), ("OtherRate", r_o), ("Excess", excess), ("Weight", weight)]:
    put("Lite" + name, value, "{:.6f}")
put("LiteKeyCredit", 100 * weight, "{:.2f}")
put("LiteAllCredit", 100 * weight * r_b, "{:.2f}")

primary = BD["consensus"]
put("MmluSize", BD["n_items"], "{:,}")
put("CsExtraDrops", primary["ceiling"]["n_drop"] - int(M["ErrNonRel"]))
put("CsCeilExact", primary["ceiling"]["clean_pts_max"], "{:.4f}")
for policy, tag in [("relabel", "Rel"), ("clean", "Clean")]:
    for end in ["min", "max"]:
        put("CsSigned" + tag + end.title(), primary["observed"][policy + "_" + end], "{:.5f}")

# The joint-only filter changes relabels, leaving no-key records untouched.
demo = json.load(open(P("results/lint_demo.json"), encoding="utf-8"))
tiny = pd.read_csv(P("results/propagation_summary.csv")).set_index("copy").loc[["tinyBenchmarks/tinyMMLU"]]
put("TinyRows", int(tiny.copy_n.item()))
put("TinyLive", int(tiny.drop_present.item() + tiny.relabel_preserved.item()))
put("LintProRows", demo["pro_rows"], "{:,}")
put("LintPrimaryFound", demo["errata_found"] - demo["relabel_found"] + BD["mmlu_pro_lint"]["found"])
put("LintPrimaryTotal", primary["ceiling"]["n_relabel"] + int(M["ErrNonRel"]))

# Held-out audit counts one copy per language plus the non-identical Hindi pair.
audit = P("..", "analyses", "patch-precision", "results")
held = pd.read_csv(os.path.join(audit, "heldout_summary.csv"))
held = held[(held.policy == "primary") & (held.threshold == float(M["PairedFrozenTau"]))]
held = held[(held.dataset == "CohereForAI/Global-MMLU") | (held.config == "HI-IN")]
assert held.config.is_unique and set(held.config) == {"bn", "hi", "id", "it", "pt", "yo", "HI-IN"}
totals = held[["correct", "incorrect", "unresolved", "edits", "skipped"]].sum()
resolved = totals.correct + totals.incorrect
assert resolved + totals.unresolved == totals.edits
# Unedited items with no established need for a change have no ledger row.
unlisted = int(M["LintPrimaryTotal"]) - (held.edits + held.skipped)
assert (unlisted >= 0).all()
put("HeldUnlisted", unlisted.sum())
for name, count in totals.items():
    put("Held" + name.title(), int(count), "{:,}")
put("HeldResolved", int(resolved), "{:,}")
put("HeldPrecision", 100 * totals.correct / resolved, "{:.2f}")
put("HeldMin", 100 * totals.correct / totals.edits, "{:.2f}")
put("HeldMax", 100 * (totals.correct + totals.unresolved) / totals.edits, "{:.2f}")
put("HeldYoSkipped", held.loc[held.config == "yo", "skipped"].item())
ledger = pd.read_csv(os.path.join(audit, "heldout_ledger.csv"))
yo = ledger[(ledger.config == "yo") & (ledger.policy == "primary") &
            (ledger.threshold == float(M["PairedFrozenTau"])) & (ledger.verdict == "skipped")]
assert len(yo) == int(M["HeldYoSkipped"])
put("HeldYoAbsent", (yo.lint_status == "absent").sum())

demos = pd.read_csv(os.path.join(audit, "demo_summary.csv"))
demos = demos[demos.demo != "MMLU-Pro --upheld-after-tiebreak"]
assert len(demos) == int(M["XFam"]) and demos.demo.is_unique
put("DemoCorrect", demos.correct.sum(), "{:,}")
put("DemoEdits", demos.edits.sum(), "{:,}")
put("DemoSwag", demos.loc[demos.demo == "HellaSwag", "edits"].item(), "{:,}")

# Constant-A scores and signed differences for the relabelled subset.
lighteval = json.load(open(os.path.join(runtime_dir, "lighteval-summary.json"), encoding="utf-8"))
assert lighteval["docs"] == scope["graded"]
put("RuntimeLightHits", lighteval["constant_A_hits"], "{:,}")
put("RuntimeScopeHits", int(scope["correct"]), "{:,}")
put("RuntimeSubjects", lighteval["subjects"])
put("RuntimeMacroN", scope["direct_macro_graded"])
rel = rx_[rx_.fix_action == "relabel"]
assert len(rel) == scope["inventory_relabels_applied"]
put("RuntimePubA", (rel.answer == 0).sum())
put("RuntimeFixedA", (rel.fixed_answer == 0).sum())
put("ArrowApplied", BD["evalscope"]["applied"])
put("ArrowMissed", len(rel) - BD["evalscope"]["applied"])
scores = pd.read_csv(os.path.join(runtime_dir, "runtime-model-scores.csv"))
delta = 100 * (scores.es_100 - scores.old_100)
assert len(delta) == int(M["NOLBModels"]) and delta.notna().all()
put("RuntimeKeyMean", delta.mean(), "{:+.2f}")
put("RuntimeKeyMin", delta.min(), "{:+.0f}")
put("RuntimeKeyMax", delta.max(), "{:+.0f}")

# File-update history and alternate HumanEval release date.
history = P("..", "analyses", "copy-update-history")
groups = pd.read_csv(os.path.join(history, "group_summary.csv")).set_index("group")
for group, tag in [("post", "Post"), ("pre_mod", "Older"), ("total", "All")]:
    put("History" + tag + "N", int(groups.loc[group, "n"]))
    put("History" + tag + "Changed", groups.loc[group, "changed_of_all"].split("/")[0])
for kind, group in [("correction", "total"), ("creation", "post")]:
    for stat in ("median", "min", "max"):
        put("History" + kind.title() + stat.title(), int(groups.loc[group, f"days_from_{kind}_{stat}"]), "{:,}")
sensitivity = pd.read_csv(os.path.join(history, "humaneval_date_sensitivity.csv"))
for version in ("old", "new"):
    rows = sensitivity[sensitivity[version + "_group"].isin(["pre_mod", "post"])]
    put("He" + version.title() + "N", len(rows))
    put("He" + version.title() + "Changed", (rows[version + "_outcome"] == "changed").sum())
for suffix in ["N", "Changed"]:
    put("HistoryAlt" + suffix, int(M["HistoryAll" + suffix]) - int(M["HeOld" + suffix]) + int(M["HeNew" + suffix]))
audit_rows = pd.read_csv(os.path.join(history, "audit_67.csv"))
assert len(audit_rows) == int(M["HistoryAllN"])
put("HistoryUnknown", audit_rows.initial_upload_date.isna().sum())

_sec_dir = P("sections") if os.path.isdir(P("sections")) else os.path.join(ROOT, "..", "manuscript", "sections")
with open(os.path.join(_sec_dir, "numbers.tex"), "w", encoding="utf-8", newline="\n") as fo:
    fo.write("% AUTO-GENERATED by code/make_numbers.py -- do not edit by hand\n")
    for k, v in M.items():
        fo.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

print(json.dumps(M, indent=0))
