# Analyses and supporting evidence

| Research question | Results | Reproduction |
|---|---|---|
| What test material did the adjudication APIs receive? | [Provider terms and source checks](api-terms/README.md) | [Offline check of archived item IDs](api-terms/check_sources.py) |
| Which public copies could have adopted a correction at release? | [Census by adoption opportunity](census-and-lite/census_breakdown.csv) | [Counting rules and commands](census-and-lite/REPORT.md) |
| Which copies changed their evaluation data after a correction? | [Counts by group](copy-update-history/group_summary.csv) and [per-copy evidence](copy-update-history/audit_67.csv) | [Git history and reproduction](copy-update-history/README.md) |
| Does a common removal test change which copies carry a correction? | [Per-copy comparison](harmonised-removal/results/copies.csv) | [Analysis and reproduction](harmonised-removal/README.md) |
| Which flagged questions survive in Global-MMLU-Lite? | [Redux overlap](census-and-lite/lite_overlap.csv) and [coverage by subject](census-and-lite/lite_subject_coverage.csv) | [Metadata and scope](census-and-lite/lite_metadata_notes.md) |
| How much of the virology score gain comes from changing keys and from dropping questions? | [Item counts and paired scores](virology.json) | Run `python code/bounds_r6.py` from `artifact/` with the archived predictions. |
| Do ID-only patching and errata-lint edit the intended translated row and option? | [Paired results](translated-patches/results/paired_results.csv) and [per-record ledger](translated-patches/results/paired_ledger.csv) | [Evaluation and reference checks](translated-patches/README.md) |
| How precise are errata-lint patches on its demonstrations and on held-out translated copies? | [Demo summary](patch-precision/results/demo_summary.csv) and [held-out summary](patch-precision/results/heldout_summary.csv) | [Selection rule, references and commands](patch-precision/README.md) |
| How often did reviewers agree, and which edits and proposed keys did they support? | [Agreement](human-validation/results/agreement.csv) and [comparison with frozen policies](human-validation/results/comparison.csv) | [Counting rules and privacy](human-validation/README.md) |

The [manuscript](../manuscript/main.tex) also covers the [harness policy replay](../README.md#harness-policy-replay) and [MEXMA-NN comparison](../mexma-evaluation.md).
