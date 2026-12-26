"""Freeze the blind judgments before reconciliation. Requires only the private blind packet."""

import json
from collections import Counter

from build_errata_counts import PRIVATE, RESULTS_DIR, read_csv, write_csv

LETTERS = "ABCD"
MAP_FIELDS = [f"english_{letter}_maps_to" for letter in LETTERS]
REVIEWER = "OpenAI Codex (GPT-6 assistant), independent bilingual second pass"


def private(name):
    return json.loads((PRIVATE / name).read_text(encoding="utf-8-sig"))


def reviews():
    items = {}
    for lang, files in [("zh", ["pass2_zh.json"]), ("ko", ["pass2_ko_first.json", "pass2_ko_last.json"])]:
        source = private(f"blind_{lang}.json")
        readings = [r for file in files for r in private(file)]
        by_id = {r["source_id"]: r for r in readings}
        assert len(readings) == len(by_id) == len(source) and set(by_id) == {item["source_id"] for item in source}
        for item in source:
            uid = item["source_id"]
            r = by_id[uid]
            assert r["config_language"] == lang and len(r["map"]) == 4
            assert all(v in [*LETTERS, "?", "-"] for v in r["map"])
            assert r["stem"] in {"equivalent", "non_equivalent", "unresolved"}
            assert r["selected"] is None or 0 <= r["selected"] < len(item["candidates"])
            assert r["rationale"].strip()
            items[lang, uid] = item, r
    return items


def check_selection(index, target):
    if not index:
        return "no_selection"
    if target == "":
        return "unresolved"
    return "confirmed_row" if int(index) == target else "different_row"


def check_permutation(raw, row_check, mappings):
    if not raw or row_check != "confirmed_row":
        return "not_comparable"
    predicted = ["no_equivalent" if n is None or n < 0 else LETTERS[n] for n in json.loads(raw)]
    assert len(predicted) == 4
    if any(gold != "unresolved" and gold != pred for gold, pred in zip(mappings, predicted)):
        return "differs_on_verified_component"
    return "partially_verified" if "unresolved" in mappings else "agrees"


def main():
    items = reviews()
    public = {}
    for lang in ("ko", "zh"):
        for line in (PRIVATE / f"packet_public_{lang}.txt").read_text(encoding="utf-8-sig").splitlines():
            uid, evidence = line.split("|", 1)
            assert (lang, uid) not in public and evidence.strip()
            public[lang, uid] = evidence
    assert public.keys() == items.keys()
    rows = []
    for q in read_csv(RESULTS_DIR / "manual_review_queue.csv"):
        item, r = items[q["config"][:2].lower(), q["source_id"]]
        copy, = [c for c in item["copies"] if c["config"] == q["config"] and c["dataset"] == q["dataset"]]
        assert copy["case_number"] == int(q["case_number"])
        selected = r["selected"]
        maps = [{"?": "unresolved", "-": "no_equivalent"}.get(v, v) for v in r["map"]]
        unknown = [ch for ch, v in zip(LETTERS, maps) if v == "unresolved"]
        if r["stem"] == "unresolved":
            unknown.insert(0, "stem")
        if selected is None:
            unknown.insert(0, "row")
        field_order = ("case_number", "source_id", "dataset", "config", "policies", "fix", "english_file",
                       "english_row_0based", "translation_file", "english_corrected_option")
        row = {k: q[k] for k in field_order}
        row.update(candidate_rows_0based=json.dumps(copy["rows"]), reviewer=REVIEWER,
                   translation_row_0based=copy["rows"][selected] if selected is not None else "",
                   row_identity="confirmed" if selected is not None else "unresolved",
                   stem_equivalence=r["stem"], **dict(zip(MAP_FIELDS, maps)),
                   verified_target_option=maps[LETTERS.index(q["english_corrected_option"])] if q["fix"] == "relabel" else "",
                   unresolved_components=",".join(unknown), review_status="unresolved" if unknown else "resolved",
                   review_evidence=public[q["config"][:2].lower(), q["source_id"]])
        for method in ("id","lint_0.62","lint_0.65"):
            locator = method + "_row_0based"
            row[locator] = q[locator]
            row_check = check_selection(q[locator], row["translation_row_0based"])
            row[method + "_row_check"] = row_check
            if method.startswith("lint"):
                permutation = method + "_permutation"
                row[permutation] = q[permutation]
                row[method + "_option_check"] = check_permutation(q[permutation], row_check, maps)
        rows.append(row)
    assert len({(r["source_id"],r["dataset"],r["config"]) for r in rows}) == len(rows) == 196
    assert Counter(r["config"] for r in rows) == {"ko":58, "KO-KR":58, "zh":40, "ZH-CN":40}
    assert {int(r["case_number"]) for r in rows} == set(range(1, 197))
    write_csv(RESULTS_DIR / "manual_review_results_pass2.csv", rows)
    print(Counter(r["review_status"] for r in rows))


if __name__ == "__main__":
    main()
