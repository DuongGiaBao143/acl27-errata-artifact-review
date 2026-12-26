#!/bin/bash
# Sequential model evaluation queue (one model process at a time; shared GPU).
# Phase 1: English Redux-covered items (5,703), template t1, all 11 models.
# Phase 2: translated copies (MMMLU FR/ZH, Global-MMLU fr), 7 models.  Phase 3: template t2 robustness.
cd "$(dirname "$0")/.."
source .venv/bin/activate
ALL="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct Qwen/Qwen2.5-3B-Instruct Qwen/Qwen2.5-7B-Instruct Qwen/Qwen2.5-0.5B Qwen/Qwen2.5-1.5B Qwen/Qwen2.5-3B NousResearch/Meta-Llama-3.1-8B NousResearch/Meta-Llama-3.1-8B-Instruct microsoft/Phi-3.5-mini-instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct Qwen/Qwen2.5-3B-Instruct Qwen/Qwen2.5-7B-Instruct NousResearch/Meta-Llama-3.1-8B-Instruct microsoft/Phi-3.5-mini-instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ALL; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t1 --bs 16; done
for M in $ML; do
  for T in mmmlu_ZH-CN mmmlu_FR-FR global_fr; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done
done
for M in $ALL; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
echo ALLDONE
