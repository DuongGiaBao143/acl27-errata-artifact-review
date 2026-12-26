OVERALL_MERIT: 3 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 4 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 3
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.39

## Paper summary

The paper traces published benchmark corrections through dataset copies, evaluation configurations and grading functions. It demonstrates that three English MMLU-Redux tasks implement substantially different policies for the same 100 proposed answer changes, and isolates the effects of item selection and answer acceptance using archived predictions from 69 models and a second panel of 100. It also reconstructs public evaluation scores, investigates revision-dependent grading in MMLU-Pro, and examines correction propagation across seven benchmark families. The accompanying resource includes a discrepancy detector, candidate patching machinery and reproducibility scripts.

## Strengths

- S1 The central distinction between retaining an original key, accepting a replacement and excluding a question is consequential and unusually well demonstrated. The four-choice probes, upstream filter verification and comparison against logged targets provide substantially stronger evidence than reading adapter source alone. The integer-zero versus string-zero example is particularly instructive for evaluation infrastructure researchers (§§3.2–5.1, pages 2–4, Appendix A, page 19).

- S2 The fixed-prediction design answers a precise question. The authors separate item selection from answer acceptance, exclude rewritten options from the primary target comparison, account for gains and losses separately, and verify agreement on the common unflagged control. The distinction between 5,680 changed decisions and 3,004 net gains is useful even where leaderboard rankings barely move (§§4–5.3, pages 3–6).

- S3 The public-score reconstructions substantially improve the paper's practical significance. Recovering all 684 EvalScope grades, identifying the limitation of filtered lm-eval logs, and reconstructing the treatment of null predictions in the MMLU-Pro leaderboard are convincing examples of how ostensibly straightforward reproduction can depend on implementation details (§§5.4–6.3, pages 6–7, Appendix B.1, pages 21–23, Appendix B.3, pages 33–34).

- S4 The sensitivity analyses are unusually candid. Subject omissions, family weighting, duplicate inputs, tied likelihoods, alternative fallback behavior and a separately screened model panel address several plausible sources of misleading results. The authors correctly distinguish descriptive observations from population estimates and acknowledge the retrospective development of the analysis (§4.2, pages 3–4, Appendix B.2–B.3, pages 23–24).

- S5 The multilingual experiments expose genuine operational failure modes. The paper evaluates actual output edits, includes an ID-only baseline, tests stale identifiers and shuffled options, distinguishes wrong-question edits from incorrect option mappings, and reports cases where the simple baseline performs better. The explicit exclusion of unverifiable rating forms is also appropriate (Ethics Statement, page 10, Appendix B.3, pages 26–31).

- S6 The proposed reporting practice is inexpensive and actionable. The example scoring digest and the separation of offline verification, public reconstruction and withheld material give practitioners a reasonable starting point for documenting grading decisions (§7, pages 7–8, Appendix E, page 47).

## Weaknesses

- W1 [MAJOR] (§§5.4–6.3, pages 6–7, Appendix B.1, pages 21–23, Appendix B.3, pages 33–34) The strongest result concerns three configurations of one English benchmark. The real-world evidence is narrower than the breadth of the surrounding study might suggest. Both EvalScope runs use the same prefix sample containing five replacement keys. The three lm-eval runs have overwhelmingly corrupted-looking responses and cannot support the filtering counterfactual. The MMLU-Pro reconstruction convincingly establishes a related revision effect, but the original commands are unknown and the result cannot be attributed to the tested frameworks. I accept the demonstrated existence and magnitude of these scoring effects in the specified settings. I have less confidence that the paper establishes how consequential this failure mode is in contemporary evaluation practice more broadly. This limits the significance of the contribution at a highly selective main conference.

- W2 [MAJOR] (Limitations, page 9, Appendix B.3, pages 27–30, Appendix E, page 47) The held-out translation experiment does not establish independent patch precision. The reference relies on IDs or positions, subject-level answer agreement and literal anchors. It infers option order from agreement elsewhere in the subject. Consequently, the reported 99.40–99.86% range is conditional on thousands of unverified reference decisions. The three negative Yoruba judgments apparently misidentify the intended rows, while the Italian example demonstrates that an accepted edit can concern a meaningfully changed question. The authors acknowledge these limitations, but they leave the central practical uncertainty about translated patching unresolved. Holding out languages protects against some development leakage. It does little to detect shared errors between the evaluation reference and the candidate methods.

- W3 [MAJOR] (Appendix B.3, pages 26–30, Appendix C, pages 34–35, Tables 29–30, pages 45–46) The evaluation does not identify a sufficiently justified operating policy for users of the released tool. The frozen threshold is 0.65, the CLI default is 0.62, and the matched German calibration selects 0.45. The default introduces a documented wrong-question deletion in Hindi. The frozen cascade exceeds its stated 5% false-link budget, while the direct join yields 2,372 reference-matching edits against 2,138 for the frozen linter on natural copies. The post-hoc agreement gate helps under particular corruptions but can defer every request. Moreover, `--fix` writes executable REVIEW edits into the candidate output. These are informative experiments, yet a practitioner still lacks a validated recommendation for choosing a method, threshold and abstention rule given the available provenance. This concern affects the resource contribution much more than the English grading results.

- W4 [MINOR] (§§4.1–5.3, pages 3–6, Appendix B.1–B.2, page 23) The main analysis consistently uses item micro-accuracy, which is defensible. However, filtering changes the relative weights of subjects because each begins with 100 questions and loses a different number. The large concentration in virology makes this potentially material. The leave-one-subject-out analysis addresses concentration but does not quantify how much of the reported filtering effect arises from changing subject weights. A fixed-subject-weight comparison and an explicit account of native aggregation for the named tasks would improve the interpretation of the policy differences.

- W5 [MINOR] (§6, pages 6–7, Appendix A, pages 14–21, Appendix C, page 35) The cross-family census is useful context, but its main numerical conclusions require considerable reconstruction. In particular, readers must distinguish a matching edit, an inherited absence, a targeted-removal credit and a composite majority classification. The Arabic match depends on automated alignment, the ProX matches come from its parent, and the only composite-positive Other copy is a subset whose selection mechanism remains indeterminate. I appreciate the explicit caveats. I would prefer the main text to state directly how little evidence remains for independently introduced matching edits once these cases are separated.

- W6 [MINOR] (§7, page 8, Appendix B.3, pages 28–30, Appendix E, pages 47–49) Reproducibility appears strongest for the central grading analysis. For multilingual patching, archived vectors lack a recorded model revision, and Table 31 does not clearly establish which end-to-end comparisons can be regenerated from public inputs versus checked from supplied ledgers. The distinction matters because regenerating an embedding cache can affect near-threshold assignments and therefore actual edits. I evaluated the manuscript's description of the release and could not independently execute the archive.

- W7 [MINOR] (§2, pages 1–2, §7, pages 7–8, Appendices A–E, pages 13–49) The conceptual novelty is moderate. The clearest advance over existing lineage and evaluation-reproducibility work is the empirical connection between source annotations, native grading behavior and individual archived predictions. The extensive secondary material on advisory formats, conditional adjudication, removal statistics and patch transfer makes it harder to assess which additional contributions the authors intend reviewers to evaluate as mature results. A sharper comparison with the cited concurrent MMLU lineage work would help establish the incremental contribution.

## Questions for the authors

1. Can you demonstrate an additional complete public evaluation in which the recorded responses, native task configuration and reported aggregate permit a direct reconstruction of one of the main policy contrasts? How systematically were eligible public archives sought?

2. Can you provide an independent bilingual audit of a stratified sample of accepted translated edits, including apparently straightforward agreements, low-confidence links, Yoruba cases and option permutations? How frequently does a structurally correct edit remain semantically appropriate?

3. For the exact released CLI, what are the per-language correct, harmful and unresolved edit counts when users retain only AUTO decisions under the default settings? How do these compare with a validated-ID-first policy that abstains on inconsistent anchors?

4. How much of the mean filtering effect survives when each subject retains its original weight? Which aggregation conventions are actually used by the pinned configurations and the reconstructed public runs?

5. Can an external reader regenerate Tables 22–26 from the released code and pinned public inputs without private caches or reference material? Which quantities would remain unverifiable?

## What would raise your score

- Provide a complete additional operational replication of the grading-policy effect, preferably on another benchmark or a full contemporary public evaluation, with native aggregation verified.
- Establish a deployable multilingual patching policy through independent semantic validation and explicit coverage-versus-harm comparisons against a strong ID-first baseline.
- Make the release independently regenerable for the principal patch comparisons, and tighten the manuscript around the grading contribution and the precise evidential status of the secondary analyses.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---:|---|---|
| C1 | 20, 38 | “Table 13 follows the corrections along each documented lineage edge.” | Table 13 aggregates edges by type. It does not provide individual parent–copy outcomes for each documented edge. |
| C2 | 28, 32 | “The cross-family census and everything else ran on CPU.” | Page 28 explicitly reports computing new English BGE-M3 vectors on an RTX 3050 Laptop GPU. The compute summary needs a narrower scope or an additional exception. |
