# Do Benchmark Corrections Propagate?
### Tracing Published Fixes from Dataset Copies to Grading Decisions

**[Read the paper (PDF)](manuscript/main.pdf)** · [Manuscript source](manuscript/main.tex) · [Analysis index](analyses/README.md) · [Study records](release/study/)

Two evaluators can load identical benchmark files and still give opposite grades. On MMLU-Redux, Lighteval used the original answer for all 100 proposed single-key replacements. EvalScope used the replacement for all 100. The English lm-eval task loaded a copy that omitted those questions.

**One question, three outcomes.** For [elementary_mathematics/342](analyses/redux-runtime/item-trace.json), the published key was A, the proposed replacement was B and the model chose B. In the [recorded grading decisions](release/study/native_acceptance_masks.csv), Lighteval rejected B, EvalScope credited B and lm-eval excluded the question from the denominator.

## Reproduce the main results

From the repository root, use Python 3.12 in a fresh environment. The first command installs the dependencies. The second runs on CPU using the records in this checkout. It requires no archive extraction, GPU, model download or API key.

```sh
python -m pip install -r release/requirements-lint.txt
python verify.py
```

The [verification script](verify.py) prints the results and exits with an error if a check fails. To save the full report, run `python verify.py --json review-results.json` with an unused filename.

| Fixed predictions from 69 models | Items per model | Mean accuracy change |
|---|---:|---:|
| Remove flagged questions, keeping the original keys | 5,700 → 5,330 | +1.37 pp |
| Change accepted answers, keeping the same questions and options | 5,679 → 5,679 | +0.77 pp |

The two rows use different comparison sets. **Do not add the effects.** In the second row, 4,342 decisions gained credit and 1,338 lost it. Dividing the net gain of 3,004 by 391,851 decisions gives the change in percentage points after multiplying by 100. [Per-model counts](release/study/grading_changes.csv)

## Follow the evidence

| Paper | What to inspect | Where to look |
|---|---|---|
| §5.1 · Which key controls credit? | Membership, accepted letters and field interventions | [Runtime audit](analyses/redux-runtime/README.md) · [Native probes](release/NATIVE.md) |
| §§5.2–5.3 · How sensitive are the scores? | Fixed choices, subject omissions and a second panel of 100 models | [Score replay](release/SCORES.md) · [Panel checks](release/PANEL.md) |
| §5.5 · Can readers recover the scoring rules? | 23 reports and a replay of 24 published error rates across 12 models | [Survey and replay](release/SURVEY.md) · [Evidence](release/study/redux_survey.csv) |
| §6 · Which mechanisms differ? | An external answer file in MMMU and executable tests in MBPP+ and HumanEval+ | [MMMU](release/MMMU.md) · [Program tests](release/MBPP.md) · [Paired verdicts](release/study/plus_pairs.csv) |
| Appendix B.4 · How broad is the evidence? | Of 124 cross-framework pairs screened, only one had competing keys on identical files | [Eligibility rules](release/SECOND_CASE.md) · [Task inventory](release/study/task_screen.csv) |
| Appendix B.8 · Which translated edits warrant review? | At least one procedure flagged 21 of 2,354 written edits. Flags measure disagreement, not semantic accuracy. | [Method](release/COPIES.md) · [Recorded judgments](release/study/translation_checks.csv) |

### What the checks establish

The offline checks recompute the reported comparisons from saved decisions. They do not generate new answers or execute model-written programs. The [evidence map in Appendix D](manuscript/sections/appendix_e_terms.tex) identifies the inputs for each result.

For an independent reconstruction, start with the [public Redux data](release/REDUX.md), then follow the [grader setup](release/NATIVE.md) or [prediction download](release/SCORES.md). The [supplement guide](release/README.md) uses paths relative to the packaged supplement. In this checkout, its `reproduce/` and `study/` directories are under `release/`. The linter source is in [artifact/code](artifact/code/).

Some checks require separate access to private alignments, archived model responses or the original datasets. The [historical archive notes](docs/archive/README.md) describe these inputs and the optional experiments.

## Build the paper

The [compiled PDF](manuscript/main.pdf) is included. To rebuild it with a LaTeX distribution containing pdfLaTeX, BibTeX and latexmk, run this from the repository root.

```sh
latexmk -cd -g -pdf -interaction=nonstopmode -halt-on-error manuscript/main.tex
```

## License and credits

The [MIT license](LICENSE) covers the original software and its documentation. The [data license](release/DATA_LICENSE.txt) covers the anonymized first-party study records. The manuscript, artwork and third-party resources retain their respective terms.

Figure 1 uses modified [OpenMoji](https://openmoji.org/) 15.1 icons under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and Kalam by Indian Type Foundry under the [SIL Open Font License](manuscript/figures/comic/OFL-kalam.txt).
