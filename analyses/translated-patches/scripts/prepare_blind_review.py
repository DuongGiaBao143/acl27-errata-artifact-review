"""Extract only raw stems, ordered choices and locators for independent bilingual reading."""

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS, PRIVATE, RESULTS_DIR, read_csv

LOCATORS = ("positional_row_0based", "translation_row_0based", "id_row_0based",
            "lint_0.62_row_0based", "lint_0.65_row_0based")


@lru_cache(None)
def raw_file(name):
    path = DEFAULT_RESULTS.parent / name
    return read_csv(path) if path.suffix == ".csv" else pq.read_table(path).to_pylist()


def excerpt(name, index):
    row = raw_file(name)[int(index)]
    if "Question" in row:
        return [row["Question"], *(row[k] for k in "ABCD")]
    options = row["choices"] if "choices" in row else [row["option_" + k] for k in "abcd"]
    assert len(options) == 4
    return [row["question"], *options]


def main():
    groups = defaultdict(list)
    for r in read_csv(RESULTS_DIR / "manual_review_queue.csv"):
        groups[r["config"][:2].lower(), r["source_id"]].append(r)
    by_language = defaultdict(list)
    for (language, uid), copies in sorted(groups.items()):
        assert len(copies) == 2 and len({r["dataset"] for r in copies}) == 2
        item = None
        locators = []
        for r in copies:
            indices = sorted({int(r[k]) for k in LOCATORS if r[k]})
            english = excerpt(r["english_file"], r["english_row_0based"])
            candidates = [excerpt(r["translation_file"], i) for i in indices]
            content = dict(source_id=uid, english=english, candidates=candidates)
            if item is not None and item != content:
                raise ValueError(f"Copies differ at {uid} ({language})")
            item = content
            locators.append(dict(case_number=int(r["case_number"]), dataset=r["dataset"],
                                 config=r["config"], translation_file=r["translation_file"], rows=indices))
        by_language[language].append(dict(**item, copies=locators))
    assert {lang: len(rows) for lang, rows in by_language.items()} == {"zh": 40, "ko": 58}
    PRIVATE.mkdir(exist_ok=True)
    for language, rows in by_language.items():
        (PRIVATE / f"blind_{language}.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
