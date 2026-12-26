# Census of benchmark copies and Global-MMLU-Lite coverage

## Findings

Of the 47 post-release copies, 27 could draw on MMLU annotations, six were GSM8K training-format derivations, and 14 could directly copy a corrected release. The sole positive occurred in the first group. Under the primary definition, adding the five copies built on an update gives three carriers among 52 copies.

Section 5.1 reports four tests of flagged-item removal in Global-MMLU-Lite. Appendix A gives the Redux overlap, aggregation rules and subset-aware interpretation. The subset-aware threshold was chosen post hoc.

## Tables

**47 Post entries by what adoption required** (carrying / copies)

| Group | Count | Macros |
|---|---:|---|
| Apply Redux annotations to MMLU | 1/27 | `\XPostAnnotK/\XPostAnnotN` |
| Update a GSM8K training-format derivation | 0/6 | `\XPostTfK/\XPostTfN` |
| Copy a released update (5 GSM8K, 1 TruthfulQA, 3 HumanEval, 4 MBPP, 1 HellaSwag) | 0/14 | `\XPostDlK/\XPostDlN`, `\XPostDlGsm`, `\XPostDlTqa`, `\XPostDlSucc` |
| All Post | 1/47 | `\XPostK/\XPostN` |

**Error-fix vs successor**

| Type | Post | Other, all dates |
|---|---:|---:|
| Error fixes (MMLU 27, GSM8K 11, TruthfulQA 1, BBH 0 Post) | 1/39 | 1/97 |
| Successor benchmarks | 0/8 | 0/23 |
| Total | 1/47 | 1/120 |

**52-copy post-release view** (primary rule): 5/52 started from an update (`\XPostBuiltN/\XPostAllN`); 2/5 of those carry
(`\XBuiltK/\XBuiltN`; 3/5 under the 373-record rule, `\XBuiltAllK`); 1/47 of the rest; 3/52 overall (`\XPostAllK`),
including Lite. Narrower training-format view: 1/41 (`\TfPostEvalK/\TfPostEvalN`).

**Lite overlap** (n / kept / expected at 198/5,330; wrong-key n / kept)

| Scope | Row | n | kept | exp. | WK n | WK kept |
|---|---|---:|---:|---:|---:|---:|
| uid in Redux 1.0 & 2.0 | flagged by both | 274 | 1 | 10.2 | 77 | 0 |
| | flagged by 1.0 only (withdrawn) | 4 | 0 | 0.1 | 0 | 0 |
| | flagged by 2.0 only | 0 | 0 | 0.0 | 0 | 0 |
| | ok in both | 2,702 | 99 | 100.4 | 0 | 0 |
| Redux-1.0 subject, no joined row | flagged by 2.0 | 1 | 0 | 0.0 | 0 | 0 |
| | ok in 2.0 | 19 | 0 | 0.7 | 0 | 0 |
| Subject audited by 2.0 only | flagged | 95 | 0 | 3.5 | 23 | 0 |
| | ok | 2,605 | 99 | 96.8 | 0 | 0 |
| Platinum reject | | 3 | 0 | 0.1 | 0 | 0 |
| **Total** | | **5,703** | 199 | | **100** | **0** |

**Four Lite tests (74-test Holm family)**: unstratified OR 14.35, p .002; difficulty 13.12, p .080; subject 15.08, p .014;
subject × difficulty 16.12, p .042. Context only: difficulty from corrected keys 13.71, unadjusted p < .001.
Observed vs expected: 1 vs 13.9 of 373 flags (majority rule); 0 vs 3.7 of 100 wrong-key items (present in ≥1 configuration).

## Lite attribution verdict

Lite's omission of flagged items is non-random: it keeps 1 of 373 flags against 13.9 expected and none of the 100
wrong-key items against 3.7, and three of the four Holm-adjusted tests fall below .05 (the fourth, .080, stratifies on a
difficulty measure that the wrong keys inflate). Global-MMLU's 2,850-item annotation pool contains 107/373 flagged items and 1,606/5,330 ok items (p = .60).
Within the pool, Lite keeps 1 of 107 flagged items (13.2 expected). Lite retains 1/274 flags shared by the two Redux
releases and 0/95 flags in subjects outside Redux 1.0. This establishes that omission extends beyond Redux 1.0's scope.
The source of the selection remains unknown. The [57-subject breakdown](lite_subject_coverage.csv) shows that the 400
English Lite items cover 43 subjects with 2–42 items each. No released field records the reason for an omission, and neither card mentions Redux
or a quality filter. **Documented Redux adoption is therefore unconfirmed**: the snapshot is consistent with use of
Redux 2.0 (four months before Lite) or with Global-MMLU's own undocumented translation/review step discarding the same
items — which would itself be an uncoordinated parallel repair.

## Reproduction

From a fresh snapshot (`python3 verify_snapshot.py`) and the current repository, with Python 3.12 + `artifact/requirements-cached.txt`:
```
cd artifact
python code/harness_compare.py
python code/final_consolidation.py      # Part A asserts; results/census_breakdown.csv
python code/lite_overlap.py             # Part B: lite_overlap.{csv,json} and lite_subject_coverage.csv under results/
python code/make_tables.py              # regenerates several tables; inspect changes in a working copy
python code/make_numbers.py             # requires results/lite_overlap.json
cd ../manuscript && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```
Result: `numbers.tex` and `tab_xfam.tex` byte-identical to the committed versions.
