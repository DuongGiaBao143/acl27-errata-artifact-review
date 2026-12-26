#!/bin/bash
# Model-evaluation queue (v2, reduced to fit the shared-GPU budget). One model process at a time.
cd "$(dirname "$0")/.."
source .venv/bin/activate
while pgrep -f "code/eval_mcq.py" > /dev/null; do sleep 20; done   # let the running job finish
EN="HuggingFaceTB/SmolLM2-1.7B-Instruct Qwen/Qwen2.5-0.5B Qwen/Qwen2.5-1.5B Qwen/Qwen2.5-3B-Instruct Qwen/Qwen2.5-3B microsoft/Phi-3.5-mini-instruct Qwen/Qwen2.5-7B-Instruct NousResearch/Meta-Llama-3.1-8B-Instruct NousResearch/Meta-Llama-3.1-8B"
for M in $EN; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t1 --bs 16; done
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct Qwen/Qwen2.5-3B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR global_fr; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
for M in Qwen/Qwen2.5-7B-Instruct NousResearch/Meta-Llama-3.1-8B-Instruct; do for T in mmmlu_ZH-CN mmmlu_FR-FR global_fr; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
echo ALLDONE
