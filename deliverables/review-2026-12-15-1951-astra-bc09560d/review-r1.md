OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.39

## Paper summary

The paper investigates how published benchmark corrections affect which questions evaluation tasks count and which answers their graders accept. On MMLU-Redux 2.0, three English evaluation tasks implement three different policies for the same 100 proposed replacements, including two tasks that load byte-identical data. Rescoring fixed predictions from 69 models, with a further 100-model sensitivity panel, separates the effects of item selection and answer acceptance. The authors also reconstruct public scores on Redux, GSM8K and MMLU-Pro and examine the contents of benchmark derivatives across seven families.

## Strengths

- S1 The paper identifies a genuine reproducibility problem that dataset provenance alone cannot resolve. The combination of identical source files, divergent grading behavior and an upstream exclusion filter is particularly compelling. The example of the five zero-valued replacements (§3.2, p. 3) demonstrates concretely why inspecting an adapter in isolation can produce an incorrect audit.
- S2 The central experiment is carefully designed. Exhaustive native choice probes, verification against logged targets, explicit treatment of rewritten options, an unchanged-item control and gain–loss accounting provide unusually direct evidence for the two research questions (§§3–5, pp. 2–6). The main estimates do not depend on accepting the proposed corrections as ground truth.
- S3 The sensitivity analyses are substantial and informative. The authors examine input mismatches, subject concentration, model-family weighting, likelihood ties, grader versions and a separately screened extension panel. They appropriately acknowledge that the ranking changes are relatively rare and sensitive to scoring conventions (§5.3, p. 6, Appendix B.1–B.4, pp. 18–22).
- S4 The public-score reconstructions materially strengthen the practical case. In particular, the two EvalScope runs establish that the replacement policy actually contributed to reported results, while GSM8K demonstrates how extraction can change the interpretation of a correction. The MMLU-Pro comparison usefully isolates a different source of disagreement through revision control (§§5.4–6.3, pp. 6–8).
- S5 The reporting recommendations are actionable, and the proposed offline verification and public-input reconstruction procedures distinguish several levels of reproducibility. The explicit disclosure of unavailable evidence, retrospective analyses and unsuccessful validation efforts is commendable (§7, p. 8, Ethics Statement, pp. 9–10, Appendix E, pp. 44–46).

## Weaknesses

- W1 [MAJOR] (§§5.4–6.3, pp. 6–8, Appendix B.1–B.2, pp. 18–20, Appendix B.7, pp. 31–32) The strongest claim to novelty is that ostensibly comparable evaluations can implement systematically different interpretations of the same published correction. The evidence for this particular phenomenon is concentrated in English MMLU-Redux. Both public EvalScope runs come from one comparison with the same 342-item sample. The complete HELM archive supplies a valuable counterfactual replay. GSM8K applies a correction retrospectively, and the MMLU-Pro graders agree within revision. These establish several important mechanisms, but leave open how often a practitioner would encounter consequential, unreported policy discrepancies in independently produced evaluations. I do not require a population prevalence estimate. A second independently documented instance of competing grading interpretations, or a systematic assessment of which real evaluation reports permit reconstruction of these choices, would substantially strengthen the case for main-conference significance.
- W2 [MINOR] (§6.1, pp. 6–7, Appendix A, pp. 13–15, Table 15, pp. 38–40) The census is carefully qualified, but its principal unit has limited operational meaning. The 47 Other entries combine annotation-bearing families, training derivatives shipping test data, subsets, translations and stricter successors. The authors narrow the opportunity set to 12 copies with later files, of which only five concern error corrections, all in GSM8K. One of those five omits 119 of 120 inspected records. Furthermore, a successor consisting solely of prescribed exclusions cannot exhibit a matching edit on a retained item by construction. Consequently, the observation that none of the 12 contains such an edit has less evidential force than its placement suggests. Reporting the number of retained, linkable, eligible edits by update type would make this analysis considerably more useful.
- W3 [MINOR] (§5.2, pp. 4–5, §5.3, p. 6, Appendix B.3–B.4, pp. 20–21) The magnitude of the target effect depends appreciably on exceptional cases. Omitting virology reduces the mean by 46%, and four prose annotations trigger unconditional acceptance, contributing 149 additional credits. The authors provide the relevant sensitivities separately, which is good. I would have liked a joint sensitivity excluding virology and disabling the prose fallback, with single-key and multiple-target effects reported separately for both panels. This would clarify how much of the headline effect reflects broadly distributed disagreement over replacement keys.
- W4 [MINOR] (§6.1, p. 7, Limitations, p. 9, Appendix B.5, pp. 24–28, Appendix C, pp. 32–33) The lineage evidence is substantially weaker for undocumented translations. The frozen matcher exceeds the stated false-link budget, and the automated patch reference shares matching evidence with the evaluated systems. This matters even for the descriptive census because the Arabic match is the only reported matching proposal among Other entries beyond the three keys inherited through MMLU-ProX. Appendix A appropriately explains what survives its exclusion. The main table would be more informative if it separated documented inheritance from unverified content-based matches directly.
- W5 [MINOR] (§7, p. 8, Appendix B.5, pp. 23–28, Appendix E, pp. 44–45) The resource contribution is promising, but the boundaries of the practical workflow need greater emphasis. The released linter defaults to a different threshold from the frozen evaluation, and its candidate output includes writable REVIEW edits. The paper itself supplies an example of an additional wrong deletion at the default threshold. Meanwhile, the offline census verifier cannot reconstruct private alignments. A practitioner needs a clearer distinction between independently reproducible grading checks, candidate generation requiring inspection, and historical census evidence that can only be aggregated from supplied records.

## Questions for the authors

1. Among the 45 inspected task entries, how many expose enough information in their ordinary evaluation reports to recover the retained items and accepted answers? Did you identify any additional independently published evaluations that use the divergent Redux policies without disclosing that distinction?
2. For the five post-update GSM8K error-correction copies, how many of the ten revised numeric targets are actually present, reliably linked and eligible for comparison in each copy? How many are associated with an evaluation task or public scoring record?
3. How large are the two panels’ mean target changes and strict reversals after jointly excluding virology and restoring the original keys on the four prose-fallback items? How much of the remaining effect comes from single-key replacements?
4. Can the supplied archive support independent reconstruction of the individual links underlying the non-inherited Arabic and Russian key discrepancies, including the option permutations and competing candidate matches?

## What would raise your score

- Establish a second independently observed case of divergent grading interpretations, or systematically quantify the recoverability of grading policies from the inspected evaluation configurations and public reports.
- Reorganize the census around concrete opportunities to apply each kind of correction, with retained and linkable edit denominators, evidence of evaluation use where available, and separate treatment of inherited and uncertain matches.
- Provide a concise, independently executable maintenance workflow with an explicit conservative configuration, auditable abstentions and a clear distinction between verified grading behavior and proposed semantic repairs.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---:|---|---|
| C1 | 33 | “one formula-positive among 115 entries” | The term “formula-positive” is used without an explicit definition. Appendix A describes an earlier weighted omission rule, but the manuscript does not identify this term with that rule or specify its decision threshold here. |
| C2 | 33 | “Under the subset-aware rule” | The manuscript reports 114 non-carriers and one indeterminate case under this rule without defining the rule or its classification criteria. |
