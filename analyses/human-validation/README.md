# Human validation

[Agreement counts](results/agreement.csv) summarize the W2 and W5 forms available
on 14 December 2026. We retained the revised labels without adjudication.
Ten pairs disagreed and eight more lacked sufficient information. The files alone cannot establish
whether the original ratings were independent.

Each item counts once. For W2, both the same-item judgment and all four
option mappings must match. For W5, the selected answer must match.
Two identical `UNSURE` labels count as agreement. Explanations are excluded
from the comparison. CSV and Excel copies of one form count as one response.

These counts measure agreement between reviewers. Patch accuracy, comparison
with proposed answer keys and adjudication are separate analyses.

## Reproduce the counts

Keep the returned forms, original versions, reviewer register, consent records,
coordinator key and item-level output in restricted storage outside Git.
Use the coordinator kit's `check_returns.py` beside its original
`CSV-by-language.zip`. Supply one CSV per assignment from one version of
the returns. Choose a new private path for the intermediate file.

From this directory, run the following commands with your private paths.

```sh
python /private/kit/check_returns.py /private/returns /private/intake.csv
python summarize.py /private/intake.csv
```

Compare stdout with the tracked CSV. The script requires two ratings for every
sampled item and emits counts only. Keep both responses unchanged.
The sensitivity analysis below retains all cases in their respective frames.

## Compare the sample with the frozen policies

[Comparison counts and sensitivity estimates](results/comparison.csv) separate
edits, skipped candidates and answer changes. The 83 edits include 70 accepted,
three flagged and ten unresolved edits under the automated reference. The 27
skips use the reference candidate only. W5 covers the 22 virology proposals
and six other proposals selected from the 68 jointly supported changes.

From this directory, run `python test_compare.py` for the public checks.
Coordinators can use `python compare.py /private/snapshot` to reproduce the
aggregate CSV. The private directory contains:

- `returns/` with the checked forms and `intake.csv` at the snapshot root
- `kit/PRIVATE-coordinator.zip` with the two key tables and sampling seed
- `snapshot.json` with a `sha256` mapping from relative filenames to digests

The script reconstructs the stratified draw from the held-out ledger and
the two LLM votes, checks the IDs, displayed row indices and source keys,
and verifies the pair statuses. The seed is `ERRATA-20261213-01`.
No response text, reviewer code or item ID appears in the output.

An edit receives support only when the entire pair of ratings agrees, both
readers judge the question equivalent, and the original key maps to the
observed target key. Relabels also require the mapped replacement. A unanimous
change in meaning counts against transfer. We treat disagreements, uncertainty
and missing required mappings as open. This conservative rule also leaves an
edit open when only a distractor mapping differs. For skips we check the
displayed candidate under the same mapping rules without crediting an edit.
W5 support requires both reviewers to choose the proposed key.

Each observation has weight N/n in its sampling stratum. The two percentages
count all open outcomes as unsupported or supported respectively. They measure
sensitivity to unresolved cases. The final column bounds the standard error
of each endpoint under independent random rankings within strata. We use
the finite population correction and bound binary variance by 1/4, including
strata sampled once. The cap is rounded up to 0.01 percentage point. It does
not account for reviewer error. Action rows show unweighted counts only.
Rows describing overlapping subsets must never be added to their totals.
