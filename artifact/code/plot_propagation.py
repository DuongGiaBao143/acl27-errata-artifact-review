"""Plot applicable flags in the corrected MMLU lineage frame."""
import matplotlib
import matplotlib.patheffects as effects
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

import display_names as DN
import paper_style as ST
from make_tables import corrected_items, EMBED_COPIES, REPO

it = corrected_items(resolved=False)
it = it.loc[it.status.ne("inherited-absence")].copy()
it.loc[it.status.isin(["missing-link", "missing-parent-link"]), "status"] = "unresolved"
it.loc[it["copy"].isin(EMBED_COPIES), "kind"] = "undocumented"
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
counts = e.groupby(["copy", "kind"]).status.value_counts().unstack(fill_value=0)
totals = counts.sum(axis=1)
T = counts.div(totals, axis=0).assign(pairs=totals).reset_index()
assert T.pairs.sum() == len(e) and T["copy"].is_unique
T["k"] = T.kind.map(lambda k: kord.index(k) if k in kord else 99)
T = T.sort_values(["k", "copy"]).reset_index(drop=True)
T["label"] = T["copy"].map(lambda c: DN.names().get(c) or short.get(c, c))
ST.setup()
matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["hatch.linewidth"] = 0.55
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
fig = ST.fig(ST.TEXT_W, 19)
ax = fig.add_axes([0.34, 0.08, 0.48, 0.85])
cols = {"preserved": ST.ORANGE, "changed": ST.RUST, "removed": ST.NEUTRAL, "forwarded": ST.BLUE, "unresolved": ST.PALE}
names = {"preserved": "Published key", "changed": "Other key", "removed": "Removed", "forwarded": "Proposed key", "unresolved": "Unresolved link"}
left = np.zeros(len(T))
handles = []
for c in names:
    style = dict(facecolor=cols[c], edgecolor="none", linewidth=0)
    if c == "unresolved":
        style.update(edgecolor=ST.NAVY, hatch="////")
    handles.append(Patch(**style))
    if c in T:
        ax.barh(ypos, T[c], left=left, height=0.74, zorder=2, **style)
        left += T[c].values
if not np.allclose(left, 1):
    raise ValueError("Unaccounted copy status in propagation figure")
ax.set_yticks(ypos); ax.set_yticklabels(T.label); ax.set_ylim(ypos.max() + 0.7, -0.7)
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
ax.tick_params(axis="y", length=0, pad=36)
ax.spines["left"].set_visible(False)
for y, n in zip(ypos, T.pairs):
    ax.text(-0.035, y, f"{n:,}", transform=ax.get_yaxis_transform(),
            fontsize=7, ha="right", va="center")
for x, label in [(-0.165, "Copy"), (-0.035, "Pairs")]:
    ax.text(x, 1.014, label, transform=ax.transAxes, fontsize=7, weight="bold", ha="right")
ax.xaxis.tick_top(); ax.xaxis.set_label_position("top"); ax.spines["bottom"].set_visible(False); ax.spines["top"].set_visible(True)
ax.set_xlabel("Share of flagged item–configuration pairs", labelpad=3)
# removal base rate on ok items (if the copy dropped errata no more than ok items, removal is not a fix)
ok = it[it.error_type.eq("ok") & it.parent_presence.eq("present") & it.status.ne("unresolved")]
o = ok.status.eq("absent-ok").groupby(ok["copy"]).mean()
ticks = T["copy"].map(o)
assert ticks.notna().all()
ax.scatter(ticks, ypos, marker="|", s=58, color="black", zorder=5, linewidths=1.3,
           path_effects=[effects.withStroke(linewidth=2.4, foreground="white")], clip_on=False)
# kind labels on the right, with a thin bracket
for k, g in T.groupby("k"):
    y0, y1 = ypos[g.index.min()] - 0.4, ypos[g.index.max()] + 0.4
    ax.plot([1.02, 1.035, 1.035, 1.02], [y0, y0, y1, y1], color=ST.MUTED, lw=0.6, clip_on=False)
    ax.text(1.05, (y0 + y1) / 2, kname.get(g.kind.iloc[0], g.kind.iloc[0]), fontsize=7, color=ST.MUTED, va="center", ha="left", clip_on=False)
handles.append(Line2D([], [], ls="none", marker="|", ms=7, mew=1.3, color="black"))
fig.legend(handles, [*names.values(), "Removal rate among resolved unflagged pairs"],
           ncol=3, loc="lower center", bbox_to_anchor=(0.5, 0.005))
out = REPO / "manuscript/figures"
matplotlib.rcParams["svg.hashsalt"] = "propagation"
fig.savefig(out / "propagation.pdf", metadata={"CreationDate": None})
svg = out / "propagation.svg"
fig.savefig(svg, metadata={"Date": None})
# Matplotlib appends spaces to multiline SVG paths.
lines = svg.read_text(encoding="utf8").splitlines()
svg.write_text("".join(line.rstrip() + "\n" for line in lines), encoding="utf8")
print("ok", len(T))
