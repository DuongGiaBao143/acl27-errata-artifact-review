"""Figures: (a) Open LLM Leaderboard models: score gain from forwarding fixes vs original accuracy;
(b) local models: paired deltas with 95% CIs across copies. Also writes sections/tab_local.tex."""
import os, json, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42  # TrueType, no Type 3 fonts
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paper_style as ST  # shared style (2026-11-20)
from matplotlib.lines import Line2D
ST.setup()
S = pd.read_csv(P("results/olb_scores.csv")); R = json.load(open(P("results/olb_rank.json")))
g = S[S.universe == "redux"]
fig = ST.fig(ST.COL_W, 5.0); ax = fig.add_axes([0.115, 0.185, 0.865, 0.795])
ax.axhline(0, color=ST.MUTED, lw=0.6, zorder=1); ax.axvline(35, color=ST.MUTED, lw=0.6, ls=(0, (1.5, 1.5)), zorder=1)
ax.scatter(100 * g.acc_orig, 100 * g.d_relabel, s=13, color=ST.BLUE, marker="^", edgecolor="white", linewidth=0.4, zorder=3)
ax.scatter(100 * g.acc_orig, 100 * g.d_clean, s=12, color=ST.ORANGE, marker="o", edgecolor="white", linewidth=0.4, zorder=3)
ax.text(52, 1.62, "Clean (relabel + drop)", color=ST.ORANGE, fontsize=7.5, weight="bold", ha="right", va="center")
ax.text(58, 0.28, "Relabel (keys only)", color=ST.BLUE, fontsize=7.5, weight="bold", ha="left", va="center")
ax.text(35.6, -0.33, "near chance", color=ST.MUTED, fontsize=7, ha="left", va="bottom")
ax.set_xlabel("original accuracy on Redux items (%)"); ax.set_ylabel("gain from forwarding (pts)")
ax.set_ylim(-0.35, 1.95); ST.ygrid(ax)
fig.savefig(P("figures/olb_delta.pdf"))

C = pd.read_csv(P("results/consequences_scores.csv"))
C = C[C.universe == "redux"]
setname = {"en_t1": "English (subject heading)", "en_t2": "English (letter instruction)", "mmmlu_ZH-CN_t1": "MMMLU zh", "mmmlu_FR-FR_t1": "MMMLU fr", "global_fr_t1": "Global-MMLU fr"}
C["setn"] = C.set.map(setname)
sets = [s for s in ["en_t1", "en_t2", "mmmlu_ZH-CN_t1", "mmmlu_FR-FR_t1"] if s in set(C.set)]  # round 4: t2 and MMMLU zh/fr run
models = C[C.set == "en_t1"].sort_values("acc_orig").model.tolist()
style = {"en_t1": (ST.BLUE, "o"), "en_t2": (ST.SKY, "s"), "mmmlu_ZH-CN_t1": (ST.ORANGE, "^"), "mmmlu_FR-FR_t1": (ST.RUST, "D")}
fig = ST.fig(ST.COL_W, 6.6); ax = fig.add_axes([0.445, 0.205, 0.53, 0.63])
for k in range(len(models)): ax.axhspan(k - 0.5, k + 0.5, color=ST.ICE if k % 2 == 0 else "white", lw=0, zorder=0)
for i, s in enumerate(sets):
    d = C[C.set == s].set_index("model").reindex(models).dropna(subset=["d_clean"])
    yy = np.array([models.index(m) for m in d.index]) + (1.5 - i) * 0.19  # first setting on top within each model
    col, mk = style[s]
    ax.errorbar(100 * d.d_clean, yy, xerr=[100 * (d.d_clean - d.d_clean_cl_lo), 100 * (d.d_clean_cl_hi - d.d_clean)],  # subject-cluster CIs, as in Table tab:local
                fmt=mk, ms=3.2, mfc=col, mec="white", mew=0.4, ecolor=col, elinewidth=0.9, capsize=0, color=col, zorder=3)
ax.set_yticks(range(len(models))); ax.set_yticklabels(models); ax.set_ylim(-0.5, len(models) - 0.5)
ax.axvline(0, color=ST.MUTED, lw=0.6, zorder=1); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Clean minus Orig (points)\n95% cluster CI"); ST.xgrid(ax)
H = [Line2D([], [], color=style[s][0], marker=style[s][1], ms=3.6, mec="white", mew=0.4, lw=0.9) for s in sets]
fig.legend(H, [setname[s] for s in sets], ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.0), handlelength=1.6)
fig.savefig(P("figures/local_delta.pdf"))
from pathlib import Path
from make_local_table import write_table

write_table(Path(ROOT), Path(P("sections/tab_local.tex")))
