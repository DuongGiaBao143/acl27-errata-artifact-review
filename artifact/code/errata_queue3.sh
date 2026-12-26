#!/bin/bash
# Final GPU queue segment (after the lineage evaluation). One model process at a time.
cd "$(dirname "$0")/.."
source .venv/bin/activate
while pgrep -f "code/eval_lineage.py" > /dev/null; do sleep 20; done
python code/propagation.py "FreedomIntelligence/MMLU_Chinese" "CIIRC-NLP/mmlu-cs" "MBZUAI/human_translated_arabic_mmlu" "OVHaiLLM/MMLU_ru" "NYTK/hu-mmlu"
ML="Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-1.5B-Instruct HuggingFaceTB/SmolLM2-1.7B-Instruct"
for M in $ML; do for T in mmmlu_ZH-CN mmmlu_FR-FR; do python code/eval_mcq.py --model $M --items data/items/eval_$T.parquet --tag $T --template t1 --bs 8; done; done
for M in $ML; do python code/eval_mcq.py --model $M --items data/items/eval_en.parquet --tag en --template t2 --bs 16; done
python code/eval_mcq.py --model Qwen/Qwen2.5-7B-Instruct --items data/items/eval_en.parquet --tag en --template t1 --bs 16
echo ALLDONE
