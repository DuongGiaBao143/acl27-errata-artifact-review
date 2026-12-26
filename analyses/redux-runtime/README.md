# Native Redux grading audit

Start with the [A-D verification](NATIVE.md) for the full response checks on all three tasks. The original constant-A runs below document the end-to-end loading path and historical target trace.

Pinned tasks use lighteval b97a6533bec22c4184b88526366fdf5d73d502c9 and EvalScope fb61a8ddb4127e56162873d3c3bf1a6293e68ea1. The constant model always chooses A. Both native loading and grading pipelines execute on CPU.

The paired rerun 98f3c74d-3844-4b84-aeb5-b570b7a976b3 used source commit 2b5ae70 and completed on 7 December 2026. Both tasks graded 5,700 items. Lighteval scored 1,298 correct and EvalScope 1,311. On the archived 100 proposed key changes, lighteval used all published keys and EvalScope used all proposed replacements. Their constant-A scores on that cohort are 26 and 30. See paired-rerun-98f3c74d.json and graded-targets.csv.gz.

The full rerun used cached Hugging Face splits and the verified local ModelScope snapshot. source-check.json records hashes. The earlier EvalScope run 3dcdfca5-bb8f-403c-8783-60e1dd74b721 also checked 100 macroeconomics items directly from ModelScope after a full online attempt timed out. The loader supplied numeric annotations as strings, changing five relabels and one multiple-answer conversion relative to the earlier raw-record replay.

audit.py instruments loading, task conversion and grading. It supplies the constant model. check_paired.py verifies all item hashes and targets against the archived inventory. run.sh uses the existing WSL environments and local snapshots named in that script. From the project root in the prepared WSL environment, set ORX_RUN_ID to a fresh output name and run bash analyses/redux-runtime/run.sh. It creates fresh traces and paired-summary.json under the named output directory.

rescore.py separately applies the observed runtime targets to 69 saved model prediction sets. Its positional arguments are the artifact root, the directory containing lighteval-trace.jsonl and evalscope-mirror_all.jsonl, and an output directory. These are fixed archived model answers. EvalScope rewrites 21 option lists, so the full-set scores reuse choices from the old prompts. The 5,679-item common comparison excludes those rewritten items. Native constant-A runs and this archived-prediction rescoring have separate purposes.

make_tables.py, make_numbers.py and plot_lineage_graph.py read these retained runtime summaries when generating the manuscript. The original raw-record replay remains available in artifact/code/harness_compare.py.

The automatic patch policy is retained. The manual-review trial deferred all 322 Chinese and 307 Korean primary repairs per copy. The CLI regression suite verifies both relabels and drops reached through embedding retrieval. It runs offline with a stubbed encoder and exercises the real matching cascade and file writer.

## One correction from source to score

[The worked example](item-trace.json) follows MMLU item `elementary_mathematics/342`. Use a complete `artifact/` directory with matching versions of `code/`, `data/` and `results/`. The script calls the linter in that directory, which locates the canonical items and patch records relative to its own code. Install the archive dependencies, including `rapidfuzz` and `datasketch`, and run the following command from the project root.

```sh
python analyses/redux-runtime/trace_item.py artifact
```

The script matches Redux row 78 and mirror test row 342 by the exact question and ordered choices. Indices start at zero. It checks the v2 record consumed by the MMLU CLI against the active v3 record `EP-MMLU-00097`, then runs the CLI on the entire elementary mathematics test split in a temporary directory. The check compares the written row with its original and requires only `answer` to change on that row.

At the pinned lighteval revision, `src/lighteval/tasks/tasks/mmlu.py` lines 28–43 and 271–283 load `lighteval/mmlu` and map the mirror's integer `answer` to `gold_index` (configured there with generative exact match). The script takes the highest-likelihood choice from Yi-1.5-34B's archived five-shot `lm-eval` results on Open LLM Leaderboard v1. It scores that same choice in Python against `answer` before and after patching. This step does not run lighteval or the model. The native constant-A run provides a separate check of the two Redux targets. We selected this item to illustrate a score change. Its effect on one prediction does not estimate an average gain.

## Scoring decomposition and input sensitivity

Run from the project root. The private archive needs canonical.parquet, redux2_all.parquet and the 69 archived model prediction files under artifact/data. In a code-only worktree supply --archive pointing to a matching artifact directory. The runtime trace and published scores are read from this worktree.

    python analyses/redux-runtime/check_redux_pipeline.py --archive artifact
    python analyses/redux-runtime/plot_policy_effects.py
    python release/reproduce/verify_study.py

The first command verifies the alignment, compares six stored score columns, partitions all rows and repeats both contrasts without the ten normalized mismatches. Pass --out release/study/grading_changes.csv to regenerate per-model counts. The second command regenerates the TeX scatter plot from the released score ledger. The third checks the release without private data. The additional mismatch test and gain/loss accounting were retrospective.

To update older, private census ledgers in a complete matching checkout, run artifact/code/xfam_analysis.py, lineage_loss.py and decisions.py before rendering the census tables or exporting ledgers. The code-only checkout intentionally omits the private data and results directories. Do not replace the retained native traces with raw Arrow replay results.
