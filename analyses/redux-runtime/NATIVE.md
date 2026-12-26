# Native A–D grading contract probe

This check closes the coverage gap of the historical constant-A runs. It executes
the actual task loaders, converters and scorers for canonical A, B, C and D on
every Redux item. It then indexes those observed masks with the 69 archived
five-shot predictions. No model is loaded, called, or rerun. The historical
`audit.py`, native summaries, traces and `graded-targets.csv.gz` are preserved.

## Results and boundaries

All 5,700 items were checked in lighteval and EvalScope, including all 100
single replacements, 30 actual multiple-target records, and the 5,330-item
shared `ok` set. The registered lighteval Redux task uses log-likelihood accuracy
and generative pass@1; both produced identical masks. This is not the separate
original-MMLU exact-match task. Each metric saw 22,800 A–D stimuli, so lighteval
executed 45,600 metric calls and EvalScope 22,800 native match-score calls.

The pinned lm-eval EN generative task also executed its real configured filters
and exact-match scorer on all 5,330 loaded items (21,320 A–D stimuli). Full
question hashes, **ordered** option hashes, published keys and annotation type
match the Redux `ok` multiset exactly. Duplicate complete identities are joined
with multiplicities; a repeated question hash alone is never an item ID. The
remaining 370 Redux rows are excluded by the loaded dataset, including all 100
replacements and all 30 multiple-target records. Exclusions have blank masks and
blank grades, never four zero grades. This verifies the saved dataset's
inclusion behavior, not a claim that the lm-eval loader itself actively filters
the unfiltered 5,700-row Redux dataset.

Every included mask agrees with a separate reconstruction from Redux source
annotations and with the historical native target trace. The 69 saved
prediction sets reproduce **5,680 / 391,851** changed grading decisions on the
5,679-item common comparison: 3,721 gains and 1,338 losses from replacements,
plus 621 gains and no losses from multiple-target acceptance; net +3,004. Every
model matches all six archived comparison score columns. All shared-`ok`
decisions remain identical. The count delta from the historical decomposition
is zero. The 21 rewritten option lists remain excluded from this comparison.

Five multiple-target records accept all four choices. One explicitly lists
`0 1 2 3`; four contain prose about interpretation and produce an empty target
list inside the native converter, which falls back to A–D. The latter four
are `professional_law/1201`, `professional_law/625`, `professional_law/960`, and
`professional_law/562` (UIDs are checked in the summary). All-four acceptance
adds 189 of the 621 gains; the four fallback records contribute 149 and the
explicit all-four record contributes 40. These are nested subsets, not extra
gains. This behavior does **not** establish that every answer is semantically
correct. Single-choice A–D probes do not test free-form outputs, multi-letter
responses, ties, model tokenization, prompts' effects on inference, or other
revisions. These probes are not 69 new model evaluations.

## Exact native functions executed

| Task and pinned revision | Executed boundary |
| --- | --- |
| lighteval `b97a6533bec22c4184b88526366fdf5d73d502c9` | `LightevalTask.download_dataset_worker`, `eval_docs`, registered `mmlu_redux_2_prompt`, `Metric.compute_sample`, `LoglikelihoodAcc.compute`, `PassAtK.compute` |
| EvalScope `fb61a8ddb4127e56162873d3c3bf1a6293e68ea1` | `get_benchmark`, `DefaultDataAdapter.load_dataset`, `DatasetHub.load`, `MMLUReduxAdapter.record_to_sample`, `filter_prediction`, `MultiChoiceAdapter.extract_answer`, `MultiChoiceAdapter.match_score`, `DefaultDataAdapter.match_score`, registered accuracy metric |
| lm-eval `d6de81643928d653435c431bae19945d41d32520` | native YAML `load_yaml`, `ConfigurableTask.download`, `test_docs`, `doc_to_target`, `apply_filters`, `RegexFilter.apply`, `TakeFirstFilter.apply`, `process_results`, `exact_match_fn` |

The lighteval likelihood stimuli give the chosen letter log-probability 0 and
the others −10; generative stimuli are the single letter. EvalScope stimuli
are `ANSWER: A` through `ANSWER: D`, passed through its real extraction and
accuracy metric with `allow_inclusion=True`. lm-eval receives A–D through its
real YAML regex/take-first filter ensemble. Mask construction records actual
native return values. Expected-mask membership is calculated separately and
never substitutes for native scoring.

The imported source modules are hashed and required to match the corresponding
saved pinned source tree. Public evidence records those hashes and package
versions. Revision labels refer to the already archived source snapshots;
this check does not refetch upstream or attest a signed upstream release.

## Reproduction

The [public procedure](../../release/NATIVE.md) uses the downloaded snapshots and the same native functions in `release/reproduce/run_native.py`. The commands below are for reconciliation with the historical archive. Run from this checkout with the existing compatible harness environments.
`LIGHT_PY`, `SCOPE_PY`, `ARCHIVE`, `LIGHT_SOURCE`, `SCOPE_SOURCE`, `LM_SOURCE`,
`MIRROR`, and `SCRATCH` below are local paths supplied by the operator. The
archive and source snapshots are read-only. `SCRATCH` must be writable and kept
outside the public release. Commands use POSIX syntax, including WSL.

```sh
SCRIPT=analyses/redux-runtime/native_probe.py
"$LIGHT_PY" "$SCRIPT" lighteval --out "$SCRATCH" --harness-source "$LIGHT_SOURCE"
"$SCOPE_PY" "$SCRIPT" evalscope --out "$SCRATCH" --mirror "$MIRROR" --harness-source "$SCOPE_SOURCE"
"$LIGHT_PY" "$SCRIPT" lm_eval --out "$SCRATCH" --archive "$ARCHIVE" --lm-source "$LM_SOURCE"
"$SCOPE_PY" "$SCRIPT" reconcile --out "$SCRATCH" --archive "$ARCHIVE"
python -m pytest -q analyses/redux-runtime/test_native_probe.py -p no:cacheprovider
```

The script forces HF offline mode, disables CUDA, and disables bytecode writes.
lighteval uses its warm HF cache for Redux revision
`372ea425445d51e1ba1188c56e5e893f8138621f`. EvalScope uses the same verified
ModelScope mirror boundary as the earlier native run: all 58 files must match the equivalent hashes
in `release/reproduce/redux_sources.json`, while native registered loading/schema conversion and
grading stay intact. lm-eval's saved fxmarty snapshot is supplied at the
`datasets.load_dataset` transport boundary; `load_from_disk` reads the 57 saved
Arrow datasets. Their individual SHA-256 hashes are recorded and every record
is compared against the Redux `ok` multiset. The archive manifest records
fxmarty revision `8dd06e599d20d57e83b590d497c95869a2d18781`.

lm-eval is built offline, without dependencies, in scratch from the archived
native Python library and EN Redux YAMLs. Only the archived README's `.txt`
filename is restored to `.md` for packaging. Native Python code is unchanged;
all executed owning modules must match the source archive. Existing native
environments need setuptools and the libraries recorded in the public summary.
No full evaluation CLI, generation, external compute, or experiment launch is
part of these commands. A successful final reconciliation requires the two
core native outputs; it includes lm-eval when its successful JSON exists.

## Public evidence schema

`release/study/native_acceptance_masks.csv` has one row per task and Redux item,
17,100 rows for all three tasks. It contains only IDs, annotation categories,
hashes, inclusion/rewrite flags, and letter-indexed grades. `harness` is one of
`lighteval`, `evalscope`, `lm_eval`; `redux_idx` is the zero-based parent split
row. `uid` is the separately archived canonical item identity. Question hashes
are SHA-256 over exact UTF-8. Ordered option hashes cover compact JSON with
`ensure_ascii=False`, separators `(',', ':')`, and original array order.
`native_options_sha256` changes on the 21 observed EvalScope rewrites.

`expected_mask` and `actual_mask` are four-character strings in A–D order,
e.g. `0100` means only B is accepted. Read them as strings to preserve leading
zeros. `grade_A` through `grade_D` are integer 0/1 for included items and blank
for exclusions. `included=0` is the authoritative exclusion indicator.

`release/study/native_model_counts.csv` has one row per saved model, its
prediction-file SHA-256, per-model decision counts and nested
`all_four_gains`/`fallback_gains`. The public summary records native source
hashes, counts, the four fallback UIDs, environment versions and limitations.
It contains no prompt text, benchmark option text, per-item model predictions,
logs or machine paths. The [public replay](../../release/SCORES.md) recovers the archived numerical
likelihoods from public runs. The archive command also verifies the original
Parquet byte hashes. The offline verifier compares the masks and counts
with the study ledgers.

The regression suite includes a B→C mask mutation that leaves the constant-A
score unchanged, the numeric-zero relabel case, option permutation, missing
multi-answer annotations, prose fallback, and exclusion-vs-zero rejection.
