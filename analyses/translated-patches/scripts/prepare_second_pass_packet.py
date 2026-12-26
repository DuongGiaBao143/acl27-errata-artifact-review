"""Build the private local reader for cases left open after reconciliation."""

import json
from collections import defaultdict
from html import escape

from build_errata_counts import RESULTS_DIR, read_csv
from record_second_pass import LETTERS, PRIVATE, reviews


PARTS = ("Stem", *LETTERS)
LANGUAGES = {"zh": "Chinese", "ko": "Korean"}
OUTPUT = PRIVATE / "unresolved_pass2.html"
STYLE = """
* { box-sizing: border-box }
body { max-width: 78rem; margin: 0 auto; padding: 2rem clamp(1rem,4vw,3rem);
       font: 1rem/1.5 system-ui,sans-serif; color: #192b35; background: #fafaf7 }
h1,h2,h3 { line-height: 1.2; color: #153c40 }
h1 { margin: .3rem 0; font-size: clamp(1.8rem,4vw,2.7rem) }
h2 { margin: 0; font-size: 1.65rem }
h3 { margin: 1.5rem 0 .55rem; font-size: 1.12rem }
a { color: #075d67 }
nav { margin: 1.5rem 0; background: #edf3f1; padding: 1rem 1.3rem }
nav ul { padding-left: 1.3rem; columns: 2; margin: .5rem 0 }
nav li { break-inside: avoid; margin: .3rem 0 }
article { background: white; border: 1px solid #cdd8d6; border-radius: .55rem;
          padding: clamp(1rem,3vw,2rem); margin: 1.5rem 0 2.25rem }
.meta,.decision,.score { margin: 1rem 0; padding: .7rem 1rem; overflow-wrap: anywhere }
.meta { background: #f4f6f4 } .meta p,.decision p,.score p { margin: .25rem 0 }
.decision { background: #fff4d6; border-left: .25rem solid #987130 }
.score { background: #e9f2f5 }
.tablebox { overflow-x: auto }
table { border-collapse: collapse; width: 100%; margin-bottom: .7rem }
th,td { text-align: left; vertical-align: top; border: 1px solid #d6dfdc; padding: .55rem .65rem }
thead th { background: #edf3f1 }
.readings { table-layout: fixed }
.readings th:first-child { width: 4rem }
.readings td { white-space: pre-wrap; overflow-wrap: anywhere }
summary { cursor: pointer; padding: .4rem 0; font-weight: 650 }
.case-label { font-weight: 650; color: #47635e; margin: 0 0 .25rem }
.back { display: inline-block; margin-top: .7rem }
@media(max-width:42rem){ nav ul {columns:1} .readings th:first-child{width:3rem} td,th{padding:.35rem} }
@media print { body{background:white;padding:0} nav,.back{display:none} article{break-before:page;border:0;padding:0} tr{break-inside:avoid} }
"""


def e(value):
    return escape(str(value), quote=True)


def private_aids():
    path = PRIVATE / "packet_aids.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def five(values, uid, description):
    if not isinstance(values, list) or len(values) != 5 or not all(
        isinstance(v, str) and v.strip() for v in values
    ):
        raise ValueError(f"{uid}: missing complete {description}")
    return values


def cell_table(headers, lines):
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{e(v)}</td>" for v in line) + "</tr>" for line in lines)
    return f'<div class="tablebox"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def reading_table(uid, raw, gloss, language):
    raw = five(raw, uid, f"{language} text")
    gloss = five(gloss, uid, f"Vietnamese reading of {language} text")
    code = {"English": "en", "Chinese": "zh", "Korean": "ko"}[language]
    rows = "".join(
        f'<tr><th scope="row">{part}</th><td lang="{code}">{e(original)}</td>'
        f'<td lang="vi">{e(reading)}</td></tr>'
        for part, original, reading in zip(PARTS, raw, gloss)
    )
    return ('<table class="readings"><thead><tr><th scope="col">Part</th>'
            f'<th scope="col">{language} source text</th><th scope="col">Vietnamese reading</th>'
            f'</tr></thead><tbody>{rows}</tbody></table>')


def render_packet(items, final_rows, frozen_rows, ledger, aids):
    references = {int(r["case_number"]): r for r in final_rows if r.get("case_number")}
    frozen = {int(r["case_number"]): r for r in frozen_rows}
    required = {cid for cid, row in references.items() if row["review_status"] == "unresolved"}
    if required - frozen.keys():
        raise ValueError(f"Missing frozen cases {sorted(required - frozen.keys())}")

    # An alternative row can itself have been read as the matching text for another item.
    known_gloss = {}
    for (language, _), (item, vote) in items.items():
        if vote["selected"] is not None and vote.get("gloss_target"):
            known_gloss[language, tuple(item["candidates"][vote["selected"]])] = vote["gloss_target"]
    eligible = defaultdict(list)
    for row in ledger:
        eligible[row["source_id"], row["dataset"], row["config"]].append(row)

    cards, shown = [], set()
    for (language, uid), (item, vote) in sorted(items.items()):
        copies = sorted(item["copies"], key=lambda copy: copy["case_number"])
        case_ids = [copy["case_number"] for copy in copies]
        pending = required.intersection(case_ids)
        if not pending:
            continue
        if shown & pending:
            raise ValueError(f"{uid}: repeated open case")
        shown.update(pending)
        extra = aids.get(f"{language}:{uid}", {})
        question = extra.get("question_vi") or vote.get("question_vi")
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"{language} {uid}: missing Vietnamese decision question")
        lang = LANGUAGES[language]
        anchor = f"case-{case_ids[0]}"
        case_text = ", ".join(map(str, case_ids))
        section = [f'<article id="{anchor}"><p class="case-label">{lang} · Cases {case_text}</p>'
                   f'<h2>{e(uid)}</h2>',
                   '<div class="decision"><b>Question for the reviewer</b>'
                   f'<p lang="vi">{e(question)}</p></div>']

        identities = []
        scores = []
        for copy in copies:
            cid = copy["case_number"]
            ref, vote_row = references[cid], frozen[cid]
            key = (uid, copy["dataset"], copy["config"])
            if (ref["source_id"], ref["dataset"], ref["config"]) != key:
                raise ValueError(f"Wrong reference for case {cid}")
            correction = vote_row["fix"]
            if correction == "relabel":
                correction += f' to English {vote_row["english_corrected_option"]}'
            identities.append((cid, copy["dataset"], copy["config"], correction, ref["review_status"],
                               ref["reference_row_0based"] or "Undetermined",
                               ref["verified_target_option"] or "—"))
            scores.extend((cid, r["policy"], r["threshold"], r["id_only_outcome"], r["lint_outcome"])
                          for r in eligible[key])
        section.append(cell_table(("Case", "Dataset", "Config", "English erratum", "Review status",
                                   "Reference row (0-based)", "Reconciled target option"), identities))
        notes = list(dict.fromkeys(references[c]["reconciliation_note"] for c in case_ids if c in pending))
        section.append('<h3>Reconciliation</h3>' + "".join(f'<p>{e(note)}</p>' for note in notes))
        evidence = list(dict.fromkeys(references[c]["review_evidence"] for c in case_ids if c in pending))
        section.extend(f'<p>{e(note)}</p>' for note in evidence if note and note not in notes)

        score_pending = any("unresolved_edit" in (s[3], s[4]) for s in scores)
        if score_pending:
            impact = "At least one eligible edit is still ungraded. The decision may change its classification."
        elif scores:
            impact = "All listed eligible outcomes already have a classification under the current reference."
        else:
            impact = "Neither copy has an eligible row in the paired scoring ledger."
        section.append(f'<div class="score"><b>Scoring impact</b><p>{impact}</p></div>')
        if scores:
            section.append('<details><summary>Eligible policy and threshold outcomes</summary>'
                           + cell_table(("Case", "Policy", "Threshold", "ID-only", "LINT"),
                                        sorted(scores, key=lambda s: (s[0], s[1], s[2])))
                           + '</details>')
        section.append('<h3>English source</h3><div class="meta">')
        for cid in case_ids:
            row = frozen[cid]
            section.append(f'<p>Case {cid} · {e(row["english_file"])} · row {e(row["english_row_0based"])} (0-based)</p>')
        section.append('</div>')
        section.append(reading_table(uid, item["english"], extra.get("gloss_en") or vote["gloss_en"], "English"))

        for n, raw in enumerate(item["candidates"]):
            selected = [str(c["case_number"]) for c in copies
                        if str(c["rows"][n]) == str(references[c["case_number"]]["reference_row_0based"])]
            heading = "Reconciled target row" if len(selected) == len(copies) else "Candidate target row"
            if len(item["candidates"]) > 1:
                heading += f" · candidate {n + 1} of {len(item['candidates'])}"
            section.append(f'<h3>{heading}</h3><div class="meta">')
            for c in copies:
                section.append(f'<p>Case {c["case_number"]} · {e(c["translation_file"])}'
                               f' · row {e(c["rows"][n])} (0-based)</p>')
            section.append('</div>')
            gloss = extra.get("candidates", {}).get(str(n))
            if not gloss and n == vote["selected"]:
                gloss = vote.get("gloss_target")
            if not gloss:
                gloss = known_gloss.get((language, tuple(raw)))
            section.append(reading_table(f"{uid} candidate {n + 1}", raw, gloss, lang))
        section.append('<a class="back" href="#index">Return to case index</a></article>')
        link = f'<li><a href="#{anchor}">{lang} · {e(uid)} · {case_text}</a></li>'
        cards.append((score_pending, case_ids[0], link, "\n".join(section)))
    if required != shown:
        raise ValueError(f"Missing open cases {sorted(required - shown)}")
    cards.sort(key=lambda card: (not card[0], card[1]))
    index = '<nav id="index" aria-label="Case index"><b>Case index</b>'
    for priority, title in [(True, "Cases with an ungraded edit"), (False, "Other open text comparisons")]:
        links = "".join(link for score_pending, _, link, _ in cards if score_pending == priority)
        if links:
            index += f"<h3>{title}</h3><ul>{links}</ul>"
    index += "</nav>"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Unresolved second-pass comparisons</title><style>{STYLE}</style></head><body>'
            '<main><h1>Unresolved second-pass comparisons</h1>'
            f'<p>{len(required)} unresolved copy-level cases across {len(cards)} source and language pairs. '
            'Each pair groups copies with identical English and translated text. '
            'Answer the Vietnamese question using the case numbers and option letters shown. '
            'Vietnamese readings are provided for comparison.</p>'
            '<p lang="vi">Hãy đối chiếu câu hỏi và từng phương án ở hai ngôn ngữ có cùng nghĩa hay không. '
            'Việc xác minh đáp án đúng về mặt khoa học nằm ngoài phần đối chiếu này. '
            'Khi trả lời, hãy ghi số ca và chữ cái của phương án liên quan.</p>'
            + index + "\n".join(section for _, _, _, section in cards) + '</main></body></html>')


def main():
    document = render_packet(reviews(), read_csv(RESULTS_DIR / "reference_reconciled.csv"),
                             read_csv(RESULTS_DIR / "manual_review_results_pass2.csv"),
                             read_csv(RESULTS_DIR / "paired_ledger.csv"), private_aids())
    OUTPUT.write_text(document, encoding="utf-8")
    print(f"Wrote {OUTPUT.name} with {document.count('<article ')} source/language pairs.")


if __name__ == "__main__":
    main()
