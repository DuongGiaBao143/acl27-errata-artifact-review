# How often does errata-lint apply the intended correction?

**Owner:** Huy · **Task:** #4 · **Review:** R3-W1

Measure how many edits reach the right question and make the intended change. First check the demonstrations in the paper. Then measure precision on benchmark copies held out from development. Most checks can be scripted. Read a case manually when the independent reference leaves the target row or replacement ambiguous. [Reviewer request](../review.md) · [Current demonstrations in Appendix B](../manuscript/sections/appendix_b_details.tex)

## Start with the tested version

Start from the current `main` branch. From the repository root, install the test dependencies in your Python environment and run the [eight regression tests](../artifact/code/test_errata_lint.py).

```sh
python -m pip install pytest pandas pyarrow numpy scipy rapidfuzz datasketch
python -m pytest -q artifact/code/test_errata_lint.py
```

The fixtures use synthetic inputs. For the real copies, use the project's archived snapshots and correction records. Record the code revision, dataset revisions, policy, matching threshold and exact command for each evaluation. Keep the paper's operating point fixed throughout the held-out measurement.

## 1. Verify the edits in each demonstration

Compare the input and output to enumerate the rows the tool actually changed or removed. Check each edit against the upstream corrected release or another independently established reference. Reuse the checks already present in the [MMLU-Pro demo](../artifact/code/lint_demo.py) and [cross-family demos](../artifact/code/lint_demo_x.py). Both scripts work with temporary patched copies, so collect the evidence while their output is available.

- **Relabel:** verify the target row and its new answer in the copy's option order. For example, if the corrected English answer is C and its translation is option D, only a change to D on the intended row counts as correct. Using the linter's own option mapping as the reference would hide a mapping error.
- **Drop, text edit or test update:** verify that the intended row disappeared, or that the changed field matches the published correction. Check for unintended changes to other rows or fields.
- **TruthfulQA:** trace the edited question into the 2025 release using its old and new wording, then check the answer fields covered by the patch. After a text edit the old hash can disappear, producing a clean re-lint even if the output is wrong. Record the evidence for this case or mark it unresolved.

## 2. Measure precision on held-out copies

Before inspecting the tool's output, list the selected copies, revisions and selection rule. Document how you established that these copies were held out when choosing thresholds, changing the matcher and selecting demonstrations. The existing [Chinese and Korean ID-only comparison](../analyses/translated-patches/README.md) provides a ledger format and prior results. If the archive offers no suitable held-out copy, report that gap explicitly.

Build the reference from evidence independent of the patcher's decision. Checked source IDs, upstream answer lists or a separately verified translation mapping can support automated comparison. Inspect the remaining ambiguous cases by hand and retain **unresolved** when the evidence is insufficient.

## Return to the team

1. A reproducible command and script, plus a ledger of observed edits. Include copy and revision, correction ID, action, affected row, expected and observed change, source of the reference, and verdict (**correct**, **incorrect**, **unresolved**). Record skipped corrections separately. Share IDs, hashes and outcomes rather than full benchmark text.
2. One summary row per copy, with distinct tables for demonstrations and held-out copies. Give counts of correct, incorrect, unresolved and skipped cases. Precision among verified edits is `correct / (correct + incorrect)`. If edits are unresolved, give the possible overall range from `correct / all edits` to `(correct + unresolved) / all edits`. Use **undefined** for a zero denominator.
3. A short paragraph for §5.6 or Appendix B stating the held-out denominator, verified precision, and the result of the TruthfulQA check. Keep claims scoped to the copies and operations you could evaluate.
