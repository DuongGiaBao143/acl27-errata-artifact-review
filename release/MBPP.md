# MBPP+ program tests

Section 6 and Appendix B.12 compare which tests give credit to a fixed program. Table 29 reports three Qwen archives under two extractions, then six other archives under one selection rule per source. The pins for [Qwen and the grading paths](study/mbpp_sources.json) and [the additional archives](study/mbpp_extra_sources.json) give revisions, URLs and SHA-256 values. No model outputs, test text, prompts or sandbox images are distributed with this check.

## Offline check

From the extracted kit, run

```sh
python reproduce/verify_mbpp.py
python reproduce/verify_mbpp_extra.py
python -m pytest -q test_mbpp.py
```

The study report exposes these results under `mbpp` and `mbpp_extra`, respectively. Each verifier checks the ledger and source manifest digests, row identities, coverage, repeated solution consistency, the three control programs and signed score changes. It recomputes totals and sensitivity from recorded verdicts. Run the check from the directory containing this document.

For the post hoc sensitivity in Appendix B.12, inspect `distinct_programs` in each report. Within the common-extraction Qwen group and separately within the six additional archives, each distinct (`task`, `solution_sha256`) contributes once. The verifier requires identical verdicts on repeated programs. Different problems remain separate even when the solution bytes coincide. The check excludes stored alternative extractions and diagnostics. For the two groups respectively, 949 and 2,187 distinct pairs yield shifts of −14.33 and −13.35 percentage points (EvalScope minus lm-eval). `losses_per_task` lists problems with at least one lost pass. `top_ten_losses` counts gross losses on the ten most affected problems in that group.

## Qwen and original MBPP responses

The 3,147 rows in [the Qwen ledger](study/mbpp_paired.csv) include several controls. Use the following groups separately.

| Group | Rows | Meaning |
|---|---:|---|
| `q3`, `q17`, `q4` | 1,134 | Common extraction on 378 problems in each of three public response sets |
| Same labels with `_stored` | 1,134 | Same responses, stored code fields taken verbatim |
| `coder_*` | 498 | Six original MBPP sets on 83 transferred tasks each |
| `reference` | 378 | Dataset reference program |
| `defective`, `corrected`, `always_false` | 3 | Synthetic boundary controls on ID 3, excluded from all archive means |

For the main rows, the panel names follow [Qwen3-1.7B](https://huggingface.co/datasets/rasdani/mbppplus_Qwen3-1.7B), [git-diff Qwen-1.7B](https://huggingface.co/datasets/rasdani/mbppplus_git-diff-Qwen-1.7B) and [git-diff Qwen-4B](https://huggingface.co/datasets/rasdani/mbppplus_git-diff-Qwen-4B). Model labels come from a single uploader. Weight each archive equally. Programs and tasks can repeat. The six Qwen2.5-Coder-Instruct archives come from wentingzhao, with 500 MBPP problems per size. Of 224 shared IDs, 83 have matching trimmed questions and identical first three ordinary tests in all six. They give a separate transfer contrast.

## Six additional archives

We fixed the selection rules for this extension after the Qwen replay and before scoring the new programs. Each main archive contributes one program for every target ID. The two groups have different sources and prompt conventions. Compare scores within each group. Archive names and settings follow the depositors' descriptions. We cannot authenticate model weights or recover every generation prompt.

The [additional ledger](study/mbpp_extra.csv) has 3,912 rows. Its `full` group includes only the six rows of Table 29 listed below. Each has 378 problems, including extraction failures. We used no earlier grades to select the programs.

| Archive | lm-eval | ES first three | ES ordinary | ES full | Lost | Gained | Change (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Claude Haiku 4.5 | 346 | 346 | 346 | 294 | 52 | 0 | −13.76 |
| Gemini 2.5 Flash-Lite | 344 | 344 | 344 | 297 | 47 | 0 | −12.43 |
| GPT-4o mini | 325 | 325 | 325 | 277 | 48 | 0 | −12.70 |
| Kimi-K2 | 342 | 342 | 342 | 283 | 59 | 0 | −15.61 |
| DeepSeek-V3.1 | 334 | 334 | 335 | 276 | 58 | 0 | −15.34 |
| Llama 3B SFT, step 13 | 237 | 237 | 237 | 205 | 32 | 0 | −8.47 |
| All six | 1,928 | 1,928 | 1,929 | 1,632 | 296 | 0 | −13.05 |

- [Test-verified cascades](https://github.com/hruthik25/test-verified-cascades/tree/13f625ce4f748a95a7880c1e53ad9f1d47834bc0/bench/results/evalplus) supplies the first three greedy solution files. Each solution string matches the one in the companion results file. This subgroup lost 147 passes and gained none on 1,134 pairs (−12.96 points).
- [Error taxonomy](https://github.com/Yujun-Lu/llm-codegen-error-taxonomy/tree/40d38d45e6e64fd34b181f296cdf787f1f4b3708/results/evalplus/mbpp) supplies the single non-thinking solution per task for Kimi-K2 and DeepSeek-V3.1. We use the saved solution strings verbatim for all five archives. Their archived EvalPlus identifier matches the companion data file. All 378 IDs and first assertions match the target. Removing URLs reconciles 18 questions. The other 360 match literally.
- [The Llama SFT archive](https://huggingface.co/datasets/RL-Forgetting-Experiments-3/coding-sft-mbppplus-evals/tree/2742e23ee87e3d4897e952e9afb84301891b54d7) supplies 160 responses per problem at step 13. We take the first in file order, then use the same extraction as for free-form Qwen responses. Each input includes the target question and first assertion.

We keep four kinds of checks outside this total.

| Other rows | Count | Selection |
|---|---:|---|
| DeepSeek-V3.1 thinking | 378 | One archived solution per task from the same taxonomy source. 359 passes became 304, with 56 losses and one gain. |
| [DeepSeek-Coder 1.3B Base](https://huggingface.co/datasets/stojchet/deepseek.coder.1.3b.base.python.mbpp.evalp/tree/e678cdc327435a58460037e96de742c73208841d) | 378 | Hash the tail following the embedded docstring. Remove its terminal EOS marker before extraction. Only two passed under either grader. |
| [PPE](https://huggingface.co/datasets/lmarena-ai/PPE-MBPP-Plus-Best-of-K/tree/afa814632c1df94e76b6af2c1d282511114cd2b7) | 507 | Take `response_1` on 298 distinct tasks. Llama 3 8B, Claude 3 Haiku, Gemma 2 9B and GPT-4o mini contribute 158, 248, 38 and 63 rows. Every archived mean is strictly between zero and one. |
| References and controls | 381 | 378 reference programs and the three ID 3 controls. |

## What ran

We used [the 378-problem snapshot](https://huggingface.co/datasets/evalplus/mbppplus/tree/b2d74c91837c3f2a20c1299ae98133cbe7cfa077) for both scoring paths. For the three Qwen archives we checked all IDs and the problem and ordinary assertions in each prompt. For free-form responses we took the first fenced Python block containing a function after the final reasoning delimiter, then the first matching code block or the remaining answer if necessary. No test outcome or target name guided the choice. We kept malformed submissions and reused the chosen program verbatim. The second Qwen extraction uses the stored generation, even when it contains only tests.

Each row records the task ID, archive, extraction, response and solution digests, ordinary test and import counts, and four verdicts. Each verdict has a reason and a digest of the program plus tests. The trace order is

1. `lm` uses lm-eval at `d6de8164`, the inherited MBPP template, `process_results`, `pass_at_1` and evaluate 0.4.6 with code_eval at `b9bbd07a`. Its check uses the first three ordinary assertions and a three-second limit.
2. `first3` uses EvalScope at `fb61a8dd`, with `record_to_sample`, `match_score` and the sandbox mixin. Keep the first three assertions and clear the test imports and augmented field.
3. `basic` restores all ordinary assertions and test imports. Identical controls share their execution.
4. `scope` uses the intact EvalScope task, adding the augmented test field.

EvalScope has a 60-second limit. For the released ledgers we routed both graders to local isolated Docker workers with fresh child processes, Python 3.11.18, NumPy 1.26.4, one CPU and 512 MiB per worker. Workers had read-only root filesystems, no network and no host mounts. The first-three control agrees on all 1,134 Qwen pairs under the common extraction. The control also agrees on all 2,268 programs from the six additional archives. The separate original MBPP transfer has one disagreement. The same limits and guards need not apply in hosted environments.

`changed` is the last verdict minus the first. A 1 in a trace means pass. For the common Qwen extraction, the four paths credit 948, 948, 950 and 796 programs. Of the 153 cross-grader losses, 151 have trace 1110 and two have 1100 (ID 787). The sole gain is 0011 (ID 98, test imports). Another three rows have 0010, explaining why removing the augmented field inside EvalScope alone restores 154 credits. The 1110 group includes 111 assertion failures across 58 tasks, 38 other errors or unsuccessful exits and two timeouts. The 118 example was selected after scoring. Score changes measure grading behavior and do not establish test validity or the history of any public leaderboard score.

Across the six additional archives, all 296 losses have trace 1110. They affect 100 tasks, including 15 with a loss in all six archives. There are 203 assertion failures across 68 tasks, 80 other failures and 13 timeouts. DeepSeek-V3.1 on 300 has trace 0010 with a missing name under the three-test control. The ordinary tests and imports resolve that name before an overflow in the full suite. This program fails under both original rules. Adding just the augmented tests inside EvalScope therefore costs 297 passes (−13.10 points).

The row-level check removes 15 timeouts and one missing dependency, leaving 2,252 pairs (−12.57 points). Restricting to the 360 literal matches gives −12.55 points. Requiring all four paths to pass the reference leaves 373 tasks (−12.73 points). The `function_block` field separately reports Llama SFT and PPE subsets with a fenced function.

For the post hoc order check, we compare unrounded counts for all 15 pairs of archives on common IDs. A strict reversal requires opposite signs. Two pairs reverse on all 378 tasks. Both still reverse when we omit the same ten tasks with a timeout or missing dependency in any of the six archives. On the 373 reference-pass tasks, GPT-4o mini and DeepSeek-V3.1 tie in EvalScope at 275 each. The other reversal remains. The comparison concerns archived programs under different prompts.

## Optional public input verification

For the additional archives, run the following command with PyArrow and public network access. It reads 29 pinned files (about 137 MB) in memory, checks their hashes, reconstructs the task selection and compares all four program digests for 3,531 archived responses and 378 references. It keeps no downloaded files.

```sh
python reproduce/verify_mbpp_extra.py --check-sources
```

### Qwen and original MBPP inputs

Save the Parquet files from the URLs in `study/mbpp_sources.json` to a local directory. The following optional command downloads only data to a new directory. It checks each digest before saving. Access to the public repositories and PyArrow is needed for this step.

```sh
python - <<'PY'
from pathlib import Path
import hashlib, json, urllib.request
pins = json.loads(Path("study/mbpp_sources.json").read_text(encoding="utf-8"))
folder = Path("mbpp-inputs")
folder.mkdir()
for tag, pin in {"snapshot": pins["snapshot"], **pins["responses"]}.items():
    with urllib.request.urlopen(pin["url"], timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != pin["sha256"]:
        raise ValueError("Unexpected input for " + tag)
    (folder / (tag + ".parquet")).write_bytes(data)
PY
python reproduce/verify_mbpp.py --inputs mbpp-inputs
```

The Qwen input check rebuilds the cohorts, extractions and all four program digests for the 3,144 source-derived rows. The synthetic controls have no corresponding public files. These checks compare digests and never execute a submission.

## Run the programs again

`reproduce/mbpp_exec/run.py` downloads the pinned public files, matches every program to the ledgers by digest, runs all four conditions and compares each verdict with the released one. The programs are untrusted. They run only inside the containers defined in `reproduce/mbpp_exec/sandbox.py`. Do not call them on the host.

You need Linux or WSL with Docker, Python 3.12 and network access for the setup steps. The two graders need separate environments. Run from the directory containing this document.

```sh
WORK=$HOME/mbpp-replay && mkdir -p "$WORK"
git init -q "$WORK/lm" && git -C "$WORK/lm" fetch -q --depth 1 https://github.com/EleutherAI/lm-evaluation-harness d6de81643928d653435c431bae19945d41d32520 && git -C "$WORK/lm" checkout -q FETCH_HEAD
git init -q "$WORK/scope" && git -C "$WORK/scope" fetch -q --depth 1 https://github.com/modelscope/evalscope fb61a8ddb4127e56162873d3c3bf1a6293e68ea1 && git -C "$WORK/scope" checkout -q FETCH_HEAD
python3 -m venv "$WORK/lm-env" && "$WORK/lm-env/bin/pip" install "$WORK/lm" evaluate==0.4.6 datasets==4.5.0 pyarrow
python3 -m venv "$WORK/scope-env" && "$WORK/scope-env/bin/pip" install "$WORK/scope" transformers==4.57.6 datasets==4.8.4 modelscope==1.40.3

RUN=reproduce/mbpp_exec/run.py
"$WORK/lm-env/bin/python" $RUN prepare --work "$WORK/data"
"$WORK/lm-env/bin/python" $RUN lm --work "$WORK/data" --source "$WORK/lm" --repeats 3
"$WORK/scope-env/bin/python" $RUN scope --work "$WORK/data" --repeats 3
"$WORK/lm-env/bin/python" $RUN compare --work "$WORK/data" --out "$WORK/mbpp_repeats.json"
```

`prepare` builds the image `errata-mbpp-exec` from a digest-pinned `python:3.11-slim` with NumPy 1.26.4. If Docker has another name on your machine, pass `--docker`. The runner checks the hash of every grading file listed in `study/mbpp_sources.json` before it uses the file. It stops if a container fails its own checks, if a transport error occurs or if a digest differs. None of these becomes a verdict.

| Setting | Value |
|---|---|
| Containers | Six by default (`--workers`), one program at a time in each |
| Limits per container | One CPU, 512 MiB memory without swap, 32 processes, 1 MiB per written file |
| Isolation | No network or host mounts, read-only root, unprivileged user, no capabilities, 32 MiB temporary directory |
| Each program | Fresh child process |
| Timeout | 3 s in lm-eval, 60 s in EvalScope, both taken from the pinned graders |
| Runtime inside | Python 3.11.18, NumPy 1.26.4, `PYTHONHASHSEED=0` |
| Disk | About 2 GB for the two environments, 0.3 GB for the image and 20 MB for data and results |

### Repeatability and import control

Table 29 accounts for 4,536 of 7,059 rows in the two ledgers. The remaining 2,523 cover the original MBPP transfer, other extractions, reference solutions and controls. Deduplicating by problem and solution digest leaves 5,376 programs. Each repeat maps their four conditions back to 28,236 row-level verdicts.

Our isolated lm-eval worker initially omitted the NumPy import that code_eval performs before forking. All six workers failed a first import inside the execution guard and passed the same probe after preloading NumPy. We corrected the worker and repeated all 5,376 lm-eval executions three times on 26 December 2026 (55–58 seconds each). Each repeat changed exactly one previous grade. GPT-4o mini on problem 721 now passes the first three tests and still fails the full suite. Its trace changed from 0110 to 1110.

We paired these runs by repeat index with the three original executions of the EvalScope conditions on 24 December (436–477 seconds each). Those conditions use separate Python processes. Across the three sets, all 84,708 mapped grades and their status labels match the corrected ledgers. These are repeated checks on one machine (i7-13650HX, 17.6 GiB available to Docker). Timeout behaviour may differ elsewhere. [Repeat records](study/mbpp_repeats.json) include both versions of the lm-eval timing and the change log. This repeat check covers the two original ledgers only.

## Three graders on two Plus benchmarks

Run `python reproduce/verify_plus.py` for Table 30. The [ledger](study/plus_pairs.csv) records one row per benchmark, archive and problem, including SHA-256 digests of the program and both HF scripts. The [source list](study/plus_sources.json) pins inputs and grader versions. The offline check validates the files, matches MBPP+ grades to Table 29 by archive and ID, reconstructs the OpenCompass aggregation rules and counts gains and losses per archive and overall. It does not run untrusted code. The Docker replay above covers Table 29 only.

| Dataset | Graders in order | Passes | Lost | Gained | Different | Distinct IDs |
|---|---|---:|---:|---:|---:|---:|
| MBPP+ | LM → ES | 1,015 → 868 | 147 | 0 | 147 | 70 |
| MBPP+ | LM → OC | 1,015 → 858 | 168 | 11 | 179 | 84 |
| MBPP+ | ES → OC | 868 → 858 | 21 | 11 | 32 | 16 |
| HumanEval+ | LM → ES | 417 → 429 | 0 | 12 | 12 | 5 |
| HumanEval+ | LM → OC | 417 → 423 | 3 | 9 | 12 | 5 |
| HumanEval+ | ES → OC | 429 → 423 | 6 | 0 | 6 | 2 |

LM denotes lm-eval, ES EvalScope and OC OpenCompass. Three greedy archives from the same source each supply 378 MBPP+ and 164 HumanEval+ solutions. We applied the OC MBPP parser once for all graders (four changes beyond trimming, no LM or ES grade changes). On HumanEval+ every grader prepends the shared prompt to the complete archived solution. A later definition can replace an earlier one. We tested scoring methods on these fixed programs. The comparisons share rows and do not estimate end-to-end default performance.

We ran the OC evaluator methods at 75175f30 with upstream EvalPlus 0.2.1. The linked fork expected a mapping where the methods supplied a namespace. We checked the first assertion on the 378 shared MBPP+ IDs out of 399 in v0.1.0, and prompts and entry points on all 164 HumanEval+ IDs in v0.1.9. OC records separate base and extra outcomes. On MBPP+ it credits the extra outcome alone, which passes seven programs across six IDs that fail base tests. Requiring both reduces the total to 851. ES accepted two of those seven. On HumanEval+ OC requires both outcomes. Its six differences from ES concern problems 21 and 39.

The LM and ES scripts on HumanEval+ have identical hashes in all 492 rows. The initial LM worker failed all 492 before the NumPy fix. With preloading, LM passed 417. We retained the original ES and OC grades. All 12 LM–ES differences lie among the 14 LM timeouts (three seconds for LM, 300 for ES). The environments also differ. Excluding rows with either timeout leaves 0/478 disagreements on HumanEval+ and 139/1,126 on MBPP+. Neither test choice alone nor timeout alone accounts for every contrast.
