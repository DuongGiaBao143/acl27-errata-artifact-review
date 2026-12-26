# Opportunity Decomposition, Matched-Constraint Baselines, and Reproducibility Tiers

This directory resolves the three remaining structural and baseline critiques from the 14 December 2026 review round (R1-W1, R1-W4, R2-W4, and R3-W3) without rerunning model inference or exposing masked maintainer identities.

## 1. Record-Specific Opportunity and Partial Carry-Over (`opportunity.py`)

From `release/study/census_copies.csv`, `release/study/timing.csv`, `release/study/releases.csv`, and the archived Git histories in `analyses/copy-update-history/`:

- **Opportunity split across the 47 post-release `Other` entries:**
  - `annotation_only`: **27** MMLU entries (`1/27` carries under the primary rule: `CohereForAI/Global-MMLU-Lite` at `93.03%` via subset omission; `0/27` under the subset-aware sensitivity, with `1` indeterminate).
  - `training_format`: **6** GSM8K training-format derivations (`0/6` carry).
  - `downloadable_release`: **14** entries where a standalone corrected dataset release existed at the census date (`0/14` carry).
- **Continuous partial `carry_rate` distribution and threshold invariance:**
  - Among the 47 post-release entries, **42/47** have `carry_rate = 0%`, **4/47** lie between `1.00%` and `3.29%` (`MBZUAI/human_translated_arabic_mmlu` `1.00%`, `ellamind/mbpp-multilingual` `1.59%`, `li-lab/MMLU-ProX` `3.00%`, `akanepajs/mmlux-research` `3.29%`), and **1/47** reaches `93.03%` (`Global-MMLU-Lite`).
  - Consequently, the post-release carrier count (`1/47`) is strictly invariant for **every** binary threshold $\theta \in [3.29\%, 93.00\%]$ (and `[3.29%, 92.78%]` across all 373 MMLU records). Among the 14 downloadable-release copies, the count is `0/14` for every $\theta > 1.59\%$.
- **Record-specific availability ladder (`results/opportunity_ladder.csv`):**
  - Repository created after family reference date: `1/47` (`42` at `0%`).
  - Repository created after specific correction release: `1/46` (`41` at `0%`).
  - Every audited file demonstrably committed after specific correction release: `1/44` (`39` at `0%`; `1` predates: `codeparrot/instructhumaneval` by 329 days; `2` inherited histories have unknown local upload dates).
  - Same, evaluation-format copies only: `1/38` (`33` at `0%`).
  - Same, downloadable corrected dataset available (97 audited file paths): **`0/12`** (files postdate the specific correction release by 10 to 691 days; `11` at `0%`, `1` at `1.59%`).

## 2. Matched-Constraint Matcher Ablations (`matching.py`, `ledger_analysis.py`)

Using the 22 per-request ledgers from Blackwell run `e4165ff2-2127-4c62-8af1-0207cd1edee3` and cached Harrier/MEXMA vectors:

- **Error anatomy (`results/error_anatomy.csv`) and subject blocking (`results/subject_blocking.csv`):**
  - Across 2,387 natural requests, whole-copy retrieval makes only `0` (Harrier), `1` (MEXMA), and `6` (BGE-M3) cross-subject links (`0`, `1`, and `2` cross-subject wrong-question edits).
  - Re-running Harrier and MEXMA with **within-subject blocking** and German threshold re-selection (`results/subject_blocking.csv`) raises natural correct edits modestly (`Harrier`: `2,215 -> 2,219`, `4` harmful; `MEXMA`: `2,184 -> 2,211`, `3` harmful), confirming that subject blocking alone does not account for V1's behavior.
- **Shared option alignment (`results/alignment_effect.csv`):**
  - Holding links, thresholds, patch writer, and old-key gates fixed, adding BGE-M3 option alignment slightly reduces natural coverage (`-25` to `-39` edits) while recovering accuracy under controlled option permutation (`Harrier`: `110 -> 460`, `MEXMA`: `117 -> 490`, `BGE-M3`: `116 -> 483` at frozen thresholds).
- **Matched German $\le 5\%$ false-link budget (`results/matched_regimes.csv`, `results/paired_vs_linter.csv`):**
  - Under the shared German $\le 5\%$ false-link calibration rule (`regime=budget`), V1 selects $\tau=0.45$ and achieves **`2,289` correct edits (`95.89%`)** on the seven natural copies (`6` flagged, of which `3` are Yoruba `business_ethics` drops) and **`504` correct edits** on the option-permuted copies (`1` flagged).
  - In paired item-cluster bootstrap contrasts (10,000 resamples of the 341 MMLU items, `results/paired_vs_linter.csv`), budget-calibrated V1 outperforms every external encoder—plain, aligned, and subject-blocked—on both natural copies (`+2.93` to `+5.78` edits per 100 requests, all 95% CIs $> 0$) and option-permuted copies (`+2.05` vs `mexma_aligned` `[+0.44, +3.96]`, `+2.93` vs `harrier_aligned` `[+1.17, +4.84]`, `+3.08` vs `bge_aligned` `[+1.47, +4.99]`).
  - Freezing V1 at $\tau=0.65$ (`2,138` natural, `470` subset, `466` permuted) is a stricter operating point that trades coverage for zero non-artifact flagged errors across all three panels. Direct `ID/position` joins achieve higher coverage on unmodified natural copies (`2,372`), motivating conditional use when documented IDs and option order are intact.

## 3. Three-Tier Reproducibility Specification (`tiers.py`)

`results/reproducibility_tiers.csv`, `results/reproducibility_results.csv`, and `results/reproducibility_withheld.csv` map every paper headline to the 33-file anonymous supplementary archive (`errata-lint-code.zip`):

1. **Tier 1 (Offline verification, `~3 s`, no network/credentials):** `python reproduce/verify_study.py` recomputes all census, timing, LLM adjudication, 69-model harness policy spreads, conditional score bounds, patch/baseline summaries, partial uptake, triage and per-action totals from CC BY 4.0 text-free study ledgers.
2. **Tier 2 (Pinned public hydration, `~53 s`, no tokens):** `python reproduce/hydrate_records.py --work-dir . --family all` reconstructs the 14,042 MMLU items, 373 `errata-patch/2` records, and 9,618 `errata-patch/3` records from commit- and SHA-256-pinned public releases (`reproduce/upstream_pins.json`).
3. **Tier 3 (Privacy- and license-bounded inputs):** 31 pseudonymous personal repositories (`< 1,000` monthly downloads), per-row third-party benchmark text/outputs, and archived rating forms of unresolved origin are withheld, each represented by a SHA-256-pinned public aggregate table.

## Verification

```sh
uv run --no-project --python 3.12 --with-requirements release/requirements-lint.txt --with pytest \
  python -m pytest -q analyses/opportunity-and-matching/test_opportunity_matching.py
```
