"""Error analysis on Open LLM Leaderboard predictions:
(1) per error type: how often models pick the published key (vs. on ok items), split by model strength;
(2) per subject: mean accuracy gain from forwarding (Clean) across models.
Outputs results/analysis_errtype.csv, results/analysis_subject.csv (figures/errtype.pdf: code/plot_errtype.py)"""
import os, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams["pdf.fonttype"] = 42; matplotlib.rcParams["ps.fonttype"] = 42  # TrueType, no Type 3 fonts
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
rx = pd.read_parquet(P("data/errata/redux2_all.parquet")).set_index("uid")
er = pd.read_parquet(P("data/errata/errata.parquet")).set_index("uid")
man = json.load(open(P("data/olb/manifest.json")))
rows = []
for m, info in man.items():
    if "error" in info: continue
    d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid")
    d = d[d.index.isin(rx.index)]
    pr = d[["llA", "llB", "llC", "llD"]].values.argmax(1)
    t = pd.DataFrame({"uid": d.index, "pred": pr})
    t["key"] = can.loc[t.uid].answer.values; t["etype"] = rx.loc[t.uid].error_type.values
    t["fixed"] = [int(er.fixed_answer[u]) if u in er.index and er.fix_action[u] == "relabel" else -1 for u in t.uid]
    # round 3 (R3-W10): "wrong key" means the 100 items with a single parseable corrected key; the 6 other wrong_groundtruth
    # items (no parseable key) are kept apart and not plotted
    t.loc[(t.etype == "wrong_groundtruth") & (t.fixed < 0), "etype"] = "wrong_groundtruth_unparsed"
    t["model"] = m
    rows.append(t)
T = pd.concat(rows)
acc = T.groupby("model").apply(lambda g: (g.pred == g.key)[g.etype == "ok"].mean())
T["tier"] = T.model.map(pd.qcut(acc, 3, labels=["weak", "mid", "strong"]))
A = T.groupby(["etype", "tier"]).apply(lambda g: pd.Series({"p_key": (g.pred == g.key).mean(), "p_fixed": (g.pred == g.fixed).mean(), "n_items": g.uid.nunique()})).reset_index()
A.to_csv(P("results/analysis_errtype.csv"), index=False)
# per-subject clean gain (mean over models)
T["subject"] = T.uid.str.split("/").str[0]
T["drop"] = T.uid.map(lambda u: u in er.index and er.fix_action[u] == "drop")
def gain(g):
    c0 = (g.pred == g.key).mean()
    k1 = np.where(g.fixed >= 0, g.fixed, g.key)
    c1 = ((g.pred.values == k1) & ~g["drop"].values).sum() / max(1, (~g["drop"].values).sum())
    return c1 - c0
S = T.groupby(["subject", "model"]).apply(gain).groupby("subject").mean().sort_values(ascending=False)
ne = rx[rx.error_type != "ok"].groupby("subject").size()
pd.DataFrame({"mean_gain_pts": 100 * S, "n_errata": ne.reindex(S.index).fillna(0).astype(int)}).to_csv(P("results/analysis_subject.csv"))
# figure: drawn by code/plot_errtype.py from results/analysis_errtype.csv (shared paper style, 2026-11-20)
print(A.round(3).to_string()); print(S.head(8))
