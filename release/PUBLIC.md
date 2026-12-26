# Public MMLU-Redux scoring checks

These retrospective cases are separate from the five-shot model panels, the copy census and the MMLU-Pro leaderboard replay. They use no model calls. Python 3.11 or later and its standard library suffice. Run from the extracted kit.

## Check the supplied counts offline

```sh
python reproduce/public_redux.py
```

This reconciles the text-free counts in `study/public_counts.json` with the sample definitions in `study/redux_alignment.csv`. It checks the arithmetic and denominators only. The study-wide verifier includes this check.

## Replay from public files

```sh
python reproduce/public_redux.py --cache ../public-cache --fetch
python reproduce/public_redux.py --cache ../public-cache
```

The first command retrieves any missing files. The second works offline on a populated cache. Both compare SHA-256 digests against `reproduce/public_sources.json` and rebuild all reported counts. A missing, changed or inaccessible file prevents source verification. Use a short cache path on Windows. The cache contains third-party material including prompts and generations. Keep it separate from the release and consult the source terms before redistribution. Source URLs credit the public evaluation archives separately from the pseudonymised benchmark-copy census.

### Two complete Lighteval runs

```sh
python reproduce/public_lighteval.py
python reproduce/public_lighteval.py --cache ../lighteval-cache --fetch
```

The first command checks the counts in `study/public_lighteval.json`. The second needs `pyarrow`, downloads 114 likelihood tables and one model card, compares them with `reproduce/public_lighteval_sources.json` and rebuilds every count. The sources are the model repositories `apoorva2311/Limopro-model` (39a64c88) and `apoorva2311/TML-SFT-MODEL` (b548e051).

The replay matches all 5,700 prompts to the study trace by question and ordered option hashes. Prompt assembly strips leading whitespace from 135 questions, which the replay restores before hashing. It takes the first maximum over A-D and grades with the original keys. This gives 2,510 and 1,343 correct, matching the published 0.4404 and 0.2356. It then applies the revised targets to the 5,679 items with unchanged options, and separately the English lm-eval filter.

The second repository has no model card. Its link to the published Random SFT score rests on the shared author and the matching score. The caches do not state the Lighteval version. Random SFT chose A on 5,614 items. The two runs do not estimate how common either grading policy is.

### Two EvalScope scores, one shared subset

[Public report and records](https://github.com/Astezelex/bonsai-27b-16gb-bench/tree/31192fba86752e55f49f0cfc1240a60a2f0b6a94/results/cuda-rtx5060ti-linux/evalscope). The authors identify the endpoints as Ternary Bonsai 27B and Qwen3.6-27B UD-IQ2_XXS. Logs establish the local aliases only. The configurations give EvalScope 1.9.0, the ModelScope Redux 2.0 copy, test split, zero shots, limit six per subject, no shuffling. The dataset revision used at runtime is unknown. We compare the actual questions, ordered options, error types and accepted letters to the study trace on those 342 records. The 1.9.0 adapter and our audited commit differ in how they split some numeric lists. Agreement on observed items does not establish full equivalence.

The replay implements the English single-answer extraction in EvalScope 1.9.0, including the last-uppercase-character fallback. It checks the final response, recorded extraction, accepted set, per-item grade, all subject averages and the totals. It retains invalid responses as misses. The main comparison undoes only the five single replacements. Both models chose the replacement in each case. This reduces the two published totals from 298 to 293 and from 294 to 289 out of 342. The sensitivity check excludes the three rewritten prompts and applies original single letters versus revised targets on 339 items. This subset has no sampling weights and supports no population estimate.

### HELM responses and the Redux authors' score table

[HELM MMLU v1.3.0](https://crfm.stanford.edu/helm/mmlu/v1.3.0/) and [Redux archive](https://github.com/aryopg/mmlu-redux/tree/4563cfa79b659d76716e5b6019f46bba85fa02db/outputs/multi_expert_helm). Verify the published GPT-4o 2024-05-13 overall score against the authors' 5,700 rows. Match each original HELM question and ordered choices using canonical subject and index, then check the separate Redux hashes and each prediction. The authors' original single keys give 4,788 correct. The HELM logged grades on that selection sum to 4,789. On high_school_macroeconomics/183 the two equal option texts are both accepted in HELM.

Two records differ in flag status between the authors' file and the study snapshot. Use the authors' file to recreate the overall score and the study snapshot to compute pooled selection and target contrasts. The ten input mismatches are removed in the sensitivity check. All changes are computed within this archive. No prediction is transferred between model runs.

### Version and aggregation checks

[NATIVE.md](NATIVE.md) reruns both EvalScope versions on the same 5,700
questions and on the 684 public responses. Version 1.9.0 reproduces every
extraction. The audit changes one extraction for Bonsai without changing
credit. Both reproduce the 684 grades. Equal subject counts make the
subject and pooled means coincide on these public runs.

The source replay also reconstructs all 57 unflagged subject means using
the Redux authors' flags. Their equal average is 86.1534%. Pooling gives
4,592/5,330 (86.1538%). Our snapshot retains one fewer correct answer.
