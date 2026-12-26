# Which benchmark copies updated their data after a correction?

**Owner:** Tân · **Task:** #7 · **Review:** R2-W3

For each copy, measure how much time elapsed between the correction and the census snapshot, and determine whether a commit changed the benchmark data in that window. A repository can show recent activity because someone edited its README. The evidence for this task is the change history of the file, configuration and split used in the census. [Review checklist](../review.md)

## Reconstruct the two groups

Start with the **47 Post copies** and the **20 older copies whose repositories showed activity after the correction**. Reproducing these **67 census entries** checks the starting population. Several entries may share a repository, so retain the copy and configuration identifiers.

- The Post entries are in the [census breakdown](../analyses/census-and-lite/census_breakdown.csv). Reconstruct the older group from `pre_mod` and the combined group from `opp` in the [consolidation script](../artifact/code/final_consolidation.py). Use the project's archived inputs for `artifact/results/copy_dates.csv`, the cross-family manifest and the discovery files.
- Use the family reference dates and snapshot conventions in [Appendix A](../manuscript/sections/appendix_a_copies.tex). Check the group sizes against `XPostN`, `ModPreAfter` and `ModOppN` in the [generated numbers](../manuscript/sections/numbers.tex).

## Trace each copy

1. Save the correction date, repository creation date, census snapshot date and pinned revision. Calculate the days from correction to snapshot. For a repository created later, also report the days from creation to snapshot. This gives the period in which that copy existed and could have received the correction.
2. Inspect the history after the correction through the pinned revision. Identify changes to files serving the audited split and configuration. For repositories created after the correction, record the initial data upload separately from later changes. Document README-only edits or changes to an unrelated configuration when they explain apparent activity.
3. Assign one outcome per copy: **subsequent data change observed**, **history checked with no subsequent data change**, or **undetermined**. For a positive, retain a commit SHA, date and file path. For an undetermined case, record the missing evidence. Join these outcomes to the existing census labels to count which copies carried the correction. A data file can change simply because it was reformatted.

## Check the HumanEval reference date

The census uses **2 May 2023** for the HumanEval family. The reviewer identifies **1 May 2024** as the release date for HumanEval+ v0.1.10, the version underlying the correction records. Verify that date against the release history. Recompute group membership and data-change outcomes from the full set of eligible HumanEval copies using the version-specific date. List any entries whose group or conclusion changes. [Reviewer comment R2-W3](../review.md)

## Deliverables

- A script, a reproduction command and a per-copy CSV with the family, group, pinned revision, dates, elapsed days, data-change outcome, supporting commit and path, and census carrying label.
- A summary for each of the two starting groups. Report the median and range of elapsed days and the counts with a data change, no observed change or undetermined history. Among copies with an observed change, report how many carried the correction. Give the denominator for each share.
- A short paragraph for Appendix A covering the observed update opportunities, the HumanEval date check and any gaps in the history.
