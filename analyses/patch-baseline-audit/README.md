# Translated patch comparison

The comparison was run offline at 5a4822a. The experiment used the V1 patch writer and three external encoders. The appendix reports the original seven distinct copies and two controlled changes to Chinese and Korean. Rows that repeat across policies, thresholds or copies are not independent observations.

## Public aggregates

The two authenticated CSVs in `release/study/baseline_*.csv` are the source for this table. To regenerate the table and its numerical macros from the repository root, run

```sh
python analyses/patch-baseline-audit/render.py
python release/reproduce/verify_study.py
```

The offline verifier checks the two source digests against the run, recomputes the German selection rule, checks the action breakdown and exports both policies. No benchmark text, per-item records, weights or private inputs are required.

## Internal reconciliation

Use a checkout of 5a4822a, the original private snapshot with its checksums, and the completed run's comparison directory and full log. Use Python 3.12 with the dependencies in `release/requirements-lint.txt`. Run from the repository root with assertions enabled.

```sh
export PATCH_ARCHIVE=/path/to/snapshot/artifact
python analyses/patch-baseline-audit/audit.py /path/to/5a4822a /path/to/comparison /path/to/log /path/to/private-output
```

The auditor verifies input and model metadata, reconstructs reference rows and option keys, checks observable edit decisions, and recomputes each summary from the 22 private ledgers. It compares V1 against the earlier held-out ledger and compares both V1 and direct joins against the original Chinese/Korean paired ledger. It does not recompute embeddings or make new semantic judgments. The downloaded ledgers have no signed, run-time hashes of their own. The audit records their hashes and checks their contents against the two logged aggregates.

Keep the outputs private. The disagreement files cover all wrong links and unresolved or incorrect edits, pairwise differences against frozen V1, and changes from the earlier scoring rules. Paired comparisons repeat the direct join at each V1 threshold to match the historical layout. The primary and full policies overlap.
