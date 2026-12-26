# Benchmark corrections · Review package

*Do Benchmark Corrections Propagate? Tracing Published Fixes from Dataset Copies to Grading Decisions*

| Start here | Material |
| --- | --- |
| Read the paper | [Anonymous review PDF](submission-snapshot/main.pdf) |
| Check a result | [Review guide](REVIEW_GUIDE.md) maps the paper's claims to scripts, data and outputs |
| Edit in Overleaf | [Upload-ready source ZIP](overleaf/manuscript-overleaf.zip) and [browsable LaTeX](overleaf/main.tex) |
| Inspect the exact ARR files | [Submission snapshot](submission-snapshot/) with the PDF, software ZIP and data ZIP |
| Run the reproduction | [Instructions and evidence scope](REPRODUCIBILITY.md) |
| Inspect a completed CPU replay | [Verification report](verification/README.md) and machine-readable results |

## Run the offline checks

Use Python 3.12 and run these from the repository root. The integrity check only needs Python. Installing the dependencies requires network access. The study verifier reads the included ledgers and runs on CPU.

```sh
python verify_bundle.py
python -m pip install -r requirements-lint.txt
python -B reproduce/verify_study.py > study-replay.json
```

The [reproduction guide](REPRODUCIBILITY.md) explains which results can be recomputed from the included ledgers and which require downloading pinned public inputs. The study ledgers include IDs, hashes, grading decisions and aggregate measurements. [Software and data terms](DATA_LICENSE.txt) describe the exclusions and licensing.

This repository is the supervisor-review copy. The three frozen files in [submission-snapshot](submission-snapshot/) are the files prepared for ARR.
