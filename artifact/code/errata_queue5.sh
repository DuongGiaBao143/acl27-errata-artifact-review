#!/bin/bash
# Round-2 GPU queue, segment 2 (replaces segment 2 of errata_queue4.sh): NYTK re-link with the subject fix,
# batch-size determinism check, t2 template, MMMLU zh/fr, Qwen2.5-7B. One model process at a time.
cd "$(dirname "$0")/.."
source .venv/bin/activate
LOCKDIR="${GPU_LOCK_DIR:-${TMPDIR:-/tmp}/gpu_locks}"; mkdir -p "$LOCKDIR"; LOCK=$LOCKDIR/ERRATA.busy
trap 'rm -f $LOCK' EXIT
while ls $LOCKDIR/*.busy 2>/dev/null | grep -v ERRATA.busy | grep -q .; do echo "waiting for GPU $(date)"; sleep 60; done
echo "ACL27-ERRATA-ce761f errata_queue5: NYTK re-link, t2, MMMLU zh/fr, (no 7B) scoring (started $(date))" > $LOCK
python code/lineage_sweep.py --dump   # adds the MMLU-Pro / ProX-fr embeddings (others cached)
FORCE=1 python code/propagation.py "NYTK/hu-mmlu" "CIIRC-NLP/mmlu-cs"
python code/eval_mcq.py --model Qwen/Qwen2.5-0.5B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 4 --outdir results/preds_determinism
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
# Qwen2.5-7B-Instruct dropped for GPU budget (round 2); stays \pending in the paper
echo ALLDONE
