#!/bin/bash
# Final GPU queue (one model process at a time on the shared GPU). Order chosen so the lineage evaluation is not last.
cd "$(dirname "$0")/.."
source .venv/bin/activate
while pgrep -f "ACL27-ERRATA-ce761f/.venv/bin/python code/eval_mcq.py|python code/eval_mcq.py --model" > /dev/null; do sleep 20; done
python code/eval_mcq.py --model Qwen/Qwen2.5-1.5B --items data/items/eval_en.parquet --tag en --template t1 --bs 16
python code/eval_lineage.py
python code/propagation.py "FreedomIntelligence/MMLU_Chinese" "FreedomIntelligence/MMLU_Arabic" "FreedomIntelligence/MMLU_Hindi" "CIIRC-NLP/mmlu-cs" "MBZUAI/human_translated_arabic_mmlu" "OVHaiLLM/MMLU_ru" "sarvamai/mmlu-indic (hi)" "NYTK/hu-mmlu"
for M in microsoft/Phi-3.5-mini-instruct Qwen/Qwen2.5-7B-Instruct NousResearch/Meta-Llama-3.1-8B-Instruct Qwen/Qwen2.5-3B; do
  python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t1 --bs 16; done
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
echo ALLDONE
