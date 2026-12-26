# Rebuild fixed-prediction scores from public archived runs

This procedure rebuilds the saved five-shot MMLU likelihoods from the Open LLM
Leaderboard v1 public detail datasets, then applies the three studied Redux
policies. It performs no model inference. The original 69 prediction sets are
reused under each policy; these are not 69 new evaluations on each harness.

## Inputs and selection: 76 candidates to 69 models

`study/model_sources.json` lists every historical candidate, its inclusion
decision and, for each retained model, the actual timestamped run directory,
public dataset repository, immutable repository revision and 57 subject-file
paths with SHA-256, byte size and Git blob ID. For example,
`meta-llama/Llama-2-7b-hf` uses run `2023-08-29T17:54:59.197645` in
`open-llm-leaderboard-old/details_meta-llama__Llama-2-7b-hf`, revision
`297e285fda3d6fb174210a88a941e99e98056f34`.

This is a fixed candidate list from the historical collection, not a census
or random sample of the leaderboard. The collection chose the latest run in
lexicographic directory order with at least 57 MMLU subject files and 166
virology rows, then linked all subjects to original MMLU. Every retained set
contains all 14,042 original MMLU test items, with zero unlinked rows.

Seven candidates were excluded at collection:

| Candidate | Recorded exclusion |
| --- | --- |
| `meta-llama/Llama-2-7b-chat-hf` | No complete run |
| `meta-llama/Llama-2-13b-chat-hf` | No complete run |
| `HuggingFaceH4/zephyr-7b-alpha` | No complete run |
| `meta-llama/Llama-2-70b-chat-hf` | No complete run |
| `EleutherAI/pythia-6.9b` | Repository not found |
| `deepseek-ai/deepseek-llm-7b-base` | Repository not found |
| `internlm/internlm2-7b` | Repository not found |

These are historical collection outcomes, not claims about those models'
current availability or capability. No score-based exclusion is applied.
The retained run IDs were preserved at collection. Repository revisions and
per-file public byte hashes were recovered on 2026-12-14; the original
collection did not record those revision pins. Fresh downloads must reproduce
the archived numeric likelihood identities before the new caches are accepted.

## Run from an extracted release

Use Python 3.10 or later. The tested environment used Python 3.13.9,
NumPy 2.4.4, pandas 2.3.3, pyarrow 21.0.0 and pytest 9.0.3. Only NumPy,
pandas and pyarrow are needed for the two score scripts; the preceding Redux
alignment reconstruction also needs RapidFuzz. Downloads use Python's standard
library, without a Hugging Face account, token or model packages.

```sh
python -m pip install numpy pandas pyarrow rapidfuzz pytest

# Reconstruct item identities and policies independently of released masks:
python reproduce/rebuild_redux.py --cache-dir ../redux-cache --out ../redux-rebuilt.csv --check-study study --report ../redux-report.json

# Fetch all 69 pinned public runs and reconstruct their UID-aligned likelihoods:
python reproduce/fetch_predictions.py --cache-dir ../prediction-source-cache --out-dir ../public-predictions

# Recompute all scores/counts, then compare them to the released ledgers:
python reproduce/rebuild_scores.py --predictions-dir ../public-predictions --alignment ../redux-rebuilt.csv --out-dir ../rebuilt-scores
```

The 3,933 public prediction files total 1,591,531,878 bytes (about 1.48 GiB),
plus a 3,504,718-byte pinned original-MMLU file. Allow space for the reconstructed
Parquets too. Raw downloads are kept outside the release in a content-addressed
cache; every file is checked against its expected size and SHA-256. Cache names
are portable to Windows even though upstream filenames contain `:` and `|`.
The default is three concurrent models with eight downloads each. Reduce
`--model-workers` or `--workers` on a constrained connection.

Existing reconstructed model caches are reused only after numeric identity
verification. Downloads retry transient errors, while corrupt existing caches
fail explicitly. Source downloads, completed prediction Parquets, score CSVs
and JSON reports use temporary files followed by atomic replacement.
After an interruption, rerun the same command; completed valid caches survive.

For a smaller public smoke check, select an included model in **both** commands:

```sh
python reproduce/fetch_predictions.py --cache-dir ../prediction-source-cache --out-dir ../one-model --model meta-llama/Llama-2-7b-hf
python reproduce/rebuild_scores.py --predictions-dir ../one-model --out-dir ../one-model-scores --model meta-llama/Llama-2-7b-hf
```

Subset runs check their per-model ledgers but do not establish the 69-model
aggregate or rank-reversal counts. Unknown or excluded model names fail.

## Offline and existing-cache options

To exercise an actual offline reconstruction from downloaded public source
files, choose a **new output directory**:

```sh
python reproduce/fetch_predictions.py --cache-dir ../prediction-source-cache --out-dir ../offline-predictions --offline
python reproduce/rebuild_scores.py --predictions-dir ../offline-predictions --alignment ../redux-rebuilt.csv --out-dir ../offline-scores
```

Missing source files fail rather than trigger network access. Reusing an
existing prediction output directory verifies its likelihood caches and can
skip the corresponding source reads. The canonical MMLU cache is still checked.

An existing historical `olb` directory can be used directly:

```sh
python reproduce/rebuild_scores.py --predictions-dir /path/to/olb --out-dir ../cached-scores
```

It must contain all 69 `<model-with-slashes-replaced-by-__>.parquet` files.
Each must have unique `uid`, `llA`, `llB`, `llC`, `llD` columns covering all
14,042 items with finite values and the expected numeric digest. The script
does not use the cached `gold` or `order_ok` fields. It rejects duplicate or
missing UIDs instead of silently dropping them.

## Identity, duplicates and fixed choices

Canonical UIDs are `subject/zero-based-test-position` in `cais/mmlu` revision
`c30699e8356da336a370243923dbaf21066bb9fe`. Public detail-file order is not
canonical order. The fetcher parses each query's question and ordered A-D
choices, matches within its subject using NFKC normalization, collapsed
whitespace and lowercase, and consumes canonical positions in FIFO order for
duplicate complete inputs. It never matches a question hash alone and never
reorders choices. The historical collector used string separators for this
key; the new implementation uses tuple boundaries. Complete numeric agreement
tests their equivalence on these archived inputs.

There are 27 duplicate complete-input keys covering 54 canonical rows, of
which 34 rows appear in Redux. In the 69 archived sets every duplicate pair
has identical four-value likelihood vectors. FIFO therefore preserves the
historical linkage without changing any score for these duplicate pairs.
`fetch_report.json` exposes duplicate counts and any differing likelihoods.
This does not establish a unique semantic identity for duplicate questions.

`likelihood_sha256` is independent of Parquet encoding: sort rows by UID,
then hash each UTF-8 UID followed by LF and the four A-D likelihoods as
little-endian IEEE754 float64 bytes, with no header. This checks every number,
including nonwinning choices. `cached_parquet_sha256` separately identifies
the original archived file. Reconstructed Parquets can have different byte
hashes because their serialization differs; they must have identical numeric
hashes. The rebuilt native-count CSV records the **actual input Parquet byte
hash**, so this hash is reported rather than required to equal the old file.

Predictions are the argmax of the four likelihoods, with the first maximum
in A-D order selected on a tie. Published and corrected targets, inclusion,
rewrite and mismatch flags come from `redux_alignment.csv`, which can be
rebuilt independently as described in [REDUX.md](REDUX.md). Model likelihoods
are joined by UID. No regenerated score is read as an input to scoring.

## Outputs and checks

`rebuild_scores.py` writes three text-free per-model CSVs and
`score_summary.json` to the requested output directory. It first compares
every regenerated value against the reference ledgers: nine score columns in
`runtime_model_scores.csv`, six count columns in `grading_changes.csv` and
13 numeric columns in `native_model_counts.csv`. The JSON records software
versions, input-manifest hashes, strict reversal pairs and all ten mismatch
UIDs. The original ledgers are comparison targets, never score inputs.

The full 69-model check requires:

| Comparison | Item counts | Mean change (pp) | Max absolute change (pp) | Strict reversed pairs |
| --- | --- | ---: | ---: | ---: |
| Filtering, original to `ok` | 5,700 to 5,330 | +1.371619 | 2.133044 | 13 |
| Answer targets, common inputs | 5,679 to 5,679 | +0.766618 | 1.091742 | 8 |
| Filtering after excluding ten mismatches | 5,690 to 5,321 | +1.372258 | 2.139340 | 12 |
| Answer targets after excluding ten mismatches | 5,669 to 5,669 | +0.767970 | 1.093667 | 5 |

Strict reversals exclude pairs tied under either policy and are calculated
from integer hit counts. All shared-`ok` verdicts agree. The common comparison
excludes 21 rewritten option lists and has 391,851 decisions (69 times 5,679):
3,721 key-replacement gains, 1,338 key-replacement losses and 621 multi-answer
gains, with zero multi-answer losses. These give 5,680 changed decisions and
a net gain of 3,004. The 621 include 189 gains on five all-answer items; 149
of those arise from four empty-target fallbacks. Acceptance by a grading
implementation does not establish that these answers are semantically correct.

The ten mismatch flags use case-sensitive NFKC and whitespace normalization
of the question plus ordered choices. They are distinct from the lowercase
linkage rule. Nine mismatches are `ok` items and one is `published_flagged`.
Dropping them is a sensitivity analysis, not a claim of prompt equivalence for
the original fixed-prediction transfer. Filtering and answer-target changes
have different denominators and must not be added together.

The historical `es` field reuses the archived letter by position on all 5,700
rows, including the 21 rewritten options. In Appendix B.7, comparing `old`
with `es` gives five strict reversals. Comparing `es` with `lm` (5,330 rows)
gives 16. The report exposes these checks as `harness_policies.reused_letter_swaps`.
The archived letter can stand for different text after a rewrite. `es_lo` and `es_hi` bracket
their contributions by giving all rewritten rows zero or full credit. Use
`old_common` and `es_common` for the answer-policy comparison. A numerical
change caused by policy is not an improvement in model capability.

Run the new integrity and regression tests with:

```sh
python -m pytest -q test_rebuild_scores.py
```

For the optional complete-cache integration test, set `ERRATA_PREDICTIONS`
to the reconstructed 69-Parquet directory before running pytest. Without this
environment variable, only that integration test is skipped. Tests cover the
76-model roster, full public pins, duplicate-key consumption, choice order,
nonwinning likelihood corruption, missing/corrupt offline cache files, tie
handling, score-cancelling verdict changes, mismatch flags and ledger drift.

These deterministic computations do not rerun the original model generation,
measure current model performance, execute a native grader, or independently
validate correction semantics. See [NATIVE.md](NATIVE.md) for the separate
native harness probes. Public availability of old detail datasets can change;
the immutable pins and hashes allow a previously downloaded cache to remain
usable, but cannot guarantee continued hosting or identical software bytes
for the original model inference.

## Tied maxima and fallback targets

The `sensitivity` section of `score_summary.json` is computed from the same
likelihoods and masks. The archived rule takes the first maximum in A-D order.
Of 393,300 vectors, 12,886 have tied maxima. The alternative rules select the
last maximum or give every maximum equal mass. We rank expected totals in
integer twelfths under equal mass so that ties remain exact. Each rule uses the
same predictions for both graders.

| Rule | Filter mean (pp) | Reversals | Target mean (pp) | Reversals |
| --- | ---: | ---: | ---: | ---: |
| First | 1.3716 | 13 | 0.7666 | 8 |
| Last | 1.3948 | 10 | 0.7572 | 3 |
| Uniform | 1.3832 | 11 | 0.7618 | 4 |

The separate `published_on_fallback` scenario keeps first-maximum choices and
restores the published key on the four prose fallbacks. The explicitly
annotated all-four item is unchanged. Across 5,679 common questions the mean
target shift is +0.7286 pp, with six strict reversals. These sensitivity
diagnostics leave all primary ledgers unchanged.
