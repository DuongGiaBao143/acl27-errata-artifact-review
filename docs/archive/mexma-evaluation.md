# MEXMA-NN evaluation

Run these steps from the repository root on Linux or WSL2. A full evaluation adds nine MEXMA-NN rows alongside Embed-NN in Appendix C: two in Table 15 and seven in Table 16.

## 1. Pull the latest code and locate the data

```bash
git switch main
git pull --ff-only
```

On a fresh clone, follow [Obtaining and verifying the complete snapshot](README.md#obtaining-and-verifying-the-complete-snapshot). The data release is in the authors' private repository. If you only have access to the code repository, use the team's Google Drive snapshot. Run the scripts from the checkout you just updated. The evaluation reads the following eight files under the snapshot's `artifact/data/` directory.

```text
items/canonical.parquet
errata/redux2_all.parquet
copies/CohereForAI__Global-MMLU.parquet
copies/alexandrainst__m_mmlu.parquet
copies/openai__MMMLU.parquet
copies/TIGER-Lab__MMLU-Pro.parquet
copies/li-lab__MMLU-ProX.parquet
copies/Eurolingua__mmlux.parquet
```

## 2. Activate or create the environment

If the machine has already run Embed-NN, activate its inference environment (for example, `source artifact/.venv/bin/activate`). For a new environment, use Python 3.12 and select the PyTorch build for your hardware.

```bash
python3.12 -m venv ~/.venvs/errata-mexma
source ~/.venvs/errata-mexma/bin/activate
# CPU build. For an NVIDIA setup that supports CUDA 12.4, replace /cpu with /cu124.
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r artifact/requirements-mexma.txt
python -m pip check
```

The first run downloads about 2.3 GB of [MEXMA weights](https://huggingface.co/facebook/MEXMA/tree/c23e4c68ecc94a32c483fed8e947ccd0caaa3e58). The PDF build requires `latexmk`, `pdflatex`, `bibtex`, and the manuscript's LaTeX packages and fonts. You can check the installation with the manuscript build command in the [README](../../README.md#build-the-paper).

## 3. Run the smoke test, full evaluation, and PDF build

If your snapshot is outside the checkout, add `--artifact-dir /path/to/snapshot/artifact --output-dir "$PWD/artifact/results/mexma-nn"` to **both** evaluation commands below. If you choose a different output directory, pass its `full/` subdirectory to the PDF updater with `--results /path/to/mexma-nn/full`.

```bash
python artifact/code/eval_mexma.py --sanity && \
python artifact/code/eval_mexma.py && \
python artifact/code/update_mexma_pdf.py
```

1. **Smoke test.** The runner uses 32 queries per source with seed 0 across the development set, four main test configurations, French ProX, and three sweep configurations. Smoke results go into `sanity-32/`.
2. **Full evaluation.** The runner selects the MEXMA threshold on German Global-MMLU and freezes it. Table 15 uses 12 runs across four main configurations and a separate run matching 3,000 English MMLU-Pro queries to French ProX. Table 16 uses three curves of ten thresholds each and 36 deletion runs (three configurations × four deletion regimes × three seeds). The deletion masks in the lower half of Table 16 use seeds 100, 101, and 102, matching Embed-NN.
3. **PDF build.** The updater checks the development threshold, all 12 main runs, the ProX result, the threshold curves, and every deletion combination before it builds the manuscript. Each `&&` in the command block starts the next step only after the preceding step succeeds.

For a completed MEXMA full run from revision `f9b8cfb`, run `python artifact/code/update_mexma_pdf.py --results /path/to/old/full` directly. Finish an interrupted legacy run using its original code and environment. To run the updated evaluator, select a fresh parent with `--output-dir` for both smoke and full commands if earlier results exist, then point the updater at its `full/` subdirectory. The new evaluator checks the code version before reusing any checkpoints.

To resume an interrupted evaluation, rerun the same command with the same environment and output directory. If you previously ran the version that produced only the main Table 15 row, choose a fresh `--output-dir` and pass its `full/` subdirectory to the PDF updater. If only the LaTeX build fails, fix the LaTeX environment and rerun the last command.

## 4. Verify and share the results

Open `manuscript/main.pdf` and check for **MEXMA-NN** directly below **Embed-NN** in each group. Table 15 should contain the main result and the ProX result. Table 16 should contain three rows by dataset and four by deletion regime. Dashes (`--`) in the last two columns of a threshold-sweep row mean that no tested threshold kept the false-link rate at or below 5%.

Share the entire `artifact/results/mexma-nn/full/` directory through the team's private results storage. `manifest.json` records versions and hashes, `dev.json` records the chosen threshold, and `per_seed.csv` and `summary.json` contain the main results. `extra-prox-fr.json` contains the transfer result. The three remaining `extra-<copy>-<config>.json` files contain the threshold curves, deletion runs, and predictions for checking Table 16.

Stage the generated LaTeX rows and the PDF together and include them in the same commit so teammates can pull or rebuild the manuscript.

```bash
git add manuscript/sections/mexma_*.tex manuscript/sections/mexma_provenance.json manuscript/main.pdf
```
