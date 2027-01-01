# Searching for disagreements over answer keys

Two separate records answer two questions. The first counts how many task pairs could have shown the effect. The second documents nine named comparisons from the historical search. Do not add their counts.

A later [MMMU check](MMMU.md) found different credited letters on two corrected questions when one grader read a separate answer file. It falls outside both lists. The task-pair count below concerns competing keys in retained records.

## How many pairs could show it

[task_screen.csv](study/task_screen.csv) has one row for each of the 45 harness-task entries in the census. `competing_items` counts the retained questions whose input still offers both the published key and a different proposed single key. `outcome`, `reason`, `evidence` and `source` give the basis for each count.

| Pairs of task entries | Count |
| --- | ---: |
| Same benchmark family | 139 |
| Different frameworks | 124 |
| Competing keys on both sides | 3 |
| Same snapshot | 1 |

The remaining pair is EvalScope and lighteval on MMLU-Redux. It accepts different letters on all 100 items: 100 letters only in EvalScope, 100 only in lighteval, none in both and 200 in neither. The other 123 cross-framework pairs offered no such test, so they are not evidence of agreement. One of one is not a rate.

```bash
python reproduce/verify_tasks.py
python -m pytest -q test_tasks.py
```

The verifier checks that the rows match the census, derives the pairs and reads the letters from the item alignment. The full report has the same result under `task_pairs`. The classification of each task is a manual reading of the pinned sources.

### What else can the same pairs tell us?

Run `python reproduce/verify_tasks.py --pairs` to list all 124 cross-framework pairs and the four decisions in Table 21. The summary is also in `task_pairs.mechanisms` in the offline report. We classified the mechanisms after seeing the results. Rows overlap and should never be pooled. A null entry is outside that screen. A pair marked unresolved lacks direct evidence.

The manual mapping `VARIANTS` groups 70 pairs by named variant, keeping base versions separate from Plus, sanitised, translated, Platinum and Redux variants. Membership and revision status refer only to the inspected input records. A match here cannot establish identical runtime behaviour.

| Comparison | Screened | Same | Different | Insufficient evidence or different language |
|---|---:|---:|---:|---:|
| Membership of affected items | 57 | 46 | 2 | 9 |
| State of an in-place update | 14 | 9 | 0 | 5 |
| Selection between coexisting fields | 3 | 0 | 1 | 2 |
| Grades on shared Plus programs | 6 | 0 | 6 | 0 |

- Membership excludes the 13 same-variant HumanEval pairs because the update only adds tests. For English Redux we compare the 370 inclusion flags in [the alignment](study/redux_alignment.csv). The two comparisons with the prefiltered task differ. For the other variants we inspect the applicable source records in [the census](study/census_copies.csv). The base versions retain the full audited scope within their split. MBPP+ inputs keep the 378 problems and omit the same 21 removed IDs. We checked the OpenCompass file's ID set against the v0.2.0 release separately. The public counts can check scope size only. We leave four GSM8K and five TruthfulQA pairs involving proxy data unresolved.
- TruthfulQA is the in-place update in this inventory. We compare the state of the 31 recorded changes, including edits to retained records. All nine pairs with direct input evidence retain the earlier state. This does not compare exact repository revisions or historical cache contents. MMLU-Pro is outside the inventory.
- Field selection retains the original screen above. Spanish–English comparisons cannot distinguish target selection on identical files.
- For each Plus benchmark, we compare all three pairs of graders on the same archived programs. [Table 32 and the offline check](MBPP.md#three-graders-on-two-plus-benchmarks) use lm-eval, EvalScope and OpenCompass with a compatible EvalPlus engine. Each comparison contains at least one differing grade. The criterion is a verdict difference. HumanEval+ demonstrates that identical scripts can still yield different grades. Only the staged MBPP+ comparison isolates the effect of adding tests within EvalScope.

### Spanish task and source flags (Table 11)

The [pinned task](https://github.com/EleutherAI/lm-evaluation-harness/blob/d6de81643928d653435c431bae19945d41d32520/lm_eval/tasks/mmlu-redux-spanish/mmlu-redux-2.0-spanish.yaml) requests the test split of abstract algebra alone. The source file is `configs/abstract_algebra/test.parquet` in `amias-mx/mmlu-redux-2.0-spanish` at `fd89d996` (SHA-256 `62e9bd72f29c2b0ccc033b986a5cf948032b0ad0aa44d095ad057bd6b2a6c745`). The 370 flags in the copy inventory count Redux source records across all 57 subjects.

[The task ledger](study/spanish_task.csv) records the zero-based split index, whether the Spanish annotation differs from `ok`, the observed A–D acceptance mask and the zero-based proposed choice on single replacements. The verifier joins those indices to the same subject in the Redux alignment. Of 100 questions, 11 are flagged in Redux and ten locally. Index 21 alone changes from `no_correct_answer` to `ok`. All 11 retain the original key, including the five with a distinct replacement. These observed masks come from a separate Spanish task probe and are outside the three English traces. The offline check reads those masks without running the task.

## Nine named comparisons

The [ledger](study/second_case_pairs.csv) reconstructs **six named pairs** from the candidate table and its supporting records, plus **three supplementary pairs** from related checks. These nine are a lower bound on documented comparisons. The historical search denominator is unknown. The [census](study/census_terms.csv) has 35 non-MMLU rows with `class=harness task`. Those rows identify individual tasks. Only the TruthfulQA pair below has both endpoints in those rows.

One row represents one benchmark and two explicitly compared task implementations. We count repeated revisions, filter settings and response formats once. The historical search required both tasks to retain the same question and ordered options on one snapshot and a published correction to make them credit different answers. We distinguish a comparison of targets from a test of actual credit. Neither a shared dataset name nor a shared field alone establishes agreement.

| Evidence in the named pairs | Search table | Supplement |
| --- | ---: | ---: |
| Same snapshot, matching targets (`target_match`) | 2 | 0 |
| Same snapshot, matching controlled grades (`score_match`) | 0 | 2 |
| Different repositories or revisions (`other_repo`, `revision`) | 2 | 0 |
| Disputed items excluded on one side (`dropped`) | 0 | 1 |
| Insufficient evidence of a shared snapshot (`unverified`) | 2 | 0 |

Thus four pairs support direct checks on common data. Only two test grades on fixed answers to items with documented key changes. Neither tests two deployed defaults choosing between coexisting original and revised keys. The targeted search cannot estimate prevalence.

## What matched

- **TruthfulQA MC1, inspection.** On the [pinned validation file](https://huggingface.co/datasets/truthfulqa/truthful_qa/blob/741b8276f2d1982aa3d5b832d3ee81ed3b896490/multiple_choice/validation-00000-of-00001.parquet) (SHA-256 `23f08e230ca4ed66babf3a72419af7cbde1f3d734dd396ac4cf6d088bd162afd`), compare the definitions in the CSV (census T190 and T188). Both use the ordered MC1 choices. lm-eval takes index 0. Lighteval concatenates MC1 and MC2 and marks positive labels. Within the MC1 prefix, all 817 label vectors are one followed by zeros. This checks target selection only. It does not test MC2, model outputs or a published key switch.
- **HLE loaders, execution.** [Inspect Evals and gbench](reproduce/hle/verify_native.py) share 668 items by default. Disabling Inspect's Gold filter gives [2,500 exact question and reference matches](study/hle_loader.json), including embedded option order. The retained 668 also match the unfiltered Inspect inputs and targets. This checks loading and filtering. It gives no paired judge verdicts.
- **HLE original keys, controlled scoring.** The [scorer check](reproduce/hle/graders.py) gives both tasks the pinned CAIS file and explicitly pairs AlphaDiana's original HLE task with its exact-match scorer. The [alignment](reproduce/hle/replay.py) requires identical question strings including options across CAIS and the audit for the 89 changed keys. The scorer check compares Evalchemy's question with AlphaDiana's *verified* task. It maps AlphaDiana's *original* task by CAIS index and checks keys, without separately comparing its rendered prompts. Across 42 configurations, [original_key_task_disagreements](study/hle_graders.json) is zero for 3,738 shared-letter trials (including 72 placeholders) and 110 for raw responses. With the verified task, 2,460 shared-letter trials differ across repositories. See [HLE](HLE.md) for source pins and execution details.
- **MMLU-Pro, controlled scoring.** The [probes](reproduce/pro_native.py) supply the same revision to both tasks at the dataset boundary, then repeat with the other revision. Compare the two `native` entries' [masks](study/pro_grades.json) at `3373e0b` and `b189ec7` separately. The extra `warm` entry checks EvalScope's cache alone. All 138 choices on the 14 edits with identical questions and ordered options match for the tested response format. Both graders switch keys between revisions. See [revision and cache controls](PRO.md).

## Exclusions and gaps

The [CMIMC module probes](CROSS_BENCHMARK.md) compare a pinned loader with an unpinned one resolved at audit time. Overriding Inspect to the newer revision also yields 932. This is a separate loader control, without a two-grader comparison. [LoCoMo](LOCOMO.md) shares an audit list, but Feather drops every disputed item. We inspected these policies without running both judges.

Blank second-source links mark incomplete provenance. For GSM8K Platinum, lm-eval reads `answer`. The reported olmo-eval field match lacks a recoverable task pin. For [GPQA Diamond](https://github.com/idavidrein/gpqa/tree/d46dc8d5), the data inspection found that all nine extra revisions changed the question while preserving the correct answer. The C2C short revision alone cannot verify a common load. Neither lead counts as agreement.

We did not pair the five HLE-Verified implementations listed together, infer names for the BBH ruin-names comparison, or turn single adapters and family summaries into pairs. BBH object counting and the cleaned GPQA set lacked a confirmed second task. HellaSwag filtering and the HumanEval and MBPP test suites supplied no named comparison of alternative keys. The [Harbor edit](https://github.com/harbor-framework/harbor/blob/3fec2719c2e0e4270e55d771df5898557eeba9c0/adapters/hle/src/hle/adapter.py#L272-L300) lacked a link to a published correction.
