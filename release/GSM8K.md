# GSM8K scores under published Platinum corrections

Two public checkpoints share a scoring task. The strict score gap falls from five correct answers to two after filtering, then to zero after changing ten retained keys. Flexible extraction produces a different ordering, which stays unchanged through both interventions.

## Evidence and scope

The public [evaluation archive](https://huggingface.co/datasets/happynew111/haotian_data-GPS-lm-evaluation-harness/tree/4f3f4fed37ccc7e8edfa69482c79e785a9543d60/eval_out) records two full GSM8K sample files with matching timestamped reports. Both use five-shot lm-evaluation-harness 0.4.8, commit [9f152e0b](https://github.com/EleutherAI/lm-evaluation-harness/blob/9f152e0b89e777a17a21e9207da2ae4c1ea8beec/lm_eval/tasks/gsm8k/gsm8k.yaml). The task YAML, extraction module and metric module in the archive match the upstream files byte for byte. The archive has an additional step-135 report without a corresponding sample file. It is excluded. Step labels refer to the archive's Qwen2.5-Math PPO checkpoints, which share a source. The archive does not establish the identity of the underlying weights independently.

Both June 7, 2025 records score the original questions and keys, after the [March 6, 2025 Platinum release](https://gradientscience.org/gsm8k-platinum/). The recorded data match all 1,319 [original test rows](https://huggingface.co/datasets/openai/gsm8k/tree/740312add88f781978c0658806c59bc2815b9866/main) exactly. This identifies the scoring inputs without claiming the runner loaded this particular Hub commit. There is no evidence of a deliberate choice to keep or reject the corrections.

## Fixed-response comparison

1. Re-extract answers from each completion under both logged rules and reproduce every grade, mean and standard error. Strict extraction looks for the marked answer. Flexible extraction takes the last numeric match. The filters share each response. Zero-based item 1311 contains two identical strings in both checkpoints, counted once under the recorded take-first rule.
2. Match all 1,209 [Platinum questions](https://huggingface.co/datasets/madrylab/gsm8k-platinum/tree/e762492455a1cf7967de89f05b6bef72fc713b66/main) by unique verbatim question text. Remove 110 questions while keeping original keys.
3. Hold the 1,209 responses and prompts fixed, update only the numeric targets for the 10 records marked revised and count gains and losses. The last two steps estimate effects retrospectively. They do not reproduce an actual Platinum run or the Platinum authors' prompt and parser.

| Checkpoint and extraction | Reported / 1,319 | Retained / 1,209 | Updated / 1,209 | Gains / losses |
|---|---:|---:|---:|---:|
| 120 strict | 833 | 781 | 781 | 3 / 3 |
| 135 strict | 828 | 779 | 781 | 4 / 2 |
| 120 flexible | 971 | 915 | 915 | 4 / 4 |
| 135 flexible | 980 | 924 | 924 | 4 / 4 |

## Reproduce the comparison

From the root of the unpacked kit, run the offline check with the dependencies listed in README.md.

```sh
python reproduce/verify_study.py
python -m pytest -q test_gsm8k.py
```

The `gsm8k` section counts the grades in `study/gsm8k_grades.csv`. Each row identifies one step, one extraction rule and one zero-based original test ID. The status is omitted, unchanged or revised. The two grade columns are binary. A blank revised grade denotes exclusion. The intermediate score uses the original grade on retained IDs. The verifier checks coverage, a common mask, gains and losses and each table cell. It cannot authenticate the underlying responses offline.

For a full replay use Python 3.10 or newer. The following commands download public files and compare all 5,276 grade records against the included CSV.

```sh
python -m pip install requests pyarrow
python reproduce/gsm8k.py --cache gsm8k-inputs --out regenerated.csv
```

Both arguments are optional. Without them the script uses temporary storage and prints the report. The source list in `reproduce/gsm8k_sources.json` pins both test sets, the reports and logs, and three pairs of code files. The script checks SHA-256 before processing each file. It implements the logged extraction and exact-match rules locally without executing downloaded code or running a model. It checks the document, prompt, target and task hashes, verifies that each pair of filters uses identical prompts and completions, and compares the extracted answers and grades to the archived records. The kit includes no question text, model responses or answer keys for this replay.

The reported differences are percentage points. Within a step both rules use the same generations. The two steps come from one archive. The archive establishes the original scoring inputs. The Platinum scores are our retrospective calculations.
