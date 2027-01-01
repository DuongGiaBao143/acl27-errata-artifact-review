# What published MMLU-Redux scores disclose

This check underlies the last paragraph of Section 5.5 and Appendix B.14, Tables 34 and 35. It asks whether a reader of a published Redux score can tell how flagged questions were treated and which key earned credit. It also regrades one paper's public responses.

## Check the saved codes and counts

From the unpacked kit run the following commands. They need no network access. The first needs only the Python standard library.

```sh
python reproduce/redux_survey.py
python -m pytest -q test_survey.py
```

| Field | What it reports |
| --- | --- |
| `survey.basis` and `survey.main_n` | Table 34 covers 23 papers. One replayed, two settled by the text, four with linked code, 16 open |
| `survey.original_basis` | All 24 under the updated coding, including the English control at rank 48. 17 open |
| `survey.without_borderline` | The main sample without ranks 8 and 43. 15 of 21 stay open |
| `survey.count_basis` | How the item count was found. `NR` means that we did not establish it |
| `twelve_models` | 737 gains and 190 losses among 64,872 decisions, mean changes and reversed pairs |
| `membership` | Two published inclusion rules applied to the same 5,700 rows |

## Regrade the public responses

```sh
python reproduce/redux_survey.py --cache ../redux-responses --download
```

This downloads 17 files from commit `51e24eca9c241f6c31b1e4c63c14c3753e48949f` of the [public repository](https://github.com/liyu2195/taught-alike-graded-alike/tree/51e24eca9c241f6c31b1e4c63c14c3753e48949f/work/story) for *Taught Alike, Graded Alike* ([arXiv 2612.02380](https://arxiv.org/abs/2612.02380)). It checks their SHA-256 hashes, regrades every response and matches the questions to our alignment ledger. It never runs code from that repository. Without `--download` it reuses the cache.

We follow the released parser. The last standalone capital A, B, C or D counts as the answer. For the four Claude models a valid retry replaces the first response. The 24 answers without a letter count as errors under both keys. The paper already reports error rates under the original and corrected keys in its Table 38. We add gains and losses by item, the comparison with exclusion and the match to our records. The 85 replaced keys belong to the 100 single replacements studied elsewhere in this kit, so the replay tests new predictions on the same corrections.

## Selection rule

On 28 December 2026, we fixed eligibility and stopping rules before inspecting any hit.

- Take candidates in the order returned by alphaXiv keyword searches for MMLU-Redux and MMLU-Redux 2.0, a literature search and OpenAlex, dropping repeated identifiers and titles.
- Include the first 24 accessible papers or technical reports with their own numerical English MMLU-Redux evaluation. Exclude the paper that introduced Redux, mentions without a score, copied rankings and translation-only results.
- Code one observation per paper. Take the first clear main result for a system that the authors evaluated.
- Group a paper as replayed, settled by the text or settled with linked code when the evidence identifies both the item set and the credited answers. Otherwise it is open.

The 24th eligible paper stood at rank 53 of 121. The remaining 68 candidates fall outside the sample. AI assistants screened the candidates and extracted the initial evidence. A second pass over the Redux passages in the original 18 unresolved reports recovered the item count at rank 46 and left all classifications unchanged. The count at rank 16 is stated explicitly. The score, page, location and relevant code links for each result are in the ledger below.

## Restriction after screening

On 31 December we narrowed the main analysis to exclude results serving as English controls for dialect translation. This removed only rank 48 ([Table 6, ENG column](https://aclanthology.org/2026.lrec-1.251.pdf#page=6)). We did not draw a replacement. The original screen and ledger retain that row to reproduce the unrestricted result. The main sample determines all item-count, version and code-inspection summaries. Eligibility does not require comparing multiple grading rules.

One author initially marked 22 retained entries as checked and flagged ReadBench (rank 43) for follow-up. The source check below changed rank 43 from open to code-supported. The author confirmed the revised classification, completing the checklist for all 23 retained entries. This review did not include independent recoding.

## ReadBench input pool and grading rule

Rank 43 reports a change between image and text conditions for Gemini 1.5 Pro in Figure 3. The [preparation instructions](https://github.com/AnswerDotAI/readbench/blob/b6546cb05efe5cb08d1c1c9a7aeeb6447732233b/README.md#L57-L77) point to the standard split. The released implementation samples up to 35 questions per subject without filtering flags, and grades against the published answer. The scorer falls back to a random letter from A through J when parsing fails. The instructions name an older sampling script. The pinned implementation puts that logic in `data_prep.py`. The survey ledger links the relevant lines.

The optional check below reads the ZIP directory and 57 metadata files from the [pinned release](https://huggingface.co/datasets/answerdotai/ReadBench/tree/302becea484a2068bbbe85222a3c23076555a8e5) using HTTP ranges. It requires Python and `requests`. With the same ZIP already on disk, use `--archive /path/to/readbench.zip` instead of `--remote` for a standard-library-only check.

```sh
python reproduce/readbench_pool.py --remote
```

Before sampling, all 5,700 IDs match our Redux ledger by subject and test index, including question and ordered-option hashes and published answers. All 100 single-replacement items retain their original keys in this pool. The reported sample size, sampled IDs and model responses for Figure 3 remain unverified. We therefore count this as code evidence. Treating it as open instead would leave 17 of 23 open.

## Files

| File | Contents |
| --- | --- |
| [redux_survey.csv](study/redux_survey.csv) | All 24 screened-in results before the restriction, with page, locator, evidence and links to pinned code |
| [redux_survey_screen.csv](study/redux_survey_screen.csv) | All 121 candidates in search order, with the reason for each decision |
| [redux_survey_replay.csv](study/redux_survey_replay.csv) | Errors, gains and losses for twelve models |
| [redux_survey_sources.json](study/redux_survey_sources.json) | Pinned revision and input hashes for the replay |

In the first file `support` gives the evidence group. `partial` and `conflict` are both open. Under `conflict` the paper and the available script disagree or could not be tied together. PDF hashes identify the versions we read. Record hashes in the screening file refer to private retrieval records and need not match a new download. We distribute no paper text, benchmark text or model responses.

## Limits

The sample depends on search order and includes preprints. An open entry says what we could establish. The authors may have used a clear rule that we missed. These counts cannot estimate how often published scores use either key. They give no evidence that an author graded by mistake. Scores in the table come from different systems, subsets and units and should not be compared.

The membership check applies the published [Draft-KV](https://github.com/Svardfox/Draft-KV/blob/e369f1b2629875642fe5a87feb4d432c6f4971b8/draft_kv/train/downstream_mc_data.py#L90-L107) and [LatentCommBench](https://github.com/timechess/LatentCommBench/blob/e6e39781c9c1b82caa2d998641b87e83e91a67f6/src/latentcommbench/data/prepare.py#L56-L76) rules to our Redux snapshot. It reproduces their reported 5,632 and 5,659 items. It does not verify the item IDs behind either paper's score.
