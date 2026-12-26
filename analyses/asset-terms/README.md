# Third-party asset terms

Source inventory for R4-W3/B2, checked 13 December 2026. It records what each source **declares**. It is not a rights clearance or legal advice, and a licence tag does not show that the uploader holds rights to every underlying question, passage or model output.

The [code-only release](../../release/manifest.json) ships our linter, tests and a synthetic example under [MIT](../../LICENSE). It ships **none** of the third-party assets below: no benchmark text, patched copies, predictions, logs, weights or correction records. That MIT licence does not relicense anything listed here. The "If shared later" column gives conditions that would still need to be met.

Copy-by-copy terms are in the [census inventory](census.md). Provider terms for the two adjudication APIs are in the [API terms review](../api-terms/README.md).

**Reading the tables.** "Card" is the Hugging Face dataset or model card. "Repo" is the licence file of a GitHub repository. "None declared" means we saw no licence tag or notice for the data; it does not mean the asset is free to reuse. **Unresolved** marks gaps and conflicts. Dataset pins are the revisions the study recorded unless a row says otherwise.

## Benchmarks and corrections

| Asset (pin) | Use | Declared terms | Attribution | If shared later |
|---|---|---|---|---|
| [cais/mmlu](https://huggingface.co/datasets/cais/mmlu/tree/c30699e8356da336a370243923dbaf21066bb9fe) `c30699e835` | MMLU original | MIT (card; [repo](https://github.com/hendrycks/test/blob/master/LICENSE)) | Hendrycks et al. | Keep the MIT notice. Rights in individual exam questions are not established. |
| [edinburgh-dawg/mmlu-redux-2.0](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0/tree/372ea425445d51e1ba1188c56e5e893f8138621f) `372ea42544` | MMLU correction | CC BY 4.0 (card) | Gema et al.; credits MMLU | Attribute, link the licence, mark changes. |
| [edinburgh-dawg/mmlu-redux](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux/tree/3720db6aeb3d019de48bf37916c1a54074ff4997) `3720db6aeb` | Redux 1.0, secondary | CC BY 4.0 (card) | Same authors | As above. |
| [madrylab/platinum-bench](https://huggingface.co/datasets/madrylab/platinum-bench/tree/51920a33bfb4620c789729ace14141e87a14969b) `51920a33bf` | MMLU math and BBH corrections | Card: added annotations CC BY-SA 4.0; originals keep their own terms. [Repo](https://github.com/MadryLab/platinum-benchmarks): CC BY 4.0 | Vendrow et al. | Meet the BY-SA conditions for annotations. **Unresolved:** card and repo differ. |
| [openai/gsm8k](https://huggingface.co/datasets/openai/gsm8k/tree/740312add88f781978c0658806c59bc2815b9866) `740312add8` | GSM8K original | MIT (card; [repo](https://github.com/openai/grade-school-math)) | Cobbe et al. | Keep the MIT notice. |
| [madrylab/gsm8k-platinum](https://huggingface.co/datasets/madrylab/gsm8k-platinum/tree/e762492455a1cf7967de89f05b6bef72fc713b66) `e762492455` | GSM8K correction | Original GSM8K content: MIT. Vendrow et al.'s added annotations: **CC BY-SA 4.0** (card text). The card's `mit` tag does not cover the additions | Vendrow et al.; credits GSM8K | Keep the MIT notice for original content; attribute and share the annotations alike. |
| [truthfulqa/truthful_qa](https://huggingface.co/datasets/truthfulqa/truthful_qa/tree/741b8276f2d1982aa3d5b832d3ee81ed3b896490) `741b8276f2` | TruthfulQA Hub original | Apache-2.0 (card) | Lin et al. | Keep licence and notices, state changes. |
| [sylinrl/TruthfulQA](https://github.com/sylinrl/TruthfulQA/tree/d71c110897f5d31c5d7f309e7bc316c152f6f031) `d71c110897` | TruthfulQA update (`TruthfulQA.csv`); HELM's pre-update file (`data/v1/TruthfulQA.csv`, census T185) | Apache-2.0 ([licence at this commit](https://raw.githubusercontent.com/sylinrl/TruthfulQA/d71c110897f5d31c5d7f309e7bc316c152f6f031/LICENSE)) | Lin et al. | As above. Quoted source material is not separately cleared. |
| [lukaemon/bbh](https://huggingface.co/datasets/lukaemon/bbh/tree/982bb89fd79532a8ac676a61fc42eb1aeec63f99) `982bb89fd7` | BBH original | None declared (card). Upstream [BBH](https://github.com/suzgunmirac/BIG-Bench-Hard) repo is MIT and [BIG-bench](https://github.com/google/BIG-bench) Apache-2.0 | Suzgun et al.; BIG-bench | **Unresolved** for this copy. Upstream terms are not transferred to it. |
| [openai/openai_humaneval](https://huggingface.co/datasets/openai/openai_humaneval/tree/7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544) `7dce6050a7` | HumanEval original | MIT (card; [repo](https://github.com/openai/human-eval)) | Chen et al. | Keep the MIT notice. |
| [evalplus/humanevalplus](https://huggingface.co/datasets/evalplus/humanevalplus/tree/d32357cf319e50e9c8d8dab5ea876c72b0fd321b) `d32357cf31` | HumanEval+ v0.1.10 | Apache-2.0 (card; [repo](https://github.com/evalplus/humanevalplus_release)) | Liu et al.; HumanEval | Keep notices, state changes. |
| [google-research-datasets/mbpp](https://huggingface.co/datasets/google-research-datasets/mbpp/tree/4bb6404fdc6cacfda99d4ac4205087b89d32030c) `4bb6404fdc` | MBPP original | CC BY 4.0 (card) | Austin et al. | Attribute, mark changes. |
| [evalplus/mbppplus](https://huggingface.co/datasets/evalplus/mbppplus/tree/b2d74c91837c3f2a20c1299ae98133cbe7cfa077) `b2d74c9183` | MBPP+ | Apache-2.0 (card). [Release repo](https://github.com/evalplus/mbppplus_release) (v0.1.0, v0.2.0): Apache-2.0 | Liu et al.; MBPP | Keep notices; also attribute MBPP (CC BY 4.0). |
| [Rowan/hellaswag](https://huggingface.co/datasets/Rowan/hellaswag/tree/218ec52e09a7e7462a5400043bb9a69a41d06b76) `218ec52e09` | HellaSwag original | None declared (card). GitHub blocks [rowanz/hellaswag](https://github.com/rowanz/hellaswag) under a [wikiHow DMCA notice](https://github.com/github/dmca/blob/master/2026/09/2026-09-14-wikihow.md) that names it (dated 14 September 2026) | Zellers et al.; ActivityNet and wikiHow source text | **Unresolved. Do not redistribute text** pending review. |
| [PleIAs/GoldenSwag](https://huggingface.co/datasets/PleIAs/GoldenSwag/tree/f98259e4185c9ab868cf695ac98e9d863eba7986) `f98259e418` | HellaSwag correction | None declared (card). The card says 98.2% of retained items come from wikiHow | Chizhov et al.; HellaSwag | **Unresolved. Do not redistribute text** pending review. |

## Derivatives used in the analysis or named in the paper

This is a selection; the [census inventory](census.md) is the full list. Personal repositories masked in the paper are not named.

| Asset (pin) | Declared terms (card) | Conditions or gap |
|---|---|---|
| [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/tree/b189ec765aa7ed75c8acfea42df31fdae71f97be) `b189ec765a` | MIT | Keep notice; MMLU-derived. |
| [li-lab/MMLU-ProX](https://huggingface.co/datasets/li-lab/MMLU-ProX/tree/8e6106a6c6ce1c5027e66cc338143cf997b2aa09) `8e6106a6c6` | MIT | Keep notice; machine translation of MMLU-Pro. |
| [li-lab/MMLU-ProX-Lite](https://huggingface.co/datasets/li-lab/MMLU-ProX-Lite/tree/e82aafb9460529687d3c7e51b401d8dd1dd309dd) `e82aafb946` | No tag. The card text names MIT for **MMLU-ProX** only | **Unresolved:** whether that statement covers Lite. |
| [openai/MMMLU](https://huggingface.co/datasets/openai/MMMLU/tree/325a01dc3e173cac1578df94120499aaca2e2504) `325a01dc3e` | MIT | Keep notice. |
| [CohereForAI/Global-MMLU](https://huggingface.co/datasets/CohereForAI/Global-MMLU/tree/0e619dbeb34206cd48705a1a0ea7fb21cae09993) `0e619dbeb3` | Apache-2.0 | Keep notices, state changes. |
| [CohereForAI/Global-MMLU-Lite](https://huggingface.co/datasets/CohereForAI/Global-MMLU-Lite/tree/36c2fd756f19ccf13a9a96c8e53ccecc02192b8b) `36c2fd756f` | Apache-2.0 | As above. |
| [alexandrainst/m_mmlu](https://huggingface.co/datasets/alexandrainst/m_mmlu/tree/18e6c8e65b2010a9819fcd8152718b17f8c551a7) `18e6c8e65b` | CC BY-NC 4.0 | Non-commercial; attribute. |
| [jon-tow/okapi_mmlu](https://huggingface.co/datasets/jon-tow/okapi_mmlu/tree/8d7eedb1462c7e310b566d776bb159eb5d627b20) `8d7eedb146` | CC BY-NC 4.0 | Non-commercial; attribute. |
| [Eurolingua/mmlux](https://huggingface.co/datasets/Eurolingua/mmlux/tree/7fb62cf05c1ce9ea550dbfd2ea6c145204344882) `7fb62cf05c` | MIT | Keep notice. |
| [EC-DGT-AI/EU-MMLU](https://huggingface.co/datasets/EC-DGT-AI/EU-MMLU/tree/6bf04b0030783b3c9074c8d59416ff761962568a) `6bf04b0030` | Tag: MIT. Card text: EC translations CC BY 4.0; EN_GB is unchanged MMLU under MIT | Follow the card text per subset. |
| [juletxara/mgsm](https://huggingface.co/datasets/juletxara/mgsm/tree/b2f13d426afe3be8d69a7e739b36724db8b66bbc) `b2f13d426a` | Underlying GSM8K: MIT (the card's licensing text covers only this). This Hub repository's tag: CC BY-SA 4.0. The separate upstream [url-nlp `mgsm`](https://github.com/google-research/url-nlp/tree/main/mgsm) release: CC BY 4.0 | For this copy, keep the GSM8K MIT notice and follow the tag's BY-SA conditions. **Residual uncertainty:** the card does not explain why its tag differs from the upstream release. |
| [lightonai/mgsm-rev2](https://huggingface.co/datasets/lightonai/mgsm-rev2/tree/1463c6dc7991a8751b8e28e76f6c561b9201eb55) `1463c6dc79` | CC BY-SA 4.0 | Attribute, share alike. |
| [ellamind/gsm8k-platinum-multilingual](https://huggingface.co/datasets/ellamind/gsm8k-platinum-multilingual/tree/5cc3c131feb98f4c61d45915666370f4f397ee0b) `5cc3c131fe` | CC BY 4.0 | **Unresolved:** relation to Platinum's BY-SA annotations. |
| [bigcode/humanevalpack](https://huggingface.co/datasets/bigcode/humanevalpack/tree/9a41762f73a8cb23bb5811b73d5aab164efcf378) `9a41762f73` | MIT | Keep notice. |
| [zai-org/humaneval-x](https://huggingface.co/datasets/zai-org/humaneval-x/tree/62c78627f3072a1454fa0cb0184737cafe5e4198) `62c78627f3` | Apache-2.0 | Keep notices. |
| [nuprl/MultiPL-E](https://huggingface.co/datasets/nuprl/MultiPL-E/tree/28441b6024e71d4a1c1c0f6bf171c935cd5a43f2) `28441b6024` | MIT | Keep notice; HumanEval and MBPP translations. |
| [tinyBenchmarks/tinyMMLU](https://huggingface.co/datasets/tinyBenchmarks/tinyMMLU/tree/cd6a8ee9e1e6f3f18f683535f6c096c386a85da3) `cd6a8ee9e1` | None declared | **Unresolved.** |

## Harnesses

Read at the commits in Appendix A. A code licence does not cover the datasets a harness downloads. EvalScope's licence file is not in the archive; its Apache-2.0 entry rests on the file at the pinned commit on GitHub.

| Harness (pin) | Code licence (repo) |
|---|---|
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness/tree/d6de81643928d653435c431bae19945d41d32520) `d6de816439` | MIT |
| [lighteval](https://github.com/huggingface/lighteval/tree/b97a6533bec22c4184b88526366fdf5d73d502c9) `b97a6533be` | MIT |
| [OpenCompass](https://github.com/open-compass/opencompass/tree/75175f30cb5c086dbe3aa2a3dadc82e7ffa7b577) `75175f30cb` | Apache-2.0 |
| [EvalScope](https://github.com/modelscope/evalscope/tree/fb61a8ddb4127e56162873d3c3bf1a6293e68ea1) `fb61a8ddb4` | Apache-2.0 ([licence at this commit](https://raw.githubusercontent.com/modelscope/evalscope/fb61a8ddb4127e56162873d3c3bf1a6293e68ea1/LICENSE)) |
| [simple-evals](https://github.com/openai/simple-evals/tree/652c89d0ca9df547706735883097e9537d40dc47) `652c89d0ca` | MIT |
| [HELM](https://github.com/stanford-crfm/helm/tree/63754d05db6f874e41a395880fb573890a13e791) `63754d05db` | Apache-2.0 |

The private archive also holds data files that harness code downloads directly: HELM's Berkeley MMLU tarball, OpenCompass's `mmlu.zip`, simple-evals' MMLU CSVs and the MGSM TSVs. They have no revision pins here. We found no terms specific to the three MMLU bundles (**unresolved**; upstream MMLU is MIT) or to the downloaded MGSM TSVs (**unresolved**; the upstream `mgsm` release declares CC BY 4.0 and GSM8K is MIT). HELM's TruthfulQA file is pinned to the commit and licence listed above. EvalScope loads ModelScope's `AI-ModelScope/mmlu-redux-2.0`, whose files matched the Hub copy by SHA-256 (Appendix A); its own card terms were not checked.

## Models and encoders

No weights are redistributed.

| Model | Use | Licence (card) | Revision |
|---|---|---|---|
| Qwen2.5 [0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B), [0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), [1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B), [1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) | Local scoring | Apache-2.0 | Not recorded in this repository |
| [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) | Local scoring | **Qwen Research License** (`qwen-research`), an exception to the Apache-2.0 sizes; review its use and output conditions | Not recorded |
| [SmolLM2-1.7B-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct) | Local scoring | Apache-2.0 | Not recorded |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) | Lineage matching, linter | MIT | `5617a9f61b` for the translated-patch vectors; census-run revision not recorded |
| [multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base) | Encoder comparison | MIT | `d128750597` |
| [MEXMA](https://huggingface.co/facebook/MEXMA) | Encoder comparison | MIT | `c23e4c68ec` |
| [Harrier-OSS-v1-0.6B](https://huggingface.co/microsoft/harrier-oss-v1-0.6b) | Encoder comparison | MIT | `f9b9dc8d36` |

Where the revision is not recorded, the licence is the card's current one and may differ from the one in force at download.

## Predictions, leaderboards and logs

| Source | Use | Declared terms | Boundary |
|---|---|---|---|
| Open LLM Leaderboard v1, [`open-llm-leaderboard-old/details_*`](https://huggingface.co/open-llm-leaderboard-old) | Archived per-item predictions for MMLU, GSM8K, HellaSwag, TruthfulQA. The archive records run timestamps, not dataset revisions | None declared on the two cards sampled | **Unresolved.** Files can contain benchmark text and model output, subject to each benchmark's and model's terms. The leaderboard models' weights were not used and their licences were not reviewed. Keep private. |
| Open LLM Leaderboard v2, [`open-llm-leaderboard/contents`](https://huggingface.co/datasets/open-llm-leaderboard/contents/tree/9c09a7cae43334062a82cb164f2ef255013dafa2) `9c09a7cae4` | Entry counts | None declared | **Unresolved.** We report counts only. |
| [EEE datastore](https://huggingface.co/datasets/evaleval/EEE_datastore/tree/0337090c95406ef3eaaf376c689887d38de2b9b0) `0337090c95`, `swissai_apertus_evals` | Swiss AI evaluation logs | MIT (dataset card at this revision) | Whether that tag covers embedded benchmark text and model output is **unresolved**. We report aggregates. |
| Hugging Face Hub and GitHub metadata | Census downloads, dates, file history | Service terms, not reviewed here | Personal repositories are masked in the paper. |
| Anthropic and OpenAI API outputs | Adjudication | See [API terms](../api-terms/README.md) | Model judgements, not verified answers. |

## Figures and paper assets

| Asset | Terms | Notes |
|---|---|---|
| OpenMoji 15.1 icons, recoloured, in `manuscript/figures/comic/comic.pdf` | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) ([OpenMoji](https://openmoji.org)) | Attribute, mark changes; modified icons stay BY-SA. |
| Kalam font in the same figure | [SIL OFL 1.1](../../manuscript/figures/comic/OFL-kalam.txt), Indian Type Foundry | Keep the licence text. |
| Other figures in `manuscript/figures/` | Generated for this study | They summarise third-party data; no separate reuse licence is stated. |
| `manuscript/acl.sty`, `acl_natbib.bst` | From the [ACL style files](https://github.com/acl-org/acl-style-files). The `.bst` header states LPPL for the urlbst modifications | No separate licence for `acl.sty` was identified (**unresolved**). |

## Open decisions before any data release

1. Choose terms for our correction records and other research data. They are withheld now. Records derived from CC BY-SA or CC BY-NC sources may carry those conditions.
2. Ask the publishers to resolve the Platinum card/repository difference, to confirm the terms of the `juletxara/mgsm` repackaging, and to say whether MMLU-ProX's MIT statement covers Lite.
3. Decide whether any HellaSwag-derived content can be shared at all.
4. Obtain terms, or keep private: `lukaemon/bbh`, tinyMMLU, MMLU-ProX-Lite, leaderboard details and the harness MMLU bundles.
5. Record revisions for the local Qwen and SmolLM2 weights if the machines' caches still hold them.

## How this was checked

- Dataset pins: `data/manifest.json` and `data/xfam/manifest.json` in the private archive. Harness commits: `results/harness_commits.json` and Appendix A.
- Terms: saved dataset cards in the archive where present, otherwise public Hugging Face cards at the pinned revision; cross-family originals and corrections were compared with the saved tags in `data/xfam/candidates_info.json`.
- Repo licences: harness licence files saved in the archive (EvalScope and TruthfulQA at their pins through GitHub); other GitHub repositories at their default branch on 13 December 2026, except where a commit is linked.
- Model cards: read on 13 December 2026, at the pinned revision where one is listed.
