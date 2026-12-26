# Historical archive and optional experiments

The material below describes the original 29 November 2026 research snapshot. The [review workflow](../../README.md) runs without this archive. Only use the commands below with separate access to the protected data. The instructions assume the extracted snapshot or repository root as indicated.

This directory preserves the historical hash list, symlink map and verification script together. Run the verifier in the **original extracted snapshot** where its files are present. It cannot validate a current Git checkout. The later paper and the review repository have different contents.

See also the [MEXMA evaluation](mexma-evaluation.md) for the optional embedding experiment.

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

For translated relabels Harrier proposes an edit and MEXMA vetoes conflicting proposals. Both use a default embedding threshold of 0.55. The report distinguishes proposals (`candidate`) from actual writes (`written`). Check the [evaluation scope](../../release/COPIES.md) before interpreting Table 25. The file writer also checks the mapping, answer fields and confidence. `--embed` alone broadens diagnostics at 0.62. Exit 1 signals a live finding or a translation abstention.

Run `python -m pytest -q code/test_errata_lint.py` from `artifact/` for offline regressions. See [the CLI contract](../../release/README.md#optional-audit-of-dataset-copies) for the distinction between historical proposals and current writes. No automatic check establishes that the upstream key is true or a translation is faithful.

## Obtaining and verifying the complete snapshot

This review repository contains the manuscript, code, analysis records and reproduction materials. The original private archive also contains `artifact/data/` and `artifact/results/`. Access to that archive is separate. The checksums in `SHA256SUMS.txt` apply to the original archive only.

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

The archived snapshot is distributed privately. The [code license](../../README.md#license-and-credits) applies only to the project software and its accompanying documentation. Preserve upstream license and attribution conditions. Dataset cards and upstream license/readme documents needed for attribution are retained as `.txt` where originally Markdown. Dataset/source metadata, pinned revisions and the manifest are the starting point for any later public release review.

The reproduction guide identifies which checks use the supplied records and which require separate inputs.

Figure 1 is intentionally static: its final PDF and LaTeX inclusion remain, while its dedicated generators, raw artwork/fonts/icons, intermediate renders and figure-only data are excluded. Shared scientific data remain available for independent analysis. Updating results does not refresh Figure 1; verify the graphic against the regenerated results before reusing it.

No fresh paid API calls, GPU inference, network dataset refreshes or server jobs were started for this handover. Live Hub content may differ from these saved revisions. Full offline reproduction, new model inference and complete rule rejudging have not been established. Never interpret a successful PDF build as complete experimental reproduction.

## Validation of the original snapshot

All retained data/result files were inventoried (31,279 before the added runtime summary; 7,927,677,545 bytes). JSON/JSONL were parsed, Parquet metadata read, NPZ/ZIP CRCs checked and TAR member tables read. Two upstream extension quirks were resolved without changing their bytes: HELM's calibration `.jsonl` is one JSON object; the Italian `mmlu.test.json` is JSONL (13,127 rows). The inventory is `artifact/data_coverage.json`; these checks establish structural readability, not scientific correctness or licensing clearance.

`final_consolidation.py` reproduced its JSON exactly in a disposable copy. The first `make_numbers.py` run reproduced all macros except GpuHours (1.4 instead of 1.6) because machine logs were excluded. The needed aggregate duration was extracted into `results/runtime_summary.json`, and the staging generator reads that value instead of the log. No machine log is included.

`make_tables.py` ran successfully, but only `tab_allcopies.tex` and `tab_candidates.tex` matched the manuscript byte-for-byte. Other tables contain later manuscript edits (captions/formatting/wording); the handover preserves those original manuscript files. Regeneration must be reviewed and merged, not blindly substituted. The staged manuscript builds with latexmk. A first build using the old retained .bbl produced obsolete bibliography entries; build debris was removed and a fresh bibliography build was required. The figure construction tools are intentionally not reproducible.

After using the saved aggregate runtime, every generated manuscript macro matched the original byte-for-byte.

Final clean latexmk builds succeeded for both projects, and extracted text matched each original manuscript PDF. First-page rendering was visually checked.

## Restore check in a clean CPU environment

The complete ZIP was extracted into a new directory with no links to the original project. Every manifest hash and internal symlink passed verification. Fresh Python 3.12.15 virtual environments installed the exact packages now pinned in `artifact/requirements-cached.txt`. All cached CPU commands shown above completed successfully from the extracted files, without model inference or API calls. This validates the archived inputs and cached-analysis dependency path on macOS; it does not certify a full GPU installation or byte-identical re-generation of every manuscript asset.

The fresh-environment run reproduced `final_consolidation.json` and every macro in `sections/numbers.tex` exactly. The known manuscript-specific table differences remain as described above.
