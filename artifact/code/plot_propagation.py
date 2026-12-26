"""Plot applicable flags in the corrected MMLU lineage frame."""
import os, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42  # TrueType, no Type 3 fonts
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from make_tables import corrected_items, REPO
it = corrected_items(resolved=False)
it = it.loc[it.status.ne("inherited-absence")].copy()
it.loc[it.status.isin(["missing-link", "missing-parent-link"]), "status"] = "unresolved"
EMBED = {"FreedomIntelligence/MMLU_Chinese", "FreedomIntelligence/MMLU_Arabic", "FreedomIntelligence/MMLU_Hindi", "CIIRC-NLP/mmlu-cs",
         "MBZUAI/human_translated_arabic_mmlu", "sarvamai/mmlu-indic (hi)", "OVHaiLLM/MMLU_ru", "NYTK/hu-mmlu"}
it.loc[it["copy"].isin(EMBED), "kind"] = "undocumented"  # embedding-linked: plotted as their own, last group
e = it[it.error_type != "ok"]
# order copies by kind then name; collapse configs (share of erratum-config pairs)
short = {"FreedomIntelligence/MMLU_Arabic": "FreedomIntell./Arabic",
         "FreedomIntelligence/MMLU_Hindi": "FreedomIntell./Hindi",
         "FreedomIntelligence/MMLU_Chinese": "FreedomIntell./Chinese",
         "MBZUAI/human_translated_arabic_mmlu": "MBZUAI/Arabic",
         "hendrycks-tar (Stevross/mmlu)": "Stevross (tar)", "HELM source (berkeley data.tar)": "HELM tar",
         "simple-evals CSVs (openaipublic)": "simple-evals", "OpenCompass mmlu.zip": "OpenCompass zip",
         "HuggingFaceFW/MMLU-Redux-2.0-Generative": "HFFW/Redux-Gen", "Green-Sky/mmlu-redux-2.0-for-llama.cpp": "Green-Sky/Redux",
         "amias-mx/mmlu-redux-2.0-spanish": "amias-mx/Redux-es", "giuliolovisotto/openai_multilingual_mmlu": "giuliolovisotto/MMMLU",
         "fxmarty/mmlu-redux-2.0-ok": "fxmarty/Redux-ok", "jadeyang12/mmlu": "personal mirror A", "navitrix/mmlu": "personal mirror B"}
kord = ["original", "mirror", "mirror-shuffled", "mirror-reordered", "harness", "subset", "derived", "derived-rewrite",
        "derived-translation", "translation", "redux-derivative", "undocumented"]
T = e.groupby(["copy", "kind"]).status.value_counts(normalize=True).unstack(fill_value=0).reset_index()
for c in ["forwarded", "preserved", "changed", "removed", "unresolved"]:
    if c not in T: T[c] = 0.0
T["k"] = T.kind.map(lambda k: kord.index(k) if k in kord else 99)
T = T.sort_values(["k", "copy"]).reset_index(drop=True)
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import display_names as DN  # round 6: one naming rule
T["label"] = T["copy"].map(lambda c: DN.names().get(c) or short.get(c, c))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paper_style as ST  # shared style (2026-11-20)
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
ST.setup()
matplotlib.rcParams["font.family"] = "DejaVu Sans"
# horizontal bars at text width, so every copy name reads horizontally at 7 pt; one gap between kinds, kind named on the right
kname = {"original": "original", "mirror": "mirror", "mirror-shuffled": "shuffled", "mirror-reordered": "reordered",
         "harness": "harness file", "subset": "subset", "derived": "derived", "derived-rewrite": "rewrite",
         "derived-translation": "derived MT", "translation": "translation", "redux-derivative": "built on Redux",
         "undocumented": "undocumented\ntranslation"}
gap = 0.55; ypos = []; y = 0.0; prev = None
for k in T.k:
    if prev is not None and k != prev: y += gap
    ypos.append(y); y += 1; prev = k
ypos = np.array(ypos)
fig = ST.fig(ST.TEXT_W, 15.6); ax = fig.add_axes([0.28, 0.045, 0.55, 0.88])
cols = {"preserved": ST.ORANGE, "changed": ST.RUST, "removed": ST.NEUTRAL, "forwarded": ST.BLUE, "unresolved": ST.PALE}
names = {"preserved": "published key", "changed": "other key", "removed": "removed", "forwarded": "corrected key", "unresolved": "unresolved link"}
left = np.zeros(len(T))
for c in ["preserved", "changed", "removed", "forwarded", "unresolved"]:
    ax.barh(ypos, T[c], left=left, color=cols[c], height=0.78, edgecolor="white", linewidth=0.5, zorder=2); left += T[c].values
if not np.allclose(left, 1):
    raise ValueError("Unaccounted copy status in propagation figure")
ax.set_yticks(ypos); ax.set_yticklabels(T.label); ax.set_ylim(ypos.max() + 0.7, -0.7)
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
ax.xaxis.tick_top(); ax.xaxis.set_label_position("top"); ax.spines["bottom"].set_visible(False); ax.spines["top"].set_visible(True)
ax.set_xlabel("share of flagged (erratum, configuration) pairs", labelpad=3)
# removal base rate on ok items (if the copy dropped errata no more than ok items, removal is not a fix)
o = it[(it.error_type == "ok") & it.status.ne("unresolved")].groupby("copy").status.apply(lambda s: (s == "absent-ok").mean())
ax.scatter(T["copy"].map(o).values, ypos, marker="|", s=55, color=ST.INK, zorder=5, linewidths=1.3, clip_on=False)
# kind labels on the right, with a thin bracket
for k, g in T.groupby("k"):
    y0, y1 = ypos[g.index.min()] - 0.4, ypos[g.index.max()] + 0.4
    ax.plot([1.02, 1.035, 1.035, 1.02], [y0, y0, y1, y1], color=ST.MUTED, lw=0.6, clip_on=False)
    ax.text(1.05, (y0 + y1) / 2, kname.get(g.kind.iloc[0], g.kind.iloc[0]), fontsize=7, color=ST.MUTED, va="center", ha="left", clip_on=False)
H = [Patch(fc=cols[c], ec="none") for c in ["preserved", "changed", "removed", "forwarded", "unresolved"]] + [Line2D([], [], ls="none", marker="|", ms=7, mew=1.3, color=ST.INK)]
fig.legend(H, [names[c] for c in ["preserved", "changed", "removed", "forwarded", "unresolved"]] + ["ok-item removal rate"], ncol=6, loc="lower center", bbox_to_anchor=(0.5, 0.0))
out = REPO / "manuscript/figures"
matplotlib.rcParams["svg.hashsalt"] = "propagation"
fig.savefig(out / "propagation.pdf", metadata={"CreationDate": None})
fig.savefig(out / "propagation.svg", metadata={"Date": None})
print("ok", len(T))
