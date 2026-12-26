OVERALL_MERIT: 3 (3 Weak accept)
REVIEWER_EXPERTISE: 4 (4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 3
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.38

## Paper summary

The paper investigates how published benchmark corrections propagate through dataset copies and evaluation frameworks into individual grading decisions. It identifies three distinct treatments of MMLU-Redux corrections and isolates the effects of item selection and answer acceptance using archived predictions from 69 models, with an additional 100-model panel. Public evaluation archives provide evidence that these distinctions affect actual reported scores, including cases where individual grading decisions change without changing the displayed aggregate. The paper also presents a broader census of benchmark copies, an automated patching tool, and exploratory analyses of correction validity and downstream consequences.

## Strengths

- S1 The distinction between exclusion, retention of the original answer, and acceptance of a replacement is consequential and exceptionally well motivated. The opening example and the formal definition in Section 3 establish a clear measurement problem that conventional dataset-version reporting misses.

- S2 The central fixed-prediction analysis is technically sound. The authors separate two estimands, exclude option rewrites from the common-input comparison, account for gains and losses individually, and explicitly avoid adding incompatible contrasts. The reported arithmetic reconciles across Tables 1, 3 and 4.

- S3 The native grading checks are particularly convincing. Testing all four answer choices, comparing against independently reconstructed acceptance masks, and identifying the integer-zero loader discrepancy demonstrate why inspecting adapter source code alone can produce incorrect conclusions.

- S4 The public-score reconstructions substantially improve the paper. Recovering individual grades, handling missing answers according to the archived scoring conventions, and reproducing subject-level and aggregate results provide valuable evidence beyond hypothetical rescoring. The MMLU-Pro example is especially effective because it demonstrates that aggregate reproducibility can conceal changes in individual credit.

- S5 The sensitivity analyses are unusually thorough for a descriptive evaluation audit. Subject omissions, model-family weighting, alternative tie handling, input mismatches, fallback grading, and a separately screened model panel collectively address several plausible explanations for the observed effects. I also appreciate the decision to describe the fixed panels directly without treating hundreds of thousands of correlated model–item observations as independent samples.

- S6 The paper is appropriately cautious about ground truth. Appendix D explicitly distinguishes LLM agreement from correctness, acknowledges contamination and correlated adjudicator errors, and explains why agreement with leaderboard models is not independent validation. The authors also disclose retrospective analyses and exclude rating forms whose provenance they could not establish.

- S7 The proposed reporting practice is practical and relevant to ACL. The combination of scoring-input digests, item-level acceptance masks, pinned revisions and replay procedures could materially improve evaluation reproducibility without requiring new model inference.

## Weaknesses

- W1 [MAJOR] (Sections 4.2 and 5.2–5.4, pages 3–6, Appendix B.2, page 23) The selection experiment combines changes in within-subject accuracy with changes in the relative contribution of subjects. Redux starts with exactly 100 questions per subject, whereas the filtered set has unequal subject sizes. Under micro-accuracy, subjects with many flagged questions consequently receive less weight. This matters because virology has exceptionally concentrated corrections and its omission substantially reduces both reported effects. The aggregate contrast is correctly defined, but the reader cannot determine how much of the 1.37-point increase comes from selecting different questions within subjects and how much comes from reweighting subjects. A fixed-subject-weight decomposition would substantially improve the interpretation and establish whether the magnitude survives alternative aggregation conventions.

- W2 [MAJOR] (Section 6.2, page 7, Appendix A, pages 14–18, Table 18, page 44) The earlier carrying measure lacks a sufficiently convincing statistical interpretation. It converts excess removal into fractional correction credit using a significance gate, although the tested population can differ from the population receiving that credit. Global-MMLU-Lite illustrates the problem particularly clearly. The adjusted test uses 373 flags, while the principal coverage measure concerns 100 replacement keys. The latter have an unadjusted two-sided Fisher value of 0.0523, yet the former test produces 93.03% removal credit for them. The subsequent conditioned sampling calculation is informative, but the sampling model and the threshold of five expected survivors were introduced after observing this case. Holm adjustment addresses multiplicity under the specified nulls, while leaving selection mechanisms, population mismatch and the interpretation of the credit weight unresolved. The revised descriptive treatment in Table 7 is considerably stronger. I would make it the sole substantive basis for conclusions about correction propagation and give the historical measure less prominence.

- W3 [MINOR] (Sections 5.4 and 6.3, pages 6–7, Appendix B.1, pages 21–23, Appendix B.3, pages 33–34) The real-world validation establishes the existence of practically consequential grading differences, but its coverage remains narrow. The two EvalScope scores share the same deterministic 342-item subset and five replacement keys. The three English lm-eval archives cannot identify a filtering effect, and virtually all their responses contain a replacement character. The HELM archive supplies a useful complete comparison, although the scoring rule is applied retrospectively. These limitations are acknowledged, but the main text could more clearly distinguish the number of independently observed grading configurations from the number of model scores reproduced.

- W4 [MINOR] (Appendix B.3, pages 26–30, Appendix C, pages 34–36, Limitations, page 9) The patch evaluation does not establish independently verified precision at the level suggested by the very high agreement percentages. The automatic reference shares identifiers or positions with a baseline and infers option preservation from subject-level key agreement. The Yoruba disagreements and Italian semantic counterexample demonstrate that these assumptions can fail. Furthermore, the agreement gate was designed after inspecting errors on these copies. The authors disclose these issues responsibly, but the reported 99.40–99.86% range addresses unresolved judgments conditional on the reference’s other verdicts. It provides no bound on systematic reference errors. An independently assessed sample of both accepted and rejected edits would make the operational recommendation considerably stronger.

- W5 [MINOR] (Appendix B.3, pages 24–25 and 31–32, Appendix D, pages 36–37, Tables 19 and 28, pages 44–45) The conditional CLEAN analyses require additional care in interpretation. The 68-key policy selects corrections through model agreement, and CLEAN simultaneously changes labels and removes 280 observations. The paper appropriately describes these as hypothetical interventions. Nevertheless, the presentation of maximum gains, ranking reversals and the number of models whose intervals fall within a retrospectively chosen margin risks encouraging an equivalence interpretation. The subject bootstrap also conditions on the chosen correction set. A compact decomposition of the full-MMLU effects into relabelling and deletion contributions, together with a clearer description of the placebo’s sampling procedure and uncertainty calculation, would make these results easier to assess.

- W6 [MINOR] (Sections 6–7, pages 6–8, Appendices A–E, pages 13–49) The paper contains several substantially different studies. The central grading audit is relatively easy to follow, but the distinction between native grading policies, historical carrying credit, conditional correction policies and linter behavior becomes difficult to maintain across the appendices. For example, the linter's CLEAN mode does not implement the seven additional deletions used in the rescoring analysis. The frozen and default matching thresholds also differ. A single crosswalk of populations, policies, denominators and executable settings would improve accessibility and reduce the risk of incorrect replication.

- W7 [MINOR] (Ethics Statement, pages 9–10, Appendix E, pages 47–49) Reproducibility is strongest for the principal grading experiments and weaker for the broader audit. The private census snapshots, masked identities, unavailable adjudication transcripts and incomplete local-model revision records prevent independent reconstruction of several secondary claims. The privacy and licensing rationale is reasonable, and Table 31 is useful. I would nevertheless distinguish more explicitly between recomputing summaries from author-generated ledgers and independently regenerating those ledgers from source evidence.

## Questions for the authors

1. How large are the filtering and answer-acceptance effects under equal subject weighting? Can you decompose the filtering effect into within-subject selection and changing subject weights, particularly for virology?

2. How would the historical carrying classifications change if removal tests were calibrated on exactly the records receiving removal credit, with the eligible parent population and known sampling strata respected? Is there a substantive justification for transferring excess removal from all flags to the replacement-key subset?

3. Do the three audited native tasks aggregate subject results identically to the micro-accuracy used in the principal comparisons? If their aggregation differs, what score differences arise when each task's native aggregation is replayed on the same fixed predictions?

4. Is any independent bilingual assessment available for a prospectively selected sample of translated patch decisions, including edits accepted by both methods and cases where both methods abstain? What evidence could distinguish shared reference errors from genuine agreement?

## What would raise your score

- Provide the fixed-subject-weight decomposition and native-aggregation comparison, showing how much of the principal score difference survives these choices.
- Center the cross-family analysis on directly observed edits, documented filters, inherited absences and unresolved links. Either justify the historical removal-credit estimator under an explicit selection model or substantially reduce its role.
- Consolidate the policy definitions and reproducibility instructions, and strengthen independent validation of translated patch decisions if the tool is intended as a substantive contribution.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 45–46 | “Ablations (Global-MMLU sw, seed 0)” | Table 29 reports cascade F1 of 92.1 and anchor-free F1 of 95.8. Table 30 reports 92.2 and 95.9 respectively for the apparently identical configuration, seed and frozen operating point. Reconcile the displayed values or identify the differing evaluation conditions. |
| C2 | 44 | “reweighted (max)” | Table 19 reports three reweighted maxima, but Appendix B.3 only describes reweighting to unaudited items as a scenario. The weights and calculation needed to reproduce these specific values are not defined in the manuscript. |
| C3 | 9 | “switching type flips about 3% of all predictions” | The hardware comparison described on page 32 reports 172 changes among 5,703 predictions for one model. The broader wording in Limitations exceeds the scope of the reported hardware check. |
