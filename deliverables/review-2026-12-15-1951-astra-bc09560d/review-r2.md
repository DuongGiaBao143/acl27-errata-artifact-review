OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.43

## Paper summary

The paper traces published benchmark corrections through dataset loading, item selection and answer acceptance, demonstrating that two evaluation tasks loading identical MMLU-Redux files credit different answers on all 100 proposed single-key replacements. Fixed-prediction comparisons across 69 archived models separate the effects of filtering questions and changing accepted answers, with an additional 100-model panel supporting the direction of both mean effects. The authors reconstruct public evaluation scores on Redux, GSM8K and MMLU-Pro and investigate how extraction rules and dataset revisions affect grading. Supplementary analyses cover correction propagation across copies, multilingual matching and conditional interventions using LLM adjudication.

## Strengths

- S1 The distinction between item inclusion and answer acceptance is compelling and operationally useful. The native loader experiment uncovering the integer-zero versus string-zero discrepancy (§3.2, page 3) demonstrates why inspecting adapter code alone can give an incorrect account of grading behavior.
- S2 The central measurement design is sound. The authors define both contrasts explicitly, separate rewritten options, retain a negative control on 5,330 questions and reconcile gains and losses exactly. The 5,680 changed decisions and net gain of 3,004 follow directly from Table 4 (page 5). These finite-panel results do not require pretending that 391,851 model–item observations are independent.
- S3 The sensitivity analyses are unusually informative. Subject omissions, family weighting, alternative tie handling, input mismatches and the independent selection of an additional model panel address several plausible explanations for the observed changes (§5.3, page 6, Appendix B.3–B.4, pages 20–21). Reporting the substantial influence of virology and the instability of individual rank reversals improves credibility.
- S4 The public score reconstructions materially strengthen the contribution. The two EvalScope reports provide evidence that replacement keys actually affected reported grades. The GSM8K example demonstrates how extraction rules interact with the effects of correction. The MMLU-Pro reconstruction even accounts for differences in missing-answer scoring (Appendix B.7, pages 31–32).
- S5 The paper exercises appropriate restraint around correction validity and adoption. The revised census separates matches, documented filtering, inherited absence and unresolved links. The authors disclose the historical weighted omission rule, post-hoc margin, shared evidence in automated validation and exclusion of unverifiable rating forms. The main scoring results remain independent of the adjudicator votes.

## Weaknesses

- W1 [MAJOR] (§§4.1, 5.3–5.4, pages 3, 6, Appendix B.1–B.3, pages 18–21) The principal limitation is the breadth of empirical support for the magnitude of the effects in actual evaluations. Both large panels reuse the same historical five-shot prediction setting and the same correction inventory. The two public EvalScope reports share one configuration and a deterministic six-per-subject sample, with both models answering all five replacement items according to the proposed keys. The 1.46-point effect therefore reaches the largest possible positive effect of those five replacements on that sample. The full HELM reconstruction is valuable, but the alternative grading policies are retrospective. The paper acknowledges these restrictions. They nevertheless limit how strongly I would champion its broader practical significance.
- W2 [MINOR] (§5.2, pages 4–5, Appendix A, page 16, Appendix B.4, page 21) The headline observation that all 69 models gain under the alternative targets combines two mechanisms with different interpretations. Expanding acceptance sets mechanically benefits even an uninformed predictor. The reported distribution of accepted choices implies 43 additional accepted letters across 30 items, corresponding to an expected gain of 10.75 answers, or 0.189 percentage points, for a uniform random responder. The observed contribution is 0.1585 points. The replacement-only range of −6 to +52 answers already establishes that unanimity disappears for that intervention. Reporting the replacement-only sign distribution alongside the combined result would clarify which conclusion depends on broader acceptance.
- W3 [MINOR] (§6.1, pages 6–7, Appendix A, pages 14–17, Appendix C, page 33) The census is useful as a snapshot, but its positive evidence outside explicitly correction-derived copies is exceptionally fragile. One of the two matching entries inherits all three matching IDs from its parent. The other depends on an automated Arabic alignment with an option swap, alongside 23 unresolved links. The frozen matcher exceeds its stated false-link budget in the deletion experiments. The distinction between direct observations and uncertain matches is explained in the appendix, but Table 7 gives these entries equal visual and numerical status. The masked alignments also prevent independent reconstruction of this part of the study.
- W4 [MINOR] (Appendix B.5, pages 24–28, Appendix E, page 44) The multilingual patch evaluation has limited independent validation. The reference shares identifiers and positional assumptions with the direct baseline, and some checks reuse the matcher’s vectors. The earlier readings were AI readings. The Italian example demonstrates that agreement can survive a change in meaning, while the Yoruba examples demonstrate reference errors. Furthermore, the CLI default of 0.62 produces a harmful Hindi edit avoided by the frozen 0.65 setting. The extensive baseline comparisons are useful for structural matching, but I would place little weight on them as evidence of safe multilingual patching in deployment.
- W5 [MINOR] (Appendix B.4, pages 21–22, Appendix B.5, page 27, Appendix D, pages 33–34) The supplementary inferential analyses have less clearly specified targets than the main study. The post-hoc Clean margin cannot support a confirmatory equivalence interpretation, and the 68-proposal binomial interval relies on an exchangeability assumption that is questionable given the concentration of 22 supported corrections in one subject. The matcher comparisons bootstrap source items with copies and thresholds fixed, and several operating points and variants are examined. Their intervals therefore provide limited evidence about generalization to new languages or correction inventories. The authors appropriately qualify much of this, although the ranking placebo still needs a more explicit account of its simulation and interval construction.

## Questions for the authors

1. Across both archived panels, how many models gain, lose or tie when only the 100 single-key replacements are applied? How do these counts change after omitting virology and excluding the prose fallback cases?
2. Can you establish whether the public six-per-subject EvalScope sample is unusually favorable to replacement keys by applying the same sampling rule and alternative subject-stratified samples to the complete archived prediction panels?
3. Can the Arabic matching edit and the Russian divergent edit be independently verified at the question and option level? How would Table 7 change if all embedding-only outcomes were classified as unresolved?
4. How exactly does the Clean ranking placebo select replacement labels and deletion masks, preserve subject composition and difficulty, and calculate the reported excess and its interval?

## What would raise your score

- Additional public grading evidence from an independently configured evaluation covering substantially more replacement items, or a convincing quantitative assessment of how selective the existing public sample is.
- A compact main-text breakdown of replacement-only effects, acceptance-set expansion and their model-level sign distributions, including an uninformed-response reference.
- Independent verification of the small number of consequential multilingual census matches and a reproducible distinction between structurally matched edits and semantically validated repairs.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 22 | “The estimated excess is 3.9 pairs” | The immediately preceding comparison gives 14 observed reversals and 10.2 placebo reversals, a displayed difference of 3.8. A separately estimated excess could differ, but its estimator is unspecified. |
| C2 | 33 | “Under the subset-aware rule these are 114 non-carriers and one indeterminate case” | The subset-aware decision rule is never defined operationally. Appendix A describes the historical weighted rule and the current disaggregated outcomes, neither of which specifies this three-way classification. |
