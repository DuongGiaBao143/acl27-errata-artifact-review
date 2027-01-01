# Redux scoring manifest

Run the exporter from the unpacked kit with Python 3.10 or later.

```sh
python reproduce/scoring_manifest.py --out ../redux-scoring-manifest.json
```

The exporter uses only the Python standard library and four shipped inputs:
`study/redux_alignment.csv`, `study/native_acceptance_masks.csv`,
`study/native_grading_summary.json`, and `reproduce/redux_sources.json`.
It checks their released SHA-256 digests after CRLF-to-LF conversion,
then checks cross-file coverage, identity, option order, inclusion, grades,
and fallback provenance. It writes deterministic UTF-8 JSON after validation.
The destination's parent directory must exist. A failed validation leaves any
prior output in place.

## Compare the two signatures on page 8

~~~sh
python reproduce/compare_masks.py ../redux-scoring-manifest.json
python reproduce/compare_masks.py ../redux-scoring-manifest.json --right lm_eval
~~~

The first command aligns Lighteval and EvalScope by ID. It sets aside 21 changed option sequences. Of 5,679 aligned questions, 130 have different masks. The output lists all 243 letters that change credit as a pair of grades in left, right order. These are possible choice changes across four probes per question. The 5,680 changed grades in the paper count the choices actually recorded for the 69 models. The second command finds 370 omissions and identical grades on the remaining 5,330 items.

Both digests use the left task's order on shared inputs. Supply --other PATH to compare with a second compatible export and --left NAME or --right NAME to choose the two tasks. Retain the score aggregation rules alongside the digests. Neither a prompt nor a weight is part of the digest. The exporter includes file_sha256 under each dataset pin and question_sha256 under each item. The 58 Redux files include 57 subject files and the dataset card. The paired test checks every reported letter against the four individual native grade columns. This is a second calculation on the same observations.

## What the JSON records

| Field | Meaning |
| --- | --- |
| `schema` | Format identifier `errata-redux-scoring-manifest/1`. |
| `datasets`, `tasks.*.source` | Public dataset and harness pins. The export covers the audited configurations. EvalScope's probe uses verified Redux bytes at the local ModelScope snapshot lookup. Its configured ModelScope revision is unspecified. The English lm-eval task receives the verified prefiltered fxmarty files. |
| `items` | All 5,700 parent Redux items, keyed by canonical `subject/canonical_idx`. The canonical index and the separately recorded Redux index are zero-based within each subject. |
| `tasks.*.retained_uids` | The included IDs ordered by subject, then by position in the loaded dataset. These are export orderings across subjects. Each digest covers the UTF-8 compact JSON array, with no trailing newline. `retained_by_subject` gives the corresponding weights. |
| `items.*.tasks.*.acceptance_mask` | Four binary digits in A–D order from the native trace. A null mask marks an exclusion and carries an explicit reason. `error_type` records the underlying parent annotation. |
| `items.*.tasks.*.ordered_options_sha256` | SHA-256 of the compact UTF-8 JSON array of options in each task's decision order. A null hash marks an exclusion. The canonical and Redux order hashes are available separately, including on excluded rows. |
| `items.*.tasks.*.all_four_reason` | On the five EvalScope all-four masks, identifies one explicit annotation and four empty-target parser fallbacks. Other rows use null. |
| `audit_aggregation`, `tasks.*.task_default_aggregation` | Pool items on both sides of the paper's primary comparisons. Lighteval's cross-subject report average weights subjects equally. EvalScope uses micro averaging and English lm-eval weights by subset size. |

All three tasks have records for 5,700 parent items. Lighteval and EvalScope
retain all 5,700. English lm-eval retains 5,330, inherited from the fxmarty
dataset. The 21 EvalScope rewrites include the hash of the rewritten option
order and are outside the audit's 5,679-item common-choice comparison.
For example, on `elementary_mathematics/342` the lighteval mask is
`1000`, the EvalScope mask is `0100`, and the English lm-eval mask is null.

## Evidence boundary

The masks record the verdicts of the pinned canonical A–D probe. The export
contains public identifiers, hashes and policy metadata, with no question or
option text, model predictions or adjudication votes. The probe covers the
specified response formats. Historical run settings, arbitrary free-form
responses and semantic verification of corrected keys are outside its scope.
See [NATIVE.md](NATIVE.md) for the probe and the aggregation check,
[REDUX.md](REDUX.md) for public reconstruction, and [SCORES.md](SCORES.md)
for the fixed-prediction panel.
