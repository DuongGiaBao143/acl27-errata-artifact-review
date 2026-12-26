# Paired lineage tables

The appendix uses the same precomputed BGE-M3 vector for each distinct text in the ablation and sweep. The offline check uses aggregate counts only. From the repository root run

```sh
python analyses/lineage-audit/refresh.py analyses/lineage-audit/counts.json
```

Use `--csv FILE` for a comparison of every cell and linked macro. Add `--apply` only to update the numeric values in the TeX sources. Run this step last if using historical generators. The checker pins the input digest. A new measurement requires a deliberate update of that digest and its provenance.

## Measurement history

1. Experiment commit `cf2eb48`, run `d40bb38f-db8a-4864-a56c-dd3721f34b57`, computed 54 main, ablation and transfer comparisons and 84 sweeps or deletion comparisons. The checkpoint was written after all 138. This process subsequently failed while reading the ProX threshold in a separate baseline check. Only the completed paired comparisons are used from this run. The parent manifest records the sources, software and frozen map digest.
2. Experiment commit `bd761ca`, run `87197bcb-77ba-4df8-9946-98f9c4fa0b52`, validated the parent checkpoint and input hashes, then rescored all 32 archived MEXMA and Harrier records on CPU. ProX and sweep records store the threshold at the top level. Ordinary records use the nested row. Both development thresholds equal 0.75. All 158 score rows matched the archived metrics within 1e-8. This verifies the saved predictions and does not repeat retrieval.

The experiment scripts are in `artifact/code/replay_lineage.py` at the commits above. The parent checkpoint and its manifest are archived as `paired-counts.json` and `paired-manifest.json` in the project deliverable `lineage-tables-20261215`. The combined `counts.json` and `manifest.json` here come from the successful second run. Private source data, model weights and vectors remain outside this directory and the anonymous submission.

## Interpretation

The frozen bank contains 423,585 texts. Existing caches were read in the order Global-MMLU sw, Redux, Okapi zh, mmlux de, MMLU-Pro, keeping the first vector per exact string. Original revisions for these caches are unavailable. The remaining 210,263 texts were encoded once with BGE-M3 using batches of 32, CLS pooling, a 256-token limit, float32 normalisation and float16 storage. The recorded SHA-256 covers sorted text digests and vector bytes. Reuse controls differences between passes. The cause of the earlier disagreement remains unknown.

The main comparison averages four configurations with three seeds. The ablation uses Swahili seed 0, the French ProX transfer uses one seed, and the threshold sweep uses three configurations with seed 0. The deletion summaries cover three configurations and three seeds. Precision pools correct and predicted link counts. Other metrics average the per-run values where defined. The cap selects the highest recall at a false-link rate at most 5%, breaking ties by precision. This cap does not set the frozen operating thresholds.

Only six configuration, variant and seed combinations overlap at the frozen thresholds. All six have identical link-set hashes. The pre-existing option permutation, E5, whole-copy census and patch-writer experiments are outside this comparison. No census assignments, policy grades or public leaderboard scores were changed.
