# MMLU errata counts by subject

For the December 3 independent second reading, the reconciled reference, the
observed-edit results and the local manuscript draft, start with
[Second-pass review and patch results](SECOND_PASS_REPORT.md). The experiment
tables below document the original frozen reference and the first assistant pass.

The archived snapshot contains 373 correction records across a roster of 57 subjects. The primary policy includes 341 records. These tables identify the records eligible for the patching experiment.

## Reproduce the tables

From the project root, run the following command with Python 3. It uses the standard library and writes both CSV files to the analysis results directory (`analyses/translated-patches/results/`), replacing earlier outputs.

```sh
python analyses/translated-patches/scripts/build_errata_counts.py
```

If the snapshot is stored elsewhere, point the script to the directory containing the three input files. To compare a fresh run with the archived tables, choose a separate output directory.

```sh
python analyses/translated-patches/scripts/build_errata_counts.py --results-dir "path/to/artifact/results" --output-dir "reproduced_counts"
```

## Counting rules

1. Read the subject roster from `key_audit.csv` using `copy = openai/MMMLU` and `config = ZH-CN`. Initialize all 57 subjects with zero counts so that subjects with no records remain visible.
2. Read each line of `errata_records.jsonl` once. The part of `source_id` before the slash identifies the subject. The `fix` field specifies an answer-key change (`relabel`) or question removal (`drop`).
3. Include every `drop` in the primary scope. For each `relabel`, match its `source_id` to `uid` in `adjudication.csv`. Include the record only when both `haiku` and `codex` equal `corrected`. This follows the `--joint-only` selection rule in `artifact/code/errata_lint.py`.

## Read and check the outputs

- `errata_counts_by_subject.csv` contains one row per subject. In each row, `total_records = relabel + drop` and `primary_records = primary_relabels + drop`.
- `errata_record_scope.csv` contains one row per correction. Filter `in_primary_scope = 1` to identify the 341 primary records. The two adjudication fields are blank for drops because all drops qualify.
- Across the snapshot, the full inventory contains 100 relabels and 273 drops. The primary scope contains 68 relabels and the same 273 drops. Seven subjects have zero records. The script checks these totals before writing either file.

## Verify the five v3 cases

Run the following command from the project root with Python 3.

```sh
python analyses/translated-patches/scripts/check_v3_scope.py
```

The script reads the three original inputs listed above and `errata_records_v3.jsonl`. It selects MMLU records marked `withdrawn` or `disputed` and matches each `item.source_id` to the full inventory by exact ID. It writes one row per match or missing ID to `v3_scope_crosscheck.csv`. The `--results-dir` and `--output-dir` options work as in the count script.

| v3 status | Source IDs | In the full 373 | In the primary 341 |
|---|---|---:|---:|
| Withdrawn | `astronomy/5`, `astronomy/88`, `astronomy/84`, `global_facts/4` | 0 of 4 | 0 of 4 |
| Disputed | `international_law/61` | 1 of 1 | 0 of 1 |

The four withdrawn Redux flags are absent from the full inventory, so their vote fields are blank in the CSV. The disputed relabel is already one of the 373 records. Both adjudicators recorded `original`, which excludes it from the primary policy. To check that row by hand, look up `international_law/61` in `errata_records.jsonl`, then match the same ID in the `uid` column of `adjudication.csv`.

## English-to-translation reference mapping

`reference_mapping.csv` has one row per correction, dataset and language. The four configurations cover 373 English questions each. Filter `source_id` to follow one question. Filter `in_primary_scope = 1` for the 341 primary records in each configuration.

**Find the original row.** Paths are relative to the snapshot's `artifact/` directory. Both row indices start at zero and refer to the entire original file, before filtering or sorting. For Parquet, read the indicated row with `pq.read_table(path).slice(index, 1)`. For CSV, index the records returned by `csv.DictReader` with the file opened using `newline=""`. A quoted record can span several physical lines. Global-MMLU supplies a literal `sample_id`. For MMMLU, `translated_id` denotes the canonical subject and position assigned to that translated row under the handoff convention.

For example, English `high_school_world_history/213` is at row 6065. Both Chinese files contain the matching question at row 6066 (local position 214). Both Korean files contain it at row 6065 (local position 213). The replacement option is C in all four files.

**Evidence and coverage.** The script checks the saved input hashes, aligns the English raw file to the canonical questions and Global-MMLU English IDs, and compares each translated question and its four ordered options verbatim across the two copies of the same language. For the programmatic checks, it also compares the candidate against all translated items in its subject using the archived bilingual embeddings. Acceptance requires the same top candidate as the ID and row position, a cosine of at least 0.50, a lead of at least 0.015, and subject key agreement of at least 99% on non-inventory items. For relabels, it checks the target option by exact text or a separate option comparison. These cutoffs govern this reference-building script. It uses archived BGE-M3 vectors, so its automated content evidence partly overlaps with that used by the linter.

The resulting table contains 1,310 programmatically supported mappings and 182 mappings with an item-level reading of the question and choices. These readings were performed by the assistant. Review notes for ambiguous candidates are in `reference_reviews.csv`; the script also records the reviewed world-history item and the three Platinum math items. A spot-check of the automated route for `abstract_algebra/34` confirmed both linear-map statements and all four ordered truth pairs in Chinese and Korean. All 1,492 rows have a matched question in this snapshot. The 400 relabel rows also have a mapped replacement option. Drops have an empty option field.

If the evidence is insufficient, `mapping_status` is `unresolve`, both translated locator fields are empty, and `reason` describes the uncertainty. If only the replacement option is unclear, the verified row remains available and `option_status` is `unresolve`. During the subsequent patching experiment, revisit any disagreement or exceptional linter outcome against the original question and all four choices before using it to score repairs.

**Reproduce.** From the repository root, use Python 3.12 with NumPy and PyArrow from the project's cached requirements, then run:

```sh
python analyses/translated-patches/scripts/build_reference_mapping.py
```

The command writes only `reference_mapping.csv`. Supply `--artifact-dir` if the verified snapshot is elsewhere and `--output-dir` to write a separate comparison copy. Keep the snapshot's `SHA256SUMS.txt` in the parent of `artifact/` and retain the original cached embeddings.

## ID-only patch experiment

On the archived snapshot, the ID-only baseline edited the wrong question once in each Chinese copy and zero times in either Korean copy. Both Chinese edits arose from the same source correction, `high_school_world_history/213`. Its ID selected original data row 6065. The reference locates the intended Chinese question at row 6066. Row 6065 also carried A, so the published-key check passed and the output file changed its key from A to C. All row indices start at zero.

| Dataset | Config | Wrong joins / eligible (primary) | Wrong-question edits / eligible (primary) | Wrong joins / eligible (full) | Wrong-question edits / eligible (full) |
|---|---|---:|---:|---:|---:|
| Global-MMLU | zh | 1/341 | 1/341 | 1/373 | 1/373 |
| MMMLU | ZH-CN | 1/341 | 1/341 | 1/373 | 1/373 |
| Global-MMLU | ko | 0/341 | 0/341 | 0/373 | 0/373 |
| MMMLU | KO-KR | 0/341 | 0/341 | 0/373 | 0/373 |

All 273 drops per configuration removed the reference row under both policies. The full policy includes the primary policy. Treat the two runs as separate analyses when reporting denominators.

### Reproduce and inspect the run

From the repository root, use Python 3.12 with the NumPy and PyArrow dependencies described above. The ID-only run uses the archived raw splits, canonical IDs, correction records, adjudication and saved reference CSV. It runs on CPU.

```sh
python analyses/translated-patches/scripts/run_id_only.py
```

To replay in a separate directory or use a relocated snapshot:

```sh
python analyses/translated-patches/scripts/run_id_only.py --artifact-dir "path/to/artifact" --reference analyses/translated-patches/results/reference_mapping.csv --output-dir "reproduced_id_only"
```

- `id_only_summary.csv` gives denominators, wrong joins, wrong-question edits, same-question wrong-option edits, correct edits and skip counts. Filter `fix = all` for the eight overall results. The `relabel` and `drop` rows break down those same totals.
- `id_only_ledger.csv` gives one row per source ID, configuration and policy. Filter `wrong_question_join = 1` to inspect wrong joins, or `outcome = wrong_question_edit` to inspect confirmed changes to the wrong row. `old_key` and `new_key` are observed labels at the selected row. A dropped row has an empty new key.
- For Global-MMLU, the baseline converts the documented `subject/test/index` ID to `subject/index`. For MMMLU, it assigns canonical IDs in original file order. Both assume A–D option order. A missing or duplicate ID causes a skip. An existing replacement key is recorded as already corrected. A different existing key from the published one also causes a skip. Otherwise the baseline writes the replacement letter or removes the row.
- Each policy starts from the original data. The script writes a temporary patched copy with stable original row indices, reads it back, compares all fields, and checks every change or deletion against the edits applied. It scores the observed changes against the reference row and replacement option. The temporary files are discarded after the comparison.
- The reference SHA-256 for the reported run is `4834edfb6749d9e5cdb9b131d5d3db424c1888eeeb87a8c09acc0d66cc1bd598`. The script prints the digest on each run.

## Compare errata-lint with ID-only at 0.62 and 0.65

Across all 16 patched copies, every observed linter edit agreed with the saved reference on the target question and, for relabels, the replacement option. The number of edits fell as the threshold increased. Each entry below gives **correct / wrong / skipped** per dataset. Global-MMLU and MMMLU had identical results within each language. The groups overlap and should be reported separately.

| Language (each dataset) | Eligible | ID-only | errata-lint 0.62 | errata-lint 0.65 |
|---|---:|---:|---:|---:|
| Chinese | 341 primary | 340 / 1 / 0 | 322 / 0 / 19 | 306 / 0 / 35 |
| Chinese | 373 full | 372 / 1 / 0 | 352 / 0 / 21 | 334 / 0 / 39 |
| Korean | 341 primary | 341 / 0 / 0 | 307 / 0 / 34 | 293 / 0 / 48 |
| Korean | 373 full | 373 / 0 / 0 | 334 / 0 / 39 | 317 / 0 / 56 |

For `high_school_world_history/213`, the linter skipped the Chinese correction at both thresholds. In Korean, its accepted score of 0.648073 gave a correct edit at 0.62 and a skip at 0.65. Each Korean full-policy run also produced two wrong-question joins, `college_chemistry/5` and `college_chemistry/92`. The CLI classified them as `changed` and `forwarded`, respectively, and edited neither row. A `forwarded` status at a wrong join describes the label at the selected row.

The English vector preparation ran on an NVIDIA GeForce RTX 3050 6GB Laptop GPU. It filled 34,205 missing texts in 304 seconds. The CPU matching and file comparisons took another 109 seconds with the completed cache. The following excerpts are from the completed run's stdout.

```text
English vectors: 59010 unique texts; 34205 outside the archive.
Encoding on cuda; max length 256; batch size 16.
34205/34205 available (304s).
Running full matcher for CohereForAI/Global-MMLU zh.
Running full matcher for CohereForAI/Global-MMLU ko.
Verified 16 patch outputs and 5,712 record outcomes.
```

The two matcher progress messages correspond to the two distinct ordered language inputs. For each language the runner verified equality of the MMMLU and Global-MMLU matcher inputs, reused the threshold-specific links, then invoked the CLI and checked a separate patched file for each dataset, threshold and policy.

Use Python 3.12 and a CUDA-enabled PyTorch installation for the GPU run. The encoder uses the English and translated text locally. Only public model files are downloaded. From the project root, install the packages and run the comparison. The following PowerShell example uses the CUDA 12.8 build of PyTorch.

```powershell
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip install sentence-transformers==3.4.1 transformers==4.49.0 "huggingface-hub<1" numpy==2.5.5 pandas==3.1.2 scipy==1.18.1 pyarrow==26.0.1 rapidfuzz==3.14.7 datasketch==2.0.0
$env:PYTHONHASHSEED = "0"
$env:OPENBLAS_NUM_THREADS = "2"
$env:OMP_NUM_THREADS = "2"
$cache = Join-Path $env:TEMP "acl-lint-vector-cache"
python analyses/translated-patches/scripts/lint_vectors.py --cache-dir $cache --batch-size 16
python analyses/translated-patches/scripts/run_lint_comparison.py --cache-dir $cache --batch-size 16 --output-dir reproduced_lint
```

The first command that uses the cache prepares the missing English vectors. The second command reuses them, which frees GPU memory before matching. Both accept `--artifact-dir` and `--model-dir`. The comparison accepts `--output-dir` for a separate replay. For offline use, supply a local Sentence Transformers model directory from `BAAI/bge-m3` revision `5617a9f61b028005a4858fdac845db406aefb181`. Its `pytorch_model.bin` SHA-256 is `b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38`.

### Matching and scoring

1. Load the hash-verified archived BGE-M3 vectors for the English Redux subset and each translation. Compute missing English vectors at the pinned revision with normalized embeddings and a maximum sequence length of 256. The handoff archives store vectors in float16 and do not record a model commit. The revision above applies to the newly generated vectors.
2. Match all 14,042 English questions against the full translation. Verify that every target row has a canonical subject and that all 57 subjects are present. Run the shipped `lineage.link` threshold sweep with the CLI's `mh_question_only=True` setting. Exact, normalized and MinHash stages precede the embedding stage. Each threshold receives its own greedy one-to-one assignment. The runner reuses a match only when the full ordered matcher inputs are identical, including target row IDs, subjects, questions and ordered options.
3. Run the shipped `errata_lint.main` with `--embed --fix-mode clean --fix` for each configuration, threshold and policy. The primary run adds `--joint-only`. Each run receives its precomputed links after an input equality check. The script reads back the patched JSONL and checks every original field, key change and deletion against the original row index. Temporary benchmark text is discarded.
4. Score the observed changes against `reference_mapping.csv`. A correct relabel requires the reference row and replacement option. A correct drop requires removal of the reference row. A wrong-question join that produces no change counts as a skip for the edit comparison. Skips are broken down into absent links, changed keys, already-forwarded keys and unpatchable options. The reference includes automated mappings that share BGE-M3 evidence with the linter. The scores measure agreement with this saved reference.

Filter `lint_comparison_summary.csv` to `fix = all` for overall counts. Relabel and drop rows break down the same denominator. The primary and full policies overlap. In `lint_comparison_ledger.csv`, each row records the reference, the linter stage and score, its decision and observed edit, and the corresponding ID-only result. `lint_run.json` identifies the inputs, software and run times.

## Manual review queue

`manual_review_queue.csv` contains 196 question–configuration pairs covering 67 distinct English questions. Each Chinese configuration has 40 cases and each Korean configuration has 58. Policies that produce identical outcomes for a record are grouped. The two threshold results remain visible side by side. The queue includes all evaluated world-history records, row disagreements, incomplete or nonidentity option alignments, and skipped edits including forwarded-key skips. An `absent` status means the linter returned no accepted link. Inspect the raw translation to establish whether the source question is present. In a permutation such as `[1, 0, 2, 3]`, English A maps to translated B and English B to translated A.

Sixty cases already have an assistant item-level reference review; 136 previously used the programmatic reference. The two `previous_reference_*` columns preserve that evidence for comparison. The queue describes required checks and makes no claim of completed human review. The handoff also calls for a documented spot-check of agreeing records outside world history; the existing algebra spot-check is described above.

Rebuild the queue with `python analyses/translated-patches/scripts/build_manual_review_queue.py`. To inspect case 1 locally, run `python analyses/translated-patches/scripts/build_manual_review_queue.py --show 1` using the project's PyArrow environment. Use another case number to inspect a different row. The command reads the source and each distinct candidate row from the original files and displays the stems and four options. Compare the stem and options before consulting the saved reference outcome. In a separate review copy, record the reviewer, verified zero-based row, option order, replacement option where applicable, and a short reason. Mark genuinely ambiguous decisions `unresolved`. Keep full question and option text local.

## Item-level review results

`manual_review_results.csv` covers 196 queue entries (67 English questions, 98 question–language pairs). The assistant compared the English stem and each option with the translated candidate and examined competing rows. The English test CSV used for reading was checked against the pinned English Parquet. Within each language, the two datasets had identical stems and ordered choices at every inspected candidate row. One reading therefore supports two dataset-specific records. These are assistant judgments pending any human adjudication.

All 196 reference **row identities** were confirmed. In 162 entries the stem and all four option correspondences were sufficiently clear. In 34 entries (17 question–language pairs across 16 English IDs) at least one component remains **unresolved**. Each Chinese dataset has five such entries and each Korean dataset has twelve. A confirmed row can still contain a mistranslation, a missing distinction or an ambiguous option. Definitive row identification alone does not establish semantic equivalence.

Filter `review_status = unresolved` and read `reason`. The four `english_*_maps_to` fields give independently reviewed target letters; a blank means no confident equivalent was established. `stem_equivalence` tracks ambiguity in the question separately. Each threshold has separate checks for the selected row and its predicted option permutation. The verified replacement letter may still be available when a different option is uncertain. The review addresses correspondence rather than the scientific validity of a proposed answer.

**Effect on the earlier comparison.** The only unresolved *replacement* is C for Korean `virology/45` in both datasets. Korean C can be read as a large bat; a reviewer should decide whether it denotes the specific English animal category here. This correction occurs only in the full policy. The saved reference gave ID-only credit for the edit. Pending confirmation, each Korean full-policy ID-only result has **372 confirmed correct edits and one edit with unresolved option equivalence**. The linter skipped that edit at both thresholds. The earlier ledgers record their original scoring against the frozen reference.

**Private reading packet.** Open [the first-pass reader](../private_review/unresolved_comparisons.html) locally. For each outstanding question–language pair, it shows the English original, the raw translated question, Vietnamese glosses of both, all four choices, the relevant dataset locators and the reason for review. Highlighted fields need a decision. Vietnamese glosses deliberately retain problematic wording and numbers. The local packet and glosses are excluded from Git because they contain benchmark material. To regenerate the packet on the review machine, run `python analyses/translated-patches/scripts/prepare_manual_review_packet.py` with PyArrow installed and the private gloss file present.
