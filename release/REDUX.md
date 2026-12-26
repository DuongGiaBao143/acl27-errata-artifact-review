# Rebuild the Redux grading traces from public sources

`reproduce/rebuild_redux.py` reconstructs all 5,700 Redux item identities,
the three studied grading policies, and the ten normalized-input mismatches.
It downloads pinned public bytes; no private archive, predictions, prebuilt
item table, or acceptance masks are needed to construct its output. The
released masks are used only for the optional final comparison.

## Run

Use Python 3.10 or later with `pyarrow` and `rapidfuzz`. The checked environment
used Python 3.13.9, pyarrow 21.0.0 and rapidfuzz 3.14.6. Commands below start in the
extracted release directory. In the source checkout, start in `release`, or
prefix these script/study paths with `release/`.

```sh
python -m pip install pyarrow rapidfuzz
python reproduce/rebuild_redux.py --cache-dir ../redux-cache --out ../redux-rebuilt.csv --check-study study --report ../redux-report.json

# Repeat without network access, using the exact cached public bytes:
python reproduce/rebuild_redux.py --cache-dir ../redux-cache --offline --out ../redux-offline.csv --check-study study
```

The first command fetches 120 files totaling 8,992,236 bytes from Hugging Face
and GitHub. It checks each SHA-256 before reading it, then checks all 17,100
task/item rows against `study/native_acceptance_masks.csv` and the rebuilt CSV
byte for byte against `study/redux_alignment.csv`. An existing corrupt cache
file fails the check. Downloads, CSV and JSON writes use atomic replacement;
all reference comparisons finish before the output CSV is replaced. Choose a
cache and output outside the release to keep benchmark text out of the package.

An existing public snapshot cache is also supported:

```sh
python reproduce/rebuild_redux.py --cache-dir ../redux-cache --raw-dir /path/to/data/raw --out ../redux-rebuilt.csv --check-study study
```

`--raw-dir` is read-only and expects `cais__mmlu`,
`edinburgh-dawg__mmlu-redux-2.0` and `fxmarty__mmlu-redux-2.0-ok` subdirectories.
Every reused file must match its public byte hash. Missing files, including
the public dataset cards and three harness source files, are fetched into
`--cache-dir`; add `--offline` to fail instead. The old cache is optional, not
a required private input. Without `--check-study`, reconstruction still works
when no released alignment/masks exist. Output masks must be read as strings
to preserve leading zeros; an excluded row has a blank mask, not `0000`.

## Public pins and reconstruction boundary

`reproduce/redux_sources.json` lists exact file paths, byte hashes and revisions:

| Input | Revision |
| --- | --- |
| `cais/mmlu`, original `all/test` | `c30699e8356da336a370243923dbaf21066bb9fe` |
| `edinburgh-dawg/mmlu-redux-2.0`, 57 Arrow subsets and dataset card | `372ea425445d51e1ba1188c56e5e893f8138621f` |
| `fxmarty/mmlu-redux-2.0-ok`, 57 Arrow subsets and dataset card | `8dd06e599d20d57e83b590d497c95869a2d18781` |
| `huggingface/lighteval`, Redux task source | `b97a6533bec22c4184b88526366fdf5d73d502c9` |
| `modelscope/evalscope`, Redux adapter source | `fb61a8ddb4127e56162873d3c3bf1a6293e68ea1` |
| `EleutherAI/lm-evaluation-harness`, generative Redux YAML | `d6de81643928d653435c431bae19945d41d32520` |

The deterministic replay separately implements the source policies: lighteval
keeps the published key, EvalScope converts the correction annotation and can
rewrite a choice, and lm-eval uses the already filtered English fxmarty dataset.
For fxmarty, the replay joins the **exact question, ordered choices, published
answer and error type** with multiplicities and records the actual subset row
index. It does not infer membership from `error_type` alone or from a question
hash. All 5,330 fxmarty rows must be consumed exactly once, agree with Redux's
`ok` multiset, and retain the same ordered choices and key.

The replay casts `correct_answer` to Arrow string before conversion, following
the pinned Redux dataset card's declared features. Numeric zero becomes `"0"`
and remains truthy; Arrow null remains null. Skipping this loader schema step
would miss five replacements. Four prose multi-answer annotations parse to an
empty target list in EvalScope and fall back to accepting A-D. The output
exposes these as `empty_target_fallback=1`, independently of the saved masks.
These fallback acceptances do not establish semantic correctness.

This script does **not** execute a native loader, response filter or metric.
The three fetched harness source files pin the policy being replayed; hashing
them does not turn the replay into native execution. See [NATIVE.md](NATIVE.md)
and `reproduce/run_native.py` for actual native A-D contract probes, compatible
per-harness environments, source installations and their transport boundaries.
For example, once the pinned EvalScope environment and source checkout are
available, its public native entry point is:

```sh
python reproduce/run_native.py evalscope --source /path/to/pinned/evalscope --redux ../redux-cache/datasets/edinburgh-dawg__mmlu-redux-2.0 --out ../native-scratch
```

Native probes use deterministic canonical responses, with no model inference.
This public source reconstruction and comparison do not rerun 69 models or
validate free-form response handling, prompt equivalence or answer semantics.

## Identity, schema and the ten mismatches

The original MMLU Parquet contains 14,042 test rows. `canonical_idx` is the
zero-based within-subject position in that pinned file; `uid` is
`subject/canonical_idx`. `redux_idx` is the separate zero-based within-subject
Redux position. Canonical linkage first consumes complete normalized inputs
in order with duplicate multiplicities, then tries a unique normalized question,
then within-subject fuzzy input matching (RapidFuzz ratio at least 85) or unique
ordered options. The output records `linkage_method` and any fuzzy score. All
5,700 linked canonical UIDs must be unique and retain the published answer.
The ten fallback links are provenance links, not proof that their inputs are
identical; they are flagged for the fixed-prediction sensitivity analysis.

Normalization for **linkage** is NFKC, lowercase and collapsed whitespace.
Normalization for **input mismatch sensitivity** is NFKC and collapsed
whitespace, preserving case and option order. Thus lineage and prompt identity
are explicitly separate checks. The actual partition is:

| Policy group | Rows | Input mismatches |
| --- | ---: | ---: |
| `ok` | 5,330 | 9 |
| `single_replacement` | 100 | 0 |
| `multiple` | 30 | 0 |
| `rewrite` | 21 | 0 |
| `published_flagged` | 219 | 1 |

All ten mismatch identities are reproduced and tested:

| Canonical UID | Redux row | Group | Normalized difference |
| --- | ---: | --- | --- |
| `global_facts/64` | 18 | `published_flagged` | Question |
| `global_facts/79` | 48 | `ok` | Question |
| `global_facts/51` | 54 | `ok` | Question |
| `global_facts/22` | 62 | `ok` | Question |
| `high_school_microeconomics/237` | 99 | `ok` | Question |
| `high_school_statistics/89` | 19 | `ok` | Question |
| `moral_scenarios/285` | 52 | `ok` | Question |
| `professional_law/299` | 20 | `ok` | Question and choices |
| `professional_law/364` | 75 | `ok` | Choices |
| `public_relations/99` | 7 | `ok` | Question |

The public CSV contains IDs, categories, hashes, indices, masks and flags only:

- `question_sha256` / `ordered_options_sha256`: exact Redux question UTF-8 and
  ordered choice-array hashes. `canonical_*` counterparts describe the original
  MMLU input. Array hashes use compact JSON, UTF-8, `ensure_ascii=False` and
  separators `(',', ':')`, without sorting or case changes.
- `normalized_question_sha256`: canonical NFKC/whitespace question hash;
  `normalized_redux_question_sha256` is the Redux counterpart.
  `canonical_normalized_input_sha256` / `redux_normalized_input_sha256` hash
  the ordered normalized `[question, choice_A, choice_B, choice_C, choice_D]`.
- `normalized_input_mismatch`, `question_mismatch` and
  `ordered_options_mismatch`: integer sensitivity flags, not correctness labels.
- `correction_sha256`: compact JSON hash of the loader-typed annotation
  (including JSON `null`), without publishing its text.
- `<harness>_included` and `<harness>_mask`: for `lighteval`, `evalscope` and
  `lm_eval`. A mask is four bits in A-D order. `evalscope_options_sha256` and
  `rewritten_options` expose changed options; `empty_target_fallback` identifies
  the four all-answer fallback cases. `fxmarty_idx` and its exact input hashes
  expose ordered matching to the filtered public dataset.

Filtering leaves 5,330 items. Excluding all ten mismatches first leaves
5,690 original and 5,321 `ok` rows; the common answer-policy comparison excludes
the 21 rewrites and has 5,679 rows, or 5,669 after mismatch removal. The scoring
reproducer can join this CSV by `uid` and use these flags without private
canonical/Redux tables. Recreating model scores additionally requires the
public archived prediction inputs described by the scoring instructions.

## Checks

The fresh-download and offline reconstructions produced the same CSV SHA-256:
`a883301ba49ac6eb29b097f50d626896b8ef092db2a71c56036f7d2032f0cb4a`.
The source manifest SHA-256 is
`b9399e7068d9842e96057f7833aaf89c87adcb418fcc5ad835043edb8f5d9cb7`.
`--report` records all verified source hashes and exact mismatch identities.

From the source checkout, run:

```sh
python -m pytest -q release/test_rebuild_redux.py -p no:cacheprovider
```

The tests check all ten identities/groups, duplicate multiplicities, ordered
choice matching, the zero-correction schema cast, fallback behavior, exclusion
blanks, every native row, cache integrity, and atomic/reference preservation.
They also inject B-to-C mask corruption that a constant-A check would miss and
tamper with rewritten-choice hashes. Native scorer execution is a separate
check described in `NATIVE.md`.
