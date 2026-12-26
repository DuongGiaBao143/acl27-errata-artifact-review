OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.45

## Paper summary

The paper investigates how published benchmark corrections affect which questions evaluation frameworks score and which answers receive credit. It demonstrates that three MMLU-Redux configurations implement substantially different grading policies, including two that load identical data files. By rescoring archived predictions from 69 models and an additional panel of 100, the authors separate the effects of filtering questions from changing accepted answers. A controlled checkpoint experiment, reconstructions of public evaluations, and a broader census of benchmark copies provide complementary evidence about the practical consequences of these decisions.

## Strengths

- S1 The central finding is concrete, consequential and immediately understandable. Two evaluation frameworks can load byte-identical benchmark files and disagree on every proposed single-answer replacement. The third framework removes those questions upstream. This is a compelling demonstration of why reporting a dataset revision alone is insufficient for reproducible evaluation (§§3–5, pages 2–6).

- S2 The authors exercise the native evaluation pipelines with considerable care. The discovery that raw Arrow records and runtime-loaded records represent option A differently illustrates precisely why inspecting adapter source code can produce an incorrect audit. The field-edit interventions, fresh-cache checks and exhaustive choice probes substantially strengthen the attribution of grading differences (§3.2, pages 2–3, Appendix B.1, page 18).

- S3 The score decomposition is appropriately designed. Holding predictions fixed, distinguishing changes to the denominator from changes to accepted answers, and reporting gross gains and losses alongside net differences make the results considerably more informative than aggregate score comparisons. The treatment of rewritten options and mismatched inputs is particularly careful (§§4–5, pages 3–6).

- S4 The controlled Qwen experiment provides the strongest evidence of practical significance. Changing task inputs costs 166 correct answers, while changing the grading rule recovers 58 net correct answers on the same predictions. An ordinary comparison of final task scores would obscure the direction of the grading effect. This is a useful lesson for practitioners investigating discrepancies between evaluation implementations (§5.4, page 6, Appendix B.3, page 19).

- S5 The additional model panel, subject omissions, family reweighting, alternative tie conventions and fallback-grading checks address several plausible concerns about the original convenience sample. I particularly appreciate the explicit reporting of how much the results depend on virology and how few model pairs actually reverse order (§5.3, pages 5–6, Appendices B.4–B.5, pages 19–20).

- S6 The public score reconstructions strengthen the paper beyond a hypothetical sensitivity exercise. The GSM8K example demonstrates that aggregate accuracy can remain unchanged despite individual grading differences, while the MMLU-Pro example establishes that revision differences can produce different grades for identical responses in published results (§§5.5–6.3, pages 6–7).

- S7 The proposed reporting entry and diagnostic procedure are actionable. The distinction between offline verification, reconstruction from public inputs and withheld evidence is unusually explicit. The authors also appropriately distinguish agreement with a published correction from evidence that the correction is valid (§7, page 8, Appendix D, pages 32–34).

## Weaknesses

- W1 [MAJOR] (§§5.4–6.3, pages 6–7, Appendices B.1–B.3 and B.8, pages 16–19 and 22–23) **The evidence for generality is materially narrower than the evidence for the central Redux finding.** The striking disagreement between graders reading identical files is established for one benchmark with an unusual dual-answer annotation format. GSM8K demonstrates retrospective application of an alternative dataset release. MMLU-Pro demonstrates disagreement across revisions, with the graders agreeing within each revision. These are valuable complementary cases, but neither establishes that different implementations routinely interpret the same published correction differently outside Redux. The two public EvalScope runs also share the same truncated sample and expose only five single replacements. I regard the Redux result as convincing. My uncertainty concerns how broadly the specific mechanism motivating the paper applies across NLP evaluation.

- W2 [MAJOR] (§6.1, pages 6–7, Appendix A, pages 13–16) **The copy census has a weak connection to the practical opportunity to incorporate a correction.** Its 47 Other entries include 27 MMLU copies for which the update is an annotation layer and six GSM8K training-format derivatives. Of the 12 entries whose audited files postdate an available downloadable update, only five concern error corrections, all from GSM8K. The authors acknowledge this limitation, which I appreciate. Nevertheless, the census devotes substantial space to a population in which preserving the original benchmark can be entirely appropriate. The 31 entries preserving every inspected record consequently tell me little about how often an evaluation maintainer with a relevant update available would encounter or propagate a correction. A smaller analysis organized around actual evaluation dependencies and credible update opportunities would have greater practical value. I am not asking for a community-wide prevalence estimate.

- W3 [MINOR] (§§3.1–3.2, pages 2–3, §7, page 8, Appendix A, page 14) The paper establishes the importance of following the native loader, but the incremental diagnostic value of exhaustive choice probing over inspecting the targets produced by that loader is less clear. The observed accepted sets agree with logged targets throughout the principal comparison. For practitioners maintaining many evaluation tasks, the paper would be more useful if it established which discrepancies can be detected cheaply from loaded samples and which require exercising the full scorer. The manuscript also provides little information about the computational or engineering cost of this distinction.

- W4 [MINOR] (§5.2, page 5, §5.5, page 6, Appendices B.1 and B.5, pages 18 and 20) The main text understates the dependence of the exact grading counts on implementation version. Appendix B.1 establishes that the public EvalScope release accepts additional answers on two items, producing 3,033 net gains where the audited commit produces 3,004. This is an interesting finding in its own right, particularly because the paper advocates precise reporting of grading policies. I would bring it into the main text and make the distinction between the two versions explicit alongside the headline counts.

- W5 [MINOR] (Limitations, page 9, Appendix B.6, pages 21–22, Appendix C, page 24, Table 17, page 31) The evidence supporting automated correction transfer is substantially weaker than the evidence supporting the grading audit. The frozen matcher exceeds its stated false-link budget, and the direct identifier join agrees with the automated reference on more proposed edits than the linter. The reference itself shares matching evidence with the methods and exhibits documented errors. The authors disclose these issues responsibly, but the practical value of the more elaborate matcher remains uncertain without an estimate of the additional correct candidates it recovers beyond reliable identifiers and the associated review workload. This concern has limited impact on my overall assessment because the principal grading results do not depend on translated-copy patch accuracy.

- W6 [MINOR] (§7, page 8, Appendix D, pages 32–33) The reproducibility design appears strong for the principal Redux contrasts. The broader census is less independently auditable because the offline verifier aggregates supplied outcomes and some alignments cannot be reconstructed. Privacy provides a reasonable justification for withholding repository identities. It would still be useful to distinguish how many of the 52 dated entries can be independently reconstructed through public source evidence, particularly the entries supporting the uncommon matching and differing outcomes.

## Questions for the authors

1. Did the inspection of the 45 task configurations identify another benchmark outside the MMLU family where two implementations consume the same correction-bearing records but interpret them differently? If so, could you demonstrate that disagreement with controlled responses?

2. Among the audited copies, how many have both a verified downstream evaluation dependency and evidence that their relevant data files became available after the specific correction under consideration? What outcomes occur within that intersection?

3. Across the tested configurations, which observed grading discrepancies would have escaped an audit that compared retained IDs, ordered options and targets immediately after native loading? What additional failures are detected by invoking the scorers?

4. Can the uncommon matching and differing outcomes in Table 7 be independently reconstructed from the public portion of the release, and how do the census conclusions change when restricted to independently reconstructible entries with reliable lineage?

## What would raise your score

- Demonstrate the same-file grading disagreement on an independent benchmark family, or provide a systematic account of the eligible configurations searched and the resulting positive and negative cases.
- Reorganize the census around downstream evaluation use, correction applicability and version-specific availability. Make the broad inventory supplementary to that analysis.
- Establish the practical advantage and cost of the proposed auditing procedure over simpler checks of native loader outputs, ideally through a small reproducible comparison of the discrepancies each approach detects.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 24, 26 | “We therefore identify the five copies that depend on embedding retrieval in Table 13” | Table 13 labels nine translation entries as “cascade” without distinguishing the five that require embedding retrieval. Figure 4 identifies the undocumented translation group, but the cited table does not provide the stated distinction. |