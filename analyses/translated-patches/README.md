# Patch targeting in Chinese and Korean MMLU copies

The evaluation compares ID-only joins with errata-lint on the Chinese and Korean test sets of Global-MMLU and MMMLU. Each method is scored on the row it actually changed or dropped. Relabels also require the intended translated option. The [results report](reports/SECOND_PASS_REPORT.md) explains the outcome categories and cases with unresolved reference evidence.

| Question | Evidence |
|---|---|
| How many repairs were correct, incorrect or skipped? | [Paired results](results/paired_results.csv). Select a dataset, language, threshold and policy. The full policy includes the primary cohort. |
| What happened to a particular question? | [Per-record ledger](results/paired_ledger.csv), [reconciled reference](results/reference_reconciled.csv) and [ungraded edits](results/unresolved_edits.csv). |
| How were judgments and CLI outputs checked? | [Review differences](results/review_changes.csv), [literal-anchor checks](results/reference_anchor_checks.csv) and [default CLI replay](results/default_cli_check.csv). |
| How can I reproduce the comparison? | [Commands and dependencies](reports/EXPERIMENT.md) and [input revisions and checksums](results/review_provenance.json). |

The [translated-patch section of Appendix B](../../manuscript/sections/appendix_b_details.tex) describes the comparison. Private review packets contain original benchmark text and are generated locally.
