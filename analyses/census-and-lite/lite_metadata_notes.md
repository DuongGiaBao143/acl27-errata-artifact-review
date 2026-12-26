# Global-MMLU-Lite: selection criteria, released metadata and Redux overlap (R2-W1)

All numbers regenerate with `python code/lite_overlap.py` (from `artifact/`), which writes
`results/lite_overlap.csv`, `results/lite_overlap.json` and `results/lite_subject_coverage.csv` (copies in this folder). Inputs are the pinned snapshot only.

## Sources read

| Source | Path (under `artifact/`) | What it says / contains |
|---|---|---|
| Lite card | `data/raw/CohereForAI__Global-MMLU-Lite/README.txt` | 23 languages (v3.0, May 2026); "200 Culturally Sensitive (CS) and 200 Culturally Agnostic (CA) samples per language. All samples … fully human translated or post edited." Table "MMLU Annotated: 400 per language". No selection rule beyond CS/CA balance and human translation. **No mention of Redux, quality filtering, error flags or removed items.** |
| Global-MMLU card | `data/raw/CohereForAI__Global-MMLU/README.txt` | 42 languages; cultural-sensitivity annotations for 2,850 questions per language; Lite described as "more balanced, 200 samples each for CA and CS". Annotation and translation-review platforms; "Dates of Collection: May 2024 - Aug 2024". **No mention of Redux or of excluding problematic questions.** |
| Attribution note | `code/xfam_analysis.py`, `NOT_ATTRIBUTABLE` | "selection not attributable to Redux (card does not mention it; curated concurrently)". Redux 1.0: June 2024; Redux 2.0: August 2024; Lite v1.0: December 2024. |
| Lite English data | `data/raw/CohereForAI__Global-MMLU-Lite/en/test-00000-of-00001.parquet` | 400 rows; columns `sample_id, subject, subject_category, question, option_a–d, answer, required_knowledge, time_sensitive, reference, culture, region, country, cultural_sensitivity_label, is_annotated`. |
| Global-MMLU English | `data/raw/CohereForAI__Global-MMLU/en/test-00000-of-00001.parquet` | 14,042 rows, same columns; `is_annotated` True for 2,850 (CA 2,058, CS 792, `-` 11,192). |

`sample_id` `subject/test/i` maps to the canonical uid `subject/i`; all 14,042 English questions match `data/items/canonical.parquet`
text exactly after whitespace/case normalisation, and Lite English membership agrees with the majority-rule retained status from
`results/propagation_items.parquet` for all 5,703 audited uids.

## Field-by-field: (i) correlation with omission of the 373 flagged items, (ii) does a card say it governed selection?

| Field | (i) Data | (ii) Card |
|---|---|---|
| `is_annotated` (cultural-annotation pool) | All 400 Lite English items are in the pool. Observed pool membership was 107/373 (28.7%) vs 1,606/5,330 (30.1%); Fisher OR 0.93, p = 0.60. **Within the pool**, Lite keeps 1 of 107 flagged vs 198 of 1,606 ok (12.3%); 13.2 flagged expected; Fisher OR 0.067, p = 3.1e-5 (descriptive, outside the 74-test Holm family). | Yes, implicitly (Lite = 400 annotated items; "MMLU Annotated 400"). Explains the pool, not the omission. |
| `cultural_sensitivity_label` (CS/CA) | Within the pool, the observed CS shares were similar (22/107 flagged vs 376/1,606 ok are CS; OR 0.85, p = 0.56). Omission holds in both strata: CA 0/85 flagged kept vs 96/1,230 ok; CS 1/22 vs 102/376. | Yes: 200 CS + 200 CA per language. Balancing on this label cannot explain flagged-item omission within each label. |
| `subject` (coverage) | Lite English covers 43 of 57 subjects. 63 flagged and 1,337 ok items lie in subjects Lite never samples; flagged items are slightly *over*-represented in covered subjects (OR 1.65). The subject-stratified test (OR 15.08, p_Holm 0.014) already conditions on subject. | No subject rule stated. |
| `time_sensitive` (majority "Yes") | Within the pool 2/107 flagged vs 3/1,606 ok are time-sensitive (p = 0.034) — five items in total, cannot explain 372 removals. | Not stated as a selection criterion. |
| `required_knowledge` (majority "none") | 85/107 flagged vs 1,230/1,606 ok (p = 0.56). | Not stated. |
| `reference`, `culture`, `region`, `country` | Free-form annotator lists; none records a quality judgement. | Not stated. |
| Any quality / error / Redux field | **None exists** in either release. | Not stated. |

## English subject coverage

[Counts for all 57 subjects](lite_subject_coverage.csv) use one row per English question ID. The 400 Lite items span 43 subjects, with 2–42 items per represented subject. Fourteen subjects have zero. The table gives the full and annotated English populations, Lite count and full-population retention fraction for each subject. The remaining columns use the 5,703 audited IDs as their population and give the flagged count and fraction, the audited count retained and the flagged count retained.

The highest observed flag fraction was in virology (57/100 audited). Lite includes eight English virology items, all outside those 100 audited IDs. Formal logic had 13/100 flagged and no Lite items. Overall, represented subjects contained 310/4,303 flagged audited items, and absent subjects contained 63/1,400. Subject omission alone cannot account for the loss of flagged items within represented subjects.

## Overlap with Redux 1.0 vs 2.0 (all 5,703 audited items; table = `lite_overlap.csv`)

Aggregation: retained/removed per uid by the majority rule over Lite's 23 configurations (removed = absent, i.e. status
`removed`/`absent-ok`, in more than half); wrong-key items retained if present in ≥1 configuration. Expected = n × 198/5,330.

| Scope | Row | n | kept | expected | wrong-key n | wrong-key kept |
|---|---|---:|---:|---:|---:|---:|
| (a) uid in Redux 1.0 and 2.0 | flagged by both | 274 | 1 | 10.2 | 77 | 0 |
| | flagged only by 1.0 (withdrawn in 2.0; ok in the tests) | 4 | 0 | 0.1 | 0 | 0 |
| | flagged only by 2.0 | 0 | 0 | 0.0 | 0 | 0 |
| | ok in both | 2,702 | 99 | 100.4 | 0 | 0 |
| (b) Redux-1.0 subject, no joined 1.0 row | flagged by 2.0 | 1 | 0 | 0.0 | 0 | 0 |
| | ok in 2.0 | 19 | 0 | 0.7 | 0 | 0 |
| (c) subject audited only by Redux 2.0 | flagged | 95 | 0 | 3.5 | 23 | 0 |
| | ok | 2,605 | 99 | 96.8 | 0 | 0 |
| (d) Platinum reject | — | 3 | 0 | 0.1 | 0 | 0 |
| **Total** | | **5,703** (373 flagged) | 199 | | **100** | **0** |

- Redux 1.0 has 3,000 rows in 30 subjects; 2,980 join to a Redux 2.0 uid (`redux1_vs_redux2.parquet`). The 20 residual
  1.0 rows (8 without a canonical uid, the rest duplicate/unjoined matches; all `ok` in 1.0) are not additional audited
  items; scope (b) holds the 20 Redux 2.0 items of those subjects that have no joined 1.0 row.
- Flags shared with Redux 1.0: 1/274 kept (10.2 expected). Flags in subjects Redux 1.0 never audited: 0/95 kept (3.5
  expected). Fisher on retained/removed: p = 1.0. ok-item retention: 3.6% in Redux-1.0 subjects vs 3.8% in 2.0-only subjects.
  Omission also occurs outside Redux 1.0's subject coverage. With one retained flag across the two groups, this comparison cannot establish equal removal rates or identify the source used in selection.

## Verdict

Non-random omission is supported (1 of 373 flagged kept vs 13.9 expected; 0 of 100 wrong-key vs 3.7; three of four
74-family Holm tests below .05, the fourth at .080 under a difficulty measure that the wrong keys themselves inflate).
Underrepresentation persists within the annotation pool and within represented subjects. The released metadata do not identify which selection decision produced it. Neither card mentions Redux or quality filtering. **Documented Redux
adoption is unconfirmed.** The data are consistent with Lite's curators using Redux 2.0 (released four months before Lite)
or with Global-MMLU's own (undocumented) translation/post-editing review discarding the same flawed items — the latter
would be an uncoordinated parallel repair. The snapshot cannot distinguish the two.
