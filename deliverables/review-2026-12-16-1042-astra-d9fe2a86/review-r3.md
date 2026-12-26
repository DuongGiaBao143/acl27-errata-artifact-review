OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.38

## Paper summary

The paper investigates how published benchmark corrections affect the items included in an evaluation and the answers that receive credit. It establishes that three MMLU-Redux evaluation configurations implement substantially different policies, including two that load byte-identical data. Replaying predictions from 69 models and a separate panel of 100 models isolates the effects of filtering and changing accepted answers. Additional experiments reconstruct public scores, examine revision-dependent grading in MMLU-Pro, and investigate correction propagation across benchmark copies. The authors also provide a maintenance tool whose multilingual matching and patching capabilities receive a separate evaluation.

## Strengths

- S1 The distinction between stored annotations, retained items and actual grading decisions is important and operationally actionable. The paper establishes this distinction particularly convincingly through its exhaustive choice probes and controlled edits to source fields (§3.2, pages 2–3 and Appendix B.1, page 18). The integer-zero versus string-zero example demonstrates a genuine failure mode of audits that bypass native loaders.

- S2 The fixed-prediction comparisons are carefully constructed. Excluding rewritten choices, checking ordered inputs, decomposing gains and losses, and independently examining aggregation conventions address several common confounds in benchmark comparisons (§§4–5, pages 3–6 and Appendix B.1, page 18). Reporting 5,680 changed decisions alongside 3,004 net additional credits is substantially more informative than reporting aggregate accuracy alone.

- S3 The paper makes a serious effort to establish operational relevance. Reconstructing all 684 grades from two public EvalScope runs and recovering the MMLU-Pro leaderboard scores, including the handling of missing predictions, provide unusually concrete evidence that these distinctions matter in published evaluations (§5.5, page 6 and Appendix B.8, page 23). The controlled cache experiment is especially useful for practitioners who assume that specifying a repository determines the evaluated data.

- S4 The sensitivity analysis is extensive and appropriately descriptive. The separate model panel, family weighting, subject omissions, alternative tie handling and examination of fallback grading make the central result considerably more credible. The substantial concentration in virology is disclosed clearly (Appendices B.4–B.5, pages 19–20).

- S5 The multilingual audit reports difficult negative results, including false links, incorrect option mapping, a wrong-question deletion and a semantic discrepancy that survives structural checks (Appendix B.6, page 21 and Appendix C, page 24). The authors appropriately distinguish agreement with proposed corrections from evidence that those corrections are valid.

- S6 The separation of offline verification, public reconstruction and withheld material is valuable. The proposed reporting entry on page 8 could be adopted by evaluation frameworks with relatively little conceptual overhead. Excluding unverifiable historical rating forms from the evidence is also the appropriate decision.

## Weaknesses

- W1 [MAJOR] (Appendix B.6, page 21 and Appendix D, pages 32–33) The translated-copy evaluation does not establish the precision or operational coverage of candidate patches. Across seven distinct copies there are 2,611 correction requests. The direct join and frozen linter respectively produce 2,596 and 2,335 edits agreeing with the automated reference. The paper does not account separately for the remaining 15 and 276 requests as abstentions, unwritable edits, incorrect rows, incorrect options or reference errors. Consequently, a practitioner cannot determine whether the linter sacrifices coverage to improve safety or simply makes more mistakes. The reference also shares identifiers and positional assumptions with the direct join, and the Yoruba examples demonstrate that the reference itself can fail. The seven-copy evaluation is a useful generalization check, but it is insufficient evidence for reliable multilingual patching.

- W2 [MAJOR] (Appendix B.6, page 21 and Appendix C, page 24) The tool's operational behavior deserves stronger safeguards and evaluation. The candidate output includes writable REVIEW edits, and the default threshold of 0.62 admits a demonstrated wrong-question deletion that the evaluated threshold of 0.65 rejects. Even the frozen threshold exceeds the authors' false-link budget. AUTO can rely on documented identity despite the demonstrated possibility of semantic drift. Although the reporting-only default and explicit warnings mitigate these concerns, the paper provides no action-specific error rates for the actual candidate-writing workflow. Deletions in particular warrant separate treatment because they can silently change evaluation denominators.

- W3 [MINOR] (Appendix C, page 24 and Table 17, page 31) The retrieval comparison establishes useful operating points but provides limited evidence for choosing the cascade over simpler alternatives. Its mean F1 advantage over Harrier is 0.5 points, and MEXMA performs better on the French ProX transfer while producing substantially fewer false links. The methods use different matching constraints and scoring information. I would like to see comparisons at a common false-link budget, an ablation of one-to-one assignment and option alignment, and language-level results. The present evaluation also leaves the additional computational cost of the cascade unclear.

- W4 [MINOR] (§6.1, pages 6–7, Appendix A, pages 13–16 and Appendix D, pages 32–33) The census is less independently reproducible than the grading study. The release allows readers to recompute summaries, but private alignments prevent independent reconstruction of some underlying classifications. This matters particularly for undocumented translations, where the matcher exceeds the stated error budget, and for distinguishing unresolved links from genuine absences. The exclusion analysis for the Arabic match is helpful. A corresponding sensitivity analysis covering all outcomes dependent on inferred links would better establish the robustness of the census.

- W5 [MINOR] (§§5.4–5.5, page 6 and Appendix B.3, page 19) The evidence for naturally occurring, full-scale differences between harnesses remains limited. The public EvalScope runs cover the same 342-item prefix, while the full three-task comparison uses constrained next-token selection and a shared backend. The paper explains these restrictions honestly. Nevertheless, the practical frequency and magnitude of grading differences under ordinary free-form generation and extraction remain open. This limits how far I would generalize the numerical findings beyond the controlled replay.

- W6 [MINOR] (§6, pages 6–7 and Appendices B–C, pages 21–24) The paper contains several research contributions of uneven maturity. The native grading study is compelling, whereas the multilingual patching study remains exploratory. The main text gives relatively little space to the latter's concrete failure modes, despite presenting the tool as a resource for auditing new copies. A short main-text statement of the measured false-link rate and the candidate-writing limitations would help readers understand the appropriate scope of use.

## Questions for the authors

1. Can you provide a complete accounting of all 2,611 translated-copy requests for both methods, separating correct edits, wrong-question edits, wrong-option edits, abstentions, unsupported actions and unresolved reference cases, with separate results for relabels and deletions?

2. What precision and coverage do AUTO and writable REVIEW edits achieve separately under the released default settings and the frozen evaluation settings? Can the release generate an AUTO-only candidate file?

3. At a common maximum false-link rate of 5%, what recall do the cascade, BGE-M3, MEXMA and Harrier achieve on each evaluation language? Does the cascade retain a meaningful advantage?

4. How do the census conclusions change after excluding every entry dependent on undocumented cross-lingual retrieval? Can readers independently reproduce the remaining classifications from public inputs?

5. Is there an independently recoverable, full-coverage Redux evaluation using ordinary generation and native extraction that could establish the magnitude of the grading effect outside the constrained-choice experiment and the two short public runs?

## What would raise your score

- Provide a complete, independently checked evaluation of translated patch actions, including abstention and wrong-question rates, with a small blinded bilingual audit of difficult cases. This would substantially improve my confidence in the resource contribution.

- Align the released tool's defaults with the evaluated operating point, separate automatically writable edits from review-required candidates, and report performance under a common false-link budget alongside the computational cost.

- Strengthen the independently reproducible portion of the census and add a full-coverage native-generation replay if suitable public evidence exists. The core grading study already supports acceptance at a weak level. Stronger evidence of safe, reproducible maintenance across languages would make me more willing to champion the paper.

## Checkable issues

none