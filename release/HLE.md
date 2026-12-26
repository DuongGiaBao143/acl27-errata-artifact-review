# HLE filtering, replacement keys and subject omissions

## Offline checks

Run these from the archive root. No download is needed. The verifier checks both CSVs and both JSON files against pinned SHA-256 digests after normalizing CRLF to LF, as the release builder does.

```text
python reproduce/verify_study.py
python -m pytest -q test_hle.py
```

The `hle` field reports the loader record and both score contrasts. `study/hle.csv` holds counts for 42 configurations on 2,158 text questions and the 575 of them in the Gold subset. Under filtering, mean accuracy rises from 6.26% to 11.06%, and 50 of 861 pairs strictly reverse. The `hle.keys` field covers the separate replacement-key comparison. Its `rankings` entry repeats that comparison with each way of extracting a choice (see below). The `hle.graders` field reports the two-grader counts. The `subject_concentration` field reports both MMLU panels without virology and college chemistry, and 20,000 resamples of the 57 subjects. Those percentiles describe sensitivity to subject composition. They are not confidence intervals for other benchmarks or models.

## Extraction coverage on the 89 replacement items

In `hle.keys.extraction_coverage`, `by_configuration` gives results for each of the 42 configurations. `pooled` weights responses equally. For each raw response, `graders.py` checks whether each extracted letter occurs in the question’s parsed options. It uses Evalchemy’s returned label and AlphaDiana’s normalized single letter, allowing parentheses. A response without a valid letter earns neither key under that extraction. The source ledger records each count in `valid_replaced`. The `both_valid.replaced` counts describe their intersection.

For each method, divide `net_hits` (revised credits minus original credits) by `valid` to get the conditional net change. Multiply that fraction by coverage (`valid` divided by 89) and by 89/2,158 to recover the score shift for a configuration. The pooled conditional change weights configurations by their numbers of valid letters. `shared_net` and `exclusive_net` split the numerator between responses parsed by both and by that extractor alone. This post hoc comparison uses fixed responses. It cannot predict scores under a different prompt.

Evalchemy and AlphaDiana returned 3,672 and 1,870 valid letters out of 3,738. Net gains were 869 and 873 on the 1,865 shared responses, and 1,013 and 4 on the two exclusive sets. Neither returned a valid letter on 61 responses. These counts cover only changed keys. The ranking check below also includes 394 unchanged questions.

## Loader check

`study/hle_loader.json` records counts and digests from the pinned loaders. Inspect Evals keeps 668 of 2,500 questions by default and all 2,500 with its Gold filter off. gbench loads 2,500 without a limit or shard. Questions, option order and reference answers match on every row.

To repeat it, place both datasets in the Hugging Face cache, then run

```text
cd reproduce/hle
pip install -r requirements.txt
python fetch_sources.py
python verify_native.py
```

`fetch_sources.py` downloads pinned public source files and checks their hashes. The loader check uses cached data, with no network access or live judge. It writes `loader_checkpoint.json`.

## Verdict and key replays

Download the [pinned ZenMux ZIP](https://codeload.github.com/ZenMux-1/zenmux-benchmark/zip/3caf28239dc9bbfdad3ead29bc21672ec3904752) and save it as "zenmux.zip" in the archive root. The replay needs `pyarrow`, `huggingface_hub` and an account with approved access to `cais/hle`.

```text
python reproduce/hle/replay.py zenmux.zip --out hle-output --expect study/hle.csv
```

The replay checks dataset hashes, reference answers and accuracies published by ZenMux. It writes `hle.csv` and `hle_verdicts.csv`. Compare both with the files in `study/` after normalizing line endings.

### How closely does the original key reproduce the saved grades?

This post hoc check pairs each saved binary judgement with the two key replays. In `study/hle_verdicts.csv`, `slot` is the zero-based rank among the 89 revised IDs sorted lexicographically, shared across all configurations. `saved_yes` records the ZenMux judgement. `token` records which key the leading uppercase letter matched, or whether it matched neither or could not be parsed. The file contains no question, answer string or response text. The offline check reconciles all 42 sets of 89 records with both the key counts and the per-configuration saved credits in `hle_graders.json`.

| Saved extraction | ZenMux yes | ZenMux no |
|---|---:|---:|
| Original key | 283 | 0 |
| Revised key | 0 | 2,177 |
| Other letter | 1 | 1,205 |
| Unparsed | 1 | 71 |

The original-key replay agreed with 3,736 of 3,738 archived decisions. Relative to the archive it lost two credits and gained none. The revised-key replay gained 2,177 and lost 285. With all remaining judgements fixed, the latter contrast is 1,892 additional credits divided by 42 × 2,158, or +2.087 percentage points. The matched-extraction comparison in the paper uses 1,894 additional credits (+2.090 points). Both round to +2.09. See `hle.keys.against_saved` in the verifier output. These replays do not predict how the judge would re-extract a response if given the revised key.

### Reproduce the item membership without ZenMux

The pinned data contain 668 Gold items: 575 text-only and 93 with images. The 89 revised text MCQs are disjoint from Gold. Generate their ID mapping locally from the pinned Parquets; this release does not redistribute a membership CSV. No question text, answer keys, images or model responses are exported. This command requires only `pyarrow` and Python's standard library, with both datasets already cached:

```powershell
python reproduce/hle/replay.py --membership-only --cache-dir "$HOME/.cache/huggingface/hub" --out hle-output
```

An explicit `--cache-dir` reads that hub cache directly and never downloads or imports `huggingface_hub`. Missing snapshots, changed Parquets, duplicate IDs, unexpected partitions or mismatched ID digests cause failure. Without `--cache-dir`, the existing pinned Hugging Face download path remains available. The membership command needs neither the ZenMux ZIP nor `--expect`; the earlier verdict-replay invocation is unchanged and also accepts `--cache-dir`.

The output `hle-output/hle_membership.csv` has 757 rows sorted lexicographically by public dataset ID, with columns `id,gold,is_image,revised_text_mcq`. Indicators are 0 or 1. Its ID is the common CAIS/HLE-Verified ID, not Inspect's generated stable ID. Select `gold=1` for the 668-item loader subset, additionally `is_image=0` for the 575-item score subset, or `revised_text_mcq=1` for the 89-item key contrast. A row with `gold=0` is one of those 89 replacements; this CSV is the union of the two study subsets, not all 2,500 questions.

Alignment reads the CAIS **test** split (`data/test-00000-of-00001.parquet`) and all 15 audit Parquets (`Gold_subset`, `Revision_subset`, `Uncertain_subset`, five parts each). It joins on unique IDs and requires exactly the same 2,500 IDs. Image presence is determined by the original CAIS `image` field. Gold means exactly `Verified_Classes == "Gold subset"`. Revised MCQs use the filters below, including exact question and option-order agreement, agreement with the audit's original key, and distinct single uppercase replacement letters. All 16 Parquet SHA-256 digests are pinned in `reproduce/hle/replay.py`.

The command prints these counts and ID digests. Each ID digest hashes the UTF-8 encoding of lexicographically sorted IDs joined with LF, **without** a final LF. These are set digests; the native loader JSON separately records loader-order digests.

| Membership | Items | Sorted-ID SHA-256 |
|---|---:|---|
| Gold, all modalities | 668 | `6e4ec672816329c28682b5743f4dc319d9da069cc006eea069aea7bbb70a6133` |
| Gold, text-only | 575 | `dd94f4b22706b5496699582ed3bd4b735791dbba87e0df4cc6df374a0f5597d0` |
| Gold, with image | 93 | `ab90367b5a1c2e267c01ea388d09e6982b2ee92fd69f662d884717a7c03f5def` |
| Revised text MCQs | 89 | `79deb70aa7d519241575327e75c081ae4cfd6744bad7511f277739a8c1d96864` |

The source paper changed between versions: [arXiv v1](https://arxiv.org/abs/2602.13964v1) reports Gold/Revision/Uncertain counts of **641/1,170/689**, while [v4](https://arxiv.org/abs/2602.13964v4) reports **668/1,143/689**. The pinned dataset used here has the latter counts, which the exporter checks. We do not infer which individual IDs moved from the aggregate difference, or claim to reconstruct the v1 membership. The 668-item loader result and 575-item text replay refer to our pinned dataset, not the v1 counts.

For the key comparison, join the two dataset snapshots by ID. Select the text multiple-choice questions in the Revision subset with identical question strings, including option order. Require the audit's original key to agree with CAIS and both keys to be distinct single uppercase letters. For each of the 89 retained items and 42 configurations, compare the leading uppercase letter token in ZenMux's saved judge extraction with both keys. The 72 pairs without such a token contribute zero to the difference. The 283 original credits and 2,177 revised credits give a net 1,894. Dividing by 42 times 2,158 gives a mean shift of +2.09 percentage points with all other contributions fixed. The ledger gives the matched item count, unparsed count and both hit counts per configuration.

### Rankings under each extraction

For the ranking check, one extraction method grades the 89 items with the original keys and then with the revised keys. Both totals therefore use the same extraction. We compute the rankings in three ways, which differ in how the other text questions are graded. The saved verdicts give 285 credits on these items and the saved letters 283, so subtracting letter credits from the verdict totals would mix two graders.

- **89 items.** Each configuration keeps its ZenMux verdicts on the 2,069 other text questions (top-level fields of `hle.keys.rankings`).
- **483 items.** The chosen method also grades the 394 items with unchanged keys. ZenMux verdicts remain on the other 1,675 questions (`consistent`).
- **Both valid.** As in the second way, but a response earns credit on the 483 items only if Evalchemy and AlphaDiana both return one of the question's options. Every other response keeps its ZenMux verdict (`both_valid`).

| Extraction | Mean shift | Reversed, 89 items | Reversed, 483 items | Mean shift, both valid | Reversed, both valid |
|---|---:|---:|---:|---:|---:|
| ZenMux judge letters | +2.09 | 43 | 45 | +0.96 | 69 |
| Evalchemy on raw responses | +2.08 | 48 | 39 | +0.96 | 67 |
| AlphaDiana on raw responses | +0.97 | 59 | 31 | +0.96 | 69 |
| Under all three | | 11 | 0 | | 67 |
| Under at least one | | 96 | 79 | | 69 |

Counts are out of 861 pairs. The largest starting gaps are 17, 19 and 38 questions with 89 items, then 16, 19 and 31 with 483. The top ten keeps its order under the judge letters in both, under Evalchemy only with 89 items and under AlphaDiana in neither.

The mean shift is positive throughout, while the reversed pairs depend on the extraction. No pair reverses under all three methods once each method also grades the unchanged items. The third way nearly removes the disagreement by construction. It keeps 1,865 of 3,738 responses with a replaced key and 9,022 of 16,548 with an unchanged key, and between 2.5% and 96% of the responses of a configuration. Its order therefore mixes accuracy with how well a model's format suits both extractors. Do not read it as a better ranking.

## Two graders

`study/hle_graders.json` records counts from running the extraction and scoring code of Evalchemy, which loads `cais/hle`, and AlphaDiana's `hle_verified` task, which loads HLE-Verified. Both received the same 42 saved configurations. The run used cached copies of the pinned datasets and saved answers in place of model calls, with stubs for Evalchemy's base class and its unused judge client. Evalchemy sets no dataset revision, so the run fixed the one below.

- `shared_letters` gives both graders the letter from ZenMux's judge as "Answer: X", so only the key differs. They disagree on 2,460 of 3,738 grades for the 89 replaced keys and on none of the 16,548 grades for 394 unchanged keys. A pair without a letter receives a placeholder that earns no credit from either grader.
- `raw_responses` passes the full saved response through each grader's own extraction. These counts mix key and extraction effects. ZenMux's prompt also differs from the prompts of both frameworks.
- `extraction_by_key_pct` gives accuracy on the 89 items under the original and revised keys for each extraction method on raw responses.
- `by_configuration` gives, for the 89 items, the credits in the saved verdicts and the original-key and revised-key credits for each extraction method on raw responses. Its `unchanged` object gives credits on the 394 unchanged items. Its `both_valid` object repeats both counts on responses where the two extractors return a valid option.
- `items_with_parsed_options` counts the questions whose options we could parse to decide whether a label is valid. `valid_labels` counts, by key status, the responses where both extractors return such a label and those where the labels agree. When both labels are valid they agree on 1,859 of 1,865 responses with a replaced key and 9,004 of 9,022 with an unchanged key.

The verifier checks the digest, the totals and agreement with `study/hle.csv`. To repeat the run, use the same ZenMux ZIP and an account with approved access to `cais/hle`.

```text
pip install datasets==5.2.0 pyarrow==26.0.1 huggingface_hub==2.8.0 numpy==2.5.5 pillow==13.0.0
python reproduce/hle/graders.py zenmux.zip --ledger study/hle.csv --expect study/hle_graders.json --out hle-output/graders.json
```

`graders.py` downloads the 18 source files listed in `reproduce/hle/grader_sources.json`, checks their hashes and runs them on this machine. It makes no model or judge calls. Our runs took between eight and 26 minutes. It writes counts only and fails if any count differs from the reference.

The graders load different repositories, so this is not a disagreement within one snapshot.

## Pinned sources

- HLE `cais/hle` at `5a81a4c7271a2a2a312b9a690f0c2fde837e4c29`
- HLE-Verified `skylenage-ai/HLE-Verified` at `0bc83643672d4f68a5f89998617a639d85e7318b`
- Inspect Evals at `4a585c76ec67397e99b6331ef4aad1dd2060bb74`
- gbench at `0a796535c5f3ca7dcc185b14a86b4d885f26005b`
- ZenMux at `3caf28239dc9bbfdad3ead29bc21672ec3904752`
- Evalchemy `mlfoundations/evalchemy` at `70ede69c0f132dfb31877357f5a1043a33abad8a`
- AlphaDiana `tmlr-group/AlphaDiana` at `1ae085fc2bbf0303608b7130ca55af0d48493d34`

## Scope

HLE-Verified is a third-party audit. Filtering keeps the original references and removes 73.4% of the text questions. Key replacement instead holds the text denominator fixed and measures only the 89 eligible replacements, conditional on ZenMux's extraction. Both comparisons exclude all 342 image questions. The [published ZenMux implementation](https://github.com/ZenMux-1/zenmux-benchmark/blob/3caf28239dc9bbfdad3ead29bc21672ec3904752/hle/dataset.py#L25-L34) has its own loader. Of 60 configurations, 43 have a binary verdict on each text question. We report the 42 that also pass the source’s eligibility checks. The replays do not establish which software produced any historical score.
