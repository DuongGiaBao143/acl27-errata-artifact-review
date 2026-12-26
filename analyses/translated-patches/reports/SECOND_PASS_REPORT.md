# Second-pass review of translated MMLU patch targets

## Results

Both assistant readings identified the same target row for every one of the
196 queue entries. They also agreed on the proposed replacement wherever
one could be verified.

**Final adjudication (3 December 2026).** The final review confirmed
that option C of Korean `virology/45` should remain `unresolved` in both
dataset copies (cases 177 and 179). The target row is confirmed. The Korean
wording could name the group intended in English or simply describe a bat’s
size. The available text does not settle which reading applies.

ID-only changed B to C on that row under the full policy. Each Korean copy
therefore has **372 confirmed correct edits and 1 unresolved edit out of 373**.
The linter skipped the item at both thresholds. Compared with the frozen
reference, only the full-policy ID-only edit for Korean `virology/45` changed
from correct to unresolved in each copy. **No observed edit changed score between
the first and second assistant readings.**

Each cell below gives **correct / wrong / unresolved edit / skipped**.
Each row applies separately to Global-MMLU and MMMLU. Every observed wrong
edit in this table was a wrong-question edit. Same-question wrong-option
edits were zero throughout.

| Language | Policy | Eligible | ID-only | Linter at 0.62 | Linter at 0.65 |
|---|---|---:|---|---|---|
| Chinese | Primary | 341 | 340 / 1 / 0 / 0 | 322 / 0 / 0 / 19 | 306 / 0 / 0 / 35 |
| Korean | Primary | 341 | 341 / 0 / 0 / 0 | 307 / 0 / 0 / 34 | 293 / 0 / 0 / 48 |
| Chinese | Full | 373 | 372 / 1 / 0 / 0 | 352 / 0 / 0 / 21 | 334 / 0 / 0 / 39 |
| Korean | Full | 373 | 372 / 0 / 1 / 0 | 334 / 0 / 0 / 39 | 317 / 0 / 0 / 56 |

At 0.65 the linter completed 16 fewer primary repairs per Chinese copy and
14 fewer per Korean copy. On the full inventory the corresponding losses
were 18 and 17. The additional skips were absent links. At both thresholds
the Korean linter linked the wrong chemistry question once under primary and
twice under full. One selected row already had the proposed key. The other,
eligible only under full, had a changed key. Neither join altered a file.
The Chinese ID-only wrong edit came from selecting row 6065 for a correction
whose intended row was 6066. The linter skipped that correction.

The [paired CSV](../results/paired_results.csv) and [equivalent JSON](../results/paired_results.json)
give 48 rows covering four configurations, both policies, both thresholds,
and all/relabel/drop. They report skips by reason, wrong joins, both wrong-edit
categories, the fraction edited and correct repairs per eligible record.
Every eligible record has one edit outcome. The 5,712 paired rows reuse the
2,856 ID-only observations across the two linter thresholds. The full Korean
ID-only result has 372/373 graded edits per copy. All other runs grade every
observed edit.

## Where the readings differ

There are 108 changed component judgments (50 stems and 58 option mappings)
and 40 changes to the derived case status. Together these are 148 field
changes across 80 dataset entries, or 40 question–language pairs. They
cover 34 English IDs. An empty first-pass correspondence for a relabel or
individual option means unresolved. The change table retains that original
cell beside its normalized meaning. An explicit second-pass
`no_equivalent` is a decision that none of A–D expresses that option.

| First-pass status | Second-pass status | Queue entries |
|---|---|---:|
| Resolved | Resolved | 140 |
| Resolved | Unresolved | 22 |
| Unresolved | Resolved | 18 |
| Unresolved | Unresolved | 16 |

For Chinese `global_facts/45`, unit conversion establishes that three of
the four options lack equivalents. The item was a drop, so its known row is
sufficient to score the deletion. For Korean `formal_logic/4`, the scope of
negation identifies a cross-letter correspondence and a missing equivalent.
For Chinese `high_school_world_history/213`, the passage and a distractor
change meaning, while the intended replacement C on the verified row remains
identifiable. These decisions affect translation evidence and leave repair
scores intact.

The independent pass left **38 entries** open. Reconciliation added two
Chinese copies of `logical_fallacies/49`. Both readings originally accepted
the stem. The Korean comparison exposed a lower-bound distinction that can
also arise in the Chinese wording. Whether exactly one claim satisfies that bound remains open. The row and replacement A are identifiable under either reading.
The final reader therefore covers **40 entries, or 20 question–language
pairs** (8 Chinese and 12 Korean). Nineteen pairs concern translation evidence
only and still await a decision. The Korean `virology/45` pair is the one
with the final reporting decision described above.

## What the comparison measures

An edit is correct here when it removes the intended question or writes the
intended replacement option on that question. This is a test of whether a
patch reaches its target. The scientific validity of the English correction is
a separate question. A known mistranslation can identify a missing equivalent.
A term that admits two plausible readings can leave an edit ungraded.

The full inventory contains 100 proposed relabels and 273 drops. The primary
policy takes 68 jointly supported relabels and the same 273 drops. Counts are
per dataset and language. The primary cohort is a subset of the full cohort.
The two datasets also have identical ordered benchmark content within each
language. Adding those denominators would double-count observations.

## How to inspect a decision

1. Open [the local reader](../private_review/unresolved_pass2.html) for the
   evidence on all 20 pairs, including the case with a final reporting decision. It groups equivalent dataset copies, displays
   both originals with Vietnamese readings, and specifies the part to decide.
   [Unresolved file edits](../results/unresolved_edits.csv) lists only observed mutations
   retained as ungraded in this reporting round, with one record per actual
   run. The ID-only baseline has no threshold.
2. Match the same `case_number` in [the first reading](../results/manual_review_results.csv)
   and [the independent second reading](../results/manual_review_results_pass2.csv).
   [The change table](../results/review_changes.csv) lists each differing judgment and its
   effect on either method's observed edits. It compares semantic fields,
   excluding changes in wording of notes and differences in field vocabulary alone.
3. [The reconciled reference](../results/reference_reconciled.csv) covers all 1,492 source
   correction–dataset–language combinations. It records the original locator,
   the two readings where available and the working reference used to score.
   The [paired ledger](../results/paired_ledger.csv) gives both methods' actual selections,
   observed changes and scores under the original, first-pass, second-pass and
   reconciled references. Outside the queue those comparisons retain the frozen
   reference. A wrong join with no change to the file counts as a skip. The
   wrong-join column is an additional diagnostic.

## Independence and coverage

The queue contains 196 entries for 67 English questions. The second pass first
extracted the raw English stem and A–D, and every distinct candidate from the
positional, ID-only, saved-reference and two linter locators. Fresh assistant
readers received the raw items and locators, without keys, permutations,
earlier judgments or Vietnamese glosses. Byte-for-byte equality of text values
and option order across the two copies was checked separately for every
candidate. The readers therefore assessed 40 Chinese and 58 Korean bilingual
comparisons, including the competing history and chemistry rows. Each reading
was then attached to both raw file paths and their zero-based row indices.

The 1,296 records outside the queue retain the original reference method.
Of these, 1,174 had programmatic position and content checks and 122 had prior
item-level evidence. The programmatic evidence partly shares the linter's
embedding model. For the previously documented control `abstract_algebra/34`,
the two linear-map statements, printed dimension bound and four truth-value
pairs matched raw row 34 in all four files on repeat inspection. That control
is outside the queue denominator. The two item-level readings are attributed
to the assistants. The final decision on how to report the Korean
replacement is recorded above.

### Literal evidence for the programmatic references

We checked the frozen row locators for all 1,174 programmatic cases outside
the review queue. The check reads the pinned English and translated files
and extracts printed numbers, Latin initialisms and capitalized multiword
names from the stem and options. It ranks rows within the same subject by
the number of distinct source anchors they preserve, without embeddings,
answer keys or positional information. Numeric overlap is also a feature of
the linter. This check provides row-level evidence only.

| Rank of the reference row | Chinese, per copy | Korean, per copy | All four copies |
|---|---:|---:|---:|
| Sole leader | 94 | 99 | 386 |
| Tied for highest overlap | 75 | 80 | 310 |
| Another row has greater overlap | 4 | 2 | 12 |
| No candidate shares a literal anchor | 130 | 103 | 466 |

The two copies per language contain the same translated items. The 12
disagreements therefore represent six source–language pairs. They flag limits
of literal matching and remain visible in the [per-case table](../results/reference_anchor_checks.csv).
The table also records how many candidates share every anchor found at the
frozen locator. This second statistic conditions on that locator. Neither
statistic changes an adjudication, option alignment or published score.

### Shipped CLI at the default threshold

All eight calls (four copies, two overlapping policies) reproduced the
archived default-threshold results. The [comparison table](../results/default_cli_check.csv)
records 2,856 report entries and 2,630 on-disk edits across the calls.
Every selected row, stage, status and fix type matched, as did every actual
drop and replacement key. These totals count repeat observations across
policies and copies. The 0.65 sensitivity results come from the earlier sweep.

The default-CLI verification used the archived Chinese and Korean embedding
arrays and rebuilt the missing English vectors on an RTX 4050 Laptop GPU
with batch size 16. The SHA-256 of the pinned BGE-M3 weights was
`b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38`.
The verification environment used Python 3.13.9, PyTorch 2.11.0+cu128,
Sentence Transformers 3.4.1, Transformers 4.49.0, NumPy 2.4.4,
pandas 2.3.3, SciPy 1.17.1, PyArrow 21.0.0, RapidFuzz 3.14.6 and
datasketch 2.0.0. The earlier timings in the paper refer to the original comparison.

## Reproduction

From the project root, with the shared CSV files present, use Python 3.12+
to replay reconciliation and scoring. Only the last command reads the large
snapshot files to verify their hashes.

```powershell
python analyses/translated-patches/scripts/reconcile_reviews.py
python analyses/translated-patches/scripts/review_provenance.py
```

For a relocated snapshot, pass `--artifact-dir <path-to-artifact>` to the
verifier. It checks original snapshot bytes, including raw CSVs. For tracked
text, it reproduces the archived Windows hashes and verifies the frozen
review outputs using LF-normalized SHA-256. It fails if content changes.

To reproduce the two follow-up checks with the [linter environment](EXPERIMENT.md),
run from the repository root. The default CLI check reads the complete test
files and calls the shipped entry point for each policy and copy. Only
embedding vectors are cached. It compares the UID, row, stage, status and fix
type against the archived ledger and compares all actual key edits and drops
on disk. Raw patched files are temporary. Use a writable local directory for
`$cache`.

```powershell
$env:PYTHONHASHSEED = "0"
$cache = Join-Path ([System.IO.Path]::GetTempPath()) "translated-patch-vectors"
python analyses/translated-patches/scripts/check_reference_anchors.py
python analyses/translated-patches/scripts/check_default_cli.py --cache-dir $cache --output default_cli_check.csv
```

To reproduce the private reading materials on this workstation, the raw
snapshot, private judgments and Vietnamese aids must also be present. Use the
project's PyArrow environment for the extraction.

```powershell
python analyses/translated-patches/scripts/prepare_blind_review.py
python analyses/translated-patches/scripts/record_second_pass.py
python analyses/translated-patches/scripts/prepare_second_pass_packet.py
```

Historical patch commands, subject blocking, CLI flags and vector preparation
are documented in the [experiment guide](EXPERIMENT.md). [Review provenance](../results/review_provenance.json)
records the dataset revisions, SHA-256 checks, matcher versions, runtime and
replay inputs. The split files, canonical input, archived vectors, eligibility
inputs and matching code matched the recorded hashes. The earlier scoring
pass reused the previously verified file diffs. The subsequent default-CLI
check rebuilt the missing English vectors and reran the matcher.
