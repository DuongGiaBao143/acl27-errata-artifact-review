#!/bin/bash
# Resumed GPU queue after the lineage tau tuning (reduced to fit the shared-GPU budget). One model process at a time.
cd "$(dirname "$0")/.."
source .venv/bin/activate
python code/eval_lineage.py
python code/propagation.py "FreedomIntelligence/MMLU_Chinese" "FreedomIntelligence/MMLU_Arabic" "FreedomIntelligence/MMLU_Hindi" "CIIRC-NLP/mmlu-cs" "MBZUAI/human_translated_arabic_mmlu" "OVHaiLLM/MMLU_ru" "sarvamai/mmlu-indic (hi)" "NYTK/hu-mmlu"
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
for M in microsoft/Phi-3.5-mini-instruct Qwen/Qwen2.5-7B-Instruct NousResearch/Meta-Llama-3.1-8B-Instruct; do
  python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t1 --bs 16; done
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
echo ALLDONE
