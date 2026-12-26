"""Figure 3 (MMLU in depth): the MMLU copy graph and where Redux's wrong-key fixes stop, drawn from
results/lineage_edges.csv (documented edges; undocumented translations counted in the label).

Top: copies of the original keep its keys (grey edges); MMLU-Pro's own three re-keys reach MMLU-ProX (blue).
Bottom: Redux stores its proposed keys as annotations. Rows distinguish copies that omit
questions, adapters that credit the proposed keys, and copies or adapters that keep the original keys.
Palette and meaning as in Figure 1 (code/paper_style.py). Downloads: 30-day Hub downloads.
"""
import argparse, os, sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_style as ST  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--edges", default=P("results/lineage_edges.csv"))
parser.add_argument("--output-dir", type=Path, default=Path(P("figures")))
args = parser.parse_args()
E = pd.read_csv(args.edges)
from evalscope_runtime import check_edge, load_scope
check_edge(E, load_scope()["inventory_relabels_applied"])
D = E[~E.undocumented]
k = lambda x: f"{x / 1000:.0f}k" if x >= 1000 else f"{x:.0f}"
row = lambda child: D[D.child == child].iloc[0]

# ---- groups (every documented edge is in exactly one box) ----
mir = D[D.edge.isin(["mirror", "re-upload", "harness file"])]
tr = D[(D.edge == "translation") & (D.parent == "cais/mmlu")]
sub = D[D.edge == "subset"]
der = D[(D.edge == "derivation") & (D.child != "TIGER-Lab/MMLU-Pro")]
pro, prox, red = row("TIGER-Lab/MMLU-Pro"), row("li-lab/MMLU-ProX"), row("edinburgh-dawg/mmlu-redux-2.0")
rb = D[D.edge == "built on correction set"]
n_undoc = int(E.undocumented.sum())
covered = len(mir) + len(tr) + len(sub) + len(der) + 3 + len(rb)
assert covered == len(D), (covered, len(D))
assert len(der) == 1, der.child.tolist()
fid = 100 * (D.key_fidelity * D.n_shared)[D.key_fidelity.notna()].sum() / D.n_shared[D.key_fidelity.notna()].sum()

# Consumers of Redux. The legacy edge count records both exclusions and replacements.
copies = rb[~rb.child.str.endswith("(task)")]
tasks = rb[rb.child.str.endswith("(task)")]
assert len(copies) == 4 and len(tasks) == 2, (len(copies), len(tasks))
filtered = row("fxmarty/mmlu-redux-2.0-ok")
scope = row("EvalScope mmlu_redux (task)")
assert filtered.n_shared == 0 and filtered.fix_carried == filtered.fix_available

ST.setup()
GREY, CARRY = ST.MUTED, ST.BLUE
W, H = ST.COL_W, 4.6
fig = ST.fig(W, H)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
DL = "↓"  # downloads glyph


def box(x, y, w, h, fc="white", ec=ST.NEUTRAL, lw=0.8, r=0.1, z=3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z))


def txt(x, y, s, fs=7, c=ST.INK, w="normal", ha="left", va="center", z=5, **kw):
    return ax.text(x, y, s, fontsize=fs, color=c, weight=w, ha=ha, va=va, zorder=z, linespacing=1.08, **kw)


def arrow(p, q, c, lw=1.0, ls="-", rad=0.0, z=2):
    ax.add_patch(FancyArrowPatch(p, q, connectionstyle=f"arc3,rad={rad}",
                                 arrowstyle="-|>,head_length=2.8,head_width=1.6", color=c, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0.5, zorder=z, capstyle="butt"))


def node(x, y, w, h, title, detail, dl, ec=ST.NEUTRAL, fc="white", lw=0.8):
    """white card: bold title, muted detail line, downloads at the right of the detail line"""
    box(x, y, w, h, fc=fc, ec=ec, lw=lw)
    txt(x + 0.1, y + h - 0.19, title, w="bold")
    if detail:
        txt(x + 0.1, y + 0.17, detail, c=GREY)
    if dl is not None:
        txt(x + w - 0.08, y + 0.17, f"{DL}{k(dl)}", c=GREY, ha="right")


# ---- legend (bottom left, under the Redux box) ----
l1 = 0.36
ax.plot([0.12, 0.5], [l1, l1], color=GREY, lw=1.0); txt(0.56, l1, "keys copied")
txt(1.9, l1, f"{DL} 30-day downloads", c=GREY)

# ---- source ----
sx, sw, sy, sh = 0.05, 1.3, 1.95, 1.5
box(sx, sy, sw, sh, fc=ST.NAVY, ec=ST.NAVY)
txt(sx + sw / 2, sy + sh - 0.33, "MMLU", fs=8.5, c="white", w="bold", ha="center")
txt(sx + sw / 2, sy + sh - 0.65, "cais/mmlu", c=ST.LIGHTB, ha="center")
txt(sx + sw / 2, sy + 0.38, "100 proposed\nchanges", c="white", w="bold", ha="center")

# ---- copies of the original (top) ----
mx, mw, nh = 1.85, 3.0, 0.66
y1, y2, y3 = 3.89, 3.14, 2.39
node(mx, y1, mw, nh, f"Mirrors and re-uploads ({len(mir)})",
     f"incl. {int((mir.edge == 'harness file').sum())} harness files", mir.downloads_30d.sum())
node(mx, y2, mw, nh, f"Translations ({len(tr)}, +{n_undoc} undoc.)",
     f"subsets ({len(sub)}), {der.child.iloc[0].split('/')[-1]}",
     tr.downloads_30d.sum() + sub.downloads_30d.sum() + der.downloads_30d.sum())
node(mx, y3, mw, nh, "MMLU-Pro", f"own review re-keys {int(pro.introduced)}", pro.downloads_30d)
for yy in (y1, y2, y3):
    arrow((sx + sw, sy + sh - 0.25 - (y1 - yy) * 0.18), (mx, yy + nh / 2), GREY, rad=0.0)
txt(sx + sw / 2, sy + sh + 0.32, f"keys kept\n{fid:.1f}%", c=GREY, ha="center")
# MMLU-Pro -> MMLU-ProX carries Pro's own re-keys
px, pw = 5.3, W - 5.3 - 0.05
node(px, y3, pw, nh, "MMLU-ProX", f"keeps Pro's {int(prox.fix_carried)}/{int(prox.fix_available)}",
     prox.downloads_30d, ec=CARRY, fc=ST.PALE, lw=1.0)
arrow((mx + mw, y3 + nh / 2), (px, y3 + nh / 2), CARRY, lw=1.3)

# ---- Redux (bottom left) ----
rx, rw, ry, rh = 0.12, 3.25, 0.6, 0.92
box(rx, ry, rw, rh, fc=ST.ICE, ec=CARRY, lw=1.0)
txt(rx + 0.1, ry + rh - 0.19, "MMLU-Redux 2.0", w="bold")
txt(rx + rw - 0.08, ry + rh - 0.19, f"{DL}{k(red.downloads_30d)}", c=GREY, ha="right")
txt(rx + 0.1, ry + 0.3, "100 proposed keys in annotations;\ngrading keys unchanged", c=GREY)
arrow((sx + 0.6, sy), (sx + 0.6, ry + rh), GREY, ls=(0, (2.5, 1.5)), lw=0.9)
txt(sx + 0.7, (sy + ry + rh) / 2, "annotates", c=GREY)

# ---- the six artefacts built on Redux (bottom right) ----
cx, cw, cy, ch = 3.75, W - 3.75 - 0.05, 0.05, 2.22
box(cx, cy, cw, ch, fc="white", ec=ST.NEUTRAL, lw=0.8)
txt(cx + 0.1, cy + ch - 0.2, "Redux copies and adapters", w="bold")
arrow((rx + rw, ry + rh / 2), (cx, ry + rh / 2), ST.INK, lw=1.1)


def consumer(y, label, effect, fc, c):
    box(cx + 0.08, y - 0.13, cw - 0.16, 0.26, fc=fc, ec="none", r=0.05, z=3)
    txt(cx + 0.15, y, label, w="bold")
    txt(cx + cw - 0.12, y, effect, c=c, ha="right")


yy = cy + ch - 0.47
txt(cx + 0.1, yy, f"{len(copies)} Hub copies", c=GREY, fs=6.8 + 0.2, style="italic")
yy -= 0.28
consumer(yy, "ok-only copy", f"omits all {int(filtered.fix_available)}", ST.ICE, GREY)
yy -= 0.28
consumer(yy, f"{len(copies) - 1} other copies", "store original keys", ST.ICE, GREY)
yy -= 0.33
txt(cx + 0.1, yy, f"{len(tasks)} adapters", c=GREY, fs=7, style="italic")
yy -= 0.28
consumer(yy, "EvalScope", f"credits {int(scope.fix_carried)} new keys", ST.PALE, CARRY)
yy -= 0.28
consumer(yy, "lighteval", "grades original keys", ST.ICE, GREY)

fig.savefig(args.output_dir / "lineage_graph.pdf", metadata={"CreationDate": None})
fig.savefig(args.output_dir / "lineage_graph.png", dpi=300)
print("ok", W, "x", H, "cm")
