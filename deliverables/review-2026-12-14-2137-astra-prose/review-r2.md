OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.43

## Paper summary

The paper traces proposed benchmark corrections through dataset copies, task configurations and scoring functions. For MMLU-Redux, three evaluation tasks respectively retain the original keys, apply proposed replacements or exclude the affected questions. The authors quantify the consequences of these policies using fixed predictions from 69 archived models and a separate panel of 100 models, distinguishing changes in the evaluated population from changes in answer acceptance. They extend the investigation to MMLU-Pro revisions, a seven-family census and a tool for identifying and transferring proposed corrections. The central recommendation is to report resolved data revisions, item filters and accepted-answer policies alongside evaluation results.

## Strengths

- S1 The distinction between a corrected annotation, a retained item and an accepted response is consequential for NLP evaluation. The paper provides a particularly convincing demonstration through the native scoring probes in §§3–5. The discovery that the runtime loader converts integer zero to a nonempty string illustrates why inspecting adapter code alone can produce an incorrect audit.
- S2 The main estimands are clearly defined and appropriate. The authors hold predictions fixed, separate selection from answer acceptance, exclude rewritten options from the primary target comparison and decompose changes into gains and losses. The 5,680 changed decisions underlying a net gain of 3,004 are more informative than the aggregate accuracy difference alone.
- S3 The sensitivity analyses are unusually thorough. Subject omissions, model-family weighting, alternative tie conventions, input mismatches, bounds for rewritten options and the additional archive panel address distinct threats. The authors appropriately treat the model panels as finite descriptive populations and avoid treating hundreds of thousands of correlated model–item observations as independent evidence.
- S4 The paper draws an important distinction between agreement with a proposed correction and evidence that the correction is correct. Appendix D explicitly examines hard controls, possible memorisation and dependence between adjudicators and leaderboard models. Crucially, the central grading results do not depend on these judgments.
- S5 The MMLU-Pro experiment provides complementary evidence through a controlled revision intervention and archived records containing identical choices with different keys. The proposed reporting entry and scoring digest are practical contributions that evaluation maintainers could adopt.
- S6 The reproducibility plan in Appendix E is detailed and candid about withheld materials, retrospective recovery of provenance and the distinction between recomputing summaries and rebuilding their inputs.

## Weaknesses

- W1 [MAJOR] (§§6.1–6.2, page 7; Appendix A, pages 14–17 and 42) The carrying statistic credits removal of proposed key changes using evidence estimated on a broader population. For Global-MMLU-Lite, the adjusted significance result comes from 373 flags, while the primary classification concerns 100 proposed key changes. The paper observes zero survivors among these 100, compared with 198 survivors among 5,330 unflagged items. A direct one-sided hypergeometric comparison gives approximately 0.023 before multiplicity adjustment, substantially weaker evidence than the reported adjusted result below 0.001 for all flags. Transferring the broader removal weight to the narrower population requires an additional assumption about the selection mechanism. The common Holm sensitivity changes the testing procedure but leaves this transfer assumption in place. The post-hoc five-survivor rule appropriately flags the problem, although it does not resolve it. This matters because the only positive among 47 post-release Other entries depends entirely on that assignment. The main grading results remain intact.
- W2 [MINOR] (§6.1, pages 6–7; Appendix A, pages 15–17 and 42) Even statistically significant excess removal can arise from systematic selection unrelated to correction status. MMLU-STEM illustrates this directly. The unstratified association passes adjustment, yet subject stratification is uninformative because entire subjects were selected. The paper acknowledges this limitation, but the primary rule still assigns partial credit. The census would be easier to interpret if direct changes, independently documented filters and unexplained excess omissions were reported as separate quantities throughout.
- W3 [MINOR] (§§4–5, pages 3–6; Limitations, page 9; Appendix B.2, pages 31–32) The strongest findings establish possible scoring discrepancies under real configurations. Their prevalence in published evaluations remains unknown. The additional 100 models broaden prediction coverage while retaining the same historical evaluation setup. The MMLU-Pro evidence improves external validity, although only one qualifying archive uses the later keys, and the comparisons repeatedly reuse its responses. I would value evidence connecting one exact Redux configuration to an independently archived evaluation. This limits the practical significance I assign to the results.
- W4 [MINOR] (Appendix B.2, pages 24–28; Appendix C, pages 32–33) The patch evaluation has limited independent ground truth. The held-out automated reference shares identifiers or positional assumptions with the direct baseline, and the earlier multilingual reference reuses matcher vectors. The three disputed Yoruba verdicts demonstrate that reference errors can be comparable in number to the observed failures. The reported 99.40–99.86% range varies unresolved cases only, leaving systematic reference errors outside the range. The agreement gate was also designed after observing failures. These limitations are disclosed, and I regard the tool as useful for triage, with less evidence for unattended patching.
- W5 [MINOR] (Appendix B.2, pages 22–24 and 42–43) The hypothetical CLEAN analyses receive less complete statistical treatment than the main experiment. The paper clearly specifies the changing deletion masks and discloses the retrospective equivalence margin. However, the ranking placebo description gives insufficient detail about how the random interventions recreate the respective relabeling and deletion operations, or how the interval for excess reversals is constructed. This makes the comparison of 14 observed reversals with 10.2 placebo reversals difficult to evaluate independently. The authors appropriately refrain from claiming equivalence.
- W6 [MINOR] (§6.1, page 6; Limitations, page 9; Appendix A, pages 19–20 and 36; Appendix E, page 47) The 129-entry census is conditioned on successful linkage as well as the stated eligibility criteria. Table 12 identifies ten otherwise eligible translations requiring more elaborate matching and four translations without usable anchors. Their exclusion can be informative because transformations that impede linkage may also affect correction transfer. The main text should distinguish the candidate population from the successfully audited population more explicitly.

## Questions for the authors

1. What classifications and adjusted significance values result when the MMLU removal test, its calibration weight and the primary carrying denominator all use the same 100 proposed key changes, retaining the relevant multiplicity adjustment?
2. Can you identify an independently archived Redux evaluation whose resolved input data and scoring targets reproduce one of the three audited task configurations? Even one verified example would strengthen the connection to reported practice.
3. For the CLEAN ranking placebo, how are replacement letters, deleted items and their overlap or disjointness generated, and what resampling distribution produces the interval for excess reversals?

## What would raise your score

- Report the matched-population removal analysis and separate verified direct changes from statistically inferred omissions in the main census results.
- Establish an independently documented example linking the audited Redux scoring policies to an actual evaluation result.
- Provide an independent, blinded assessment of a stratified sample of translated patch decisions, including disagreements, abstentions and apparent successes. Quantify uncertainty at the source-item level.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 30 | “The cross-family census and everything else ran on CPU.” | Appendix B.2, page 26, explicitly reports computing new English vectors on an RTX 3050 Laptop GPU. The blanket compute statement needs a narrower scope. |
| C2 | 33 | “At matched false-link rates, adding numeric anchors lowered recall in every tested configuration.” | Table 28 on page 44 reports recall under a common 5% upper bound. It does not establish that the achieved false-link rates were matched across variants. |
| C3 | 19 | “Table 14 counts the flagged items in each copy” | Table 14 on page 38 aggregates by copy kind. Table 13 supplies the individual-copy breakdown. |
