# What a reported MMLU-Redux score tells a reader

**Reporting audit · 28 December 2026 screen · 23 of 24 papers retained · one result per paper**

In 16 of 23 reports we could not establish both which questions contributed to the selected result and which answers received credit. Two papers supplied sufficient rules in the text, four further cases relied on linked implementation evidence, and one released responses that let us reproduce both scores. These are evidence levels for the selected results. The audit cannot tell us how often evaluators used the wrong key.

## What changed on actual responses

[Taught Alike, Graded Alike, Table 38](https://www.alphaxiv.org/pdf/2612.02380?page=52) reports error under two keys. We recovered **all 24 error rates** to the printed tenth of a percentage point from the [public responses](https://github.com/liyu2195/taught-alike-graded-alike/tree/51e24eca9c241f6c31b1e4c63c14c3753e48949f/work/story) of twelve models. The authors already made the two-key comparison. Our additions are an independent replay, an item-level comparison with our grading rules, and a filtering contrast. The twelve rows count as one surveyed paper.

| Decision on the same archived predictions | Items per model | Mean accuracy change from original keys |
|---|---:|---:|
| Keep the original keys | 5,406 | Reference |
| Replace 85 keys, keep all rows | 5,406 | +0.843 pp |
| Retain only the unflagged rows | 5,321 | +1.202 pp |

Changing the keys gave credit to **737** previously rejected answers and removed credit from **190**. The net gain was 547 out of 64,872 model–item decisions. All twelve models gained between 0.592 and 0.943 percentage points. For example, Claude Haiku 5.5 went from 554 errors to 504, reproducing 10.2% and 9.3%. The last row of the table is our counterfactual. It changes the denominator. [Per-model counts](table38.csv)

We matched the archived questions to our Redux ledger by subject, question and ordered options. All 5,406 rows matched with multiplicity, including thirteen repeated pairs of unflagged inputs. Each repeated pair had identical grading decisions. All 85 changed keys matched single replacements in the local audit. Those 85 are a subset of the same 100 proposals. The new evidence comes from a different response archive. The matching masks establish agreement on these items without identifying the software used to produce the original report. One of 66 model pairs changes order under the new keys. Gemini 4 Carbon goes from 266 to 219 errors and Gemini 4 Argon from 268 to 218. Excluding the 85 items reverses no pair. There is no evidence here of an unintended grading mistake or of the validity of any proposed key.

## Why counts alone are ambiguous

[Draft-KV, p. 24](https://www.alphaxiv.org/pdf/2609.34754?page=24) reports 5,632 items. [LatentCommBench, p. 19](https://www.alphaxiv.org/pdf/2612.03355?page=19) reports 5,659. Both identify Redux 2.0. We applied the published [Draft-KV rules](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/draft_kv/train/downstream_mc_data.py#L90-L107) and [LatentCommBench rules](https://github.com/timechess/LatentCommBench/blob/e6e39781c9c1b82caa2d998641b87e83e91a67f6/src/latentcommbench/data/prepare.py#L56-L76) to our fixed 5,700-row ledger.

| Decision on this ledger | Rows | Explanation |
|---|---:|---|
| Both retain | 5,627 | Common population |
| Draft-KV alone retains | 5 | The wrong-key flag has a null replacement. Draft-KV falls back to the original. |
| LatentCommBench alone retains | 32 | Draft-KV excludes the expert flag. |
| Neither retains | 36 | No correct answer |

The two totals differ by 27, but **37 rows change membership**. These reconstructed sizes match the reported counts. The calculation uses the published predicates on one local revision. It does not certify historical row IDs, loader conversions or the effect on either paper’s score.

[TuringLLM, p. 21](https://www.alphaxiv.org/pdf/2608.30567?page=21) gives 5,330 items and names OpenCompass. That count also equals the number of unflagged questions in our data. We could not establish that the paper dropped exactly the flagged questions. [Right Answer, Wrong Score, Table 11](https://www.alphaxiv.org/pdf/2503.14996?page=16) describes 5,700 questions. Its [all-subject loader](https://github.com/SapienzaNLP/mcqa-eval/blob/408f5c1c562fc40b6db54348fc8e95ac6c1e8102/src/data/data_loader.py#L117-L164) constructs the gold answer from the original field. We record a compatible 5,700-row path. The historical scored denominator was not verified.

## Survey table

A indicates a successful item-level replay. B identifies both rules from text or from the release linked to the evaluation. C records an unresolved rule or a conflict. NR means that this audit did not establish the field for this result. PDF page numbers refer to the versions hashed in [observations.csv](observations.csv). The scores have different units, subsets and evaluation conditions. Do not pool them.

| Rank and paper | PDF page | Evaluated system | Reported value | Count and basis | Evidence | What we could establish |
|---|---:|---|---|---|---|---|
| [2. Hybrid-Recast](https://www.alphaxiv.org/pdf/2612.04818?page=9) | 9 | Qwen3-Hybrid-Mamba2-8B | 90.70 accuracy % | NR | C · partial | unspecified. Same protocol as the teacher. No prompt or sampling specification. |
| [3. Jev](https://www.alphaxiv.org/pdf/2610.11978?page=4) | 4 | Jev | 95.0 accuracy % | NR | C · partial | standard split. Corrected-label description does not identify the field. |
| [6. Role-Playing](https://www.alphaxiv.org/pdf/2609.39853?page=4) | 4 | Qwen3-4B English role-play | 0.754 accuracy fraction | NR | C · conflict | 30 subjects. Released preliminary script caps at 100 per subject, reads answer and extracts generated text. Could not tie that path to the likelihood protocol. [code 1](https://github.com/XMUDeepLIT/RethinkingRolePlay/blob/abbaa231668106fbf58f944147cd7c45e45941aa/preliminary-study/Preliminary-study_MMLU-redux_test.py#L122-L154) [code 2](https://github.com/XMUDeepLIT/RethinkingRolePlay/blob/abbaa231668106fbf58f944147cd7c45e45941aa/preliminary-study/Preliminary-study_MMLU-redux_test.py#L213-L252) |
| [7. Draft-KV](https://www.alphaxiv.org/pdf/2609.34754?page=8) | 8 | Draft-KV Qwen3-8B to Qwen2.5-0.5B-Instruct | 78.04 accuracy % | 5632 stated | B · code | Other test count · Supplied corrections with fallback in code [code 1](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/draft_kv/train/downstream_mc_data.py#L90-L107) [code 2](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/script/dataset/download_downstream_mc.py#L185-L222) [code 3](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/README.md#L91-L99) [code 4](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/README.md#L235-L245) |
| [8. Stress-Testing RL](https://www.alphaxiv.org/pdf/2612.08317?page=5) | 5 | gpt-oss-120b after 10 steps | 87 accuracy % | NR | C · partial | held-out. 26 to 87. Short table heading MMLU linked via abstract and cleaned task description. Borderline. |
| [15. LSE](https://www.alphaxiv.org/pdf/2603.18620?page=7) | 7 | LSE with Qwen3-4B-Instruct | 73.3 accuracy % | 500 derived | C · partial | 10 subjects. Selection across 25 rounds. Count derived as 10 times 50. |
| [16. Taught Alike, Graded Alike](https://www.alphaxiv.org/pdf/2612.02380?page=52) | 52 | Claude Haiku 5.5 | 9.3 error % | 5406 stated | A · replay | Matched subset · Both rules replayed [code 1](https://github.com/liyu2195/taught-alike-graded-alike/blob/51e24eca9c241f6c31b1e4c63c14c3753e48949f/work/fix/mmlu_consensus.py#L11-L27) [code 2](https://github.com/liyu2195/taught-alike-graded-alike/blob/51e24eca9c241f6c31b1e4c63c14c3753e48949f/README.md#L69-L74) |
| [18. Aryabhata 2](https://www.alphaxiv.org/pdf/2605.28829?page=11) | 11 | Aryabhata 2 | 92.92 pass@1 % | 763 stated | C · partial | high school and college physics, chemistry, mathematics and biology. Exact Redux-specific parser unresolved. |
| [21. DomainPilot](https://www.alphaxiv.org/pdf/2607.22769?page=9) | 9 | DomainPilot optimized Qwen3-1.7B SFT | 71.8 score % | NR | C · partial | 57 subjects. Exclude cited Qwen3 report row. Training software does not identify grader. |
| [27. Youtu-VL 2.0](https://www.alphaxiv.org/pdf/2611.40926?page=28) | 28 | Youtu-VL 2.0 32B-A4B | 89.36 score % | NR | C · partial | unspecified. Cross-task average weighting does not specify subject weighting. |
| [35. RMoA](https://www.alphaxiv.org/pdf/2505.24442?page=7) | 7 | Qwen2.5-7B-Instruct + RMoA | 71.80 score % | NR | C · partial | 3000 described. Description of dataset size is not a scored denominator. |
| [36. QLoRA](https://www.alphaxiv.org/pdf/2608.25677?page=10) | 10 | Qwen3-4B QLoRA rank 8 | 73.0 score % | NR | C · partial | unspecified. No task configuration identified by the harness name. |
| [38. LatentCommBench](https://www.alphaxiv.org/pdf/2612.03355?page=7) | 7 | LatentMAS, four Qwen3-1.7B agents | 31.50 accuracy % | 5659 stated | B · text | Other test count · Supplied corrections on retained rows [code 1](https://github.com/timechess/LatentCommBench/blob/e6e39781c9c1b82caa2d998641b87e83e91a67f6/src/latentcommbench/data/prepare.py#L56-L76) [code 2](https://github.com/timechess/LatentCommBench/blob/e6e39781c9c1b82caa2d998641b87e83e91a67f6/README.md#L57-L79) |
| [39. TuringLLM](https://www.alphaxiv.org/pdf/2608.30567?page=10) | 10 | Turing-20B-A2B | 81.37 accuracy % | 5330 stated | C · partial | 57 subjects. A matching denominator does not show that all flagged items were dropped. |
| [40. Continual Knowledge](https://www.alphaxiv.org/pdf/2605.10640?page=9) | 9 | STOC 0.6B Original | 40.26 score % | NR | C · partial | non-law subjects. The 32.93 continual column uses law subjects. |
| [41. Right Answer, Wrong Score](https://www.alphaxiv.org/pdf/2503.14996?page=16) | 16 | Qwen2.5-7B-Instruct | 71.4 accuracy % | 5700 dataset | B · code | 5700 compatible with loader · Original answer in code [code 1](https://github.com/SapienzaNLP/mcqa-eval/blob/408f5c1c562fc40b6db54348fc8e95ac6c1e8102/src/data/data_loader.py#L46-L51) [code 2](https://github.com/SapienzaNLP/mcqa-eval/blob/408f5c1c562fc40b6db54348fc8e95ac6c1e8102/src/data/data_loader.py#L117-L164) [code 3](https://github.com/SapienzaNLP/mcqa-eval/blob/408f5c1c562fc40b6db54348fc8e95ac6c1e8102/README.md#L40-L58) |
| [43. ReadBench](https://www.alphaxiv.org/pdf/2505.19091?page=3) | 3 | Gemini 1.5 Pro | −0.85 reported image versus text change | NR | B · code | Standard split samples up to 35 per subject. All 5,700 pool keys match the published answers. Figure 3 sample unverified. |
| [45. CoMAT](https://doi.org/10.18653/v1/2025.emnlp-main.1024) | 6 | Qwen2-7B + CoMAT | 79.80 accuracy % | NR | C · conflict | math. Paper links the unsuffixed dataset. Current driver loads 2.0, filters to ok and reads answer. Exact historical path unresolved. [code 1](https://github.com/joshuaongg21/CoMAT/blob/96fcf1c6714f4206099c76cb3dd440cbc529af81/main.py#L136-L145) [code 2](https://github.com/joshuaongg21/CoMAT/blob/96fcf1c6714f4206099c76cb3dd440cbc529af81/data_preprocess/mmlu_redux.py#L12-L37) |
| [46. QuaSAR](https://doi.org/10.18653/v1/2025.acl-long.843) | 5 | GPT-4o + QuaSAR | 90.2 accuracy % | 1000 stated | C · partial | math. Table 6 gives a test set of 1k. Separate judge analysis cannot identify the Redux field. |
| [47. Non-Determinism](https://www.alphaxiv.org/pdf/2509.09705?page=5) | 5 | Llama-3-8B at temperature 0.3 | 0.590 accuracy fraction | NR | C · partial | unspecified. Use the accessible preprint once. Probable related AAAI record at rank 44. |
| [50. QALIGN](https://www.alphaxiv.org/pdf/2504.03790?page=8) | 8 | TÜLU3-8B-SFT QALIGN | 62.2 accuracy % | 3000 code | B · code | 3000 configured · Original answer in code [code 1](https://github.com/goncalorafaria/qalign/blob/29bf2fa8278ed31d01c2a5e90ee6ccae857c3dc8/qalign/utils/data.py#L646-L689) [code 2](https://github.com/goncalorafaria/qalign/blob/29bf2fa8278ed31d01c2a5e90ee6ccae857c3dc8/qalign/utils/data.py#L521-L552) [code 3](https://github.com/goncalorafaria/qalign/blob/29bf2fa8278ed31d01c2a5e90ee6ccae857c3dc8/qalign/utils/data.py#L720-L725) [code 4](https://github.com/goncalorafaria/qalign/blob/29bf2fa8278ed31d01c2a5e90ee6ccae857c3dc8/scripts/create_all_general_experiments.sh#L4-L31) [code 5](https://github.com/goncalorafaria/qalign/blob/29bf2fa8278ed31d01c2a5e90ee6ccae857c3dc8/qalign/utils/data.py#L796-L833) |
| [52. Accuracy Is Not Enough](https://doi.org/10.24002/prosidingkonstelasi.v3i2.16148) | 6 | Qwen3-4B-Instruct-2507 deterministic | 56.52 accuracy % | 92 stated | B · text | OK-only subset · No disputed key in scored subset |
| [53. ProFIL](https://www.alphaxiv.org/pdf/2605.11467?page=5) | 5 | ProFIL DeepSeek-R1-Distill-Qwen-7B | 0.624 accuracy fraction | 500 stated | C · partial | held-out. Sampled peak is for LiveCodeBench. |

## How the sample was assembled

The [selection rule](PROTOCOL.md) was recorded internally before inspecting the hits on 28 December 2026. This is a search-ranked convenience sample, including preprints. [screen.csv](screen.csv) preserves the order, identifiers and disposition of all 121 candidates. Sources were appended in this order after deduplication by identifier or title.

| List ID | Source and query | Entries returned | New ranks |
|---|---|---:|---|
| 1 | alphaXiv keyword “MMLU-Redux” | 25 | 1–25 |
| 2 | alphaXiv keyword “MMLU Redux” | Response decoding failed | None |
| 3 | alphaXiv keyword “MMLU-Redux 2.0” | 25 | 26–34 |
| 5 | Literature search for “MMLU-Redux” “MMLU-Redux 2.0” evaluation accuracy scores | 12 passages | 35–43 |
| 4 | OpenAlex “MMLU-Redux” | 100 | 44–121 |

The 24th eligible observation occurred at rank 53. We excluded 27 records and could not verify accessible full papers for two more. The remaining 68 ranks are outside the analysis, including any prefetched documents. We used targeted inspection of results, methods and appendices, with a separate screening pass on ranks 1–45. We checked that each numeric anchor appeared on the recorded PDF page, visually for ReadBench. One author marked 22 retained entries as checked and flagged ReadBench for follow-up. The [ReadBench pool check](../../release/SURVEY.md#readbench-input-pool-and-grading-rule) moved that entry from partial to code-supported. The author confirmed this revision, completing the 23-entry checklist without independent double coding. Repeating the online search may change its ranking.

The frozen screen includes an [English control for dialect translations](https://aclanthology.org/2026.lrec-1.251.pdf#page=6) at rank 48. With updated code evidence, 17 of those 24 remain unresolved. On 31 December we excluded this control after screening, leaving 16 of 23 unresolved under the updated coding. Excluding two further borderline observations (rank 8, a result labelled MMLU, and rank 43, an image-versus-text contrast) leaves 15 of 21 unresolved. Removing the error-rate observation as well leaves 15 of 20 unresolved and removes the replay. These are restrictions of the same sample, without replacement.

## Interpreting the evidence

- Eight papers stated an item count, one allowed arithmetic reconstruction, one described a dataset size, and one supplied a count in code. Twelve remained unresolved. Eight manuscripts explicitly named Redux 2.0. A count alone cannot identify either the selected rows or the credited answers.
- Three results have usable text-level rules including the replay. Four more depend on task-specific code and instructions. If code evidence is set aside, 20 of 23 lack a text-level determination in this coding. In the accounting study the only scored questions were unflagged. That case does not test the handling of competing keys.
- We inspected selected linked code for eight observations. The implementation links in the spreadsheet freeze revisions inspected during this audit. They do not identify the authors’ historical checkout. Two routes remain unresolved because of discrepancies between a written protocol and an available script. All other C rows have partial evidence only. We did not exhaustively search for missing outputs or execute third-party software. Only rank 16 was replayed.
- The count, scope and extraction fields distinguish evaluation from training, benchmark release from grader version, and subject weighting from averaging across repeated runs. A stated prompt does not identify a parser. Only a successful reconstruction receives A. Scores were never compared across papers.

## Reproduction

Python 3.10 or later with its standard library suffices. From this directory, run `python verify.py` for the offline survey and arithmetic checks. The input-file hashes in [inputs.json](inputs.json) refer to the public release at commit `51e24eca9c241f6c31b1e4c63c14c3753e48949f`. The study includes no paper texts, benchmark text or model outputs.

Run `python replay.py /path/to/private-cache --download` to fetch the 17 pinned data files and recompute [table38.csv](table38.csv). Omit the flag to reuse the cache. The file naming convention is `raw16_` followed by the original basename. We follow the [released parser and retry handling](https://github.com/liyu2195/taught-alike-graded-alike/blob/51e24eca9c241f6c31b1e4c63c14c3753e48949f/work/fix/mmlu_consensus.py#L11-L27). The last standalone uppercase A–D is read. A valid retry overwrites the first response, and 24 unparsed answers count as errors. Each key condition uses the same final predictions. The replay checks all 24 displayed error rates, not the other columns of the original table.

For the additional crosswalk, append `--alignment ../../release/study/redux_alignment.csv` inside the project, or point to the equivalent ledger from the reproducibility materials. That ledger is separate from this lightweight kit. This step checks the two membership predicates on the common snapshot and matches the twelve-model archive to the grading masks. It does not rerun the original graders.

The spreadsheet contains source links and PDF hashes. Screening hashes are for local extracts or retrieval records and need not match a new extraction. The paper now reports this audit in Section 5.5 and Appendix B.14. The published copy of the data and checks is in `release/` (see `release/SURVEY.md`). `make_tables.py` writes the two appendix tables from it. [The first draft of the paragraph](paragraph.md) is kept for reference.
