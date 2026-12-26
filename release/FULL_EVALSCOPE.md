# Full EvalScope runs on MMLU-Redux 2.0

## Which results came from whom?

The [Astezelex benchmark report](https://github.com/Astezelex/bonsai-27b-16gb-bench/tree/31192fba86752e55f49f0cfc1240a60a2f0b6a94/results/cuda-rtx5060ti-linux/evalscope) provides two public sets of **342 responses each**. Its [launch script](https://github.com/Astezelex/bonsai-27b-16gb-bench/blob/31192fba86752e55f49f0cfc1240a60a2f0b6a94/scripts/run_anchors.sh) sets the limit to six per subject. See [PUBLIC.md](PUBLIC.md) for the independent replay of those published results.

We generated **two new sets of 5,700 responses each**, including the first six questions of every subject. We borrowed the model and inference settings from the report. The table distinguishes the actual runs from alternative ways to grade their saved choices. Each pair of numbers lists Bonsai first and Qwen3.6 second.

| Response source | Items per model | EvalScope 1.9.0 hits | Hits after restoring only the original single keys |
| --- | ---: | ---: | ---: |
| Public report | 342 | 298 / 294 | 293 / 289 |
| Our runs, same first six items per subject | 342 | 289 / 290 | 284 / 285 |
| Our runs, remaining questions | 5,358 | 4,686 / 4,735 | 4,638 / 4,689 |
| Our runs, all questions | 5,700 | 4,975 / 5,025 | 4,922 / 4,974 |

The public configurations name the ModelScope copy without recording its revision. We redirected that dataset request to a verified local snapshot of [edinburgh-dawg/mmlu-redux-2.0](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0/tree/372ea425445d51e1ba1188c56e5e893f8138621f). See [REDUX.md](REDUX.md) for retrieval. We checked questions and ordered options against the study trace. The original report's dataset revision remains unknown.

## Our inference settings

We used the following GGUF checkpoints and builds of the llama.cpp server.

| Model | Repository and revision | File | Engine and commit |
| --- | --- | --- | --- |
| Ternary Bonsai 27B | [prism-ml](https://huggingface.co/prism-ml/Ternary-Bonsai-27B-gguf/tree/86e89f34c93201c3dfd5e5880fedb0022fc7e34d) | `Ternary-Bonsai-27B-Q2_0.gguf` | [PrismML-Eng](https://github.com/PrismML-Eng/llama.cpp/tree/62061f91088281e65071cc38c5f69ee95c39f14e) |
| Qwen3.6-27B | [unsloth](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF/tree/82d411acf4a06cfb8d9b073a5211bf410bfc29bf) | `Qwen3.6-27B-UD-IQ2_XXS.gguf` | [ggml-org](https://github.com/ggml-org/llama.cpp/tree/12127defda4f41b7679cb2477a4b0d65ee6a0c8f) |

The GGUF SHA-256 values are `868c11714cf8fe47f5ec9eeb2be0ab1a337112886f92ee0ede6b855c4fa31757` for Bonsai and `968bfc712832031afebec339da3ae61c6822ab9a118e1d72b6be2a7781a96e30` for Qwen3.6.

We used EvalScope 1.9.0, task `mmlu_redux`, test split, zero shots, no question or option shuffling, limit 100 per subject, task seed 42 and evaluation batch size 2. The local server used `--ctx-size 32768 --parallel 2 --jinja --flash-attn auto --n-gpu-layers 999`. We requested free responses with temperature 0.7, top-p 0.95, top-k 20 and up to 8,000 generated tokens. We used RTX PRO 6000 Blackwell hardware. We partitioned Bonsai across jobs and combined saved results by subject and within-subject index. Execution order varied by job. Sampling and scheduling can change individual responses even with a fixed task seed.

## Verify the grading comparisons

From the unpacked kit, run

```sh
python reproduce/verify_full_evalscope.py
```

The same output appears under `full_evalscope` in `python reproduce/verify_study.py`. The verifier joins `study/full_evalscope.csv` to `study/redux_alignment.csv` by UID. Each model contributes a grade under the published single key, its native EvalScope grade and an invalid-extraction flag. The first grade is blank for rewritten options. The 63 and 228 extractions outside A–D remain misses. We weight each item equally.

- `restore_only_single_5700` varies the 100 single replacements. Every other native grade stays fixed, including all 21 rewrites.
- `fixed` excludes those rewrites. On 5,679 items we compare original keys with all revised targets, including 30 multiple-answer items. The latter add seven hits per model. The changes are +77/−17 and +71/−13.
- `omit_virology_college_chemistry` repeats the second comparison on 5,484 items. It describes sensitivity to the subject mix.

The offline check starts from grades. We withhold raw model responses and prompts. For holders of the original two ZIP archives, `python reproduce/verify_full_evalscope.py --rebuild PRIVATE_ROOT` checks archive digests, coverage, input hashes, logged extractions and native grades, then compares the regenerated CSV with the released ledger. The script lists the required relative filenames and digests. It uses the same extraction helper as the public replay. Two international-law items have different acceptance masks in the audit commit and 1.9.0. Applying the audit masks to the saved 1.9.0 choices changes no verdict in these runs. This check holds extraction fixed across versions.
