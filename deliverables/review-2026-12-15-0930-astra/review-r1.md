OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 3
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.43

## Paper summary

The paper examines how published benchmark corrections reach evaluation systems and affect scores when model predictions remain fixed. It establishes that three MMLU-Redux tasks implement substantially different policies for the same 100 proposed replacements, then separates the effects of item selection and answer acceptance across two panels of archived predictions. Public EvalScope and MMLU-Pro results demonstrate that these distinctions also affect recorded evaluation outcomes. A broader census of benchmark copies and harness configurations examines where updates are present, inherited, omitted or unresolved. The authors recommend reporting scoring inputs and release tools for reconstructing grading decisions.

## Strengths

- S1 The paper identifies a practically important distinction between publishing a correction, distributing an annotation and actually awarding credit. The opening example and Table 1 make this distinction unusually concrete. The observation that two tasks can receive identical correction coverage scores while grading completely different populations is particularly useful for benchmark maintainers.
- S2 The native grading verification is excellent (§3.2, pages 2–3; Appendix A, page 19). Testing all four responses, checking the actual loader and recovering the five replacements affected by integer-versus-string representation provide convincing evidence that inspecting adapter code alone can yield incorrect conclusions.
- S3 The fixed-prediction design is appropriate for the stated research questions. Excluding option rewrites, checking input mismatches, decomposing gains and losses, and reporting sensitivity to tied predictions give the central numerical findings strong support (§§4–5, pages 3–6). The additional 100-model panel substantially improves confidence in the direction of the effects.
- S4 The public-score reconstructions materially strengthen the practical contribution. Recovering individual grades and published totals, including the handling of missing predictions in MMLU-Pro, demonstrates that the problem extends beyond synthetic comparisons of possible scoring policies (§5.4, pages 6–7; Appendix B, pages 21–23 and 33–34).
- S5 The authors are unusually transparent about retrospective analyses, uncertain lineage, incompatible prediction inputs and the distinction between correction validity and scoring behavior. The decision to exclude unverifiable rating forms is appropriate. The proposed scoring digest and tiered reproduction procedure are useful contributions in their own right (§7, pages 7–8; Appendix E, page 47).

## Weaknesses

- W1 [MAJOR] (§§6.1–6.2, pages 6–7; Appendix A, pages 14–18) The broader census has a much narrower substantive opportunity set than its headline size suggests. Of 47 post-release Other entries, 27 require interpreting MMLU annotations and six are GSM8K training-format derivations. Among the 12 entries whose files demonstrably postdate a downloadable update, seven concern successor benchmarks and five concern GSM8K. Preserving the original evaluation in the successor cases is entirely reasonable. Consequently, the strongest cross-family evidence for non-propagation of directly downloadable error corrections is concentrated in one family. The authors acknowledge the distinctions, but the main text should expose this breakdown and make clearer which maintenance conclusions each group supports.
- W2 [MAJOR] (§§5.4 and 6.3, pages 6–7; Appendix B, pages 21–23 and 33–34) The real-world evidence establishes the existence of consequential grading differences more convincingly than their practical breadth. The two EvalScope runs share a 342-item prefix and the same five replacements. Their software version differs from the audited adapter, including known parsing differences. The complete HELM archive supports counterfactual rescoring, while the MMLU-Pro reconstruction establishes revision differences without identifying the original execution commands. These are legitimate and complementary findings, but no complete public evaluation establishes the full effect of the audited Redux acceptance policy in deployed use. This limits how strongly I would champion the contribution at a selective main conference.
- W3 [MINOR] (§6.2, page 7; Appendix A, pages 14–18; Appendix C, pages 35–36) The revised edit-versus-omission analysis is substantially more interpretable than the earlier carrying rule. Nevertheless, the latter occupies much of the supplementary evidence and assigns 93.03% credit to a subset for which the authors cannot establish correction adoption. The additional sampling analysis is informative, but it does not validate that credit assignment. I would prefer the revised outcome taxonomy to govern the principal census tables throughout, with the composite measure retained as a historical sensitivity analysis.
- W4 [MINOR] (§7, page 8; Appendix B, pages 26–30) The practical recommendation concerning errata-lint is insufficiently specific. The released default threshold differs from the frozen evaluation threshold, the lower threshold introduces a documented wrong-row deletion, and candidate output can include REVIEW edits. The direct ID or position baseline also recovers more correct edits on the seven natural copies, albeit against a partially dependent reference. A maintainer reading the main text receives little guidance about when to use the linter, when to prefer documented identifiers and when to abstain.
- W5 [MINOR] (§6.1, page 6; Appendix A, pages 18–21; Appendix E, pages 47–49) Independent reconstruction of the census is weaker than reconstruction of the grading study. The manuscript discloses private snapshots, masked identities and some stored opportunity counts. The supplementary search's 90% linkage criterion appears only at the end of Appendix E. These details matter because eligibility and successful linkage can select for copies that preserve source structure. A consolidated account of the selection stages and independently rebuildable subset would improve the resource contribution.

## Questions for the authors

1. Can you report the Table 7 outcomes specifically for the five GSM8K entries with downloadable corrections and verified later files, including how many applicable relabels and exclusions could actually be assessed?
2. Across all 5,700 Redux items, how often does the public EvalScope 1.9.0 adapter disagree with the audited commit on accepted choices or rewritten options? Does replaying that version materially change the reported target contrast?
3. Can the authors identify a complete public Redux evaluation using the replacement-aware policy, or establish the scoring policy of another independently produced full-benchmark result from its archived inputs and grades?
4. How much of the revised post-release census can an independent reader reconstruct directly from public source revisions, including the opportunity classification and unresolved-link decisions?

## What would raise your score

- Demonstrate a full-benchmark public evaluation with recoverable replacement-aware grading, or provide a comprehensive version comparison connecting the audited implementation to the observed public runs.
- Present the opportunity-specific census directly in the main text, separating actionable corrections, annotation layers and optional successors, with explicit counts of assessable edits and exclusions.
- Provide a concise, tested maintenance procedure covering identifier checks, matching thresholds, mandatory review cases and generation of the scoring digest.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 20 | “Table 16 counts the flagged items in each copy” | Table 16 on page 40 aggregates by kind of copy. Table 15 on page 39 provides individual-copy counts. |
| C2 | 32 | “The cross-family census and everything else ran on CPU.” | Appendix B on page 28 explicitly reports computing new English vectors on an RTX 3050 Laptop GPU. The scope of “everything else” needs qualification. |
