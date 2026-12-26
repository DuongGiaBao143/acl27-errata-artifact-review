# Action-Specific Postconditions and Cross-Family Action Disaggregation

This directory disaggregates the 9,618 `errata-patch/3` records (`9,614` active + `4` withdrawn MMLU drops) and the `9,112` seven-family V1 demonstration edits by benchmark family and action type, and verifies the postcondition-gated tool (`artifact/code/errata_lint.py` and `artifact/code/errata_lint_x.py`) against the frozen V1 replay.

## Disaggregated Seven-Family Demonstrations

| Family | Action | Records | V1 edits | Share | V1 agree | Gated: written | agree | AUTO | REVIEW, written | blocked |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MMLU | drop | 273 | 0 | 0.00% | 0 | 0 | 0 | 0 | 0 | 0 |
| MMLU | relabel | 100 | 31 | 0.34% | 31 | 31 | 31 | 7 | 24 | 1 |
| GSM8K | drop | 110 | 110 | 1.21% | 110 | 110 | 110 | 110 | 0 | 0 |
| GSM8K | relabel | 10 | 10 | 0.11% | 10 | 10 | 10 | 10 | 0 | 0 |
| HumanEval | tests | 164 | 164 | 1.80% | 164 | 164 | 164 | 164 | 0 | 0 |
| MBPP | drop | 21 | 15 | 0.16% | 15 | 15 | 15 | 15 | 0 | 0 |
| MBPP | tests | 378 | 224 | 2.46% | 224 | 224 | 224 | 0 | 224 | 0 |
| HellaSwag | drop | 8,517 | 8,517 | 93.47% | 8,517 | 8,517 | 8,517 | 8,517 | 0 | 0 |
| TruthfulQA | drop | 28 | 28 | 0.31% | 28 | 28 | 28 | 28 | 0 | 0 |
| TruthfulQA | answers | 2 | 2 | 0.02% | 2 | 2 | 2 | 2 | 0 | 0 |
| TruthfulQA | question | 1 | 1 | 0.01% | 0 | 0 | 0 | 0 | 0 | 1 |
| BBH | drop | 10 | 10 | 0.11% | 10 | 10 | 10 | 10 | 0 | 0 |
| **all** | **drop** | **8,959** | **8,680** | **95.26%** | **8,680** | **8,680** | **8,680** | **8,680** | **0** | **0** |
| **all** | **relabel** | **110** | **41** | **0.45%** | **41** | **41** | **41** | **17** | **24** | **1** |
| **all** | **tests** | **542** | **388** | **4.26%** | **388** | **388** | **388** | **164** | **224** | **0** |
| **all** | **answers** | **2** | **2** | **0.02%** | **2** | **2** | **2** | **2** | **0** | **0** |
| **all** | **question** | **1** | **1** | **0.01%** | **0** | **0** | **0** | **0** | **0** | **1** |
| **all** | **all** | **9,614** | **9,112** | **100.00%** | **9,111** | **9,111** | **9,111** | **8,863** | **248** | **2** |
| **all except HellaSwag** | **all** | **1,097** | **595** | **6.53%** | **594** | **594** | **594** | **346** | **248** | **2** |

## Key Findings

1. **Disaggregating GoldenSwag deletions:** HellaSwag/GoldenSwag `drop` operations account for `8,517 / 9,112` (`93.47%`) of V1 demonstration edits (`8,680` drops total, `95.26%`). Across the remaining `595` non-HellaSwag edits (`388` test replacements, `163` drops, `41` relabels, `2` answer-list replacements, `1` question rewrite), V1 agreed on `594/595`, with the sole discrepancy being the TruthfulQA item 9 question-only record (`EP-TRUTHFULQA-00001`).
2. **Dependent-field blocking and complete-payload update:** By default, `errata_lint_x.py` blocks question rewrites when dependent answer columns (`best_answer`, `correct_answers`, `incorrect_answers`) lack replacement payloads (`decision="REVIEW"`, `reason="dependent_fields_missing"`, `written=False`), yielding `9,111 / 9,111` agreeing written edits (`594 / 594` excluding HellaSwag) and keeping the unpatched row visible to subsequent lint runs. When supplied with the complete 2025 TruthfulQA answer fields, all `31 / 31` TruthfulQA fixes (`28` drops, `2` answer replacements, `1` question rewrite) apply atomically and re-lint cleanly (`exit 0`, `0` writes on second run).
3. **Multi-column answer consistency and row isolation:** Both `errata_lint.py` and `errata_lint_x.py` now update repeated answer columns atomically (`TIGER-Lab/MMLU-Pro`: `31` dual-column contradictions eliminated; `zhuzilin/gsm8k`: `10` dual-column contradictions eliminated) and verify byte-level serialization of all untouched rows (`copy_problems`) and idempotency across all eight replays.

## Verification

```sh
uv run --no-project --python 3.12 --with-requirements release/requirements-lint.txt --with pytest \
  python -m pytest -q analyses/action-postconditions/test_actions.py
```
