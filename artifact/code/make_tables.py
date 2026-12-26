"""Generate LaTeX tables from results/ (sections/tab_*.tex)."""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import display_names as DN
from pathlib import Path
RUNTIME = Path(ROOT).parent / "analyses/redux-runtime"
from evalscope_runtime import check_census, check_edge, load_scope
RUNTIME_SCOPE = load_scope()
class _D(dict):  # round 6: one naming rule for all tables (code/display_names.py)
    def get(self, k, d=None): return DN.names().get(k, d)
    def __contains__(self, k): return k in DN.names()
    def __getitem__(self, k): return DN.names()[k]
DISPLAY = _D()
EMBED_COPIES = {"FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "CIIRC-NLP/mmlu-cs",
                "MBZUAI/human_translated_arabic_mmlu", "sarvamai/mmlu-indic (hi)", "OVHaiLLM/MMLU_ru", "NYTK/hu-mmlu"}
esc = lambda s: str(DISPLAY.get(s, s)).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")

REPO = Path(ROOT).parent
CENSUS = REPO / "release/study/census_copies.csv"
sys.path.insert(0, str(REPO / "release/reproduce"))
from verify_outcomes import redux_states, verify_outcomes, summary
ARCHIVE = Path(os.environ.get("ERRATA_ARCHIVE", ROOT))


def corrected_items(*, resolved=True):
    """Use the same parent-specific population for the tables and figure."""
    sys.path.insert(0, str(REPO / "analyses/harmonised-removal"))
    from parent_aware import correct_lineage, resolved_opportunities
    # The author archive can reside outside this checkout. Never write to it.
    if not (ARCHIVE / "data/xfam/owner_types.json").is_file():
        raise FileNotFoundError("Missing owner map in ERRATA_ARCHIVE")
    DN.ROOT = str(ARCHIVE)
    DN.names()
    items = correct_lineage(ARCHIVE)
    return resolved_opportunities(items) if resolved else items


def tab_copies(it=None):
    it = corrected_items() if it is None else it.copy()
    rows = []
    for (c, k), d in it.groupby(["copy", "kind"]):
        e = d[d.error_type != "ok"]; o = d[d.error_type == "ok"]
        pres = e[e.status != "removed"]
        rows.append(dict(copy=c, kind=k, cfg=d.config.nunique(), method="Redux UID" if d.method.str.startswith("validated Redux").any() else ";".join(sorted({m.split(":")[0].split("+")[0] for m in d.method.dropna()})),
                         present=len(pres), live=int(pres.status.isin(["preserved", "changed"]).sum()), fwd=int((e.status == "forwarded").sum()),
                         e_rm=100 * (e.status == "removed").mean(), ok_rm=100 * (o.status == "absent-ok").mean(),
                         div=int((o.status == "divergent").sum())))
    T = pd.DataFrame(rows)
    kord = ["original", "mirror", "mirror-shuffled", "mirror-reordered", "harness", "subset", "derived", "derived-rewrite", "derived-translation",
            "translation", "redux-derivative"]
    T["o"] = T.kind.map(kord.index); T = T.sort_values(["o", "copy"])
    # 2026-11-20 polish: rows grouped by kind of copy (no Kind column), \footnotesize
    L = [r"\begin{table*}[!tp]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3.2pt}",
         r"\begin{tabular}{@{}lrlrrrrrr@{}}", r"\toprule",
         r" & & & \multicolumn{3}{c}{Errata pairs} & \multicolumn{2}{c}{\% removed} & \\", r"\cmidrule(lr){4-6}\cmidrule(lr){7-8}",
         r"Kind / copy & Cfg & Lineage & present & live & fwd & errata & ok & Div.\ ok \\", r"\midrule"]
    prev = None
    for r in T.itertuples():
        if r.kind != prev:
            L.append(r"\multicolumn{9}{@{}l}{\emph{" + esc(r.kind) + r"}} \\"); prev = r.kind
        lineage = esc(r.method)
        if r.copy in EMBED_COPIES:
            lineage += r"$^\dagger$"
        L.append(f"\\quad {esc(r.copy)} & {r.cfg} & {lineage} & {r.present:,} & {r.live:,} & {r.fwd} & {r.e_rm:.1f} & {r.ok_rm:.1f} & {r.div} \\\\")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Traced copies and configurations. $^\dagger$ marks copies linked by the embedding cascade without documented lineage. Present flags keep the old or another uncorrected key (live) or carry the proposed key (fwd). Removal rates use resolved flags and ok items with a confirmed parent. In $^\dagger$ rows, a flag missing from the present column is an unresolved link, not a removal or a retained key. Div.\ ok counts changed keys on unflagged items.}",
          r"\label{tab:allcopies}", r"\end{table*}"]
    open(_sec_path("tab_allcopies.tex"), "w").write("\n".join(L))
    # compact family table for the main text: wrong-key and no-key items reported separately (R1-W5)
    fam = {"original": "Original", "mirror": "Mirrors", "mirror-shuffled": "Mirrors", "mirror-reordered": "Mirrors",
           "harness": "Harness files", "subset": "Subsets", "derived": "Derived", "derived-rewrite": "Derived",
           "derived-translation": "Derived MT", "translation": "Translations", "redux-derivative": "Redux copies"}
    it["fam"] = it.kind.map(fam)
    it.loc[it["copy"].isin(EMBED_COPIES), "fam"] = "Undoc.$^\\dagger$"
    F = []
    def frow(f, d):
        e = d[d.error_type != "ok"]; o = d[d.error_type == "ok"]
        rel = e[(e.fix_action == "relabel") & (e.status != "removed")]; dr = e[(e.fix_action == "drop") & (e.status != "removed")]
        return dict(fam=f, copies=d["copy"].nunique(), cfg=d.groupby(["copy", "config"]).ngroups,
                    relp=len(rel), rell=100 * rel.status.isin(["preserved", "changed"]).mean() if len(rel) else float("nan"),
                    relf=int((rel.status == "forwarded").sum()), drp=len(dr), drk=100 * (dr.status == "preserved").mean() if len(dr) else float("nan"),
                    e_rm=100 * (e.status == "removed").mean(), ok_rm=100 * (o.status == "absent-ok").mean())
    for f, d in it.groupby("fam"): F.append(frow(f, d))
    F = pd.DataFrame(F); order = list(dict.fromkeys(list(fam.values()) + ["Undoc.$^\\dagger$"])); F["o"] = F.fam.map(order.index); F = F.sort_values("o")
    fmt = lambda x: "--" if pd.isna(x) else f"{x:.1f}"
    L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{1.7pt}", r"\begin{tabular}{@{}lrrrrrrr@{}}", r"\toprule",
         r" & & \multicolumn{3}{c}{Wrong-key items} & \multicolumn{2}{c}{No-key flags} & \% rm. \\", r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}",
         r"Kind & Cp. & pairs & \% live & fwd & pairs & \% kept & fl./ok \\", r"\midrule"]
    for r in F.itertuples():
        L.append(f"{r.fam} & {r.copies} & {r.relp:,} & {fmt(r.rell)} & {r.relf} & {r.drp:,} & {fmt(r.drk)} & {r.e_rm:.0f}/{r.ok_rm:.0f} \\\\")
    t = frow("All", it)
    L += [r"\midrule", f"All & {t['copies']} & {t['relp']:,} & {t['rell']:.1f} & {t['relf']} & {t['drp']:,} & {t['drk']:.1f} & {t['e_rm']:.0f}/{t['ok_rm']:.0f} \\\\",
          r"\bottomrule", r"\end{tabular}",
          r"\caption{Present flagged item--configuration pairs by kind of copy (Cp.). Removal rates use resolved items with a confirmed parent, including 370 flags for Redux derivatives. $^\dagger$Undocumented translations linked by the embedding cascade (Appendix~\ref{app:lineage}).}",
          r"\label{tab:copies}", r"\end{table}"]
    open(_sec_path("tab_families.tex"), "w").write("\n".join(L))

def tab_harness(items=None):
    EV = json.loads((ARCHIVE / "results/evalscope_redux.json").read_text("utf8"))
    EV.update(relabel_applied=RUNTIME_SCOPE["inventory_relabels_applied"], multiple_answers_accepted=RUNTIME_SCOPE["multiple_targets"], no_correct_answer_rewritten=RUNTIME_SCOPE["actual_changed_option_text"])
    H = pd.read_csv(ARCHIVE / "results/harness_audit.csv")
    it = corrected_items() if items is None else items
    H = H[H.tracked_copy.notna()].copy()
    from verify_tasks import verify_tasks
    spanish = verify_tasks(REPO / "release/study")["spanish_task"]
    spanish_copy = "amias-mx/mmlu-redux-2.0-spanish"

    def live(c):
        if c == spanish_copy:
            # The pinned multiple-choice task requests just this subject.
            source = it[(it["copy"] == c) & (it.subject == "abstract_algebra") & (it.error_type != "ok")]
            if (len(source) != spanish["source_flags"] or not source.status.eq("preserved").all()
                    or source.fix_action.eq("relabel").sum() != spanish["competing_items"]):
                raise ValueError("Spanish Redux task and source flags disagree")
            return f"{spanish['published_on_flags']}/{spanish['source_flags']}"
        if c == "edinburgh-dawg/mmlu-redux-2.0 (correct_answer field)":  # EvalScope native grading
            ev = json.loads((RUNTIME / "runtime-rescoring.json").read_text()); return f"{ev['published_only_flagged']}/370"
        if c.startswith("edinburgh-dawg"): return "370/370"  # the task scores Redux's own 5,700 items; the 3 Platinum rejects are absent
        d = it[(it["copy"] == c) & (it.error_type != "ok")]
        if not len(d): return "--"
        p = d[d.status != "removed"]; nc = d.config.nunique()
        return f"{int(p.status.isin(['preserved','changed']).sum()/nc):d}/{int(len(d)/nc)}" if nc else "--"
    H["live"] = H.tracked_copy.map(live)
    H.loc[H.tracked_copy.eq("edinburgh-dawg/mmlu-redux-2.0 (correct_answer field)"), "dataset"] = "AI-ModelScope/mmlu-redux-2.0"
    # 2026-11-20 polish: one block per harness instead of a repeated harness column; no \resizebox; live/total aligned on the slash
    L = [r"\begin{table}[!tp]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}lr@{/}l@{}}", r"\toprule",
         r"Harness and data source & \multicolumn{2}{c}{Live flags} \\", r"\midrule"]
    short = lambda s: s.replace("https://openaipublic.blob.core.windows.net/simple-evals/", "openaipublic/").replace("https://people.eecs.berkeley.edu/~hendrycks/", "berkeley/").replace("http://opencompass.oss-cn-shanghai.aliyuncs.com/datasets/data/", "oss/").replace("{language}", "<lang>")
    first = True
    for hname, g in H.sort_values(["harness", "dataset"]).groupby("harness", sort=True):
        if not first: L.append(r"\addlinespace[2pt]")
        first = False
        L.append(r"\multicolumn{3}{@{}l}{\emph{" + esc(hname) + r"}} \\")
        for r in g.itertuples():
            k, n = (str(r.live).split("/") + [""])[:2] if "/" in str(r.live) else (str(r.live), "")
            L.append(f"\\quad\\texttt{{{esc(short(r.dataset))}}}{'$^\\dagger$' if r.any_revision_pinned else ''} & {k} & {n} \\\\")
    L += [r"\bottomrule", r"\end{tabular}",
          (r"\caption{MMLU sources in the pinned task code. Counts show retained items with an unrevised key over applicable source flags. For multilingual sources we truncate the mean per configuration. $^\dagger$The task pins a Hub revision. Redux covers 370 of 373 flags. Lighteval keeps the original keys. EvalScope replaces %d keys, accepts multiple answers on %d items and rewrites %d options, leaving 219 unchanged. The Spanish task loads only abstract algebra. It credits the original key on all %d source flags in that subject, including %d proposed replacements. The full Spanish copy appears in Table~\ref{tab:allcopies}.}"
           % (EV["relabel_applied"], EV["multiple_answers_accepted"], EV["no_correct_answer_rewritten"],
              spanish["source_flags"], spanish["competing_items"])),
          r"\label{tab:harness}", r"\end{table}"]
    open(_sec_path("tab_harness.tex"), "w").write("\n".join(L))

def tab_removal(items=None):
    """All four removal analyses per copy, one Holm family over copies x analyses (round 3, R1-W2 / R3-W3)."""
    from removal_tests import compute
    R = compute(corrected_items() if items is None else items, ARCHIVE)
    def cell(o, p):
        if pd.isna(o): return "--"
        os_ = "$\\infty$" if np.isinf(o) else (f"{o:.0f}" if o >= 100 else f"{o:.2f}")
        ps = "<.001" if p < 0.001 else f"{p:.3f}".lstrip("0") if p < 1 else "1"
        return f"{os_} {{\\scriptsize({ps})}}"
    L = [r"\begin{table*}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3.2pt}", r"\begin{tabular}{@{}lrrllll@{}}", r"\toprule",
         r" & \multicolumn{2}{c}{\% removed} & \multicolumn{4}{c}{Odds ratio of removal, flagged vs.\ ok ($p_{\text{Holm}}$)} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-7}",
         r"Copy & flagged & ok & Fisher & Difficulty & Subject & subj.\,$\times$\,diff. \\", r"\midrule"]
    for r in R.sort_values("p_holm_joint").itertuples():
        L.append(f"{esc(r.copy)} & {100*r.rate_flagged:.1f} & {100*r.rate_ok:.1f} & {cell(r.OR, r.p_holm_joint)} & {cell(r.OR_MH_difficulty, r.p_MH_difficulty_holm_joint)} & "
                 f"{cell(r.OR_MH_subject, r.p_MH_subject_holm_joint)} & {cell(r.OR_MH_subjdiff, r.p_MH_subjdiff_holm_joint)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Removal among applicable flags and ok items by copy, pooled by per-item majority. Fisher and Mantel--Haenszel tests use published-key difficulty quintiles, subjects or both for stratification where indicated. Two-sided $p$ values are Holm-adjusted jointly across \RemTestsN{} tests. Dashes indicate no informative stratum. Copies with no omissions after pooling have no test.}",
          r"\label{tab:removal}", r"\end{table*}"]
    open(_sec_path("tab_removal.tex"), "w").write("\n".join(L))

def tab_lineage_extra():
    """Appendix: operating points over tau and deletion regimes (code/lineage_sweep.py)."""
    fp1, fp2 = P("results/lineage_sweep_summary.json"), P("results/lineage_deletion.csv")
    if not (os.path.exists(fp1) and os.path.exists(fp2)):
        open(_sec_path("tab_lineage_extra.tex"), "w").write(r"\begin{center}\pending{lineage sweeps (App.~C)}\end{center}"); return
    sw = json.load(open(fp1)); op = pd.DataFrame(sw["operating_points"]); D = pd.read_csv(fp2)
    nm = {"CohereForAI__Global-MMLU": "G-MMLU", "alexandrainst__m_mmlu": "Okapi", "Eurolingua__mmlux": "mmlux"}
    vn = {"full": "Ours", "-anchor": "$-$anchors", "-1to1": "$-$one-to-one", "embed-nn": "Embed-NN"}
    f = lambda x: "--" if x is None or pd.isna(x) else f"{100*x:.1f}"
    # 2026-11-20 polish: configurations and deletion regimes as row groups instead of a repeated first column; no \resizebox
    L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
         r"Config.\ / variant & F1@$\tau^*$ & F1$_{\max}$ & $\tau_{5}$ & R@$\le$5\% FL \\", r"\midrule"]
    prev = None
    for r in op.sort_values(["copy", "config", "variant"]).itertuples():
        t5 = "--" if r.tau_at_fl5 is None or pd.isna(r.tau_at_fl5) else f"{r.tau_at_fl5:.2f}"
        cfg = f"{nm.get(r.copy, r.copy)} {r.config}"
        if cfg != prev: L.append(r"\multicolumn{5}{@{}l}{\emph{" + cfg + r"}} \\"); prev = cfg
        L.append(f"\\quad {vn[r.variant]} & {f(r.F1_frozen)} & {f(r.F1_max)} & {t5} & {f(r.R_at_fl5)} \\\\")
        if r.variant == "embed-nn":
            L.append(r"\InputIfFileExists{sections/mexma_" + r.config + r".tex}{}{\quad MEXMA-NN & TBD & TBD & TBD & TBD \\}")
            L.append(r"\input{sections/harrier_" + r.config + r".tex}")
    L += [r"\midrule", r"Deletion / variant & P & R & F1 & False link \\", r"\midrule"]
    g = D.groupby(["regime", "variant"]).agg(tp=("n_tp", "sum"), npred=("n_pred", "sum"), R=("R", "mean"), F1=("F1", "mean"), FL=("false_link", "mean")).reset_index()
    rn = {"random20": "random 20\\%", "random50": "random 50\\%", "random90": "random 90\\%", "subject20": "20\\% of subjects"}
    prev = None
    for r in g.itertuples():
        if r.regime != prev: L.append(r"\multicolumn{5}{@{}l}{\emph{" + rn[r.regime] + r"}} \\"); prev = r.regime
        L.append(f"\\quad {vn[r.variant]} & {100*r.tp/max(1,r.npred):.1f} & {100*r.R:.1f} & {100*r.F1:.1f} & {100*r.FL:.1f} \\\\")
        if r.variant == "embed-nn":
            L.append(r"\InputIfFileExists{sections/mexma_" + r.regime + r".tex}{}{\quad MEXMA-NN & TBD & TBD & TBD & TBD \\}")
            L.append(r"\input{sections/harrier_" + r.regime + r".tex}")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Top rows use 20\% deletion and seed 0. We report F1 at the frozen $\tau^*$, best F1 over $\tau\in\{0.45,0.50,\ldots,0.90\}$, and the threshold $\tau_5$ giving the highest recall at $\leq$5\% false links. Dashes mean no tested threshold met the cap. Bottom rows compare deletion regimes at $\tau^*$ across three configurations and three seeds (P pooled).}",
          r"\label{tab:lineage-extra}", r"\end{table}"]
    open(_sec_path("tab_lineage_extra.tex"), "w").write("\n".join(L))

def tab_edges():
    """Round 4, main text: where corrections are lost, by lineage edge type (code/lineage_loss.py)."""
    E = pd.read_csv(P("results/lineage_edges.csv")); E = E[~E.undocumented]
    check_edge(E, RUNTIME_SCOPE["inventory_relabels_applied"])
    order = [("mirror", "Mirror, re-upload, harness file", ["mirror", "re-upload", "harness file"]), ("subset", "Subset", ["subset"]),
             ("translation", "Translation", ["translation"]), ("derivation", "Derivation (Pro, SR)", ["derivation"]),
             ("redux", "Redux copies and adapters", ["built on correction set"])]
    L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3.5pt}", r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.34\columnwidth}rrrrr@{}}", r"\toprule",
         r" & & Key & \multicolumn{2}{c}{Fixes} & DL \\", r"\cmidrule(lr){4-5}",
         r"Edge type & Edges & fidelity & in & out & 30 d \\", r"\midrule"]
    for _, name, types in order:
        g = E[E.edge.isin(types)]; k = g[g.key_fidelity.notna()]
        fid = "--" if k.empty else f"{100 * (k.key_fidelity * k.n_shared).sum() / k.n_shared.sum():.1f}"
        dl = g.downloads_30d.sum(); dls = f"{dl/1000:.0f}k" if dl >= 1000 else (f"{dl:.0f}" if dl > 0 else "--")
        fin = int(g.fix_available.sum()); fout = int(g.fix_carried.sum()); intro = int(g.introduced.sum())
        fo = f"{fout}" + (f" (+{intro})" if intro else "")
        L.append(f"{name} & {len(g)} & {fid} & {fin} & {fo} & {dls} \\\\")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{MMLU: where corrections are lost, per documented lineage edge (parent$\rightarrow$copy). \emph{Key fidelity} (\%): share of shared wrong-key items whose key state (published, corrected, other) the copy keeps from its parent; two subset edges (tinyMMLU, Global-MMLU-Lite) share no wrong-key item with their parent. \emph{Fixes in}: corrections available at the parent for items the copy keeps, as a key or, for Redux, as an annotation (100 per edge); \emph{out}: those that arrive as a key or by targeted removal; (+$n$): fixes introduced on the edge. \emph{DL 30\,d}: Hub downloads of the copies in the last 30 days. The Redux row holds the four Hub copies built on Redux and the lighteval and EvalScope adapters, which have their own label logic (Table~\ref{tab:xfam} counts them under \emph{Built} and \emph{Fix}).}",
          r"\label{tab:edges}", r"\end{table}"]
    open(_sec_path("tab_edges.tex"), "w").write("\n".join(L))

def tab_adjudication():
    """Round 4: LLM adjudication of the 100 wrong-key corrections and how the consequence estimates change (code/upheld.py)."""
    U = json.load(open(P("results/upheld_consequences.json"))); a, u, c = U["all"], U["upheld"], U["consensus"]
    f2 = lambda x: f"{x:.2f}"
    S3 = lambda fn: (fn(c), fn(u), fn(a))
    # 2026-11-20 polish: no \resizebox; shorter row labels, gains first (points), then rho and swaps
    rows = [("Relabel, Redux (mean)",) + S3(lambda o: f2(o["redux"]["relabel_mean_pts"])),
            ("Relabel, full (max)",) + S3(lambda o: f2(o["full"]["relabel_max_pts"])),
            ("\\quad reweighted (max)",) + S3(lambda o: f2(o["full_relabel_reweighted"]["max_pts"])),
            ("Clean, full (max)",) + S3(lambda o: f2(o["full"]["clean_max_pts"])),
            ("Clean, Redux (mean)",) + S3(lambda o: f2(o["redux"]["clean_mean_pts"])),
            ("Relabel, local (range)",) + ("{:.2f}--{:.2f}".format(*U["local_consensus_relabel_range"]), "{:.2f}--{:.2f}".format(*U["local_upheld_relabel_range"]), "{:.2f}--{:.2f}".format(*U["local_all_relabel_range"])),
            None,
            ("$\\rho$(accuracy, relabel gain)",) + S3(lambda o: f2(o["redux"]["rho_relabel"])),
            ("Relabel swaps",) + S3(lambda o: f"{o['redux']['relabel_swaps']}\\,/\\,{o['full']['relabel_swaps']}"),
            ("Clean swaps",) + S3(lambda o: f"{o['redux']['clean_swaps']}\\,/\\,{o['full']['clean_swaps']}")]
    L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lrrr@{}}", r"\toprule",
         r"Gain (points) & Agreed " + str(U["n_consensus"]) + r" & Tie-br.\ " + str(U["n_upheld"]) + r" & All 100 \\", r"\midrule"]
    L += [r"\midrule" if r is None else f"{r[0]} & {r[1]} & {r[2]} & {r[3]} \\\\" for r in rows]
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{MMLU policies: 68 agreed keys, 79 after tie-break, all 100. \emph{Redux}: 5,703 covered items; \emph{Full}: 14,042 items. Swaps: Redux\,/\,full. Local models: English with the subject heading.}",
          r"\label{tab:upheld}", r"\end{table}"]
    open(_sec_path("tab_upheld.tex"), "w").write("\n".join(L))

def display(repo, dl):
    return DN.show(repo)

def tab_xfam_copies():
    """Appendix: every copy and harness task of the census (MMLU included) with observed states for the 52 dated copies."""
    D = pd.read_csv(CENSUS); D = D[~D.edge.isin(["original", "correction", "correction (annotation layer)"])]
    check_census(D, RUNTIME_SCOPE["inventory_relabels_applied"])
    lab = {"mmlu": "MMLU", "gsm8k": "GSM8K", "humaneval": "HumanEval", "mbpp": "MBPP", "hellaswag": "HellaSwag", "truthfulqa": "TruthfulQA", "bbh": "BBH"}
    esc = lambda x: str(x).replace("_", "\\_").replace("&", "\\&").replace("#", "\\#")
    post = pd.read_csv(CENSUS.parent / "post_outcomes.csv")
    codes = {}
    for key, group in post.groupby(["family", "copy"]):
        flags = summary(group)[1:]
        codes[key] = "".join(c for c, on in zip("MODFIA?", flags) if on)
    rows = []
    for r in D.sort_values(["family", "edge", "copy"]).itertuples():
        name = r.copy  # already masked in the release ledger
        note = "" if r.rule_ok else "$^b$"
        note += "" if r.applicable else "$^n$"
        if str(r.edge) == "harness task (default)": note += "$^v$" if r.task_versioned == True else ""
        rows.append(f"{lab[r.family]} & {esc(name)}{note} & {esc(r.edge)} & {r.created if isinstance(r.created, str) else ''} & "
                    f"{'' if pd.isna(r.downloads_30d) else format(int(r.downloads_30d), ',')} & {codes.get((r.family, r.copy), '--')} \\\\")
    L = []
    for k in range(0, len(rows), 60):
        L += [r"\begin{table*}[p]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{2pt}", r"\begin{tabular}{@{}lllrrl@{}}", r"\toprule",
              r"Family & Copy or task & Edge & Created & DL/30d & States \\", r"\midrule"] + rows[k:k + 60] + [r"\bottomrule", r"\end{tabular}"]
        if k == 0:
            L += [r"\caption{Copy and task inventory. The 52 dated copies in Table~\ref{tab:outcomes} show matching (M) or different (D) edits, all original (O), a documented filter (F), inherited (I) or other absence (A), or unresolved records (?). Dashes mark rows outside that comparison. $^b$Below threshold. $^n$Python tests inapplicable. $^v$Versioned or pinned task. Continued on the next pages.}", r"\label{tab:xfam-copies}"]
        L += [r"\end{table*}"]
    open(_sec_path("tab_xfam_copies.tex"), "w", encoding="utf-8").write("\n".join(L))

def tab_xfam():
    """Main census table (round 6): error fixes vs re-versions; eligible and applicable copies; tasks as a mapping."""
    X = json.load(open(P("results/xfam_summary.json"))); T = pd.DataFrame(X["table"]).set_index("family"); S = X["summary"]
    lab = {"mmlu": "MMLU", "gsm8k": "GSM8K", "humaneval": "HumanEval", "mbpp": "MBPP", "hellaswag": "HellaSwag", "truthfulqa": "TruthfulQA", "bbh": "BBH"}
    src = {"mmlu": "Redux 2.0", "gsm8k": "Platinum", "humaneval": "HumanEval+", "mbpp": "MBPP+", "hellaswag": "GoldenSwag", "truthfulqa": "2025 upd.$^\\ast$", "bbh": "Platinum"}
    fx = lambda r: (f"{r.n_fix_rel:,}/{r.n_fix:,}" if r.Index == "mmlu" else f"{r.n_fix:,}")
    # 2026-11-20 polish: no \resizebox; fractions aligned on the slash (r@{/}l), correction named in a narrow column,
    # versioned default tasks in their own column; \footnotesize throughout
    fr = lambda k, n: f"{k} & {n}"
    star = {"truthfulqa": "$^\\ast$"}
    mark = {"mmlu": "\\llap{$^\\dagger$}"}   # R1-W1: MMLU-Redux is an annotation layer (zero-width mark, keeps column 2 narrow)
    L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{1.9pt}",
         r"\begin{tabular}{@{}lr*{5}{r@{/}l}rr@{}}", r"\toprule",
         r" & & \multicolumn{6}{c}{Copies carrying} & \multicolumn{5}{c}{Harness tasks} & \\", r"\cmidrule(lr){3-8}\cmidrule(lr){9-13}",
         r"Family & Fixes & \multicolumn{2}{c}{Built} & \multicolumn{2}{c}{Post} & \multicolumn{2}{c}{Other} & \multicolumn{2}{c}{Fix} & \multicolumn{2}{c}{Def.} & v & \%DL \\", r"\midrule"]
    def row(r):
        return (f"{lab[r.Index]} & {mark.get(r.Index, '')}{fx(r)}{star.get(r.Index, '')} & {fr(r.n_built_carry, r.n_built)} & {fr(r.n_post_carry, r.n_post)} & {fr(r.n_other_carry, r.n_other)} & "
                f"{fr(r.n_tasks_corr_carry, r.n_tasks_corr)} & {fr(r.n_tasks_default_carry, r.n_tasks_default)} & {r.n_tasks_default_versioned} & {100 * r.share_dl_not_carrying:.0f} \\\\")
    for kind, fams in [("Error fixes", ["mmlu", "gsm8k", "truthfulqa", "bbh"]), ("Successor benchmarks", ["humaneval", "mbpp", "hellaswag"])]:
        L.append(r"\multicolumn{14}{@{}l}{\emph{" + kind + r"}} \\")
        L += [row(r) for r in T.loc[fams].itertuples()]
    a = S["all"]; e = S["exposure"]
    L += [r"\midrule", f"Total & & {fr(*a['built'])} & {fr(*a['post'])} & {fr(*a['other'])} & {fr(*a['corr_tasks'])} & "
          f"{fr(*a['default_tasks'])} & {a['default_versioned']} & {100 * e['all']['share_not_carrying']:.0f} \\\\"]
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Entries meeting the carrying rule over eligible entries. Built derives from an update. Post is the post-release subset of Other. Fix and Def.\ denote correction-specific and default tasks. $v$ counts versioned or pinned defaults. \%DL is the download share of non-carriers (Appendix~\ref{app:details}). \emph{Fixes}: records (MMLU has 100 key changes and 373 flags, 370 in Redux). $^\dagger$Annotation layer (\texttt{answer} keeps the published key). \emph{Total}: excludes \XInapp{} code translations. Sole \emph{Post}/\emph{Other} positive: ambiguous subset. Tasks: data and label logic, not runs. $^\ast$In-place GitHub update.}",
          r"\label{tab:xfam}", r"\end{table}"]
    open(_sec_path("tab_xfam.tex"), "w").write("\n".join(L))

def tab_redux_consumers():
    """Separate stored keys from native decisions on the 100 single replacements."""
    states = redux_states(CENSUS.parent)
    copies = {
        "HuggingFaceFW/MMLU-Redux-2.0-Generative": "HuggingFaceFW",
        "amias-mx/mmlu-redux-2.0-spanish": "amias-mx (Spanish)",
        "fxmarty/mmlu-redux-2.0-ok": "fxmarty",
        "personal copy 14": "personal copy 14",
    }
    tasks = {"lighteval": "Lighteval", "evalscope": "EvalScope", "lm_eval": "lm-eval (English)"}
    lines = [r"\begin{table}[t]", r"\centering\footnotesize",
             r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrr@{}}", r"\toprule"]
    for label, names, group in [("Hub copy", copies, "copies"), ("Native task", tasks, "tasks")]:
        lines.extend([label + r" & Original & New & Absent \\", r"\midrule"])
        for key, name in names.items():
            original, new, absent = states[group][key]
            lines.append(fr"{name} & {original} & {new} & {absent} \\")
        if group == "copies":
            lines.append(r"\midrule")
    lines.extend([r"\bottomrule", r"\end{tabular*}",
                  r"\caption{Where the 100 proposed replacements appear. The upper rows show the key stored in each copy's \texttt{answer} field. The lower rows show the answer each task credits. Absent questions are not scored at all. Personal copy 14 is a low-download personal repository whose name we withhold.}",
                  r"\label{tab:redux-consumers}", r"\end{table}"])
    Path(_sec_path("tab_redux_consumers.tex")).write_text("\n".join(lines), encoding="utf-8")


def tab_outcomes():
    copies = pd.read_csv(CENSUS)
    post = copies[copies.rule_ok & copies.applicable & copies.post_release.eq(True)
                  & ~copies.edge.str.startswith(("original", "correction", "harness task"))]
    data = verify_outcomes(CENSUS.parent, post)["entries"]
    groups = [
        ("Built", "Built"),
        ("Other", "Post"),
        ("annotations", r"\quad Annotations"),
        ("training_format", r"\quad GSM8K training"),
        ("downloadable_fixes", r"\quad Released fixes"),
        ("successors", r"\quad Successors"),
    ]
    lines = [r"\begin{table}[tb]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{2pt}",
             r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrrrrr@{}}", r"\toprule",
             r"Group & $N$ & Match & Old & Diff & Filt & Inh & Abs & ? \\", r"\midrule"]
    for key, label in groups:
        lines.append(label + " & " + " & ".join(map(str, data[key])) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular*}",
                  r"\caption{Copies created after each family reference date. For MMLU we inspect the 100 proposed replacement keys. Old means every inspected record retains its original state. The remaining columns count entries with any matching or different edit, documented filter, inherited or other absence, or unresolved record (?). Columns can overlap. Indented rows partition the 47 Post entries.}",
                  r"\label{tab:outcomes}", r"\end{table}"])
    Path(_sec_path("tab_outcomes.tex")).write_text("\n".join(lines), encoding="utf-8")


def tab_candidates():
    """Round 6: the per-candidate log (results/xfam_candidates.csv) summarised by decision and reason."""
    C = pd.read_csv(P("results/xfam_candidates.csv"))
    g = C.groupby(["decision", "reason"]).size().reset_index(name="n").sort_values(["decision", "n"], ascending=[False, False])
    esc = lambda x: str(x).replace("_", "\\_").replace("&", "\\&")
    # 2026-11-20 polish: one block per decision (no repeated prefix), \footnotesize
    L = [r"\begin{table}[!tp]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}>{\raggedright\arraybackslash\leftskip=0.8em\hangindent=0.8em\hangafter=1}p{0.86\columnwidth}r@{}}", r"\toprule",
         r"Decision and reason (Hub candidates) & $n$ \\", r"\midrule"]
    first = True
    for dec, gg in g.groupby("decision", sort=False):
        if not first: L.append(r"\addlinespace[2pt]")
        first = False
        L.append(r"\multicolumn{2}{@{}l}{\emph{" + esc(dec[:1].upper() + dec[1:]) + r"}} \\")
        # 2026-12-21: below-threshold copies stay out of the census counts, but two MMLU translations remain in Tables 13 and 15
        below = {"below threshold, no harness reference: reported apart, not in any denominator":
                 r"below threshold, no harness reference: outside the census counts; two MMLU translations remain in the traced pairs of Tables~\ref{tab:copies} and~\ref{tab:allcopies}"}
        for r in gg.itertuples(): L.append(f"{below.get(r.reason, esc(r.reason))} & {r.n} \\\\")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\caption{Every Hub search candidate with $\geq$300 downloads in 30 days, and every census copy below that, by decision (\texttt{results/xfam\_candidates.csv} lists each repository).}", r"\label{tab:candidates}", r"\end{table}"]
    open(_sec_path("tab_candidates.tex"), "w").write("\n".join(L))

def _sec_path(name):
    d = P("sections")
    if not os.path.isdir(d):
        d = os.path.join(ROOT, "..", "manuscript", "sections")
    return os.path.join(d, name)

def _require_harness_json():
    p = P("results/harness_policy_comparison.json")
    if not os.path.exists(p):
        raise FileNotFoundError(
            "Missing results/harness_policy_comparison.json; run `python code/harness_compare.py` from artifact/ before `make_tables.py`."
        )
    return p

def tab_harness_policies():
    """P0 / R1-W2: compare actual lighteval, EvalScope, and lm-eval MMLU-Redux grading policies on 69 OLB models."""
    H = json.loads((RUNTIME / "runtime-rescoring.json").read_text())
    C = H
    f2 = lambda x: f"{x:.2f}"
    fs = lambda x: f"{x:+.2f}"
    r_le_lm = C["old_lm"]
    r_com = C["old_common_es_common"]
    r_ok = dict(mean_signed_pts=0, max_abs_pts=0)
    r_le_lo = dict(mean_signed_pts=H["old_es_bounds"][0], max_abs_pts=H["old_es_bounds"][2])
    r_le_hi = dict(mean_signed_pts=H["old_es_bounds"][1], max_abs_pts=H["old_es_bounds"][3])
    L = [
        r"\begin{table}[t]",
        r"\centering\footnotesize",
        r"\setlength{\tabcolsep}{2pt}",
        r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lcrr@{}}",
        r"\toprule",
        r"Policy pair ($A{\to}B$) & $N$ ($A/B$) & Mean & Max \\",
        r"\midrule",
        r"\multicolumn{4}{@{}l}{\textbf{Primary contrasts}} \\",
        f"\\,Published $\\to$ filtered & 5,700/5,330 & {fs(r_le_lm['mean_signed_pts'])} & {f2(r_le_lm['max_abs_pts'])} \\\\",
        f"\\,Published $\\to$ revised & \\textbf{{5,679}} & \\textbf{{{fs(r_com['mean_signed_pts'])}}} & {f2(r_com['max_abs_pts'])} \\\\",
        r"\midrule",
        r"\multicolumn{4}{@{}l}{\emph{Control on unflagged items}} \\",
        f"\\,All three tasks & 5,330 & {f2(r_ok['mean_signed_pts'])} & {f2(r_ok['max_abs_pts'])} \\\\",
        r"\midrule",
        r"\multicolumn{4}{@{}l}{\emph{All 5,700, with the 21 rewrites scored all wrong to all right}} \\",
        f"\\,Published $\\to$ revised & 5,700/5,700 & {f2(r_le_lo['mean_signed_pts'])}--{f2(r_le_hi['mean_signed_pts'])} & {f2(r_le_lo['max_abs_pts'])}--{f2(r_le_hi['max_abs_pts'])} \\\\",
        r"\bottomrule",
        r"\end{tabular*}",
        r"\caption{Policy effects for 69 models with fixed choices and equal item weights. From published keys, we either filter flagged items or revise accepted answers. The tasks use different weights (Appendix~\ref{app:public-redux}). Mean and Max give the signed mean ($B-A$) and largest absolute change in percentage points.}",
        r"\label{tab:harness-policies}",
        r"\end{table}",
    ]
    Path(_sec_path("tab_harness_policies.tex")).write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

if __name__ == "__main__":
    if sys.argv[1:] == ["--policies"]:
        tab_harness_policies()
        sys.exit(0)
    if sys.argv[1:] in (["--census"], ["--outcomes"], []):
        tab_outcomes()
    if sys.argv[1:] == ["--outcomes"]:
        tab_redux_consumers()
        tab_xfam_copies()
        sys.exit(0)
    if sys.argv[1:] == ["--census"]:
        items = corrected_items()
        tab_redux_consumers()
        tab_xfam_copies()
        tab_copies(items)
        tab_harness(items)
        tab_removal(items)
        sys.exit(0)
    _require_harness_json()
    tab_copies(); tab_harness(); tab_removal(); tab_lineage_extra(); tab_edges(); tab_adjudication(); tab_xfam(); tab_xfam_copies(); tab_redux_consumers(); tab_candidates(); tab_harness_policies(); print("ok")
