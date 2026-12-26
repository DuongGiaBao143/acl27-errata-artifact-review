#!/bin/bash
# Runs after the model-evaluation queue: lineage gold evaluation, then embedding-based propagation for undocumented copies.
cd "$(dirname "$0")/.."
source .venv/bin/activate
while pgrep -f "run_all_evals.sh|run_evals_v2.sh|run_evals_v3.sh" > /dev/null; do sleep 30; done
python code/eval_lineage.py
python code/propagation.py "FreedomIntelligence/MMLU_Chinese" "FreedomIntelligence/MMLU_Arabic" "FreedomIntelligence/MMLU_Hindi" "CIIRC-NLP/mmlu-cs" "MBZUAI/human_translated_arabic_mmlu" "OVHaiLLM/MMLU_ru" "sarvamai/mmlu-indic (hi)" "NYTK/hu-mmlu"
echo TAILDONE
