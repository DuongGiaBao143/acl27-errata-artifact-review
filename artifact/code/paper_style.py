"""Shared plot style for every data figure of the paper (matches Figure 1, code/make_comic.py):
flat vector, muted print palette (deep blue + terracotta on warm neutrals), Arial Narrow, drawn at final print size
(ACL column 7.7 cm, text width 16 cm) so no text is scaled; >= 7 pt everywhere; TrueType fonts only (no Type 3).

Palette (2026-11-24, muted to match the comic Figure 1; was bright blue/orange):
  BLUE #2f6f8f, SKY #6f9fb8, ORANGE (terracotta) #b4553a, RUST #7a3a26.
Meaning, as in Figure 1: blue = the fix arrived / is carried; terracotta = it did not.
Ordinal (model-strength thirds): one blue ramp LIGHTB -> SKY -> NAVY.
Checked: blue vs terracotta and sky vs rust stay distinct under deuteranopia/protanopia simulation (different
lightness and hue families). Text colours (INK, MUTED, NAVY, BLUE, ORANGE, RUST) have >= 4.5:1 contrast on white;
  SKY (2.9:1) is for marks and fills only, never text.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CM = 1 / 2.54
COL_W = 7.7          # ACL column width, cm
TEXT_W = 16.0        # ACL text width, cm

NAVY, BLUE, SKY, LIGHTB, PALE, ICE = "#1f3f55", "#2f6f8f", "#6f9fb8", "#b3cdd9", "#dbe7ec", "#f1f5f6"
ORANGE, RUST, ORANGE_PALE = "#b4553a", "#7a3a26", "#f1ddd2"
INK, MUTED, GRID, NEUTRAL = "#2b2724", "#5f5a54", "#ddd8cf", "#bdb6ab"


def setup():
    plt.rcParams.update({
        "pdf.fonttype": 42, "ps.fonttype": 42, "pdf.compression": 9,
        "font.family": "Arial Narrow", "font.size": 7.5,
        "axes.labelsize": 7.5, "axes.titlesize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "legend.fontsize": 7, "legend.frameon": False, "legend.handlelength": 1.2, "legend.handletextpad": 0.4,
        "legend.columnspacing": 1.0, "legend.borderaxespad": 0.2,
        "axes.edgecolor": MUTED, "axes.labelcolor": INK, "axes.linewidth": 0.6,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": False, "grid.color": GRID, "grid.linewidth": 0.5,
        "text.color": INK, "savefig.dpi": 300,
    })


def fig(w_cm, h_cm):
    return plt.figure(figsize=(w_cm * CM, h_cm * CM))


def ygrid(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)


def xgrid(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
