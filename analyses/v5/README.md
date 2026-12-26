# ERRATA-Lint V5 · private research implementation

[Design and splits](DESIGN.md) · [Local freeze](freeze.json) · [Selected sources](test_sources.json) · [Evaluation report](REPORT.md)

This directory is separate from the historical linter and reviewer kit. V5 handles supplied changes to free-response questions and answers, native single-key rekeys, and single gold-text replacements. It does not implement translation scoring, row deletion, test-case updates, or multiple correct keys. The previous release entry points remain unchanged.

## Local CLI

Run from the project root. For the full CLI use the encoder environment in [environment.txt](environment.txt) with a locally cached pinned model. Use the scoring environment and `--no-encoder` for a lightweight normalized-text run. The option only allows automatic edits on exact normalized wording. A report contains decisions by record, zero-based destination row, reason and available matching scores.

Example input row in copy.jsonl

```json
{"question":"Which number is even?","choices":["5","3","4"],"gold":1,"subject":"arithmetic","local_id":"a"}
```

Example entry in changes.jsonl

```json
{"id":"example-1","before":{"question":"Which number is even?","choices":["3","4","5"],"gold":0,"subject":"arithmetic"},"after":{"question":"Which number is even?","choices":["3","4","5"],"gold":1,"subject":"arithmetic"}}
```

The local key should move to index 2, preserving all option slots and local metadata. Free-response states use `question` and `answer`. Optional `subject` and `context` in the record must match the copy. Each ledger covers one trusted benchmark and revision pair. Do not mix unrelated records in a ledger. Scope the input copy to the same family.

```powershell
python analyses/v5/v5.py --file copy.jsonl --records changes.jsonl --report review.json
python analyses/v5/v5.py --file copy.jsonl --records changes.jsonl --approved-sha256 $approvedDigest --report decisions.json --fix new-copy.jsonl
```

Use an independently vetted digest for `$approvedDigest`. The hash checks byte identity only. It cannot prove origin, authorization or semantic correctness. Without approval the CLI reports candidate changes for review and refuses to write a copy. Output files must be new. Keep the ledger, inputs and raw outputs private.

## Reproduction

Preserve LF line endings for the local freeze. [Legacy hashes](legacy.json) also cover the existing manuscript, benchmark ledger, historical replay sources and private ZIP. This workspace requires the original protected data and the archived V4 tool. The experiment uses the existing prior replay cache at `tmp/p0qa/new-holdout` and keeps new raw files under `tmp/p0qa/v5`. The local archive location is defined in cases.py. The inputs and program hashes are part of this run's provenance.

```powershell
# Use the scoring environment
python -m pytest -q analyses/v5/test_v5.py
python analyses/v5/freeze.py
python analyses/v5/select_test.py --download
# Use the encoder environment
python analyses/v5/vectors.py dev validation test
# Return to the scoring environment
python analyses/v5/benchmark.py dev
python analyses/v5/benchmark.py validation
python analyses/v5/benchmark.py test
python analyses/v5/check_results.py dev validation test
```

For verification of an existing run, use the last command and the freeze check alone. The replay commands write the corresponding result CSVs. Use a separate scratch copy for reruns to preserve the original evidence. The package is local and the digest is not an external time certificate.

## Interpretation

`rate` is complete repairs per eligible request. `coverage` counts any attempted edit on eligible rows. `precision` divides complete repairs by all observed edits, including invalid outputs and edits on protected rows. `harm` counts changes to protected rows. Empty rates indicate a zero denominator. Paired wins and losses compare V5 with the method on the same row. Curves filter accepted V5 edits by score. These scores are ranking signals, not calibrated probabilities.

Granite supplies a 384-dimensional representation of up to 192 tokens. The engine combines lexical and semantic matches with exact option, context and prior-answer checks. It rejects ambiguous mappings, conflicting writes and unsupported large rewrites. The separate verifier checks allowed field changes and untouched rows. Neither code path establishes semantic equivalence, and ambiguity can reduce coverage sharply. Time and memory grow with the number of candidate pairs. The baseline runs use full matrices.
