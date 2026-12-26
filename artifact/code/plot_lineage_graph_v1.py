"""Round 4, Figure 2: the MMLU copy graph and where corrections are lost, drawn from results/lineage_edges.csv
(documented edges; undocumented translations counted in the label). Grey: faithful edges with no fix available upstream;
blue: fixes carried; dashed orange: fixes available (Redux annotations) but not carried (Figure 1 palette). Box labels give edge counts and 30-day downloads."""
import os, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42  # TrueType, no Type 3 fonts
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
E = pd.read_csv(P("results/lineage_edges.csv")); D = E[~E.undocumented]
k = lambda x: f"{x/1000:.0f}k" if x >= 1000 else f"{x:.0f}"
def grp(types, parent=None):
    g = D[D.edge.isin(types)]
    if parent: g = g[g.parent == parent]
    return g
mir = grp(["mirror", "re-upload", "harness file"]); sub = grp(["subset"]); tr = grp(["translation"], "cais/mmlu")
pro = D[D.child == "TIGER-Lab/MMLU-Pro"].iloc[0]; prox = D[D.child == "li-lab/MMLU-ProX"].iloc[0]
rb = grp(["built on correction set"]); red = D[D.child == "edinburgh-dawg/mmlu-redux-2.0"].iloc[0]
n_undoc = int(E.undocumented.sum()); carry = rb[rb.fix_carried > 50]; lose = rb[rb.fix_carried <= 50]
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paper_style as ST  # shared style, Figure 1 palette (2026-11-20)
ST.setup()
GREY, CARRY, LOST = ST.MUTED, ST.BLUE, ST.ORANGE
W, H = ST.COL_W, 5.5   # drawn at column width, cm; >= 7 pt text
fig = ST.fig(W, 4.85); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")  # geometry in a 5.5 cm frame, printed 4.85 cm tall
def box(x, y, w, h, txt, fc="white", ec=ST.NEUTRAL, tc=ST.INK, bold=False, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.1", fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=7, color=tc, weight="bold" if bold else "normal", linespacing=1.1, zorder=4)
def arrow(p, q, c, lw=1.0, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>,head_length=2.8,head_width=1.6",
                                 color=c, lw=lw, ls=ls, shrinkA=0, shrinkB=0.5, zorder=2, capstyle="butt"))
def lab(x, y, t, c, ha="center"):
    ax.text(x, y, t, fontsize=7, color=c, ha=ha, va="center", linespacing=1.05, zorder=5)
fid = lambda g: 100 * (g.key_fidelity * g.n_shared).sum() / g.n_shared.sum()
mx, mw = 2.05, 2.85; rx, rw = 5.5, 2.15
box(0.05, 2.45, 1.45, 1.45, "MMLU\n(cais/mmlu)\n100 wrong\nkeys", fc=ST.NAVY, ec=ST.NAVY, tc="white", bold=True)
box(mx, 4.7, mw, 0.75, f"Mirrors, re-uploads,\nharness files ({len(mir)}): {k(mir.downloads_30d.sum())}")
box(mx, 3.8, mw, 0.75, f"Translations ({len(tr)}, +{n_undoc} undoc.)\nand subsets ({len(sub)}): {k(tr.downloads_30d.sum() + sub.downloads_30d.sum())}")
box(mx, 2.9, mw, 0.75, f"MMLU-Pro: {k(pro.downloads_30d)}\nown review re-keys {int(pro.introduced)}")
box(rx, 2.75, rw, 1.05, f"MMLU-ProX\n(29 lang.): {k(prox.downloads_30d)}\ncarries {int(prox.fix_carried)}/{int(prox.fix_available)}", ec=CARRY, lw=1.0)
box(mx, 0.75, mw, 1.05, f"MMLU-Redux 2.0\nfixes as annotations,\nkeys unchanged: {k(red.downloads_30d)}", fc=ST.PALE, ec=CARRY)
box(rx, 1.45, rw, 0.75, f"{len(carry)} apply it\n(deletion; relabel)", ec=CARRY, lw=1.0)
box(rx, 0.05, rw, 0.75, f"{len(lose)} do not, incl.\nlighteval's task", ec=LOST, lw=1.0)
arrow((1.5, 3.55), (mx, 5.05), GREY); arrow((1.5, 3.35), (mx, 4.17), GREY); arrow((1.5, 3.2), (mx, 3.27), GREY)
lab(0.78, 4.55, f"keys kept\n{fid(D[D.key_fidelity.notna()]):.1f}%", GREY)
arrow((1.5, 2.7), (mx, 1.3), GREY, ls=(0, (2.5, 1.5)), lw=0.9); lab(1.2, 1.95, "annotate", GREY)
arrow((mx + mw, 3.27), (rx, 3.27), CARRY, lw=1.4); lab((mx + mw + rx) / 2, 3.98, "fixes\nkept", CARRY)
arrow((mx + mw, 1.45), (rx, 1.82), CARRY, lw=1.4)
arrow((mx + mw, 1.1), (rx, 0.45), LOST, lw=1.4, ls=(0, (3.2, 1.6))); lab((mx + mw + rx) / 2 - 0.05, 0.38, "fix\nlost", LOST)
fig.savefig(P("figures/lineage_graph_v1.pdf")); fig.savefig(P("figures/lineage_graph_v1.png"), dpi=200); print("ok")
