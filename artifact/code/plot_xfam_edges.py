"""Figure (main text, fig:xfam): eligible copies carrying their benchmark's correction, by edge type and family
(primary rule). Reads results/xfam_table_copies.csv, written by code/xfam_analysis.py (which no longer draws it).
Cell: carrying/all; v<n>: default tasks that declare a version or pin their file; n/a: programming-language
translations (cannot carry Python tests). Colour: pale orange = none carries; blue ramp = share carrying."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_style as S
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.patches import Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
S.setup()
D = pd.read_csv(P("results/xfam_table_copies.csv"))
D["task_versioned"] = D.task_versioned.map(lambda v: v is True or str(v) == "True")
order = ["mirror / re-upload", "subset", "translation", "translation (code)", "derivation", "other", "harness file",
         "harness task (default)", "harness task (correction)", "built on correction"]
fams = ["mmlu", "gsm8k", "truthfulqa", "bbh", "humaneval", "mbpp", "hellaswag"]
lab = {"mmlu": "MMLU", "gsm8k": "GSM8K", "humaneval": "HumanEval", "mbpp": "MBPP", "hellaswag": "HellaSwag", "truthfulqa": "TruthfulQA", "bbh": "BBH"}
Dg = D[~D.edge.isin(["original", "correction", "correction (annotation layer)"]) & D.rule_ok]
ramp = LinearSegmentedColormap.from_list("carry", [S.LIGHTB, S.BLUE])   # share > 0: light -> full blue

f = S.fig(S.COL_W, 5.6)
ax = f.add_axes([0.335, 0.175, 0.655, 0.765])
for j, fa in enumerate(fams):
    for i, e in enumerate(order):
        g = Dg[(Dg.family == fa) & (Dg.edge_group == e)]
        cell = dict(xy=(j - 0.5, i - 0.5), width=1, height=1, zorder=1)
        if g.empty:
            ax.add_patch(Rectangle(**cell, fc=S.ICE, ec="none")); continue
        if e == "translation (code)":
            ax.add_patch(Rectangle(**cell, fc="white", ec=S.NEUTRAL, hatch="//////", lw=0))
            ax.text(j, i, f"n/a ({len(g)})", ha="center", va="center", fontsize=7, color=S.MUTED, zorder=3,
                    bbox=dict(fc="white", ec="none", pad=0.6)); continue
        k, n = int(g.carries.sum()), len(g); r = k / n
        fc = S.ORANGE_PALE if k == 0 else to_hex(ramp(r))
        ax.add_patch(Rectangle(**cell, fc=fc, ec="none"))
        txt = f"{k}/{n}"
        if fa == "mmlu" and e == "subset":
            txt += "*"
            ax.add_patch(Rectangle(**dict(cell, zorder=4), fc="none", ec=S.ORANGE, lw=1.0, ls="--"))
        if e == "harness task (default)": txt += f"\nv{int(g.task_versioned.sum())}"
        ax.text(j, i, txt, ha="center", va="center", fontsize=7, color="white" if r > 0.6 else S.INK, zorder=3, linespacing=0.95)
ax.set_xlim(-0.5, len(fams) - 0.5); ax.set_ylim(len(order) - 0.5, -0.5)
for k in range(len(fams) + 1): ax.axvline(k - 0.5, color="white", lw=1.5, zorder=2)
for k in range(len(order) + 1): ax.axhline(k - 0.5, color="white", lw=1.5, zorder=2)
ax.axvline(3.5, color=S.INK, lw=0.8, zorder=4)
ax.set_xticks(range(len(fams))); ax.set_xticklabels([lab[x] for x in fams], rotation=35, ha="right", rotation_mode="anchor")
ax.set_yticks(range(len(order))); ax.set_yticklabels(order)
ax.text(1.5, -0.62, "error fixes", ha="center", va="bottom", fontsize=7.5, weight="bold", color=S.INK)
ax.text(5.0, -0.62, "successors", ha="center", va="bottom", fontsize=7.5, weight="bold", color=S.INK)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0, pad=2)
f.savefig(P("figures/xfam_edges.pdf")); print("wrote figures/xfam_edges.pdf")
