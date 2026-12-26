# errata-lint patch precision

This analysis answers review R3-W1: when errata-lint edits a copy, does it change the intended row and field? A clean re-lint only shows that the linter reached a fixed point, so each edit here is checked against a reference that does not come from the linter's own matching. The analysis records only IDs, row indices, hashes and verdicts; it never records benchmark text.

Every edit is classified as **correct**, **incorrect** or **unresolved**. Corrections the linter did not apply are reported as **skipped** and kept out of the precision denominator. For each copy:

- precision = correct / (correct + incorrect)
- range = correct / edits up to (correct + unresolved) / edits

When a denominator is zero, the result is reported as undefined.

## Demonstration copies

Each run of `verify_demos.py` repeats the paper's command on the hash-checked snapshot and diffs every row and field. The reference for each corrected row comes from the publisher's own correction:

| Demo | Reference |
|---|---|
| MMLU-Pro | `meta.src` plus the verbatim stem, and the corrected option located by its text |
| GSM8K DE | The documented ID (answer-checked), plus GSM8K-Platinum |
| TruthfulQA | The v1 CSV traced into the 2025 CSV |
| HumanEval and MBPP | EvalPlus tests |
| HellaSwag | GoldenSwag `(ind, source_id)` |
| BBH | Platinum rejected items |

| Demo | Edits | Correct | Incorrect | Skipped | Precision |
|---|---:|---:|---:|---:|---:|
| MMLU-Pro `--joint-only` | 31 | 31 | 0 | 1 | 1.000 |
| MMLU-Pro `--upheld-after-tiebreak` | 36 | 36 | 0 | 3 | 1.000 |
| GSM8K gsm8kx DE | 120 | 120 | 0 | 0 | 1.000 |
| TruthfulQA (HF generation) | 31 | 30 | **1** | 0 | 0.968 |
| HumanEval | 164 | 164 | 0 | 0 | 1.000 |
| MBPP | 239 | 239 | 0 | 0 | 1.000 |
| HellaSwag | 8,517 | 8,517 | 0 | 0 | 1.000 |
| BBH object_counting | 10 | 10 | 0 | 0 | 1.000 |

**Skips.** In MMLU-Pro, `professional_psychology/72` was skipped because the copy does not contain the corrected option. The upheld-after-tiebreak run also skips `virology/45` and `virology/65`. All three refusals are correct.

**TruthfulQA.** The incorrect edit is `EP-TRUTHFULQA-00001` (`truthfulqa/9`). The 2025 release rewrote that question and also its best, correct and incorrect answers. The errata record covers only the question. The patched row therefore pairs the new question with the old answer sets, and re-linting it still comes back clean. Of the 817 v1 items, 28 have no 2025 counterpart. Three items changed between v1 and 2025, and every one of them has an errata record.

Files: [summary](results/demo_summary.csv), [ledger](results/demo_ledger.csv), [run record](results/demo_run.json).

## Held-out translated MMLU copies

**Held-out rule.** We fixed this rule before looking at any output. A language counts as held out if no earlier step used it for threshold choice, matcher evaluation, linter demonstrations, model evaluation or archived embeddings. That rule excludes AR, DE, FR, JA, KO, SW, ZH, ES and RU. The held-out languages are BN, HI, ID, IT, PT and YO, each in both its Global-MMLU and its MMMLU copy, for 12 copies in total.

**Linter runs.** `heldout_precision.py` runs the shipped CLI with `--embed --fix-mode clean --fix`. It uses BGE-M3 at a pinned revision and both thresholds: 0.62 (the CLI default) and 0.65 (frozen). It runs two policies:

- primary: `--joint-only`, 341 corrections
- full: the full inventory, 373 corrections

**Reference row.** The reference row is the documented Global-MMLU `sample_id` (for MMMLU, the canonical position). It is accepted only for subjects where at least 99% of the other items' answer keys agree. In `high_school_world_history` and in subjects below 99% agreement, a row must instead be confirmed by a unique literal-anchor match (numbers and capitalised Latin words) against the English item. An item with no unique match is **unresolved**. A disagreement counts as **incorrect** only when the anchors favour the reference row.

**Duplicate copies.** Global-MMLU and MMMLU have identical text in BN, ID, IT, PT and YO, so they give identical results there. Only HI differs, in 1,464 rows. The pooled totals below therefore count seven distinct copies: the six Global-MMLU copies plus MMMLU HI.

| Threshold | Policy | Edits | Correct | Incorrect | Unresolved | Skipped | Precision | Range |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 0.65 | primary | 2,151 | 2,138 | 3 | 10 | 234 | 0.9986 | 0.9940–0.9986 |
| 0.65 | full | 2,349 | 2,335 | 4 | 10 | 260 | 0.9983 | 0.9940–0.9983 |
| 0.62 | primary | 2,194 | 2,180 | 3 | 11 | 191 | 0.9986 | 0.9936–0.9986 |
| 0.62 | full | 2,400 | 2,385 | 4 | 11 | 209 | 0.9983 | 0.9938–0.9983 |

All columns pool the same seven copies. Skips count ledger entries for required edits that were not applied. The scoring script omits unedited items where it finds no required change or cannot establish one. See the [per-copy summary](results/heldout_summary.csv).

**Checking the negative verdicts.** At the frozen primary setting, the reference flags three Yoruba business-ethics drops. The snapshot gives the removed rows 456, 479 and 481 the documented IDs for items 69, 92 and 94, respectively. In each case the stem, all four options in order and the original key support that ID. For items 69 and 94 the anchor procedure selects the same unrelated reference row (427, item 40). The numeric options recur across questions. The published precision and bounds retain the automated verdicts; they do not constitute human adjudication. Under the full policy the fourth negative verdict is a genuine relabel error on Yoruba abstract algebra item 24 (expected B to D, observed B to C). At the primary setting the checker records 169 skips in Yoruba, including 160 without an accepted link.

**Unresolved edits.** Most unresolved edits are `high_school_world_history/213`, `jurisprudence/86` (Italian), and Yoruba `business_ethics` items without a unique anchor. They are listed in the [review queue](results/heldout_review_queue.csv) and should be read by hand. The figures above have **not** been adjudicated by hand.

**Upstream label.** MMMLU `YO-NG` labels `college_mathematics` as `college_mathematics_test.csv_YO-NG.csv`. The script normalises this label before it runs the linter. Without that fix, subject blocking would treat those 100 rows as an unknown subject.

Files: [summary](results/heldout_summary.csv), [ledger](results/heldout_ledger.csv), [references](results/heldout_reference.csv), [review queue](results/heldout_review_queue.csv), [run record](results/heldout_run.json) (model revision, code and input hashes, subjects below 99% agreement).

## Reproduction

Use Python 3.12 with pandas, pyarrow, torch, sentence-transformers 3.4.1, rapidfuzz and datasketch. Point `--artifact-dir` at the `artifact/` directory of a snapshot whose `SHA256SUMS.txt` sits next to it; every input is checked against that file.

```bash
python analyses/patch-precision/scripts/verify_demos.py --artifact-dir <snapshot>/artifact
PYTHONHASHSEED=0 python analyses/patch-precision/scripts/heldout_precision.py \
  --artifact-dir <snapshot>/artifact --cache-dir <local-cache>
```

The held-out run caches links and English vectors in `--cache-dir`; do not commit that directory. The first run takes about 50 minutes on one GPU, and a rerun from the cache takes about one minute.
