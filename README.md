# Do Benchmark Corrections Propagate? Tracing Published Fixes from Dataset Copies to Grading Decisions

Read [CODEX.md](CODEX.md) for the two research questions, the paper structure and the numerical checks. The core analysis isolates filtering and answer acceptance on fixed model predictions.

The [MMMU check](release/MMMU.md) traces two corrected keys from a shared validation split to two graders. Updating only the separate answer file used by InternVL restores agreement with SGLang on both questions. The kit includes an offline check and an optional reconstruction from pinned public files.

The [MBPP+ replay](release/MBPP.md) compares the tests two graders run on fixed programs. It reports three Qwen archives and six additional archives separately, with controls for the test suite within EvalScope. A separate comparison checks all three pairs of graders on MBPP+ and HumanEval+ using [saved grades](release/study/plus_pairs.csv). The offline check starts from saved verdicts. The public input check reconstructs program and test digests without executing submissions.

The [panel audit](release/PANEL.md) checks subject omissions, family weighting and a separate extension from archived predictions. The [MMLU-Pro follow-up](release/PRO.md) checks two graders on both data revisions and traces both sets of keys to public item-level outputs. It is separate from the seven-family census.

## Code license

The [MIT License](LICENSE) covers the original project software and its accompanying software documentation. This includes `errata-lint` and the other tools in `artifact/code/`, the analysis scripts in `analyses/` and `verify_snapshot.py`. Keep the copyright and permission notices with copies or substantial portions of the software.

The MIT grant excludes datasets, correction records, model outputs, research results, the manuscript and its artwork. Third-party materials, including benchmark snapshots and evaluation harnesses, retain their original terms. See [release policy](#common-boundaries-and-release-policy) for the private snapshot.

## Public software and manuscript checks

The [release manifest](release/manifest.json) enumerates the public reproducibility ZIP. It contains the linter, offline tests, a synthetic example, pinned public-source record hydration and verification scripts, documentation, dependencies and the MIT notice, plus anonymized text-free first-party study ledgers under CC BY 4.0 (`DATA_LICENSE.txt`). The builder adds SHA256SUMS.txt. The [release instructions](release/README.md) link the [public Redux reconstruction](release/REDUX.md), [three native grading checks](release/NATIVE.md) and [prediction replay](release/SCORES.md). Readers can regenerate the ten mismatch identities and both primary scoring contrasts from pinned public inputs. To validate and build from this checkout, run

```sh
python release/build_release.py --check
python release/build_release.py --out dist/errata-lint-code.zip
uv run --no-project --with-requirements release/requirements-lint.txt python -m pytest -q release artifact/code/test_errata_lint.py
```

The manuscript submission file is `manuscript/main.pdf` alone. Keep the software ZIP separate. Do not upload a repository or manuscript folder dump. In particular, exclude suggestions.md, review folders, internal notes, local paths, TeX logs, .fls and .fdb_latexmk files. The private handover includes identifying metadata and licensed data. The public ZIP omits third-party benchmark text, pre-compiled third-party correction annotations, patched copies, API transcripts, model outputs and the personal-copy lookup; `reproduce/hydrate_records.py` reconstructs the canonical items and all 9,618 patch records locally from pinned public releases.

For the final local review, set `ERRATA_ARCHIVE` to the absolute path of the private `artifact/` containing `data/` and `results/`. When this variable is set, both number generators treat that directory as read-only. With a data-complete checkout, use the local `artifact/`. The number generator uses checked-in census, Lite and Swiss AI summaries when those follow-ups are absent from the old snapshot. The checked-in Appendix C macros can be regenerated with `python artifact/code/make_lineage_numbers.py` when the archive also contains the full Harrier and MEXMA runs. Local model template IDs `t1` and `t2` correspond to the subject heading and letter instruction, respectively.

```sh
uv run --no-project --python 3.12 --with-requirements artifact/requirements-cached.txt python -X utf8 artifact/code/make_numbers.py
(cd manuscript && latexmk -g -pdf -interaction=nonstopmode -halt-on-error main.tex)
uv run --no-project --with "pypdf>=5" python manuscript/check_submission.py --archive "$ERRATA_ARCHIVE"
```

The last command also needs pdftotext and latexmk. It rebuilds the sources in a temporary directory (`--build-dir`) and rejects a `main.pdf` that is not byte-identical to that build, so run it with the TeX installation that built the PDF. Pass `--omit` once per private author name or account ID when checking locally. The check reads the logs of that rebuild, bibliography, PDF text, metadata, links and private list of masked repositories. Inspect figures and less direct clues to identity by hand. Repeat the checks after every paper change.

## Start here

For the MEXMA-NN comparison in Appendix C, follow the [MEXMA-NN evaluation guide](mexma-evaluation.md) from clone and smoke test through both tables and the rebuilt PDF. The archived standalone E5-base results are available in [PR #1](https://github.com/DuongGiaBao143/acl27-p05-errata-ce761f/pull/1).

Start with the [manuscript source](manuscript/main.tex). The [analysis index](analyses/README.md) links the census of public copies, the Global-MMLU-Lite subset tests and the translated-patch evaluation to their results and reproduction commands. The archived data snapshot is dated 29 November 2026.

Three of 52 applicable entries created after the family reference dates meet the content rule. Two of five built on updates and one of 47 others qualify. The sole other positive is an ambiguous subset. Limiting credit to items known to be present in the immediate parent gives 2/52, including 1/5 built on updates. The common removal test preserves both sets of classifications. See the [corrected census](analyses/harmonised-removal/results-parent-aware/summary.json). These are descriptive counts. The task audit covers 34 defaults and 11 correction-specific configurations.

Use [the Redux audit](analyses/redux-runtime/README.md) for the score comparisons. Under the published keys, filtering changes accuracy by up to 2.13 points. On 5,679 common items, changed targets alter 5,680 of 391,851 individual grading decisions and shift mean accuracy by 0.77 points. The 68-key hypothetical intervention and translated patch comparisons are secondary analyses. The public kit excludes estimates from archived rating forms of unresolved provenance.

## Paths and inputs

- `manuscript/`: current TeX, bibliography, final figures, generated tables/macros, and compiled PDF.
- `artifact/code/`: data acquisition, linking, propagation, cached prediction analyses, linter, figure/table generation.
- `artifact/data/manifest.json`, `artifact/data/xfam/manifest.json`, `artifact/results/harness_commits.json`: dataset/repository provenance and saved revisions.
- `artifact/data/raw/`: retained upstream benchmark snapshots and harness-side datasets; `data/harness/`: plain upstream code snapshots, without their Git history.
- `artifact/data/copies/`: normalized benchmark copies and registry; `data/emb_cache/`: saved embeddings needed for linkage analyses; `data/items/`, `data/errata/`: evaluation inputs and canonical correction records.
- `artifact/data/olb*`: per-item leaderboard prediction snapshots, including 69 usable MMLU model sets; `results/preds*`: local model outputs.
- `artifact/results/`: cached scientific tables, summaries, adjudication responses and patch records. Historical `prop_parts_old` and earlier patch formats remain for provenance; current paper macros come from `make_numbers.py`.

## Setup and reproduction

Use Python 3.12. `artifact/requirements-cached.txt` pins the small environment for the cached CPU commands below; `artifact/requirements.txt` preserves the wider original research environment. The wider inference environment has not been installed from scratch. Model weights are not included. Run all Python commands from `artifact/`:

```bash
cd artifact
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-cached.txt
source .venv/bin/activate
```

The ZIP preserves internal relative symlinks `artifact/sections -> ../manuscript/sections` and `artifact/figures -> ../manuscript/figures`. On extraction tools that do not restore symlinks, remove only placeholder link files and recreate those two links before regenerating assets. No link should point outside the project.

Compile the preserved manuscript without regenerating data or figures:

```bash
cd manuscript  # from project root
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

For inexpensive cached CPU analysis in a disposable copy:

```bash
cd artifact
python code/final_consolidation.py
python code/harness_compare.py
python code/make_local_table.py
python code/lite_overlap.py
python code/make_tables.py
python code/make_numbers.py
cd ../manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

Compare regenerated `results/final_consolidation.json` against the retained handover snapshot, verify `results/harness_policy_comparison.json` and `results/harness_policy_scores.csv` (post-snapshot outputs of `harness_compare.py`, LF SHA-256 `bf74ec959e31319debb0725941a1890d0d39ac363e9399232ecc94e38decff3e` and `77af8672c09e5469a4bc4477a100e1c49ff9ac4a76416dc07bb42c0c3d79a153`; both `make_tables.py` and `make_numbers.py` fail fast before writing if `harness_policy_comparison.json` is missing), and inspect diffs in `manuscript/sections/numbers.tex` and `tab_*.tex`; do not overwrite manuscript-specific edits blindly. Historical time totals partly depended on excluded machine logs, so their original summary is retained separately when applicable.

Further CPU entry points: `harness_compare.py` replays the three MMLU-Redux harness policies on the 69 saved prediction sets; `evalscope_check.py` replays label logic; `olb_rerank.py` and `olb_xfam_rescore.py` rescore saved predictions; `lineage_sweep.py --analyze` uses embeddings; `bounds_r6.py`, `translation_placebo.py`, `decisions.py`, `upheld.py` and `final_consolidation.py` compute scientific summaries; `errata_lint.py` / `errata_lint_x.py` apply the patch records. These wider chains were not all rerun in the handover check. Follow each script's docstring and compare against its retained JSON/CSV output.

Network operations include `fetch_data.py`, `xfam_fetch.py`, `fetch_olb.py`, `fetch_olb_xfam.py` and Hub metadata refresh flags. Downloaders are not a substitute for the archived snapshots. GPU queue scripts perform new scoring/embeddings; consult `lineage.py`, `eval_mcq.py`, `run_gx10.sh` and the manifests for model names. Historical model revisions are not uniformly pinned, so new inference is not guaranteed identical. Set `GPU_LOCK_DIR` to a directory under your control. LLM adjudication (`adjudicate.py`, `adjudicate_controls.py`) incurs charges and requires your own `ANTHROPIC_API_KEY`/`OPENAI_API_KEY` or `ANTHROPIC_KEY_FILE`/`OPENAI_KEY_FILE`. Do not rerun it to check cached tables.

For MMLU answer-key patches, `--joint-only` selects the 68 Redux changes supported by both adjudicators. The MMLU-Pro sensitivity demo (`python code/lint_demo.py` from `artifact/`) uses `--upheld-after-tiebreak` (formerly `--upheld-only`) to include 11 more changes supported after tie-breaking, for 79 in total.

The MMLU writer requires unique literal content by default and supports reordered choices. For translations use `--translated --json audit.json` with PyTorch and Transformers. Add `--fix out.jsonl` to generate a separate candidate copy. The tool never deletes MMLU rows. IDs and subjects only serve as diagnostics.

For translated relabels Harrier proposes an edit and MEXMA vetoes conflicting proposals. Both use a default embedding threshold of 0.55. The report distinguishes proposals (`candidate`) from actual writes (`written`). Check the [evaluation scope](release/COPIES.md) before interpreting Table 25. The file writer also checks the mapping, answer fields and confidence. `--embed` alone broadens diagnostics at 0.62. Exit 1 signals a live finding or a translation abstention.

Run `python -m pytest -q code/test_errata_lint.py` from `artifact/` for offline regressions. See [the CLI contract](release/README.md#optional-audit-of-dataset-copies) for the distinction between historical proposals and current writes. No automatic check establishes that the upstream key is true or a translation is faithful.

## Harness grading and policy replay

The paired rerun is recorded in [the runtime audit](analyses/redux-runtime/README.md). Both CPU runs always predicted A. Lighteval graded 5,700 items on the published key and scored 1,298 correct. EvalScope graded 5,700 items and scored 1,311 correct. On the 100 proposed key changes, lighteval used the published key on all 100 and EvalScope used the replacement on all 100. See the [lighteval runtime summary](analyses/redux-runtime/lighteval-summary.json) and [EvalScope runtime summary](analyses/redux-runtime/evalscope-summary.json).

The [four-choice check](analyses/redux-runtime/NATIVE.md) exercises all three pinned graders on 66,920 canonical responses. All verdicts match the expected masks. The coverage analysis uses 370 flags for Redux derivatives. The three additional Platinum items are outside their parent, so an absent link to those items cannot earn credit.

The score comparison rescores saved answers from 69 leaderboard models using those grading targets and the lm-eval subset of 5,330 items. EvalScope rewrote option text on 21 items. Omitting those items leaves 5,679 for the common comparison. The [runtime rescoring](analyses/redux-runtime/rescore.py), [summary](analyses/redux-runtime/runtime-rescoring.json) and [model scores](analyses/redux-runtime/runtime-model-scores.csv) accompany the table. The older `code/harness_compare.py` reconstruction uses raw Arrow records and is retained for comparison with the runtime loader in Appendix A.

## Figure and attribution details

Figure 1 is `manuscript/figures/comic/comic.pdf` (the actual LaTeX inclusion, despite older notes calling the lineage graph Figure 1). The later lineage graph and its scientific generator are retained. `make_numbers.py` was changed only in staging to remove the comic-only headline object/output; manuscript macro calculations remain. Comic generators, SVG icon helper, icon/font sources, older comic variants and `results/headline.json` are omitted.

Figure 1 includes modified OpenMoji 15.1 artwork (https://openmoji.org), CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/); the modified icons retain that license. Kalam is by Indian Type Foundry under SIL OFL 1.1; the license text accompanies the final graphic. Third-party benchmark/harness terms remain with their cards/licenses and provenance metadata; the private archive does not relicense them.

## Obtaining and verifying the complete snapshot

The private Git repository contains the manuscript, scientific code, dependency specifications, this README, the exact root review, and the complete payload manifest. Bulk `artifact/data/` and `artifact/results/` are stored in the private GitHub release `handover-2026-11-29` and in the identical complete handover ZIP on the project's shared Drive. They are deliberately not ordinary Git blobs. A Git clone alone is not the data-complete snapshot.

Download all release assets with GitHub CLI authenticated to an account granted repository access:

```bash
gh release download handover-2026-11-29 --repo lexuanbach/2026-11-29-ACL27-P05-ERRATA-ce761f --dir ../handover-download
```

The release stores a ZIP as numbered binary parts plus `ARCHIVE_SHA256SUMS.txt`. In the download directory, verify all part hashes, concatenate in numeric order, and extract into a NEW directory:

```bash
cd ../handover-download
shasum -a 256 -c ARCHIVE_SHA256SUMS.txt
cat *.zip.part* > handover.zip
unzip handover.zip -d extracted
cd extracted/ACL27-P05-ERRATA-ce761f
python3 verify_snapshot.py
```

Alternatively download the complete `.zip` from Drive and extract it directly. Run `python3 verify_snapshot.py` from its project root. This checks the contents of every retained regular file against `SHA256SUMS.txt`; the manifest excludes itself. Do verification before running scripts, because regeneration changes files. Work on a copy of the extracted snapshot.

## Common boundaries and release policy

The archived snapshot is distributed privately. The [code license](#code-license) applies only to the project software and its accompanying documentation. Preserve upstream license and attribution conditions. Dataset cards and upstream license/readme documents needed for attribution are retained as `.txt` where originally Markdown. Dataset/source metadata, pinned revisions and the manifest are the starting point for any later public release review.

In the original snapshot, the Markdown files were the root README and review. Other reviews, audits, plans, internal notes, chat/revision records, Git histories, environments, machine logs, authentication/config files and build debris are excluded. Scientific measurements such as harness/key agreement analyses are retained: these are research evidence, not internal review reports. The root review is simulated AI feedback, not human peer review or a conference decision.

Figure 1 is intentionally static: its final PDF and LaTeX inclusion remain, while its dedicated generators, raw artwork/fonts/icons, intermediate renders and figure-only data are excluded. Shared scientific data remain available for independent analysis. Updating results does not refresh Figure 1; verify the graphic against the regenerated results before reusing it.

No fresh paid API calls, GPU inference, network dataset refreshes or server jobs were started for this handover. Live Hub content may differ from these saved revisions. Full offline reproduction, new model inference and complete rule rejudging have not been established. Never interpret a successful PDF build as complete experimental reproduction.

## Validation of the original snapshot

All retained data/result files were inventoried (31,279 before the added runtime summary; 7,927,677,545 bytes). JSON/JSONL were parsed, Parquet metadata read, NPZ/ZIP CRCs checked and TAR member tables read. Two upstream extension quirks were resolved without changing their bytes: HELM's calibration `.jsonl` is one JSON object; the Italian `mmlu.test.json` is JSONL (13,127 rows). The inventory is `artifact/data_coverage.json`; these checks establish structural readability, not scientific correctness or licensing clearance.

`final_consolidation.py` reproduced its JSON exactly in a disposable copy. The first `make_numbers.py` run reproduced all macros except GpuHours (1.4 instead of 1.6) because machine logs were excluded. The needed aggregate duration was extracted into `results/runtime_summary.json`, and the staging generator reads that value instead of the log. No machine log is included.

`make_tables.py` ran successfully, but only `tab_allcopies.tex` and `tab_candidates.tex` matched the manuscript byte-for-byte. Other tables contain later manuscript edits (captions/formatting/wording); the handover preserves those original manuscript files. Regeneration must be reviewed and merged, not blindly substituted. The staged manuscript builds with latexmk. A first build using the old retained .bbl produced obsolete bibliography entries; build debris was removed and a fresh bibliography build was required. The figure construction tools are intentionally not reproducible.

After using the saved aggregate runtime, every generated manuscript macro matched the original byte-for-byte.

Final clean latexmk builds succeeded for both projects, and extracted text matched each original manuscript PDF. First-page rendering was visually checked. Root review.md was preserved byte-for-byte.

## Restore check in a clean CPU environment

The complete ZIP was extracted into a new directory with no links to the original project. Every manifest hash and internal symlink passed verification. Fresh Python 3.12.15 virtual environments installed the exact packages now pinned in `artifact/requirements-cached.txt`. All cached CPU commands shown above completed successfully from the extracted files, without model inference or API calls. This validates the archived inputs and cached-analysis dependency path on macOS; it does not certify a full GPU installation or byte-identical re-generation of every manuscript asset.

The fresh-environment run reproduced `final_consolidation.json` and every macro in `sections/numbers.tex` exactly. The known manuscript-specific table differences remain as described above.
