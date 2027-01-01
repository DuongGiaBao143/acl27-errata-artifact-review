#!/usr/bin/env bash
set -eu
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
: "${AUDIT_MIRROR:?Set AUDIT_MIRROR to the local dataset mirror directory}"
: "${AUDIT_MANIFEST:?Set AUDIT_MANIFEST to the input source-check.json file}"
export AUDIT_MIRROR AUDIT_MANIFEST
export AUDIT_OUT="$HOME/.local/share/errata-redux-results/${ORX_RUN_ID:?}"
mkdir -p "$AUDIT_OUT"
cd "$(dirname "$0")"
echo "lighteval b97a653, EvalScope fb61a8d; native CPU pipelines, constant A; output $AUDIT_OUT"
echo '::orx:: {"phase":"execute","step":0,"of":2,"unit":"harnesses"}'
if ! "$HOME/.local/share/errata-redux-light/bin/python" -u audit.py lighteval >"$AUDIT_OUT/lighteval.log" 2>&1; then tail -n 30 "$AUDIT_OUT/lighteval.log"; exit 1; fi
tail -n 1 "$AUDIT_OUT/lighteval.log"
echo '::orx:: {"phase":"execute","step":1,"of":2,"unit":"harnesses"}'
if ! AUDIT_SCOPE_MODE=mirror_all "$HOME/.local/share/errata-redux-eval/bin/python" -u audit.py evalscope >"$AUDIT_OUT/evalscope.log" 2>&1; then tail -n 30 "$AUDIT_OUT/evalscope.log"; exit 1; fi
tail -n 1 "$AUDIT_OUT/evalscope.log"
"$HOME/.local/share/errata-redux-eval/bin/python" -u check_paired.py
echo '::orx:: {"phase":"execute","step":2,"of":2,"unit":"harnesses"}'
