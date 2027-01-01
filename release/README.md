# Reproducing the grading audit

This kit accompanies *Do Benchmark Corrections Propagate? Tracing Published Fixes from Dataset Copies to Grading Decisions*. Start with the grading audit. It identifies which questions each task counts, tests which choices earn credit and separates the effects of filtering and changing accepted answers on fixed predictions. The kit omits third-party benchmark text.

The optional `errata-lint` tool helps maintainers find rows to inspect in dataset copies. Its candidate edits play no role in the Redux or GSM8K score comparisons.

- **Software (`code/`, `reproduce/`, `example/`):** MIT License (`LICENSE`).
- **Anonymized first-party study ledgers (`study/`):** CC BY 4.0 (`DATA_LICENSE.txt`). Individual repositories below 1,000 monthly downloads are pseudonymized as `personal copy 1..31`. The ledgers hold item indices, answer letters (including the 100 replacement indices), normalized translation-check decisions and derived counts. Third-party benchmark text, the prose of correction annotations, patched copies, prompts, LLM reasoning transcripts and raw model responses are excluded.

## 1. Install and run offline checks

Extract errata-lint-code.zip and errata-lint-data.zip into the same parent directory. Work in the resulting errata-lint-code/ directory with code/, reproduce/ and study/ side by side. SHA256SUMS.txt covers both archives. With Python 3.12, install the dependencies once and run the checks offline.

```sh
python -m pip install -r requirements-lint.txt
python -m pytest -q example code/test_errata_lint.py test_reproduce.py test_rebuild_redux.py test_pro.py test_public_redux.py test_full_evalscope.py test_mmmu.py test_mbpp.py test_gsm8k.py test_rebuild_scores.py test_panel.py test_qwen14.py test_sampled.py test_mechanisms.py test_null_keys.py test_hle.py test_scoring_manifest.py test_second_case.py test_tasks.py test_copies.py test_write_copies.py test_translations.py test_survey.py
python reproduce/verify_study.py
python reproduce/review_checks.py
```

We checked the offline kit on a CPU with Python 3.12.7, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1, SciPy 1.18.1, RapidFuzz 3.14.7, datasketch 2.0.0 and pytest 9.2.0. Five skips are expected in a fresh extraction. Two tests compare against the source checkout. The other three need the private archive, full model response files or a 69-model prediction cache. The checks that need nonpublic records are optional.

The second script recomputes the descriptive contrasts, including the direct difference between filtering and changing accepted answers, model accuracy bands, adjacent-model score gaps, near ties and subject contributions from the released counts. It uses only the Python standard library.

[Panel checks](PANEL.md) reproduce both contrasts after each subject omission, changes in family weighting and the separate 100-model archive extension. [Version and weighting checks](NATIVE.md#evalscope-release-comparison-and-subject-weighting) compare EvalScope 1.9.0 to the audit and separate within-subject filtering from weight changes. The offline verifier uses integer subject counts. The public replay checks those counts against fixed five-shot predictions.

To export the retained IDs, option hashes, acceptance masks, exclusions, fallback reasons and aggregation rules for the three pinned tasks (see [SCORING_MANIFEST.md](SCORING_MANIFEST.md)), run

~~~sh
python reproduce/scoring_manifest.py --out ../redux-scoring-manifest.json
python reproduce/compare_masks.py ../redux-scoring-manifest.json
~~~

[SECOND_CASE.md](SECOND_CASE.md) distinguishes the 124 cross-framework pairs from nine historical comparisons. It separates target inspection, controlled scoring and incomplete evidence. The later [MMMU check](MMMU.md) traces an external answer file outside both lists. The [MBPP+ replay](MBPP.md) examines executable tests. [HLE.md](HLE.md) gives a separate offline command to reconstruct the Gold and revised-key membership lists from the pinned datasets.

The offline report separates the two research questions from the descriptive inventory.

| Question | Inputs and scope | Where to check |
| --- | --- | --- |
| Which questions and targets reached a grader? | 5,700 Redux items, including 100 single replacements | `census.redux_states` (Table 3), `native` and [NATIVE.md](NATIVE.md) |
| How many task pairs could differ on one snapshot? | 45 task entries, 139 pairs within a benchmark family | `task_pairs` (Table 21) and [SECOND_CASE.md](SECOND_CASE.md#how-many-pairs-could-show-it) |
| What changes with fixed predictions? | 69 models, 5,700 versus 5,330 items for filtering and 5,679 shared items for targets | `grading_changes`, `harness_policies` and [SCORES.md](SCORES.md) |
| How much of the difference comes from grading? | Qwen2.5-14B-Instruct, 5,669 aligned items | `qwen14.paired` (Table 6) and [QWEN14.md](QWEN14.md) |
| Which changes offset losses from key replacement? | Separate panels of 69, 100 and seven, with signed pair margins for the original 69 | `target_mechanisms` and [PANEL.md](PANEL.md#grading-mechanisms-and-pair-margins) |
| Would random replacement letters give the same shift? | 100 single-replacement items, panels of 69 and 100 models | `null_keys` and [PANEL.md](PANEL.md#random-replacement-keys) |
| Does the target effect persist with sampled answers? | Seven checkpoints, 5,679 unchanged choice lists per checkpoint | `sampled` and [SAMPLED.md](SAMPLED.md) |
| How does the EvalScope subset compare with full runs? | Two new runs, 5,700 questions each | `full_evalscope` (Table 17) and [FULL_EVALSCOPE.md](FULL_EVALSCOPE.md) |
| What do published Redux scores disclose? | 23 reports from the original 24, and twelve models regraded on 5,406 items | `python reproduce/redux_survey.py` (Tables 34 and 35) and [SURVEY.md](SURVEY.md) |
| Which MMMU key earns credit? | Two corrections and two controls, four letters each | `mmmu` (Table 33) and [MMMU.md](MMMU.md) |
| Which MBPP+ tests determine program credit? | 378 problems each, three Qwen and six additional archives | `mbpp.full` and `mbpp_extra.full` (Table 31) and [MBPP.md](MBPP.md) |
| How do three graders compare on the same programs? | 1,134 MBPP+ and 492 HumanEval+ programs | `plus_pairs` (Table 32) and [MBPP.md](MBPP.md#three-graders-on-two-plus-benchmarks) |
| Which questions does a framework filter keep? | 2,500 HLE questions, and 42 saved configurations on 2,158 text questions | `hle` (Table 18) and [HLE.md](HLE.md) |
| How do HLE replacement keys change credit? | 89 matched questions across 42 saved configurations | `hle.keys` (Table 19) and [HLE.md](HLE.md#rankings-under-each-extraction) |
| Do two HLE graders credit the same letter? | 89 replaced and 394 unchanged keys across 42 saved configurations | `hle.graders` and [HLE.md](HLE.md#two-graders) |
| How much do two subjects contribute? | 69 and 100 models without virology and college chemistry | `subject_concentration` (Section 5.3) |
| Which proposals does the veto block at a fixed threshold? | 47 copies with item IDs at 0.55 and 0.62, plus six copies judged separately | `python reproduce/verify_copies.py` (Table 27) and [COPIES.md](COPIES.md) |
| Which proposals reached a file? | 5,300 relabel requests across the same 53 copies in a separate CLI run | `python reproduce/verify_writes.py` (Appendix B.8) |
| Which proposed translations did model judges flag? | 3,744 proposed edits and 300 decoys, two API checks | `python reproduce/verify_translations.py` (Table 28) and [COPIES.md](COPIES.md) |
| What is observable in files? | 52 copies created after family reference dates, including five built from updates | `census.observed_outcomes` (Table 9) and `study/post_outcomes.csv` |
| Which results depend on the linkage rule? | The 47 Post entries in Table 9 | `census.observed_outcomes.sensitivity` (Table 10) and `study/post_linkage.csv` |

For Table 3 the verifier joins the 100 single replacements from `study/redux_alignment.csv` to native choice masks by item ID. A blank verdict on an excluded item is distinct from a rejected answer. The four copy rows describe stored keys. The three task rows describe native grading decisions.

Table 11 restricts Spanish Redux to the subject requested by the pinned task. See [the task ledger](SECOND_CASE.md#spanish-task-and-source-flags-table-11) and `task_pairs.spanish_task`. Appendix B.7 reports two additional ranking checks on reused letters, separate from the eight common-set reversals. See [SCORES.md](SCORES.md).

The five GSM8K evaluation copies whose files postdate the audited corrections appear in [dated_gsm8k.csv](study/dated_gsm8k.csv). The verifier reconciles each action count with [post_outcomes.csv](study/post_outcomes.csv) and [timing.csv](study/timing.csv) under `census.observed_outcomes.dated_gsm8k`. Four copies retain all ten proposed replacement questions across their configurations. One retains none. The 40 distinct question–copy pairs expand to 370 retained question–configuration pairs out of 380. The drop columns separately track 110 questions per configuration proposed for exclusion. Removed means absent from the copy and does not imply intent. These counts cannot reconstruct private row alignments.

See [QWEN14.md](QWEN14.md) for the single-checkpoint comparison of the three Redux tasks. The offline report under `qwen14.paired` recovers the two rows of Table 6. Reported scores from the public EvalScope sample remain separate.

See [HLE.md](HLE.md) for the loader check and the filtering and key replacement replays. The post hoc comparison in `hle.keys.against_saved` checks 3,738 decisions against the archived binary judgements, including 72 with no parsed letter.

See [LOCOMO.md](LOCOMO.md) for the LoCoMo selection comparison, offline counts, public replay and policy checks.

Additional archived checks outside the main analysis remain available. See [GSM8K.md](GSM8K.md) for two public checkpoint scores under strict and flexible extraction. The offline verifier counts grades before filtering, after filtering and after replacing ten keys. To check every grade against the original responses, install requests and run `python reproduce/gsm8k.py`.

See [PUBLIC.md](PUBLIC.md) for two complete public Lighteval runs (`public_lighteval`), two published EvalScope scores and the HELM response replay. The offline check verifies the counts. The separate source check verifies the underlying responses and scores.

See [FULL_EVALSCOPE.md](FULL_EVALSCOPE.md) for our two new 5,700-item runs (`full_evalscope`). We extended the published 342-item protocol and generated every response ourselves. The offline check starts from paired grades.

See [PRO.md](PRO.md) for the MMLU-Pro follow-up, native graders, cache control and reconstruction of two TIGER-Lab leaderboard rows. The offline verifier checks the ledger. The public rebuild checks answer extraction and all 30 reported scores.

### Reconstructing the grading comparisons

Run `python reproduce/verify_study.py` and inspect `grading_changes`. Join `study/grading_changes.csv` to `study/runtime_model_scores.csv` by model. For each model the verifier checks the replacement and multi-target gains and losses against integer hit counts. Across 69 models, 4,342 decisions gain credit and 1,338 lose it. Divide their difference by 69 times 5,679 and multiply by 100 for the mean shift in percentage points.

The mismatch sensitivity removes nine unflagged questions and one flagged question whose single target remains unchanged. Subtract the two excluded-hit counts from each common-set total. For the filtered task subtract only the nine unflagged items' hits. These per-model aggregates let you recompute the scores and strict order reversals. The public reconstruction derives row identities and mismatch flags from the original and Redux snapshots. Native probes independently check the runtime grades.

### Post-release outcomes

The descriptive table uses all 52 applicable entries created after each family reference date. Five derive from an update. Among the other 47, 31 retain the original state throughout. Two contain at least one matching edit. Three proposed keys in MMLU-ProX already match in the linked MMLU-Pro parent. The Arabic match depends on embedding-based alignment and option mapping. One Russian translation key differs from both alternatives. No edit alone establishes use of Redux.

Table 9 counts entries. Under `census.observed_outcomes.entries`, the rows `annotations` (27), `training_format` (6), `downloadable_fixes` (6) and `successors` (8) partition Post. The family rows overlap this partition. Only Old requires every inspected record to be unchanged. Each other state indicates at least one record and can coexist with other states. Appendix codes are M (matching edit), O (all original), D (different edit), F (documented filter), I (inherited absence), A (other absence) and ? (unresolved). Dashes mark entries outside the 52.

The two timing rows under `files_after_release` use the same columns. Among the five GSM8K copies, three retain every record and two have absences. For the seven successor comparisons the counts are four and three. None of the twelve shows a matching edit on a retained item.

The following post hoc checks use the same entry-level outcomes. A row in `study/post_linkage.csv` gives the primary linkage method per Post entry. The first four rows below remove whole copies cumulatively. The last two impose separate restrictions on the original 47. “All original” requires every record to be in its original state. “Unresolved” includes any failed link or undetermined outcome.

| Restriction | Entries | Any matching edit | All original | Any unresolved |
|---|---:|---:|---:|---:|
| All Post | 47 | 2 | 31 | 9 |
| Remove direct embedding links | 45 | 1 | 31 | 7 |
| Also remove position links | 41 | 1 | 28 | 7 |
| Also remove links through MMLU-Pro | 39 | 0 | 28 | 5 |
| Documented ID throughout, no content relinking | 12 | 0 | 5 | 2 |
| Files dated after a downloadable error correction | 5 | 0 | 3 | 0 |

Of five translations flagged for embedding dependence, only the Arabic and Russian translations are in Post. The position filter removes MMMLU and three supplemental entries. The transitive filter removes ProX and ProX-Lite together. Fourteen entries use IDs as the main method. Excluding the two with any content relinking leaves 12, including entries with absences or unresolved edits. These restrictions change the mix of families and tasks. They do not estimate linkage accuracy.

For a separate check on **records**, four MMLU entries have documented IDs. Global-MMLU-Lite retains none of the 100 target questions. In the other three, dropping four links repaired by content leaves 6,117 directly linked question–configuration pairs, all with their original key. This check excludes unresolved and absent records. The same questions recur across languages.

The source screen returned 17 hits in eight Post entries. We rechecked the hits in their source context for an explicit statement that the copy applied or aimed to implement the specific audited update. We found none. The other 39 entries returned no hit. There is no denominator for a rate of uptake among explicitly committed maintainers. This judgement requires reading the sources. The verifier only recomputes screen coverage and the outcome counts.

- `study/post_outcomes.csv` partitions record and configuration pairs within each entry. MMLU covers 100 proposed keys. Other families cover in-scope changes, including 120 undetermined TruthfulQA edit pairs excluded from the historical denominator. Match, preserved and changed distinguish prescribed, original and alternative states. A retained drop target counts as preserved. Documented refers to a stated correction filter. Inherited requires upstream absence. Unexplained covers remaining verified absences without a documented correction filter, including ordinary subsetting. Unlinked and undetermined form the unresolved column. An entry can contribute to multiple columns. Matched IDs count once per entry, even across languages. The parent and embedding columns describe MMLU matches only.
- `study/post_sources.csv` records a retrospective screen at the audited Hub revisions. Among the 47 Post entries, two lacked a README. We screened 45 cards, seven scripts and 1,627 commit titles and messages. We searched case-insensitively for Redux, Platinum, GoldenSwag, EvalPlus, MBPP+, HumanEval+, corrected, correction(s), typo, removed, wrong answer, error_type, filter(ed/ing), fix(ed) and incorrect. Hits count matching lines before inspection. They include unrelated edits. No hit documented a filter applying the relevant correction in Other. Outside that group the [filtered English Redux card](https://huggingface.co/datasets/fxmarty/mmlu-redux-2.0-ok/blob/8dd06e599d20d57e83b590d497c95869a2d18781/README.md) reports 370 exclusions and the [multilingual GSM8K card](https://huggingface.co/datasets/ellamind/gsm8k-platinum-multilingual/blob/5cc3c131feb98f4c61d45915666370f4f397ee0b/README.md) identifies Platinum as its source. The search can miss other wording and external scripts. Revisions and card digests are withheld for personal repositories.
- `study/lite_cells.csv` reproduces the exact probability of zero survivors among 100 proposed replacements. Within each English subject and cultural group, the null draws uniformly without replacement from annotated items, independently across groups. For pool size N, target count K and observed sample size n, multiply choose(N-K,n)/choose(N,n) across groups. This conditions on the achieved quotas. See [Global-MMLU, Appendix C](https://arxiv.org/pdf/2412.03304#page=39). `study/lite_retention.csv` separately counts IDs missing from a majority of resolved configurations. The two-sided Fisher test compares 100 proposed replacements with 5,330 controls. We added both diagnostics during exploratory analysis. Neither assigns credit.

The offline verifier checks the table, source coverage and both diagnostics using these aggregate ledgers. It cannot reconstruct private alignments or evaluate the meaning of commit messages.

### Historical comparison and parent scope

Only the historical comparison uses `carry_rate` and `carries`. These fields combine matching edits with weighted omissions. The threshold was exceeded in 3/52 copies (2/5 Built and 1/47 Post). The last case, Global-MMLU-Lite, reflects omissions alone. These are neither adoption rates nor grading decisions. The offline report preserves the old counts and sensitivity fields for compatibility. Limiting credit to items known to be present in the immediate parent gives 2/52 overall and 1/5 among copies built on an update. The multilingual GSM8K-Platinum copy inherits 110 exclusions, leaving ten changes in scope. Neither calculation identifies maintainer intent. The subset-only positive remains indeterminate under the minimum-survivor sensitivity check.

The verifier checks the immediate input of each Redux task separately from the source copy. English lm-eval inherits 370 exclusions and loads 5,330 items. It removes zero items itself. A zero opportunity denominator leaves both rate and majority label blank. The GSM8K-Platinum task retains ten key changes after the upstream filter. Three MBPP+ tasks and the OpenCompass file inherit 21 exclusions each, leaving 378 test updates per entry. Public checks compare these aggregates with the pinned inventory. The private cross-family item manifests are outside the ZIP.

The `linkage_sensitivity` output gives every unresolved proposed key full credit, holding observed weights and denominators fixed. Only personal copy 20 crosses half (54 unresolved keys). This extreme assignment gives 4/52 compared with 3/52 under zero credit.

In study/census_opportunity.csv, each of the 305 MMLU configurations distinguishes inherited absences, unresolved links, verified removals and recovered links. Redux has 370 flags. The three additional Platinum flags cannot be removed by a Redux derivative. Spanish Redux keeps all 370. The fxmarty copy retains all 5,330 unflagged rows. Columns prefixed historical_ preserve earlier figures for comparison.

The native_acceptance_masks.csv ledger gives split indices, item identifiers, hashes, inclusion and four verdicts per task and item. Read masks as strings in ABCD order. Blank grades denote exclusion. The verifier checks stored masks against each response, reconciles 100 replacements to the published and proposed keys, and compares per-model counts to the score and grading ledgers. Of 621 additional credits from multiple targets, 189 arise on five items accepting every choice, including 149 on four prose annotations. The public reconstruction below checks those decisions against pinned sources.

The two external key replays have a text-free grade ledger and a separate [source and reproduction guide](CROSS_BENCHMARK.md). The offline verifier reports their totals under the external_keys field.

### Rebuild the central results from public inputs

Run these commands from the extracted ZIP root. Downloaded data and outputs stay in sibling directories. Start with the first command to inspect the ten mismatches and all three policies (about 9 MB). The next two recover the archived five-shot likelihoods (about 1.6 GB of downloads) and apply the independently rebuilt policies.

```sh
python reproduce/rebuild_redux.py --cache-dir ../redux-cache --out ../redux-rebuilt.csv --check-study study --report ../redux-report.json
python reproduce/fetch_predictions.py --cache-dir ../prediction-cache --out-dir ../predictions
python reproduce/rebuild_scores.py --predictions-dir ../predictions --alignment ../redux-rebuilt.csv --out-dir ../scores
```

The first step must match 17,100 task/item rows. The final report in `../scores/score_summary.json` gives the 69-model contrasts, changed decisions, mismatch IDs and reversed pairs. The expected changes are 5,680 of 391,851 decisions, with 621 gains on multiple-target items. [REDUX.md](REDUX.md) describes source reconstruction, [NATIVE.md](NATIVE.md) runs all three pinned graders in separate environments, and [SCORES.md](SCORES.md) covers model selection, individual runs and offline reuse.

For the same 5,679 items, the Lighteval mask and ordered choices yield the prefix b9866ffac9fe (redux_replay.lighteval_common_sha256). For EvalScope the paper uses the first 12 hex characters of `redux_replay.evalscope_common_sha256` from the offline verifier. For each of the 5,679 retained EvalScope rows, in ascending subject and numeric Redux split position, join the canonical UID, exact question SHA-256, native ordered-options SHA-256 and four-bit acceptance mask with tabs. Terminate every row with LF and hash the concatenated UTF-8 bytes with SHA-256. The full digest is `8d6bd0485f81b4b046e75f07b7bd08917201a530ffc322a0b3d5ba88cd5c70d7`.

### Reproducibility tiers

| Tier | Needs | Covers |
|---|---|---|
| 1. Offline | this archive | `reproduce/verify_study.py`: every count listed above, in a few seconds |
| 2. Public sources | network or populated cache, task environments for native grading | Redux alignment, grading traces and fixed-prediction replay above. Separately, `reproduce/hydrate_records.py`: 14,042 MMLU items and all 9,618 patch records from pinned sources (53 s on one laptop) |
| 3. Withheld | authors only | masked repository identities, private census snapshots, nonpublic outputs, LLM transcripts |

Five rescoring results and two opportunity counts (below) are stored values that the verifier reads back. Tier 3 inputs are represented by aggregates in `study/`. Their digests fix the published aggregates but do not let a reader recheck the withheld rows.

### Version dates and copy histories

The verifier joins the 14 released-dataset copies in the census to study/timing.csv and the five specific releases in study/releases.csv. It checks dates and joins the twelve later entries to observed outcomes by family and copy. The carrying counts are historical. The dates refer to the Git revisions introducing the audited file contents. One inherited history has no reliable local upload date. The package omits raw Git histories and withholds commit IDs for pseudonymous copies. The sensitivity check cannot establish when maintainers saw a release.

`study/opportunity_ladder.csv` narrows the 47 Post entries created after the family reference dates by stricter definitions of opportunity. The verifier recomputes four of its six rows from the census and the dates above. The other two (1/44 and 1/38) need file dates of copies outside `study/timing.csv` and are read back. Of the 47 copies, 42 carry none of the wrong-key changes, four carry 1.00–3.29% and one carries 93.03%, so any cut-off between 3.29% and 93.03% gives the same count.

### Optional audit of dataset copies

For translated MMLU copies the writer uses Harrier proposals with a MEXMA veto. See [Copies from other publishers](COPIES.md) for the proposal evaluation and its limits. Use `python code/errata_lint.py --file COPY --json report.json --fix candidate.jsonl` after reconstructing the canonical data and correction records below. Omit `--fix` for report mode. Provide `--id COLUMN` for a documented source ID if available. MMLU recognizes `sample_id` by default. A filtered run with `--where` exports only the selected rows.

- `PATCH` (`AUTO`) means eligible. Check `written` to count actual changes. `ABSTAIN` (`REVIEW`) leaves a candidate untouched and records the reason. `UNCHANGED` (`SKIP`) includes absent or already corrected items. No operator action is required. Exit 1 signals a live finding even if nothing was written.
- By default, MMLU requires a unique canonical item and target with literally equal question and option texts. Reordered choices need a unique, verified mapping. Inconsistent keys or answer fields prevent the edit. A drop is reported in `--fix-mode clean` and skipped in `--fix-mode relabel`. Neither mode removes rows. `--embed` broadens the audit at 0.62 by default. Neither the embedding score nor a matching ID authorizes a write. The census calibration stays at 0.65.
- The general `code/errata_lint_x.py` CLI requires matching normalized content and checks declared anchors. For explicit removal records it also requires `--allow-drop`. Incomplete question rewrites and type-changing test migrations abstain. The partial-question override has been removed. Use trusted correction records and payloads. Structural checks cannot verify a proposed key, a translation, an explanation or a test program.
- Both tools check planned differences before publishing a separate JSONL file. Count all requests, actual writes and abstentions separately. With zero writes, precision is undefined. Run `python -m pytest -q code/test_errata_lint.py example` for offline checks.

#### Checking dataset format

Use this command to see which columns the MMLU CLI will read and to validate the question, choices and keys. It does not load an embedding model, open a correction ledger or write a file.

```sh
python code/errata_lint.py --file COPY --check-format
```

Declare a mapping for a copy that uses different column names. For example, a Parquet dataset might store the question in `prompt`, the list of choices in `alternatives` and the grader key in `ans`.

```sh
python code/errata_lint.py --file custom.parquet --check-format \
  --question-column prompt --choices-column alternatives --answer-column ans
```

Use the same column flags on the audit or fix command. For separate choice columns, use `--option-columns first second third fourth` in their original order. Supply `--answer-column` again for each additional custom key column that must stay in sync. The first declared key is the primary one. The writer also checks and updates the usual answer aliases, and keeps the input column names in the candidate JSONL.

The primary key must be a single choice letter or a zero-based choice index. For one-based indices, nested answers or sets of accepted choices, provide a dataset-specific adapter. The tool cannot infer which column a third-party grader reads. When common answer-like names remain unmapped, report mode lists them and an automatic write requests an explicit key mapping. The format check reports per-row issues separately so occasional missing options or malformed keys do not hide a valid column mapping.

#### Matching translations by content

Use the hydrated MMLU data and a translated copy. Install PyTorch and Transformers with Qwen3 support for live embedding retrieval. The first invocation may download two checkpoints from the Hub. The offline table checks do not need the models.

```sh
python code/errata_lint.py --file COPY --translated --json report.json
python code/errata_lint.py --file COPY --translated --json report.json --fix candidate.jsonl
```

For translations, the V1 matcher runs once per encoder over the whole source and copy. It matches on the question and choices. Subjects and identifiers play no part in scoring. Literal links, normalized matches and string candidates precede embedding retrieval. `--tau` sets a common embedding threshold for both encoders, 0.55 by default. Matching can reorder options. A proposed replacement requires the stored answer to map back to the original key.

Harrier proposes the row and new option. If MEXMA proposes a different row or option, the tool abstains. A missing MEXMA proposal does not block Harrier. MEXMA cannot introduce an edit. The JSON report records the primary link in `content_proposal` (row, old and new option), the second proposal in `mexma_proposal` and the surviving pair in `candidate` (row, new option). Indices start at zero. The `veto` field distinguishes `agree`, `unopposed`, `conflict` and `no_proposal` for relabels. These describe proposals before file checks. Table 27 evaluates this stage.

The file writer can abstain even on a surviving proposal. It checks for unique source and target content, consistent answer fields, valid replacements, an unambiguous permutation and conflicting instructions. For embedding matches the Harrier score must reach 0.55, with item cosine at least 0.55 and a lead of at least 0.05 in both directions over available rivals. Both affected options need literal matches or reciprocal alignment with cosine at least 0.50 and a lead of 0.05. Inspect `reason` and `evidence`. Only `written` counts actual changes. No rows are deleted. Translation mode returns exit 1 for a live finding or abstention. Verify meaning and key validity separately, including when the encoders agree.

Harrier uses left padding and the final token after the parallel-sentence retrieval prompt. MEXMA uses the first token. Both use a limit of 256 tokens and normalize in float32. CPU and GPU batching can give small score differences at cutoffs. For offline inference supply `--harrier-path DIR` and `--mexma-path DIR` for the [pinned revisions](COPIES.md#inputs). Missing required weights stop the run before publication. `--translated --bge-only` selects the separate BGE-M3 baseline at 0.62. `--embed` alone broadens diagnostics and never authorizes nonliteral changes.

#### Historical translation results

Run `python reproduce/verify_linter_default.py` to check the historical block of Table 26 offline. Each row in that block covers 373 requests on each of seven distinct translations (2,611 in total). `python reproduce/verify_copies.py` covers the proposals in Table 27. `python reproduce/verify_writes.py` checks the separate file-write results in Appendix B.8.

| Method | Reference match | Different row | Different option | Unresolved edit | No edit |
|---|---:|---:|---:|---:|---:|
| ID or position | 2,596 | 3 | 0 | 11 | 1 |
| Historical V1 (0.62) | 2,385 | 4 | 1 | 10 | 211 |
| Frozen comparison (0.65) | 2,335 | 3 | 1 | 10 | 262 |

The historical V1 setting adds 38 matching drops, 12 matching relabels and a wrong-row drop in Hindi MMMLU (logical_fallacies/93, score 0.626621). Check the row and option order before using candidates. A reference match does not verify the translation. These counts include historical `REVIEW` writes. They do not measure the current writer. All tables through the end of this section describe historical policies.

#### Automated agreement on translations

The verifier checks both aggregate digests, the German threshold grid and all action subtotals. Its `translated_baselines` output reports each policy separately for seven distinct original copies and two matched Chinese/Korean stress conditions. The latter share a shuffle and removal mask. Only `permuted` also reorders choices. Each `_aligned` method uses the same links as its plain counterpart and adds V1 option alignment.

Use `study/baseline_summary.csv` for per-copy counts and `study/baseline_development.csv` for German calibration. Select one setting and one policy. The full policy includes every primary request. The `all` rows already contain drops and relabels. The automatic reference shares IDs or positions with some methods. To recover agreement on resolved edits, divide the matching count by the sum of matching, wrong-question and wrong-option counts. This measure cannot establish semantic correctness.

This comparison counts every request, including two unedited cases excluded by the earlier study (236 versus 234 skips). At the historical V1 threshold of 0.62, one Hindi wrong-row drop previously marked unresolved counts as wrong under the comparison rule. The historical 0.65 comparison is unaffected. These summaries reproduce the tables offline. Recomputing embeddings and reviewing individual links require inputs outside this kit.

#### Candidate edits by action

`study/triage_summary.csv` compares three policies on the same requests: document ID or row position, the V1 matcher at 0.65, and a gate that applies an edit only when both agree (`auto`), writes the rest to a review list (`review`), or leaves the row alone (`skip`). On the seven original translated copies the gate gives 2,151 / 235 / 1 for the 341-record primary policy and 2,348 / 262 / 1 for the 373-record full policy. The other cohorts change the Chinese and Korean copies by shuffling, removing rows, permuting options, or making IDs missing or stale. Use the `ALL` rows for totals. `correct`, `wrong_question`, `wrong_option` and `unresolved` compare `auto` edits with the automatic reference, not with human judgement.

`study/action_breakdown.csv` splits the 9,112 demonstration edits by family and action. HellaSwag drops make up 8,517 of them, so read the `all except HellaSwag` row (594 of 595) as well. `gated_*` columns show the same edits under the linter's own triage.

## 2. Optional synthetic copy audit

```sh
python code/errata_lint_x.py --family toy --file example/copy.jsonl --records example/records.jsonl --text question --answer answer --id id --id-format "toy/{}" --fix patched.jsonl
python code/errata_lint_x.py --family toy --file patched.jsonl --records example/records.jsonl --text question --answer answer --id id --id-format "toy/{}"
```

The first command exits with status `1` (live erratum found) and writes `patched.jsonl` (changing item `0001` from `8` to `9` while leaving item `0002` at `4`). Re-linting `patched.jsonl` exits with status `0`.

## 3. Reconstruct canonical items and all 9,618 patch records from pinned public sources

Rather than redistributing third-party benchmark prose or annotations, `reproduce/hydrate_records.py` fetches the public upstream releases at the exact commit hashes pinned in `reproduce/upstream_pins.json` (terms per source are listed in `study/census_terms.csv`) and builds `data/items/canonical.parquet` (14,042 MMLU items), `results/errata_records.jsonl` (373 MMLU `errata-patch/2` records) and `results/errata_records_v3.jsonl` (all 9,618 `errata-patch/3` records across seven families):

```sh
python -m pip install huggingface_hub datasets
# Hydrate MMLU only (fast) or all seven benchmark families:
python reproduce/hydrate_records.py --work-dir . --family mmlu
python reproduce/hydrate_records.py --work-dir . --family all
```

Of 9,618 records, 9,614 are current and four preserve withdrawn MMLU flags from Redux 1.0 that Redux 2.0 marked as OK.

```sh
# Inspect a local copy using errata-patch/3 records
python code/errata_lint_x.py --family gsm8k --file <copy.parquet|jsonl> --text question --answer answer --id id --id-format "gsm8k/{}"
```

A live finding exits with code 1. Inspect the summary to distinguish findings from an execution error. The Hub example reads the current public copy, which may change. The four GitHub inputs are checked against SHA-256 digests on download, including the two tagged MBPP+ assets.

Install `torch` and `transformers` for `--translated`, and `sentence-transformers` for `--embed` or `--translated --bge-only`. `SHA256SUMS.txt` lists the SHA-256 digest of every shipped file in the ZIP.
