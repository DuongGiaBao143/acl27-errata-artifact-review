# How much do model and subject choices matter?

These additional checks use two disjoint lists of archived five-shot MMLU predictions. They share questions, scoring policies and potentially pretraining or fine-tuning ancestry. The extension checks transfer to other archived outputs. It cannot estimate the frequency of grading discrepancies in deployed systems.

## Reproduce

Run from the unpacked kit. An offline check needs only the distributed ledgers and Python dependencies. It verifies source selection, model-by-subject coverage, count constraints, the historical per-model scores and both panels' summaries.

```sh
python reproduce/panel.py
```

For a replay from public files, use the original predictions from [SCORES.md](SCORES.md) or fetch them with the first command below. The second fetch uses the extension pins. Each panel uses the same canonical split and the same included rows and masks from [REDUX.md](REDUX.md). Rebuilding the 169 models reads 9,633 subject files plus the canonical test split. Budget several GB of local disk space. Add `--offline` to both fetches to replay a populated raw cache into empty prediction directories.

```sh
python reproduce/fetch_predictions.py --cache-dir ../prediction-source-cache --out-dir ../original
python reproduce/fetch_predictions.py --sources study/extension_sources.json --cache-dir ../prediction-source-cache --out-dir ../extension
python reproduce/panel.py --original ../original --extension ../extension
```

The replay checks all 14,042 four-choice likelihood vectors per model against the recorded numeric digests. It reproduces every integer in the two subject ledgers, then verifies the reported summary. Use `--export` with an existing empty folder to write fresh tables for comparison. Public access to old files can change.

## Selection

The initial list of 76 Open LLM Leaderboard v1 candidates was fixed at the start of the study before any rescoring. Seven candidates failed the completeness or availability screen, leaving 69 usable entries fixed throughout. The extension protocol was set after inspecting the original contrasts and before scoring the additional predictions. We used the following deterministic procedure.

1. Freeze the 7,055 public detail repository IDs and revisions returned on 14 December 2026 by the [historical archive](https://huggingface.co/open-llm-leaderboard-old/datasets) listing. The `pool` field of `study/extension_sources.json` stores the snapshot. We used the datasets API with author `open-llm-leaderboard-old`, SHA expansion and pagination, retaining IDs containing `/details_`.
2. Decode the publisher and model from the repository ID. Exclude all 76 historical candidates case-insensitively. We chose 23 priority namespaces to broaden coverage of less common series. The exact list is in `reproduce/select_panel.py`. Other publishers must be absent from the historical list. Rank each tier by ascending SHA-256 of the complete UTF-8 dataset ID. Stop after 100 accepted records, with at most one per publisher. The initial 160 ranks could supply only 20 eligible publishers. Even 260 could supply at most 59, so we extended the search window to 360 before scoring.
3. Take the lexicographically newest run directory with one file per subject for all 57 five-shot subjects. Check the pinned source bytes, align each query and ordered options within subject, require 14,042 unique UIDs, four finite values per row and equal likelihoods for duplicate inputs. Reject duplicate numeric digests, including matches to the historical panel. Exclude the documented [quantization of the original Llama-2-13B](https://huggingface.co/TheBloke/Llama-2-13B-GPTQ/blob/dc078861968fc39b3303df619d1606c7528c6f87/README.md). The screening log records every rank through the stopping point. Network errors require a retry.
4. Keep the panels separate. A distinct publisher or likelihood digest cannot establish unique weights. Shared training data, fine-tunes, merges and model conversions may remain. We did not filter on accuracy, direction of change, parameter count or perceived quality.

To audit selection against the live Hub, copy the manifest's `pool` object to `pool.json` in a new directory, then run `python reproduce/select_panel.py DIRECTORY 360 100`. This step also requests metadata for excluded candidates. The pinned replay above avoids that dependency.

Of the first 312 candidates, 201 repeated an accepted publisher, nine lacked a complete run, one reused an existing likelihood array and one was a quantized copy. The 100 accepted records span 100 namespaces. Two models have unchanged target scores despite 32 gains and 32 losses for one, and 37 of each for the other.

The metadata check found weight lists for 65 original and 75 additional models. No complete lists matched among those visible. The audit hashes sorted LFS SHA-256 entries for files ending in `.bin` or `.safetensors`. The pinned metadata revisions in `study/weight_audit.json` describe the inspection date, not necessarily the weights used for evaluation. To refresh against current repositories, run `python reproduce/check_weights.py study/extension_sources.json --out ../weight-audit.json`. Current access and revisions may differ.

## Reading the tables

The two subject ledgers contain one row per model and subject. The columns `old`, `ok` and `common` are counts of hits under published keys on the full, retained and unchanged-option sets. Gains and losses compare the two target rules on that last set. We sum counts before dividing by the corresponding item totals. For an omitted subject we subtract both its counts and its denominators. Units in `study/panel_summary.json` are percentage points.

The original panel's 18 groups combine scales and generations within a named series, with derivatives assigned to the family of the base or the source weights. See `study/model_families.csv` for the mapping and model-card links. MPT and DBRX use names alone where the cards were unavailable. SOLAR uses Mistral weights after depth expansion. An alternative pools Mixtral and Mistral. These are sensitivity groupings, not a verified genealogy.

For each contrast, family weighting averages within-group means. Taking the minimum or maximum within each group and averaging gives the exact endpoints over every possible choice of one model per group. Leaving a group out otherwise keeps equal model weights. After each subject omission, the mean of the 35 smallest model shifts is the sharp lower bound over all 35-model subsets. The two minimizing subsets can differ. These bounds describe the observed panel only.

## Grading mechanisms and pair margins

The checks below compare each policy to published keys on the same 5,679 unchanged-option items. For both archived panels, omitting virology removes 97 common items from both sides. The sampled comparison uses the seven final choices per item in [SAMPLED.md](SAMPLED.md), kept separate from the likelihood panels.

```sh
python reproduce/mechanisms.py --export ../audit
python reproduce/mechanisms.py --original ../original --extension ../extension --export ../replay
```

The first command works offline. The second also checks the numeric digests of all 169 prediction arrays in the folders above, rebuilds the two ledgers from them, compares every cell and exports the rebuilt ledgers. The sampled grades are checked and joined by UID in both modes.

- `study/mechanisms.csv` records published hits and gains and losses per model and scope. Multiple-answer gains include the four prose fallbacks. Keys alone use only single replacements. Multiple alone changes only the multiple-answer items. Combined sums these disjoint changes. No fallback restores the four published keys while retaining the explicit all-four item. It keeps the same denominator.
- `mechanism_summary.csv` in the export folder counts gains plus losses as changed decisions and gains minus losses as net credit. Mean and maximum absolute changes use percentage points. A model ties when its net credit change is zero. A gain describes credit under the grader and cannot establish answer validity.
- `study/target_order.csv` gives exact original and revised totals per model for the original panel. First, last and uniform resolve tied maxima in the archived likelihoods. Within each rule both graders receive the same choices or distribution. Matched excludes ten input mismatches from both sides. No fallback restores only the four keys. Both of these checks use first maxima.
- `pair_margins.csv` gives all five comparisons for each pair that reverses at least once. Subtract right from left and divide the recorded signed difference by `units` for a margin in hits (12 units per expected hit for uniform, one otherwise). Multiply by 100 and divide by `n` for percentage points. Only opposite nonzero signs qualify. Of the eight first-maximum reversals, five recur on matched inputs, six without fallback, two under uniform and none with last maxima. These describe fixed archival comparisons only.

## Random replacement keys

`reproduce/null_keys.py` keeps every recorded choice and changes only the letter accepted on the 100 single-replacement items. One baseline draws one of the three letters other than the published key for each item. Another reassigns the proposed letters among items that share a published key. The third (`stratified`) reassigns them only among items that share both a subject and a published key. Each uses 100,000 draws with seed 20261221, except that the third enumerates every distinct assignment when there are at most 100,000. The verifier repeats all three baselines without virology and college chemistry, a pair chosen after seeing the subject counts (`without_two_subjects`: 46 replacements among 5,484 questions). These baselines were added post hoc and do not test whether a proposed key is correct.

Few items can move under the third baseline. A group must hold at least two different proposed letters. `movable_items` and `movable_groups` report this.

| Panel | Scope | Observed | Mean within subject and key (95% range) | Maximum | Movable items | Assignments at or above observed |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 69 models | 100 replacements | +0.608 | +0.363 (0.287 to 0.441) | +0.521 | 69 in 15 of 44 groups | 0 of 100,000 draws |
| 100 models | 100 replacements | +0.483 | +0.297 (0.231 to 0.365) | +0.435 | 69 in 15 of 44 groups | 0 of 100,000 draws |
| 69 models | Without two subjects | +0.247 | +0.192 | +0.247 | 15 in 7 of 36 groups | 1 of 192, all enumerated |
| 100 models | Without two subjects | +0.203 | +0.156 | +0.206 | 15 in 7 of 36 groups | 2 of 192, all enumerated |

The `decomposition` field in each panel of `null_keys` also reports the exact conditional mean and the observed gain above it, in percentage points. For each item in a subject and original-letter group of size g, sum the numbers of models selecting each of the g proposed letters, with repeats, and divide by g. Subtract the number selecting the original answer. Sum these expected net credits by subject and apply the same factor 100 / (models × 5,679) to every contribution. Subtract expected from observed before rounding. The separate omission result uses 5,484 items.

| Contribution on 5,679 items | 69 observed | 69 expected | 69 excess | 100 observed | 100 expected | 100 excess |
|---|---:|---:|---:|---:|---:|---:|
| Virology | 0.3221 | 0.1656 | 0.1565 | 0.2507 | 0.1277 | 0.1230 |
| College chemistry | 0.0477 | 0.0124 | 0.0353 | 0.0359 | 0.0186 | 0.0173 |
| Other subjects | 0.2384 | 0.1853 | 0.0531 | 0.1962 | 0.1507 | 0.0455 |
| All | 0.6081 | 0.3633 | 0.2449 | 0.4828 | 0.2970 | 0.1858 |

The two largest subjects by replacement count account for 78.3% and 75.5% of the excess. This post hoc contrast conditions on the same 100 replacements for both panels. Only 15 of the other 46 can move. The 31 immovable items contribute 620 and 596 net credits respectively to both observed and expected gains.

The fixed items keep their observed contribution in every draw, so this mean is not centered on zero. With two subjects removed, 31 of the 46 items cannot move and the 192 assignments say little.

`study/null_choice_counts.csv` stores, for each item and panel, how many models chose A, B, C and D. The offline check reads that ledger:

```bash
python reproduce/null_keys.py
```

With the pinned prediction folders, the same script rebuilds the counts and requires them to match:

```bash
python reproduce/null_keys.py --original ORIGINAL --extension EXTENSION
```
