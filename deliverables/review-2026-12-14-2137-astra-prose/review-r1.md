OVERALL_MERIT: 3 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 4 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.43

## Paper summary

The paper investigates how published benchmark corrections affect the items and answers that evaluation frameworks actually score. It finds that three MMLU-Redux configurations retain the original answers, accept proposed replacements, or exclude the affected questions, respectively. Using archived predictions from two panels of 69 and 100 models, it separates the effects of item selection and answer acceptance, demonstrating that aggregate scores can conceal substantial disagreement about individual predictions. A broader census examines correction coverage across seven benchmark families, while an MMLU-Pro case study establishes that different dataset revisions can produce different grades for identical responses. The authors recommend reporting the resolved dataset revision, retained items and accepted-answer policy alongside benchmark scores.

## Strengths

- S1 The paper identifies a practically important distinction between the presence of correction annotations and their effect on grading. The opening example, the three native configurations and the distinction between replacement and exclusion make this contribution unusually concrete. A researcher reporting an MMLU-Redux score could immediately use the proposed reporting practice (§§1, 3, 7, pp. 1–3, 8).

- S2 The native grading checks are particularly convincing. Exercising all four choices, verifying the upstream filter, checking the logged targets and discovering the integer-zero versus string-zero discrepancy demonstrate why inspecting dataset fields or adapter source alone can produce incorrect conclusions. The agreement across 66,920 controlled verdicts provides strong evidence for the central configuration-specific claims (§§3.2, 5.1, pp. 2–4, Appendix A, p. 18).

- S3 The fixed-prediction design answers a well-defined evaluation question. Separating selection from target changes, excluding rewritten options from the primary target comparison, accounting for both gains and losses, and checking the common unflagged population are sound decisions. The finding that two additional models have identical aggregate scores despite 64 and 74 changed decisions is especially informative (§§4–5, pp. 3–6, Appendix B.1, pp. 20–22).

- S4 The sensitivity analyses meaningfully qualify the results. The paper establishes how much the estimates depend on virology, related model families, tied likelihoods, input mismatches and unparseable annotations. It also acknowledges the fragility of rank reversals. The additional model panel substantially improves confidence in the direction of the average effects within the historical evaluation setup (Appendices B.1–B.2, pp. 20–23).

- S5 The MMLU-Pro investigation strengthens the practical contribution. The combination of actual public prediction records, controlled revision changes, same-revision agreement and cache reuse provides evidence for a second mechanism by which benchmark scores can become incomparable. The authors appropriately distinguish their reconstructed grades from published aggregate results (§6.3, pp. 7–8, Appendix B.2, pp. 31–32).

- S6 The paper is unusually transparent about retrospective analyses, uncertain linkage, imperfect automated references, excluded human-rating evidence and reproducibility limits. The tiered release design, including offline verification and reconstruction from pinned public inputs, is valuable for benchmark-maintenance research (Limitations and Ethics, pp. 9–10, Appendix E, pp. 45–47).

## Weaknesses

- W1 [MAJOR] (§§6.1–6.2, pp. 6–7, Appendix A, pp. 14–17, 19–20, Tables 10, 12 and 15, pp. 35–36, 39–41) The population underlying the broader census remains insufficiently specified. The paper defines a task as a named evaluation configuration, yet Table 15 combines some named configurations into single entries and Table 10 identifies several additional MMLU-family configurations whose exclusion from the 45-task population is difficult to reconstruct. The copy population also depends on successful linkage. Table 12 identifies ten eligible translations requiring more sophisticated matching and four further translations without usable anchors that do not enter the census. Within included copies, failed links receive zero credit. These are different treatments of missing information at different levels of selection. The results are useful descriptions of inspected entries, but I cannot fully determine what population the 0/34 default-task or 1/47 post-release figures characterize. This matters for interpreting the breadth of the contribution, even without making any community-wide prevalence claim.

- W2 [MAJOR] (§§6.1–6.2, pp. 6–7, Appendix A, pp. 13–17) The carrying measure combines substantively different outcomes whose practical implications the Redux experiment itself demonstrates to be distinct. A copy can qualify through direct replacement, inherited exclusion or statistically disproportionate omission. The removal test can additionally use a broader population than the records receiving credit. Global-MMLU-Lite illustrates the resulting interpretive difficulty particularly starkly. It receives 93.03% credit despite retaining no proposed-key items, with only 3.7 expected survivors under untargeted removal. The authors investigate this case carefully, but the primary census still presents it as the sole positive among 47 other post-release copies. Likewise, the multilingual GSM8K copy falls from 95.37% to 44.44% when inherited exclusions are removed. Section 6.2 usefully decomposes the four partial cases. I would extend this decomposition to the entire census and make the separate counts for observed corrected keys, inherited exclusions and evidence of selective omission the primary results. The existing sensitivity analyses make this weakness addressable.

- W3 [MINOR] (§§5.2–6.3, pp. 4–8, Limitations, p. 9, Appendix B.2, pp. 31–32) The paper convincingly establishes that the grading discrepancy exists. Its practical magnitude in contemporary evaluations remains less clear. Both large model panels reuse historical five-shot MMLU predictions, and the authors have not connected the exact three Redux configurations to reported scores. MMLU-Pro provides valuable real-record evidence, although the changed keys concern only 14 items and 13 share a source tag. The GSM8K logs establish co-use of two versions with different prompts, while the additional GSM8K and TruthfulQA rescoring analyses do not trace equivalent native grading contrasts. Consequently, the strongest evidence for the magnitude of the phenomenon remains concentrated in one benchmark lineage.

- W4 [MINOR] (§7, p. 8, Appendix B.2, pp. 24–29, Appendix C, pp. 32–33) The released linter's operational defaults warrant more prominent treatment. The default threshold differs from the frozen evaluation threshold, the default policy includes all proposed relabels, and candidate output generated with `--fix` can contain REVIEW edits. The appendix documents an actual wrong-question deletion at the default threshold and explains why agreement between matching methods cannot establish semantic equivalence. These findings are important for practitioners deciding whether to deploy the tool. The main text's brief recommendation to review discrepancies does not sufficiently communicate the distinction between the evaluated and default configurations.

- W5 [MINOR] (§6.2, p. 7, Appendix A, pp. 15–17, Appendix E, p. 45) The opportunity analysis is stronger than its presentation in the main text suggests. Section 6.2 appropriately identifies the 12 downloadable-update cases and the five error-fix cases within them. However, the broader verification that 44 of 47 copies have audited files postdating the specific release appears only in Appendix A. This is a useful response to concerns about relying on repository creation dates. The main text could foreground this result and state which census results can be independently reconstructed given the withheld snapshots and masked identities.

## Questions for the authors

1. What precise enumeration rule produces the 34 default and 11 correction-specific tasks? How would the results change if every separately named configuration associated with the sources in Table 10 were counted individually, with aliases explicitly reconciled?

2. Across the full eligible census, how many entries directly implement a prescribed correction, how many receive credit exclusively from inherited or selective omissions, and how many have sufficiently complete evidence to rule out majority adoption? How sensitive are these counts to the exclusion of otherwise eligible translations that could not be linked?

3. Can you identify a public evaluation using one of the exact three Redux configurations and reproduce its reported score from the resolved inputs? Alternatively, is there a comparable native grading disagreement outside the MMLU family for which public item-level predictions exist?

4. Does the released tool provide a straightforward mode that writes only independently confirmed candidate edits and defers ambiguous matches, with the evaluated threshold and correction policy explicitly selected? What coverage would that mode retain on the seven natural copies?

## What would raise your score

- Replace the single headline carrying classification with an action-specific census that explicitly separates inherited exclusions, direct corrections, selective omissions and unresolved cases. Provide a reproducible rule for enumerating tasks and handling unlinked repositories.
- Establish the practical consequences in one additional independent benchmark family through a native grading comparison on identical responses, or reconstruct an actual published Redux evaluation under its resolved configuration.
- Make the evaluated linter configuration and its known failure modes immediately accessible to practitioners, including a conservative editing workflow and explicit reporting of its coverage.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---:|---|---|
| C1 | 19 | “per edge in Appendix Table 11” | Table 11 on p. 36 aggregates edges into five categories. It does not provide individual edge-level results. |
| C2 | 19 | “Table 14 counts the flagged items in each copy” | Table 14 on p. 38 aggregates counts by kind of copy. Table 13 on p. 37 provides the individual-copy inventory. |
| C3 | 30 | “The cross-family census and everything else ran on CPU.” | The blanket compute statement conflicts with the RTX 3050 GPU computation of new English vectors reported on p. 26. The scope of “everything else” needs qualification. |
