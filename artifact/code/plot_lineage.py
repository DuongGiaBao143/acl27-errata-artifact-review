"""Figure + table: lineage matcher vs baselines and ablations on documented gold (results/lineage_eval.csv)."""
import os, json, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42  # TrueType, no Type 3 fonts
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
D = pd.read_csv(P("results/lineage_eval.csv"))
D = D[D.shuffle == False]
D["setting"] = D.copy_.map(str) if "copy_" in D else D["copy"].map(str)
D["setting"] = D["copy"] + ":" + D.config
main = D[D["copy"] != "prox"]
order = ["exact", "minhash", "embed-nn", "full", "-optalign", "-anchor", "-block", "-1to1", "full(e5)"]
MAIN_TABLE = {"exact", "minhash", "embed-nn", "full", "-optalign", "-anchor", "-block", "-1to1"}  # e5 row + shuffle test: text/CSV only
names = {"exact": "Exact hash", "minhash": "MinHash", "embed-nn": "Embed-NN", "full": "Ours (cascade)", "-optalign": "\\quad $-$ option align",
         "-anchor": "\\quad $-$ anchors", "-block": "\\quad $-$ subject block", "-1to1": "\\quad $-$ one-to-one", "full(e5)": "\\quad e5 for bge-m3 (same $\\tau$)"}
abl_cfg = set(main[main.method == "-optalign"].setting)
rows = []
for m in order:
    d = main[main.method == m]
    if m in ("exact", "minhash", "embed-nn", "full"):
        d_all = d
    else:
        d_all = d
    if not len(d_all): continue
    ref = main[(main.method == "full") & main.setting.isin(set(d_all.setting))]
    npred = d_all.n_pred.sum(); Ppool = (d_all.P * d_all.n_pred).sum() / npred if npred else np.nan
    cfgF = d_all.groupby("setting").F1.mean()
    rows.append(dict(method=names[m], key=m, n_runs=len(d_all), n_pred=int(npred), P_pooled=Ppool, F1_cfg_min=cfgF.min(), F1_cfg_max=cfgF.max(), P=d_all.P.mean(), R=d_all.R.mean(), F1=d_all.F1.mean(), F1_sd=d_all.F1.std(),
                     FL=d_all.false_link_rate_on_deleted.mean(), ans=d_all.ans_map_acc.mean(),
                     settings=";".join(sorted(set(d_all.setting)))))
T = pd.DataFrame(rows); T.to_csv(P("results/table_lineage.csv"), index=False)
pro = D[D["copy"] == "prox"].groupby("method")[["P", "R", "F1", "false_link_rate_on_deleted", "n_pred", "ans_map_acc"]].mean()
pro.to_csv(P("results/table_lineage_prox.csv"))
sh = pd.read_csv(P("results/lineage_eval.csv")); sh = sh[sh.shuffle == True].groupby("method").ans_map_acc.mean()
# 2026-11-20 polish: no \resizebox, \footnotesize, two-line headers
L = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule",
     r" & & & & False & Key \\", r"Method & P & R & F1 & link & map \\", r"\midrule"]
for r in T.itertuples():
    if r.key not in MAIN_TABLE: continue
    if r.key == "-optalign":
        L.append(r"\midrule \multicolumn{6}{@{}l}{\emph{Ablations (Global-MMLU sw, seed 0)}} \\")
        ref = main[(main.setting == "global:sw") & (main.seed == 0) & (main.method == "full")].iloc[0]
        L.append(f"Ours (sw, seed 0) & {100*ref.P:.1f} & {100*ref.R:.1f} & {100*ref.F1:.1f} & {100*ref.false_link_rate_on_deleted:.1f} & {100*ref.ans_map_acc:.1f} \\\\")
    pc = "--" if r.n_pred < 30 else f"{100*r.P_pooled:.1f}"
    L.append(f"{r.method} & {pc} & {100*r.R:.1f} & {100*r.F1:.1f} & {100*r.FL:.1f} & {'--' if (pd.isna(r.ans) or r.n_pred < 30) else f'{100*r.ans:.1f}'} \\\\")
    if r.key == "embed-nn":
        L.append(r"\InputIfFileExists{sections/mexma_row.tex}{}{MEXMA-NN & TBD & TBD & TBD & TBD & TBD \\}")
        L.append(r"\input{sections/harrier_row.tex}")
if any(k in pro.index for k in ["embed-nn", "full"]): L += [r"\midrule \multicolumn{6}{@{}l}{\emph{MMLU-Pro$\rightarrow$MMLU-ProX (10 options; fr, one seed)}} \\"]
for k in ["embed-nn", "full"]:
    if k in pro.index: L.append(f"{names[k].replace(chr(92)+'quad ','')} & {100*pro.P[k]:.1f} & {100*pro.R[k]:.1f} & {100*pro.F1[k]:.1f} & {100*pro.false_link_rate_on_deleted[k]:.1f} & {100*pro.ans_map_acc[k]:.1f} \\\\")
    if k == "embed-nn" and k in pro.index:
        L.append(r"\InputIfFileExists{sections/mexma_prox.tex}{}{MEXMA-NN & TBD & TBD & TBD & TBD & TBD \\}")
        L.append(r"\input{sections/harrier_prox.tex}")
L += [r"\bottomrule", r"\end{tabular}",
      r"\caption{Lineage linking against documented gold, in \% (main rows: mean over Global-MMLU sw/ar, Okapi zh, MMMLU ja and 3 seeds deleting 20\% of rows, P pooled, ``--'': fewer than 30 links).}",
      r"\label{tab:lineage}", r"\end{table}"]
open(P("sections/tab_lineage.tex"), "w").write("\n".join(L))
# figure: P/R per method per setting
m4 = main[main.method.isin(["exact", "minhash", "embed-nn", "full"])]
g = m4.groupby(["setting", "method"]).F1.mean().unstack()[["exact", "minhash", "embed-nn", "full"]]
fig, ax = plt.subplots(figsize=(3.3, 1.9))
x = np.arange(len(g)); w = 0.2
cols = ["#bdc3c7", "#7f8c8d", "#2980b9", "#c0392b"]
for i, m in enumerate(g.columns):
    ax.bar(x + (i - 1.5) * w, g[m], w, label=names[m], color=cols[i])
ax.set_xticks(x); ax.set_xticklabels([s.replace("global:", "G-").replace("okapi:", "Ok-").replace("mmmlu:", "MM-") for s in g.index], fontsize=6)
ax.set_ylabel("link F1", fontsize=7); ax.tick_params(axis="y", labelsize=6); ax.set_ylim(0, 1.05)
ax.legend(fontsize=5.5, ncol=2, loc="lower right", frameon=True)
plt.tight_layout(); fig.savefig(P("figures/lineage.pdf")); print(T.round(3).to_string())
