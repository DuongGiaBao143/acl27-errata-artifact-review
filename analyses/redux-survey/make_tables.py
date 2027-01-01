"""Write the two appendix tables of the Redux survey from release/study.

  python analyses/redux-survey/make_tables.py          # check the committed TeX
  python analyses/redux-survey/make_tables.py --apply  # rewrite it

Scores, pages, item counts and evidence groups come from the ledgers. The short descriptions below
condense the inclusion, scope and accepted_answer fields.
"""
import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "release/reproduce"))
import redux_survey as rs  # noqa: E402

SECTIONS = REPO / "manuscript/sections"
ORIGINAL, OPEN = "Published", "---"
# rank: (citation key, which items count, which answer earns credit)
PAPERS = {
    16: ("yue2026taught", "Unflagged items and 85 replacements", "Each in turn"),
    38: ("tao2026latentcommbench", "Drops no-answer items and missing keys", "Proposed if supplied"),
    52: ("susanto2026accuracy", "Unflagged accounting items", "Published, undisputed"),
    7: ("wu2026draftkv", "Drops no-answer items and expert flags", "Proposed, else published"),
    41: ("molfese2025right", "All items", ORIGINAL),
    50: ("faria2025sample", "First 3,000 in subject order", ORIGINAL),
    2: ("lin2026hybridrecast", "Internal protocol", OPEN),
    3: ("li2026jev", OPEN, OPEN),
    6: ("zhuang2026roleplaying", "30 subjects", OPEN),
    8: ("zukowska2026stress", "Held-out items", OPEN),
    15: ("chen2026selfevolve", "50 from each of ten subjects", OPEN),
    18: ("rastogi2026aryabhata", "School and college science and math", OPEN),
    21: ("zhang2026domainpilot", "57 subjects", OPEN),
    27: ("zhang2026youtuvl", OPEN, OPEN),
    35: ("xie2025rmoa", OPEN, OPEN),
    36: ("zheng2026qlora", OPEN, OPEN),
    39: ("zhang2026turingllm", "57 subjects", OPEN),
    40: ("wang2026continual", "Subjects other than law", OPEN),
    43: ("clavie2025readbench", "Up to 35 sampled per subject", ORIGINAL),
    45: ("leang2025comat", "Mathematics subjects", OPEN),
    46: ("ranaldi2025quasar", "Mathematics subjects", OPEN),
    47: ("pinhanez2025nondeterminism", OPEN, OPEN),
    53: ("parekh2026profil", "Held-out items, 57 subjects", OPEN),
}
GROUPS = [("replayed", "Replayed from released responses"), ("text", "Settled by the text"),
          ("linked code", "Settled with linked code"),
          ("open", "Insufficient evidence to establish both rules")]
MARK = {"stated": "", "NR": "", "derived": "$^a$", "dataset": "$^b$", "code": "$^c$"}


def survey_table():
    sample = rs.main_sample(rs.read(rs.STUDY, "redux_survey.csv"))
    rows = {int(r["rank"]): r for r in sample}
    assert set(rows) == set(PAPERS)
    out = [r"\begin{table*}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{2pt}",
           r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrlrll@{}}", r"\toprule",
           r"Paper & Page & Reported & Items & Which items count & Which key earns credit\\"]
    for basis, title in GROUPS:
        chosen = [k for k in sorted(rows) if rs.BASIS[rows[k]["support"]] == basis]
        out += [r"\midrule", rf"\multicolumn{{6}}{{@{{}}l}}{{\emph{{{title}}} ({len(chosen)})}}\\"]
        for k in chosen:
            r, (key, items, answer) = rows[k], PAPERS[k]
            assert (answer == OPEN) == (basis == "open")
            unit = {"error %": r"\% error", "accuracy fraction": "",
                    "reported image versus text change": " (change)"}.get(r["metric"], r"\%")
            score = r["score"].replace("−", "$-$") + unit
            count = f"{int(r['n']):,}" + MARK[r["count_basis"]] if r["n"] else OPEN
            out.append(rf"\citet{{{key}}} & {r['page']} & {score} & {count} & {items} & {answer}\\")
    s = rs.survey()
    assert s["basis"] == {"open": 16, "linked code": 4, "text": 2, "replayed": 1}
    return out + [
        r"\bottomrule", r"\end{tabular*}",
        r"\caption{One English Redux result from each of 23 papers, with its PDF page. Scores use different "
        r"systems, subsets and units and should not be compared. A dash marks what we could not establish. "
        r"$^a$Derived. $^b$Dataset size. $^c$From code.}",
        r"\label{tab:survey}", r"\end{table*}"]


def replay_table():
    out = [r"\begin{table}[tp]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{2pt}",
           r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrrr@{}}", r"\toprule",
           r"& \multicolumn{2}{c}{Errors} & \multicolumn{2}{c}{Credit} & \multicolumn{2}{c}{Change (pp)}\\",
           r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}",
           r"Model & Pub. & Prop. & Gain & Loss & Replace & Omit\\", r"\midrule"]
    for r in rs.read(rs.STUDY, "redux_survey_replay.csv"):
        out.append(f"{rs.TABLE[r['model']][0]} & {r['original_errors']} & {r['corrected_errors']} & {r['gains']} & "
                   f"{r['losses']} & $+{float(r['accuracy_delta_pp']):.2f}$ & "
                   rf"$+{float(r['filter_vs_original_pp']):.2f}$\\")
    s = rs.replay_summary()
    out += [r"\midrule",
            f"All twelve & & & {s['gains']} & {s['losses']} & $+{s['replace_keys_pp']['mean']:.2f}$ & "
            rf"$+{s['omit_items_pp']['mean']:.2f}$\\"]
    return out + [
        r"\bottomrule", r"\end{tabular*}",
        r"\caption{Regrading the responses released by \citet{yue2026taught}. Errors are out of 5,406 under "
        r"published and proposed keys. Omit drops the 85 items with a new key. The last row averages changes.}",
        r"\label{tab:survey-replay}", r"\end{table}"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    apply = ap.parse_args().apply
    stale = []
    for name, rows in (("tab_survey.tex", survey_table()), ("tab_survey_replay.tex", replay_table())):
        text, path = "\n".join(rows) + "\n", SECTIONS / name
        if apply:
            path.write_text(text, encoding="utf-8", newline="\n")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(name)
    if stale:
        raise SystemExit("Run with --apply: " + ", ".join(stale))
    print("Survey tables match release/study")


if __name__ == "__main__":
    main()
