"""Matched-regime and alignment-only comparisons from the two public baseline aggregates. Offline.

All methods share the V1 patch writer and its old-key gate. Regime "frozen" uses the thresholds of Table 18. Regime
"budget" applies one rule to every method: highest German link F1 among thresholds that link at most 5% of removed rows.

  python analyses/opportunity-and-matching/matching.py
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "release/study"
PANELS = {"natural": ["bn", "hi", "HI-IN", "id", "it", "pt", "yo"],
          "subset": ["zh_subset", "ko_subset"],
          "permuted": ["zh_permuted", "ko_permuted"]}
COUNTS = ["requests", "edits", "correct", "wrong_question", "wrong_option", "unresolved", "skipped", "absent_ok"]
ENCODERS = ["harrier", "mexma", "bge"]


def load():
    s = pd.read_csv(STUDY / "baseline_summary.csv")
    dev = pd.read_csv(STUDY / "baseline_development.csv")
    return s[(s.policy == "primary")], dev


def regimes(s, dev):
    rows = []
    for panel, configs in PANELS.items():
        d = s[s.config.isin(configs) & (s.action == "all")]
        for regime in ("frozen", "budget"):
            for method in ["id", "v1"] + [e + a for e in ENCODERS for a in ("", "_aligned")]:
                x = d[(d.method == method) & (d.setting == ("fixed" if method == "id" else regime))]
                assert sorted(x.config) == sorted(configs), (panel, regime, method)
                t = x[COUNTS].sum()
                tau = None if method == "id" else float(x.tau.iloc[0])
                g = dev[(dev.method == method.removesuffix("_aligned")) & (dev.tau == tau)]
                harmful = t.wrong_question + t.wrong_option
                rows.append(dict(panel=panel, regime=regime, method=method, tau=tau,
                                 german_f1=None if g.empty else g.f1.iloc[0],
                                 german_false_link_pct=None if g.empty else 100 * g.false_rate.iloc[0],
                                 **t.to_dict(), harmful=harmful, correct_per_100=100 * t.correct / t.requests,
                                 harmful_per_1000=1000 * harmful / t.requests,
                                 precision_pct=100 * t.correct / (t.correct + harmful)))
    out = pd.DataFrame(rows)
    assert (out.edits == out.correct + out.harmful + out.unresolved).all()
    assert (out.requests == out.edits + out.skipped + out.absent_ok).all()
    return out.round(4)


def alignment(s):
    """Only the option map differs within a row: links, threshold, patch writer and gates are the same."""
    rows = []
    for panel, configs in PANELS.items():
        for regime in ("frozen", "budget"):
            for enc in ENCODERS:
                for action in ("all", "drop", "relabel"):
                    d = s[s.config.isin(configs) & (s.setting == regime) & (s.action == action)]
                    a, b = (d[d.method == m].groupby("config")[[*COUNTS, "wrong_links"]].sum() for m in (enc, enc + "_aligned"))
                    assert a.wrong_links.equals(b.wrong_links)  # shared links
                    a, b = a.sum(), b.sum()
                    rows.append(dict(panel=panel, regime=regime, encoder=enc, action=action, requests=a.requests,
                                     correct_plain=a.correct, correct_aligned=b.correct,
                                     harmful_plain=a.wrong_question + a.wrong_option,
                                     harmful_aligned=b.wrong_question + b.wrong_option,
                                     **{"delta_" + c: b[c] - a[c] for c in COUNTS[2:]}))
    return pd.DataFrame(rows)


def budget_check(dev):
    rows = []
    for method, g in dev.groupby("method", sort=False):
        order = ["f1", "false_rate", "tau"]
        best = g.sort_values(order, ascending=[False, True, False]).iloc[0]
        ok = g[g.false_rate <= .05].sort_values(order, ascending=[False, True, False]).iloc[0]
        rows.append(dict(method=method, tau_unconstrained_f1=best.tau, tau_budget=ok.tau,
                         lowest_tau_tested=g.tau.min(), highest_false_link_pct=100 * g.false_rate.max(),
                         false_link_pct_at_budget_tau=100 * ok.false_rate, f1_at_budget_tau=ok.f1,
                         budget_binds=bool(best.tau != ok.tau)))
    return pd.DataFrame(rows).round(4)


def build():
    s, dev = load()
    return dict(matched_regimes=regimes(s, dev), alignment_effect=alignment(s), budget_check=budget_check(dev))


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    for name, frame in build().items():
        frame.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(name, frame.to_string(), sep="\n", end="\n\n")


if __name__ == "__main__":
    main()
