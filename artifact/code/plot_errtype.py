"""Figure (App. B, fig:errtype): how often leaderboard models (thirds by accuracy on ok items) pick the published key,
by Redux error type; orange diamonds: picks of the Redux-corrected key on the 100 wrong-key items.
Reads results/analysis_errtype.csv, written by code/analysis_extra.py (which no longer draws it)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_style as S
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
S.setup()
A = pd.read_csv(P("results/analysis_errtype.csv"))
order = ["ok", "wrong_groundtruth", "no_correct_answer", "multiple_correct_answers", "bad_question_clarity", "bad_options_clarity", "expert"]
lab = {"ok": "ok", "wrong_groundtruth": "wrong\nkey", "no_correct_answer": "no\ncorrect", "multiple_correct_answers": "multi\ncorrect",
       "bad_question_clarity": "unclear\nquestion", "bad_options_clarity": "unclear\noptions", "expert": "expert"}
tiers = ["weak", "mid", "strong"]; cols = [S.LIGHTB, S.SKY, S.NAVY]
f = S.fig(S.COL_W, 4.6); ax = f.add_axes([0.105, 0.17, 0.885, 0.70])
x = np.arange(len(order)); w = 0.27
for i, t in enumerate(tiers):
    v = A[A.tier == t].set_index("etype").reindex(order).p_key
    ax.bar(x + (i - 1) * w, 100 * v, w, color=cols[i], edgecolor="white", linewidth=0.6, zorder=2)
wg = A[A.etype == "wrong_groundtruth"].set_index("tier").p_fixed
ax.scatter([1 + (i - 1) * w for i in range(3)], [100 * wg.get(t, np.nan) for t in tiers], marker="D", s=14, color=S.ORANGE,
           edgecolor="white", linewidth=0.6, zorder=5)
ax.set_xticks(x); ax.set_xticklabels([lab[o] for o in order], linespacing=0.95)
ax.set_ylabel("% picks published key"); ax.set_ylim(0, 80); ax.set_yticks([0, 20, 40, 60, 80])
ax.set_xlim(-0.55, len(order) - 0.45); S.ygrid(ax); ax.tick_params(axis="x", length=0)
H = [Patch(fc=c, ec="none") for c in cols] + [Line2D([], [], ls="none", marker="D", ms=4, color=S.ORANGE, mec="white", mew=0.6)]
ax.legend(H, ["weak third", "mid third", "strong third", "picks corrected key"], ncol=4, loc="lower left", bbox_to_anchor=(-0.02, 1.0))
f.savefig(P("figures/errtype.pdf")); print("wrote figures/errtype.pdf")
