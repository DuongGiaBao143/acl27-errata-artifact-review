"""Render the appendix sensitivity paragraph from archived comparison outputs."""
import argparse
import json
from pathlib import Path

import pandas as pd


def render(results, output):
    summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
    copies = pd.read_csv(results / "copies.csv")
    changed = copies.loc[copies.common_changed_label]
    if changed["copy"].tolist() != ["ellamind/gsm8k-platinum-multilingual"]:
        raise ValueError("The identity of a changed classification needs editorial review")
    row = changed.iloc[0]
    mmlu = copies.loc[copies.family.eq("mmlu")].set_index("copy", verify_integrity=True)
    stem = mmlu.loc["TIGER-Lab/MMLU-STEM"]
    spanish = mmlu.loc["amias-mx/mmlu-redux-2.0-spanish"]
    restricted = summary["common"]["inclusion_rule_only"]
    if restricted["changed_decisions"]:
        raise ValueError("Review the inclusion sensitivity before describing the decisions as unchanged")
    built, post = summary["built"], summary["post"]
    text = (
        r"\paragraph{Common removal test.} As a sensitivity analysis, we tested for preferential removal "
        f"within each of {summary['common']['tests']} dataset configurations using a one-sided Fisher test "
        r"and a single Holm correction ($p_{\mathrm{Holm}}<.05$). "
        "Harness tasks loading a copy inherited its removal decision. "
        f"Restricting the Holm correction to the {restricted['tests']} configurations whose source "
        f"met the census inclusion rule preserved every decision ({restricted['passing']} passed). "
        f"Primary credit changed in {summary['all_rows']['common_changed_credit']} of "
        f"{summary['all_rows']['n']} census rows. Only Ellamind's multilingual GSM8K-Platinum copy "
        f"crossed the carrying threshold, from {100*row.published:.2f}\\% to {100*row.common:.2f}\\%. "
        "Five small configurations omitted many unflagged items as well as every prescribed drop. "
        "Their removals received no credit after joint adjustment. "
        f"The Built count fell from {built['published']} to {built['common']} of {built['n']}. "
        f"All {summary['ordinary']['n']} Other entries kept their classifications "
        f"({post['common']}/{post['n']} Post under the formula). "
        "Keeping the original MMLU pooling and credit weights while changing only the test and "
        "its adjustment yielded the same single classification change. "
        f"Under the common test, wrong-key credit was {100*stem.common:.2f}\\% for MMLU-STEM "
        f"and {100*spanish.common:.0f}\\% for Spanish Redux. On all records, Spanish Redux fell "
        f"from {100*spanish.published_all:.2f}\\% to {100*spanish.common_all:.0f}\\%.\n"
    )
    output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.results, args.output)
