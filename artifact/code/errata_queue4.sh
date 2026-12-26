#!/bin/bash
# Round-2 GPU queue (one model process at a time). Segment 1: embedding work; segment 2: model scoring.
# The lock is released between segments so another paper can take the GPU.
cd "$(dirname "$0")/.."
source .venv/bin/activate
LOCKDIR="${GPU_LOCK_DIR:-${TMPDIR:-/tmp}/gpu_locks}"; mkdir -p "$LOCKDIR"; LOCK=$LOCKDIR/ERRATA.busy
trap 'rm -f $LOCK' EXIT
acquire() {
  while ls $LOCKDIR/*.busy 2>/dev/null | grep -v ERRATA.busy | grep -q .; do echo "waiting for GPU $(date)"; sleep 60; done
  echo "ACL27-ERRATA-ce761f errata_queue4 $1 (started $(date))" > $LOCK
}
acquire "segment 1: embedding-linked copies, lineage embedding dumps, ProX lineage row"
python code/propagation.py "FreedomIntelligence/MMLU_Chinese" "CIIRC-NLP/mmlu-cs" "MBZUAI/human_translated_arabic_mmlu" "OVHaiLLM/MMLU_ru" "NYTK/hu-mmlu"
python code/lineage_sweep.py --dump
PROP_NOSKIP=1 python code/propagation.py "FreedomIntelligence/MMLU_Arabic" "FreedomIntelligence/MMLU_Hindi" "sarvamai/mmlu-indic (hi)"
python code/eval_lineage.py
echo SEG1DONE
rm -f $LOCK; sleep 90
acquire "segment 2: t2 template, MMMLU zh/fr, Qwen2.5-7B scoring"
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
python code/eval_mcq.py --model Qwen/Qwen2.5-7B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 8
echo ALLDONE
