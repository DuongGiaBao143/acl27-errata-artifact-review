# Fixed-response replays on SVAMP and CMIMC

This supplement checks the two comparisons in “Answer replacements outside MMLU.” We hold the response and the scored item set fixed and vary the published key. Both scoring paths use local Python and deterministic rules.

| Benchmark | Matched questions | Configurations | Replaced keys | Old correct | Revised correct | Gains / losses | Mean change (percentage points) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SVAMP-Platinum | 273 | 25 | 3 | 6,663 / 6,825 | 6,719 / 6,825 | 65 / 9 | +0.8205 |
| CMIMC 2025 | 39 | 35 | 1 | 4,266 / 5,460 | 4,238 / 5,460 | 10 / 38 | −0.5128 |

## Source and scope

- **SVAMP.** The pinned Platinum paper release supplies the original and revised keys and the filter. We join the 25-model cache to the released prompts, allowing the documented wording variant of the formatting instruction. Each scorer call uses the same extraction and numeric comparison code. We hold the 273-item paper mask common to both passes and count one retained parse error as incorrect. The newer dataset is checked for the same three corrected keys. See [the pin list](reproduce/external_keys/sources.json) and [the numeric scorer](https://github.com/MadryLab/platinum-benchmarks/blob/8fd2f82e63c49ea1cca4266f4dded82b7ddbcb55/src/utils.py).
- **CMIMC.** The maintainers [confirmed the change from 930 to 932](https://github.com/eth-sri/matharena/issues/38). We verify the unchanged statement and all 140 archived replies to problem 7 under both keys. The native scorer reproduces both sets of published verdicts. We omit problem 23 because its statement changes. To measure accuracy on the other 39 questions, only problem 7 is regraded and the 38 other archived grades stay fixed, including any archive overrides. See [data and archives](reproduce/external_keys/cmimc-sources.json) and [symbolic grading code](reproduce/external_keys/cmimc-code-sources.json).
- **Revision check.** The registered [Inspect Evals bridge](https://ukgovernmentbeis.github.io/inspect_evals/evals/cmimc_2025/index.html) pins the earlier snapshot (8f27517). [NeMo Skills Challenge19](https://github.com/NVIDIA-NeMo/Skills/blob/b123c1ac994f105a0624c099725229bfd1fd19d8/nemo_skills/dataset/challenge19/prepare.py) reads the unpinned Hub dataset. Its main revision at the audit (7b3ca7c) has the corrected key. The module probes check the selected revision and target with pinned local rows. NeMo's checker is also tested on the two integer replies. The probes establish what these task configurations would grade on those revisions.

## Offline counts

Run from the extracted release directory. The ledger contains source item IDs, configuration names, trial numbers and binary grades. It has no question text, answer keys or raw responses.

~~~powershell
python reproduce/verify_external_keys.py
~~~

The same result appears in the **external_keys** field of the study verifier.

## Regenerate from the public sources

The following commands require public network access for the initial downloads and use Python 3.12 with uv. Source files go to a scratch cache outside the release. Set **ERRATA_EXTERNAL_CACHE** and **ERRATA_EXTERNAL_OUTPUT** to use other paths. Defaults are **errata-external-key-replays** under the system temporary directory and its **output** subdirectory. The restore commands verify the listed SHA-256 values. No model generation or external judge is called.

~~~powershell
$repro = 'reproduce/external_keys'
python "$repro/restore_svamp_sources.py"
python "$repro/restore_cmimc_sources.py"
uv run --isolated --no-project --python 3.12 --with pyarrow==26.0.1 python "$repro/verify_svamp.py"
uv run --isolated --no-project --python 3.12 --with pyarrow==26.0.1 --with loguru==0.8.0 --with sympy==1.14.0 --with regex==2026.12.10 --with antlr4-python3-runtime==4.11.0 --with PyYAML==6.0.5 --with axiom-axle==1.10.0 python "$repro/verify_cmimc.py"
uv run --isolated --no-project --python 3.12 --with pyarrow==26.0.1 python "$repro/build_grade_ledger.py" external_key_grades.csv
~~~

Compare the regenerated CSV against **study/external_key_grades.csv**. **axiom-axle** is an import dependency of the upstream MathArena module. The CMIMC task uses its local symbolic path.

For the separate loader and target checks:

~~~powershell
uv run --isolated --no-project --python 3.12 --with pyarrow --with huggingface_hub python "$repro/verify_inspect_cmimc.py"
uv run --isolated --no-project --python 3.12 --with pyarrow --with huggingface_hub --with math-verify==0.9.0 python "$repro/verify_nemo_cmimc.py"
~~~

The NeMo probe uses synchronous Math-Verify for two fixed integer fixtures to avoid Windows timeout worker errors. See the outputs for the source hashes and the substitutions at the module boundary. The raw archives are fetched from their source providers. CMIMC's data and outputs are marked CC BY-NC-SA 4.0.
