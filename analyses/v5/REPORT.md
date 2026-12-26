# V5 replay with frozen code

**Decision.** Keep V5 experimental. It handles changed wording and reordered choices better than the inspected V4 on these simulations. An embedding matcher with option alignment completed more of those repairs, with the same observed control error count. The trials do not justify replacing the paper's main evaluation.

## Separation and audit trail

* [Development and validation design](DESIGN.md) was set before the final source search. Earlier trials and the four known failure families informed development. Internal validation reused previously screened LiveBench data. We added an option-set comparator after development and before validation. We did not tune on validation or test results.
* [Freeze](freeze.json) at 2026-12-14 11:01:08 UTC+7, SHA-256 `fa8fb8d4896690fcce1c29fdadc70439355d1540c26dc3d08221115dd8c88a0a`. This local record covers code, verifier, thresholds, input mapping, protocol, comparison scripts and prior split results. It is not independently timestamped. Legacy digests were checked before and after the run.
* After the freeze we screened [AQuA-RAT](https://huggingface.co/datasets/deepmind/aqua_rat/tree/33301c6a050c96af81f63cad5562cb5363e88971/raw) and [MedMCQA](https://huggingface.co/datasets/openlifescienceai/medmcqa/tree/91c6572c454088bf71b679ad90aa8dffcd0d5868/data). Both met the selection rule. No earlier use surfaced in the inspected V2–V4 ZIP or local Git history for the code, analyses and release. Unrecorded use, encoder pretraining and semantic duplication remain possible.
* The [selection manifest](test_sources.json) was created before scoring. It pins the raw files, field mappings and selected input digest. We screened normalized questions against the four replayed development families, reserved validation inputs, canonical MMLU questions, existing correction hashes and across the two new sources. This is a partial historical screen. All 254 AQuA-RAT validation items remained. One of 4,183 MedMCQA validation rows overlapped. The deterministic ranking selected 500 and omitted 3,682 beyond the cap.
* The observed source histories and search did not establish an authentic before/after correction ledger for these two validation splits. Both final cohorts use injected faults. AQuA-RAT keeps its literal option labels, even after reordering. Of the 500 MedMCQA rows, 178 carry a multi tag and 322 a single tag. The target is the stored single index in both cases. This evaluates preservation of recorded fields, without verifying medical correctness, multiple valid answers or standalone interpretability.

## Final test

Complete native restorations per eligible request. The same rows recur under several transformations. Each row of the table is a separate comparison. A dash indicates an unsupported comparator.

| Source and scenario | Eligible | V1 | V4 | V5 | Guarded rekey | Option set | Embedding + alignment |
|---|---:|---:|---:|---:|---:|---:|---:|
| AQuA-RAT rekey | 254 | 0 | 254 | 254 | 254 | 238 | 254 |
| AQuA-RAT replace | 254 | 0 | 254 | 254 | — | 254 | 254 |
| AQuA-RAT mixed | 85 | 0 | 85 | 85 | 85 | 76 | 85 |
| AQuA-RAT drift | 254 | 0 | 0 | 250 | 0 | 238 | 254 |
| MedMCQA rekey | 500 | 0 | 498 | 498 | 498 | 496 | 498 |
| MedMCQA replace | 500 | 0 | 498 | 498 | — | 499 | 499 |
| MedMCQA mixed | 167 | 0 | 166 | 166 | 166 | 165 | 166 |
| MedMCQA drift | 500 | 0 | 0 | 313 | 0 | 496 | 498 |

**Controls.** In the mixed tests V5, V4, guarded rekey and embedding with alignment left all 169 and 333 protected rows untouched. Direct ID, fuzzy and plain embedding each edited every protected row under the specified index-writing policy. The simple lookup discards distractors and its invalid outputs count as failures. V1's question handler cannot apply these native key corrections.

**Failures.** V5 made no observed incorrect edits on the test, including protected rows. It declined two ambiguous MedMCQA replacements. V4 declined one and made one wrong edit. V5 deferred four AQuA-RAT drift cases and 187 MedMCQA drift cases, including 185 rejected by the wording or semantic checks and two with ambiguous options. V5 made no further edits on a second pass. These counts cannot establish universal safety.

**Paired comparison.** With a neutral question prefix plus an option rotation, V5 gained 250 and 313 complete repairs over V4. Against embedding with alignment it gained zero and lost four and 185 respectively. The no-encoder ablation scored zero on both drift tests. The fixed rotation cancels the numeric shift of the injected gold position. A writer copying the original index back without aligning options therefore leaves the wrong answer in place. These are mechanical transformations, with no evidence here about real paraphrases or independent downstream copies.

**Threshold sensitivity.** Raising the post-filter from 0.84 to 0.95 reduced drift completions from 250 to 236 and 313 to 139. The score is a ranking heuristic. No cutoff was selected from these observations.

## Previously seen inputs

On development, V5 recovered 16/16 keys on the older AA-LCR copy versus 15/16 for V4. It deferred all 135 unverified AA-Omniscience replacements even with approval enabled. V4 applied 69. V5 avoided the six incorrect CommonsenseQA replacements by declining ambiguous edits. V5 recovered 926/926 QASC rekeys versus 865/926 for V4, matching the simple option-set baseline. Full source options give V5 additional information relative to V4's projected question records. On QASC drift V5 completed only 271/926 versus 926/926 for option-set matching.

On internal validation, all three of V1, V4 and V5 applied the ten publisher wording changes in LiveBench Math. Reasoning had no eligible natural change. On simulated options derived from these families, V5 completed 225/232 and 100/100 drift edits. These validation results did not predict the magnitude of the MedMCQA gap.

## Artifacts

[Reproduction](README.md) · [Development](dev_results.csv) · [Validation](validation_results.csv) · [Final comparisons](test_results.csv) · [Risk and coverage](test_curve.csv)

The final families have now been observed. Any revision motivated by these outcomes needs a fresh independent evaluation. No V5 files or results were added to the reviewer ZIP or manuscript.
