# Selective patching · P0.1

The exploratory follow-up supported 146 of 150 retained transfers. Four drops remain open. The lower 95% bound of 94.15% missed the 98% target. The source check recorded 36 joint endorsements, one joint preference for the published key and three splits. The original V1 matcher, forms and thresholds stay frozen. See [protocol](protocol.md), [machine results](results/machine.csv), [paired checks](results/paired_check.csv) and [sampling](results/sampling.csv).

For the completed study, run `python analyses/selective-patching/export_human.py` with the private archive available, then `python release/reproduce/verify_human.py`. The exporter checks both archived versions against each other and the inbox. It counts structured decisions once, preserving disagreement. The packet and response files stay private. Do not regenerate packets for this replay. See the [release notes](../../release/README.md) for interpretation and provenance limits.

## Result on the seven original copies

| Method | Requests | Edited | Reference agrees | Flagged row | Unresolved | Review | Other skips |
|---|---:|---:|---:|---:|---:|---:|---:|
| ID or position | 2,387 | 2,386 | 2,372 | 3 | 11 | 0 | 1 |
| Frozen V1 | 2,387 | 2,151 | 2,138 | 3 | 10 | 0 | 236 |
| Selective | 2,387 | 2,137 | 2,124 | 3 | 10 | 249 | 1 |

The comparator and V1 agree on all 2,151 edits, including the three changed-meaning cases in the earlier sample. Of 235 additional direct edits, 234 match the automated reference and one is unresolved. The reference itself relies on IDs in most subjects. Do not treat the extra 234 as validated gains. The first review queue consists of these 235 and 14 repeated-option edits (13 drops, one relabel). The screen costs coverage without removing any machine-flagged edits. The three machine flags were supported in the earlier human check. There is no evidence yet of safer automatic use.

The 83 edited rows from the previous check are identical for the two methods. The old 27 sampled skip candidates match the direct rows. Their 17 support judgments checked candidate equivalence and required mappings, without directly comparing the replacement actually written by ID on the ten relabel candidates. Do not count those 17 as newly validated edits or pool these data with the new round.

## Rebuild without network or GPU

Use Python 3.12 with pandas and PyArrow (tested with 3.0.1 and 26.0.1). Intake alone uses the standard library. Run from the repository root in a private copy with the original artifact data. The original data are not part of the public reproduction kit.

1. `python analyses/selective-patching/build.py` reads hash-checked files from the original snapshot and the 0.65 primary held-out diff ledger. It reconstructs unique Global-MMLU IDs and Hindi MMMLU positions using the identity mapping from the direct baseline. The reference ledger enters scoring only after routing. It checks per-copy and per-action counts against the 42 matching baseline summary rows. Both omitted unedited requests are retained. Replays are checked against every original field in memory and discarded. No new embedding inference or recovery of full skipped link permutations is claimed.
2. `python analyses/selective-patching/pack.py` also produces new packets in `deliverables/P0-private/`. Generate only before distributing forms. It reconstitutes prior sampling IDs using the published seed in the human-validation analysis. It never reads old individual responses. Keep admin data, question text and returns out of Git, publication bundles and shared folders. Reserve each assignment for one individual. Use the same reader code across passes.
3. `python analyses/selective-patching/test_audit.py -v` runs unit checks and, if present, validates all private packet schemas and tests synthetic intake in an isolated temporary directory.
4. `python analyses/selective-patching/intake.py` validates FINAL JSON files in the private admin inbox. It locks originals in digest-named files and records UTC intake time. The coordinator must verify assignment, consent and order independently. A hash identifies content and cannot authenticate the author. Round two is available to intake only after both first passes have been locked in an earlier run. Do not regenerate the packet set after distribution.

The private paired ledger encodes edits as zero-based row, prior letter and replacement or DROP. Empty edit means no change. In machine.csv, skipped includes REVIEW and skip_only. T1 has no proposed changes. T2 shows the proposed patch conditional on the English source, hiding the method. W5 solicits an independent answer without exposing any key. The only request skipped by both is a counterfactual review case and receives no credit for either method.

The intake tool reports initial results only on complete panels. Review disputed cases separately. Never edit locked files or substitute adjudicated responses for the originals. Standard errors concern sampling within strata and omit reader dependence and systematic errors. A zero plug-in standard error does not imply a risk-free workflow. Review the AUTO finite-population lower limit and the open-case sensitivity estimates together.
