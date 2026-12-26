#!/bin/bash
# Round-4 GPU queue (CUDA host; one model process at a time; replaces the unfinished errata_queue5.sh):
#  1) bge-m3 embeddings of MMLU-ProX fr (for the MMLU-Pro -> ProX gold transfer row; scoring itself runs on CPU)
#  2) hardware / batch-size determinism: Qwen2.5-0.5B-Instruct, English t1, bs 16 and bs 4 (compared with the original MPS run)
#  3) translated copies: MMMLU zh and fr, template t1, five instruct models
#  4) second template t2 on English, same five models; 5) Qwen2.5-7B-Instruct on English t1
# usage (from artifact/): GPU_LOCK_DIR=<lock dir> bash code/run_gx10.sh
cd "$(dirname "$0")/.."
PY=${PY:-python}
LOCKDIR="${GPU_LOCK_DIR:-${TMPDIR:-/tmp}/gpu_locks}"; mkdir -p "$LOCKDIR"; LOCK=$LOCKDIR/ERRATA.busy
trap 'rm -f $LOCK' EXIT
echo "ACL27-ERRATA round-4 queue: ProX embeddings, MMMLU zh/fr, t2, 7B (started $(date))" > $LOCK
echo "other locks at start: $(ls $LOCKDIR | grep -v ERRATA.busy | tr '\n' ' ')"
$PY code/lineage_sweep.py --dump --only li-lab__MMLU-ProX_fr
$PY code/eval_mcq.py --model Qwen/Qwen2.5-0.5B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 16 --outdir results/preds_cuda
$PY code/eval_mcq.py --model Qwen/Qwen2.5-0.5B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 4 --outdir results/preds_determinism
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct Qwen/Qwen2.5-3B-Instruct Qwen/Qwen2.5-7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do $PY code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 16; done; done
for M in $ML; do $PY code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
$PY code/eval_mcq.py --model Qwen/Qwen2.5-7B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 16
echo ALLDONE $(date)
