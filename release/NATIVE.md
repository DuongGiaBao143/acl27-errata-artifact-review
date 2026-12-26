# Execute the three Redux graders

Run the public data reconstruction in [REDUX.md](REDUX.md) first. The instructions
below use its `../redux-cache` and start in the extracted ZIP directory. No
predictions or credentials are needed. Allow disk space for the CPU harness
environments. For a lightweight check of the published masks, run
`python reproduce/verify_study.py` in the base environment.

## Source and environments

The native checks use Linux, Python 3.12 and two separate environments. The
following shell commands fetch the source revisions in
`reproduce/redux_sources.json`. Use fresh directories and LF source files.
The source and environment paths can also refer to existing installations.
The checked package versions and hashes of imported modules are recorded
under `functions` in `study/native_grading_summary.json`.

```sh
mkdir -p ../native
N=$(cd ../native && pwd)
git clone --filter=blob:none --no-checkout https://github.com/huggingface/lighteval.git "$N/light"
git -C "$N/light" checkout --detach b97a6533bec22c4184b88526366fdf5d73d502c9
git clone --filter=blob:none --no-checkout https://github.com/modelscope/evalscope.git "$N/scope"
git -C "$N/scope" checkout --detach fb61a8ddb4127e56162873d3c3bf1a6293e68ea1
git clone --filter=blob:none --no-checkout https://github.com/EleutherAI/lm-evaluation-harness.git "$N/lm"
git -C "$N/lm" checkout --detach d6de81643928d653435c431bae19945d41d32520
python3.12 -m venv "$N/light-env"
python3.12 -m venv "$N/scope-env"
LIGHT="$N/light-env/bin/python"
SCOPE="$N/scope-env/bin/python"
"$LIGHT" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
"$LIGHT" -m pip install "$N/light" transformers==4.57.6 datasets==4.5.0 setuptools==78.1.0 pytablewriter
"$SCOPE" -m pip install "$N/scope" transformers==4.57.6 datasets==4.8.4 modelscope==1.40.3
```

## Native checks

```sh
REDUX=../redux-cache/datasets/edinburgh-dawg__mmlu-redux-2.0
FILTERED=../redux-cache/datasets/fxmarty__mmlu-redux-2.0-ok
"$LIGHT" reproduce/run_native.py lighteval --source "$N/light" --redux "$REDUX" --out "$N/traces"
"$SCOPE" reproduce/run_native.py evalscope --source "$N/scope" --redux "$REDUX" --out "$N/traces"
"$LIGHT" reproduce/run_native.py lm_eval --source "$N/lm" --redux "$REDUX" --fxmarty "$FILTERED" --out "$N/traces"
```

Use normal Python mode with assertions enabled. The probe checks the hashes
of the 57 Redux subject files and the dataset card. It redirects data access
to those local public files and disables GPU and Hub access. It records the
actual grades before comparing each subject and row to the released trace.
The comparison covers question and ordered option hashes, key, inclusion,
rewrites, all four verdicts and source module hashes. Each command writes
a text-free JSON trace after its checks succeed.

| Task | Transport and tested responses | Expected matches |
| --- | --- | ---: |
| lighteval | Supply the local snapshot to the registered loader. For each choice, give it log probability 0 and the others −10. The single-letter generative response must give the same grade. | 22,800 |
| EvalScope | Use the hash-identical public files at the ModelScope snapshot lookup. Pass `ANSWER: A` through `ANSWER: D` to the extraction and scoring functions. | 22,800 |
| lm-eval EN | Build the pinned library and Redux YAMLs offline in scratch. Supply the filtered Arrow files at the datasets loading boundary. Run the configured regex, take-first filter and exact match on A–D. | 21,320 |

The last task includes 5,330 items and excludes 370. An exclusion has four
blank grades. All three traces have 5,700 parent rows. The total of 66,920
counts each included task, item and response once, including the two
agreeing lighteval metrics as one decision. These checks cover the specified
responses. They do not measure free-form parsing or model behavior under a
different prompt. See [SCORES.md](SCORES.md) for the separate replay of
archived predictions.

## EvalScope release comparison and subject weighting

The 1.9.0 probe is a separate sensitivity check. It adds no observations to
the three-task total above. Keep the source directories, REDUX and SCOPE from
above. Populate ../public-cache with [PUBLIC.md](PUBLIC.md) and prepare
../public-predictions with [SCORES.md](SCORES.md). Start in the base kit
environment. The following commands use a fresh directory for the wheel.

```sh
python3.12 -m venv "$N/legacy-env"
OLD="$N/legacy-env/bin/python"
"$OLD" -m pip download --no-deps --only-binary=:all: evalscope==1.9.0 -d "$N"
W="$N/evalscope-1.9.0-py3-none-any.whl"
echo "ad1c6df8e3ca9b4f40079fe59b5691c1791a8a4fa91c9e119d212263456b627a  $W" | sha256sum -c -
"$OLD" -m zipfile -e "$W" "$N/wheel"
"$OLD" -m pip install "$W" transformers==4.57.6 datasets==4.8.4 modelscope==1.40.3 setuptools==78.1.0
"$OLD" reproduce/run_native.py evalscope190 --source "$N/wheel" --redux "$REDUX" --public-cache ../public-cache --out "$N/traces"
"$SCOPE" reproduce/run_native.py evalscope --source "$N/scope" --redux "$REDUX" --public-cache ../public-cache --out "$N/traces"
python reproduce/check_versions.py --native "$N" --predictions-dir ../public-predictions
```

For 1.9.0 we redirect the dataset hub to its local loader and put the
response in TaskState.output. The audit uses the snapshot lookup above.
Both probes hash the same 58 source files, including the card, and use
the native converters, filters and scorers. The public cache contains the
recorded final answers for the first six questions per subject in two runs.
The historical dataset revision is unknown. The comparison holds the
available snapshot fixed and does not rerun inference.

The comparison checks identity, order of choices, all A–D grades, the
two extra accepted sets and the 69 likelihood digests. Masks are in A–D
order. The 1.9.0 parser accepts all four letters on international law rows
36 and 98 (zero-based). The audit accepts ABD and BC. Across the 5,679
items without rewritten options, the two versions give 3,033 and 3,004
net gains over original keys. Divide each by 69 × 5,679 and multiply by
100 for percentage points. A strict reversal requires opposite nonzero
score differences. Ties are excluded.

For aggregation, the script checks pinned files by SHA-256 and executes
the selected function definitions on full-precision subject means. It
uses MetricsLogger.aggregate with precomputed metrics, the English YAML
weights and aggregate_subtask_metrics, and both EvalScope micro_mean
functions. These checks isolate averaging before display rounding. They
do not run the entire reporting pipeline. Each of 169 models is checked
on the full, filtered and two common-set vectors. The primary contrasts
pool items on both sides. The alternative target_mixed uses a subject
mean on the original keys and pooled accuracy on revised targets. It
combines two changes.

Without arguments, `python reproduce/check_versions.py` recomputes both
panels from the subject counts and checks the arithmetic and locations
in `study/version_weights.json`. Only the native command above rechecks
the archived predictions, extraction differences and task functions.
## Editing one answer field at a time

This exploratory check uses the two pinned tasks above. The third task inherits an already filtered file. The study-wide verifier checks the archived masks in study/field_interventions.csv, the aggregate field_summary.json and selected field_archives.json totals. To regenerate the field tests use the environments above, the public downloads from PUBLIC.md, and a fresh, empty work directory. The following commands use Bash, Python 3.12 and the LIGHT, SCOPE, N and REDUX paths from the previous commands.

~~~bash
set -eu
F=reproduce/redux_fields
W=$(mktemp -d)
P=../public-cache
mkdir "$W/traces"
python "$F/verify_archive.py" "$P" "$W/traces" > "$W/verified.json"
python "$F/check_heldout.py" study "$W/traces/helm_fixed.csv" "$W/verified.json"
python "$F/test_fields.py"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 HF_DATASETS_DISABLE_PROGRESS_BARS=1
"$LIGHT" "$F/fields.py" prepare "$REDUX" "$W"
for arm in source roundtrip answer correct_answer null; do
  for task in lighteval evalscope; do
    py="$LIGHT"
    if [ "$task" = evalscope ]; then py="$SCOPE"; fi
    export HF_HOME="$W/cache-$task-$arm"
    export HF_DATASETS_CACHE="$HF_HOME/datasets" HF_HUB_CACHE="$HF_HOME/hub"
    export MODELSCOPE_CACHE="$HF_HOME/modelscope" XDG_CACHE_HOME="$HF_HOME/xdg"
    "$py" "$F/fields.py" "$task" "$arm" "$W" "$W/traces" "$P"
  done
done
python "$F/compare.py" "$W/traces"
cmp study/field_interventions.csv "$W/traces/interventions.csv"
python -c 'import json,sys; assert json.load(open(sys.argv[1]))==json.load(open(sys.argv[2]))' study/field_summary.json "$W/traces/summary.json"
python -c 'import json,sys; assert json.load(open(sys.argv[1]))==json.load(open(sys.argv[2]))' study/field_archives.json "$W/verified.json"
~~~

The source and roundtrip arms are controls. The other three arms edit only the 100 single replacements and 30 multiple-answer records. For a single replacement, order the two unused indices. Use the larger for the original-field edit and the smaller for the correction edit. For a multiple-answer record, rotate the original index by one modulo four or supply the first different pair containing the original. The null arm clears the correction while preserving the error flag and Arrow schema. Each row records a four-bit signature in A through D order. A changed signature counts once per item even if two binary grades flip. Recompute signatures from the task metrics, compare prompt digests within each task and require stability on the 5,570 untouched items. Synthetic values serve only to test field dependence.

The public replay checks Bonsai responses against the audited adapter and the 1.9.0 logs. One extracted value differs on a rewritten question. Both grades are zero. In the null trial seven sampled rows have edits, including two multiple-answer rows. Only five single replacements change grade. The separate HELM analysis fixes the published GPT-4o letters. Exclude 21 option rewrites for paired scoring and ten further input mismatches for the aligned sensitivity. The post-hoc subject omissions hold the original key fixed on all multiple-answer records. These data cannot establish that the original HELM evaluation used either adapter.
