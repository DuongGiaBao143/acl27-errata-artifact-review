"""Write the macros and table rows for the triage, opportunity, matcher and per-action analyses.

  python manuscript/render_followup.py           # write sections/followup_numbers.tex
  python manuscript/render_followup.py --check   # fail if the file is out of date

Every value comes from a tracked CSV under analyses/ or release/study/. Standard library only.
"""
import csv
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "sections/followup_numbers.tex"
OPP, TRI, ACT = (ROOT / "analyses" / p for p in
                 ("opportunity-and-matching/results", "patch-triage/results", "action-postconditions"))


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def one(rows, **want):
    hit = [r for r in rows if all(r[k] == v for k, v in want.items())]
    assert len(hit) == 1, (want, len(hit))
    return hit[0]


def n(x):
    return f"{int(x):,}"


def pct(x):
    return str(Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP))


def wrong(r):
    return int(r["wrong_question"]) + int(r["wrong_option"])


def opportunity():
    ladder = read(OPP / "opportunity_ladder.csv")
    names = [("Repo", "Repository newer than the specific correction release"),
             ("Files", "Every audited file demonstrably newer than the specific release"),
             ("Eval", "Same, evaluation-format copies only"), ("Dl", "Same, corrected dataset downloadable")]
    out = {}
    for key, name in names:
        r = one(ladder, opportunity_definition=name)
        out[f"Opp{key}K"], out[f"Opp{key}N"] = r["carriers"], r["n"]
        out[f"Opp{key}Next"] = pct(r["largest_noncarrier_pct"])
    d = one(read(OPP / "carry_rate_distribution.csv"), population="Post", rule="wrong-key", removal_test="published")
    out |= {"OppZero": d["zero"], "OppPartial": d["partial"], "OppPartMin": pct(d["partial_min_pct"]),
            "OppPartMax": pct(d["partial_max_pct"])}
    after = [r for r in read(ROOT / "release/study/timing.csv") if r["timing"] == "after"]
    assert len(after) == int(out["OppDlN"])
    out |= {"OppDaysMin": str(min(int(float(r["days_min"])) for r in after)),
            "OppDaysMax": str(max(int(float(r["days_max"])) for r in after))}
    return out


def triage():
    rows = read(TRI / "policy_comparison_summary.csv")
    taus = read(TRI / "threshold_062_vs_065.csv")

    def line(label, cohort, policy="primary"):
        i, v, g = (one(rows, cohort=cohort, copy="ALL", request_policy=policy, method=m)
                   for m in ("id_position", "v1_0.65", "consensus"))
        return (label, i["auto"], wrong(i), v["auto"], wrong(v), g["auto"], wrong(g), g["review"], g["skip"])

    i = one(rows, cohort="natural_7", copy="ALL", request_policy="primary", method="id_position")
    t = one(taus, tau="0.62", request_policy="primary", copy="ALL", action="all")
    low = (r"Primary, $\tau=.62$", i["auto"], wrong(i), t["edits"], wrong(t), t["gate_auto"],
           int(t["gate_auto_wrong_question"]) + int(t["gate_auto_wrong_option"]), t["gate_review"], t["gate_skip"])
    natural = [line("Primary", "natural_7"), line("Full", "natural_7", "full"), low]
    changed = [line("Unchanged", "zh_ko_natural"), line("Rows shuffled", "shuffled_ids_kept"),
               line(r"\quad + 20\% removed", "shuffled_20pct_removed_ids_kept"),
               line(r"\quad + options permuted", "subset_options_permuted_ids_kept"),
               line("IDs missing", "ids_missing_shuffle"), line("Stale row numbers", "stale_row_numbers_shuffle"),
               line(r"\quad + 20\% removed", "stale_row_numbers_subset")]

    def tex(lines):
        return "\n".join(" & ".join([r[0], *map(str, map(int, r[1:]))]) + r" \\" for r in lines)

    g = one(rows, cohort="natural_7", copy="ALL", request_policy="primary", method="consensus")
    f = one(rows, cohort="natural_7", copy="ALL", request_policy="full", method="consensus")
    v = one(rows, cohort="natural_7", copy="ALL", request_policy="full", method="v1_0.65")
    yo = one(read(TRI / "policy_by_action_and_lang.csv"), copy="yo", request_policy="primary", action="all",
             method="consensus")
    stale, gone, perm = ({m: one(rows, cohort=c, copy="ALL", request_policy="primary", method=m)
                          for m in ("id_position", "v1_0.65", "consensus")}
                         for c in ("stale_row_numbers_shuffle", "stale_row_numbers_subset",
                                   "subset_options_permuted_ids_kept"))
    assert all(wrong(x[m]) == 0 for x in (stale, gone, perm) for m in ("v1_0.65", "consensus"))
    assert int(g["auto"]) == int(g["correct"]) + wrong(g) + int(g["unresolved"])
    base = one(taus, tau="0.65", request_policy="primary", copy="ALL", action="all")
    out = {"GateAuto": n(g["auto"]), "GateAutoPct": g["auto_pct"], "GateReview": g["review"],
           "GateReviewPct": g["review_pct"], "GateSkip": g["skip"], "GateSkipPct": g["skip_pct"],
           "GateReviewYo": yo["review"], "GateReviewRef": g["review_ref_correct"],
           "GateFullN": n(f["requests"]), "GateFullVone": n(v["auto"]), "GateFullAuto": n(f["auto"]),
           "GateFullReview": f["review"], "GateFullSkip": f["skip"],
           "StaleEdits": stale["id_position"]["auto"], "StaleWrong": str(wrong(stale["id_position"])),
           "StaleGoneEdits": gone["id_position"]["auto"], "StaleGoneWrong": str(wrong(gone["id_position"])),
           "PermEdits": perm["id_position"]["auto"], "PermWrong": str(wrong(perm["id_position"])),
           "PermAuto": perm["consensus"]["auto"], "PermReview": perm["consensus"]["review"],
           "TauLowEdits": n(t["edits"]), "TauAdded": str(int(t["edits"]) - int(base["edits"])),
           "TauAddedRight": str(int(t["correct"]) - int(base["correct"])),
           "TauAddedWrong": str(wrong(t) - wrong(base))}
    return out, {"GateRowsNatural": tex(natural), "GateRowsChanged": tex(changed)}


def forms():
    rows = read(TRI / "human_policy_evaluation.csv")
    lines = []
    for label, edits, action in [("V1, all \\textsc{auto}", "v1_0.65_edits", "all"), (r"\quad drops", "v1_0.65_edits", "drop"),
                                 (r"\quad relabels", "v1_0.65_edits", "relabel"),
                                 ("ID or position", "id_position_edits", "all"),
                                 ("ID only, \\textsc{review}", "consensus_review_id_candidates", "all")]:
        r = one(rows, edits=edits, action=action)
        assert r["wrong_key"] == r["uninspected_row"] == "0"
        lines.append(f"{label} & {n(r['census_edits'])} & {r['n_checked']} & {r['support']} & {r['changed_meaning']} & "
                     f"{r['open']} & {r['support_low_pct']}--{r['support_high_pct']} & {r['max_design_se_pp']} \\\\")
    return {"FormRows": "\n".join(lines)}


def components():
    m = read(OPP / "matched_regimes.csv")
    sub = read(OPP / "subject_blocking.csv")
    pair = [r for r in read(OPP / "paired_vs_linter.csv") if r["regime"] == "budget" and r["comparator"] != "id"]
    nat = [r for r in pair if r["panel"] == "natural"]
    per = [r for r in pair if r["panel"] == "permuted" and r["comparator"].endswith("_aligned")]
    assert len(nat) == 8 and len(per) == 3 and all(float(r["ci_low"]) > 0 for r in nat + per)

    def ci(name):
        r = one(nat, comparator=name)
        return f"{float(r['diff_per_100']):.1f} [{float(r['ci_low']):.1f}, {float(r['ci_high']):.1f}]"

    def span(rows):
        return [f"{f(float(r['diff_per_100']) for r in rows):.1f}" for f in (min, max)]

    others = [(int(r["other_correct"])) for r in nat]
    return m, sub, {"CmpMin": span(nat)[0], "CmpMax": span(nat)[1], "CmpPermMin": span(per)[0], "CmpPermMax": span(per)[1],
                    "CmpHaSubject": ci("harrier_subject"), "CmpMexSubject": ci("mexma_subject"),
                    "CmpOtherMin": n(min(others)), "CmpOtherMax": n(max(others)),
                    "CmpPermOtherMin": str(min(int(r["other_correct"]) for r in per)),
                    "CmpPermOtherMax": str(max(int(r["other_correct"]) for r in per)),
                    "CmpCapMax": f"{max(float(r['highest_false_link_pct']) for r in read(OPP / 'budget_check.csv')):.2f}"}


def component_rows(m, sub):
    def cells(regime, method):
        a, b = (one(m, regime=regime, panel=p, method=method) for p in ("natural", "permuted"))
        return f"{a['correct']} & {a['harmful']} & {b['correct']} & {b['harmful']}"

    def replay(method, search):
        a = one(sub, panel="natural", method=method, search=search)
        b = [r for r in sub if (r["panel"], r["method"], r["search"]) == ("permuted", method, search)]
        return f"{a['correct']} & {a['harmful']} & " + (f"{b[0]['correct']} & {b[0]['harmful']}" if b else "-- & --")

    lines = [f"ID or position & -- & {cells('budget', 'id')} \\\\", r"\midrule",
             f"\\tool{{}} (frozen) & .65 & {cells('frozen', 'v1')} \\\\", f"\\tool{{}} & .45 & {cells('budget', 'v1')} \\\\"]
    for key, label, tau in [("harrier", "Harrier", ".55"), ("mexma", "MEXMA", "1.00"), ("bge", "BGE-M3", ".50")]:
        lines += [f"{label} & {tau} & {cells('budget', key)} \\\\",
                  f"\\quad + alignment & {tau} & {cells('budget', key + '_aligned')} \\\\"]
        if key == "harrier":
            lines.append(f"Harrier replay & {tau} & {replay(key, 'whole copy')} \\\\")
        if key != "bge":
            lines.append(f"\\quad + same subject & {tau} & {replay(key, 'subject')} \\\\")
    return "\n".join(lines)


def actions():
    rows = read(ACT / "cross_family_by_action.csv")
    keys = ("records", "v1_edits", "v1_agree", "gated_auto", "gated_review_written", "gated_blocked")

    def line(label, values):
        return " & ".join([label, *map(n, values)]) + r" \\"

    hs = one(rows, scope="family", family="HellaSwag", action="drop")
    tot = {a: one(rows, scope="total", family="all", action=a) for a in ("drop", "relabel", "tests", "answers", "question", "all")}
    rest = one(rows, scope="total", family="all except HellaSwag", action="all")
    lines = [line("Drop, HellaSwag", [hs[k] for k in keys]),
             line("Drop, other families", [int(tot["drop"][k]) - int(hs[k]) for k in keys])]
    lines += [line(name, [tot[a][k] for k in keys]) for name, a in
              [("Relabel", "relabel"), ("Tests", "tests"), ("Answer lists", "answers"), ("Question", "question")]]
    lines += [r"\midrule", line("Without HellaSwag", [rest[k] for k in keys]), line("All", [tot["all"][k] for k in keys])]
    out = {"ActRest": rest["v1_edits"], "ActRestAgree": rest["v1_agree"], "ActHsPct": hs["share_of_v1_edits_pct"],
           "ActDrop": n(tot["drop"]["v1_edits"]), "ActDropRest": str(int(tot["drop"]["v1_edits"]) - int(hs["v1_edits"])),
           "ActTests": tot["tests"]["v1_edits"], "ActRelabel": tot["relabel"]["v1_edits"],
           "ActAnswers": tot["answers"]["v1_edits"], "ActQuestion": tot["question"]["v1_edits"],
           "ActWritten": n(tot["all"]["gated_edits"]), "ActWrittenAgree": n(tot["all"]["gated_agree"])}
    return out, {"ActRows": "\n".join(lines)}


def render():
    gate, gate_rows = triage()
    m, sub, cmp_ = components()
    act, act_rows = actions()
    tables = gate_rows | forms() | {"CmpRows": component_rows(m, sub)} | act_rows
    out = ["% Generated by manuscript/render_followup.py"]
    out += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in (opportunity() | gate | cmp_ | act).items()]
    out += [f"\\newcommand{{\\{k}}}{{%\n{v}%\n}}" for k, v in tables.items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    text = render()
    if "--check" in sys.argv:
        sys.exit(0 if OUT.read_text(encoding="utf-8") == text else "followup_numbers.tex is out of date")
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text)
