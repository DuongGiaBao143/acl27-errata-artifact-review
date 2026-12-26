OVERALL_MERIT: 2
REVIEWER_EXPERTISE: 4
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 3
PRESENTATION: 2
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.20

## Paper summary
The paper asks whether published corrections to NLP benchmarks reach the public copies and evaluation harnesses that people use. It audits 129 eligible copy entries and 45 harness tasks across seven benchmark families, separating four "error fix" updates from three stricter successor benchmarks. Of 47 post-release copies not built on an update, only one (Global-MMLU-Lite, judged ambiguous) meets the carrying rule, and none of the 34 default tasks loads corrected data. Archived predictions from 69 models are rescored under three MMLU-Redux policies: item filtering shifts accuracy by up to 2.13 points, and accepted answers by up to 1.09 points on a common item set. The authors also release patch records and a linter, errata-lint, and use two LLMs to select 68 of 100 proposed MMLU key changes for rescoring.

## Strengths
- S1 The question is useful and under-studied. Work on finding benchmark errors is plentiful, but what happens after a fix is released is rarely measured. Separating copy, default task, correction-specific task and label logic is a good framing for maintainers (§3, pages 3–4).
- S2 The MMLU-Redux finding is concrete and actionable. Lighteval's Redux task grades the published key on all 100 proposed changes, EvalScope grades the replacement, and the English lm-eval task drops flagged items (§5.2, Tables 3–4, pages 6–7). This was checked end to end with a constant predictor (Appendix A, page 18). Anyone reporting "MMLU-Redux" should know it.
- S3 Fixed-prediction rescoring with a common item set, plus bounds for the 21 rewritten items, cleanly separates item filtering from key choice (Table 3, page 6).
- S4 Claims are restrained. The sole positive is treated as ambiguous, full-MMLU effects are bounded arithmetically (0.48 points), reordering is compared with placebos, and LLM agreement is not presented as ground truth (§§5.1, 5.3–5.4, pages 6–8).
- S5 Opportunity is examined under several definitions, including file-level dating, and the count stays at one or zero carriers (Table 6, page 17). Candidate decisions are logged with reasons (Table 10, page 35).

## Weaknesses
- W1 [MAJOR] (§3.4, page 4; §5.1 and Table 2, page 5; Appendix A, page 16) The headline uptake estimand is close to true by construction. A copy that adopts an update in the ordinary way, by deriving from it, is typed "built on the correction" and removed from Post and Other. The paper then reports that 1 of the 47 remaining copies carries the update. What is left to detect is mainly silent or partial adoption. The natural population is all 52 post-release entries, with 3 carriers under the primary rule, and it appears only in Appendix A. The body should lead with it and explain what 1/47 measures beyond the classification rule.
- W2 [MAJOR] (§3.1, page 3; §5.1, pages 5–6) The opportunity set mixes cases where non-carriage means different things.
  - 27 of the 47 entries are MMLU copies. For these, Redux is a partial audit (5,700 of 14,042 items) whose own card calls the replacements suggestions and leaves `answer` unchanged.
  - Six entries are GSM8K training-format derivations.
  - Eight belong to successor benchmarks, where a faithful copy of HumanEval or HellaSwag should not carry EvalPlus tests or GoldenSwag filtering.
  - Only 6 error-fix copies had a downloadable corrected dataset (5 GSM8K, 1 TruthfulQA).
  - The paper discloses most of this, but the evidence for failed propagation of actual errata is then very thin, and the seven-family framing overstates its breadth.
- W3 [MAJOR] (§5.2, page 6; §5.4, pages 7–8; §6, page 8) The demonstrated consequences are narrow.
  - The strongest result covers three adapters of one benchmark.
  - The 2.13-point maximum comes from dropping 370 flagged items, and on shared items that pair is identical by definition.
  - For full MMLU, relabelling moves scores by at most 0.36 points observed, and reordering is not distinguishable from the placebo (p=0.11).
  - No comparable policy divergence is shown for another family. GSM8K-Platinum and TruthfulQA rescoring is left to Appendix B (page 30).
  - Harness-dependent MMLU scores are already known (Fourrier et al., 2023, cited). The increment is real but modest for a main-conference paper.
- W4 [MAJOR] (§4, page 5; §5.5, page 8; Ethics, page 9; Appendix B, pages 25–26; Appendix D, page 33) The paper reports rating data whose origin the authors cannot establish. All 276 ratings were blank at 00:27 and filled by 00:32 with complete agreement between paired forms, and the register's dates conflict with the files. The disclosure is commendable. Even so, the data are stratified, weighted and given sampling-error caps in Tables 20 and 27. Data that may not come from human raters should not yield ranges at all. They should be removed, leaving a short statement that no human validation exists.
- W5 [MAJOR] (§5.2, page 7; §5.5, page 8; Tables 17, 18, 21, pages 23–26) The tool contribution is weakly supported.
  - On the seven natural copies, a plain ID or position join makes 2,372 correct edits. The linter makes 2,138 at the frozen threshold and 2,289 at the recalibrated one.
  - The gate "adds no precision" there.
  - The claim that inherited identifiers misdirect patches rests, on natural data, on one wrong edit per Chinese copy and none per Korean copy. The 165-of-170 failure is a simulated stale-row condition.
  - The reference shares IDs and positions with the join, and no verified bilingual check exists.
  - A practitioner would conclude that joining on IDs is best when IDs exist, which the paper itself recommends.
- W6 [MINOR] (§3.4, page 4; Appendix A, pages 15–16) The carrying rule is intricate and uses different tests across families: two-sided pooled for the MMLU lineage frame, one-sided per configuration elsewhere. Under the common test, Built falls from 2/5 to 1/5 because a copy derived from GSM8K-Platinum drops from 95.37% to 44.44%. The rule can therefore miss a known positive. This sensitivity belongs beside Table 2.
- W7 [MINOR] (§4, page 4; §5.2, page 6; Appendix A, page 18) The "policies of three harnesses" are simulated on five-shot lm-eval predictions collected on original MMLU from models of 2023–2024. The paper says it compares only how fixed predictions are scored. It should also say plainly that the gaps are not the differences a user would see when running the three harnesses, which may also differ in prompting and answer extraction.
- W8 [MINOR] (whole body, pages 3–8) The paper is hard to read. The body carries a census, grading rescoring, LLM adjudication, a translation probe, local models, a linter, encoder baselines and a gate, and many results are one-sentence pointers to 30 pages of appendix. Several symbols are undefined where they are used. Cutting §5.5 and most of §5.3 would let the census and the Redux result be explained properly. I could not see the figures and do not judge them.
- W9 [MINOR] (Table 28, page 44) Per Table 28, the offline tier stores five rescoring results as values, and the hydration tier does not rebuild the audited copy snapshots. It is unclear whether a reader can recompute the Table 3 gaps or any copy's classification from the archive.

## Questions for the authors
1. Suppose a maintainer re-uploads MMLU with Redux keys applied. Would the copy be typed as a mirror, a derivation or "built on the correction"? If the last, what non-ambiguous event could make an "Other" entry a carrier?
2. How much of the 0.77-point mean gap on the 5,679 common items comes from the 100 key changes, and how much from the 30 items where EvalScope accepts several answers?
3. Do any other correction-specific tasks (GSM8K-Platinum, HumanEval+, MBPP+) differ across harnesses in items, tests or accepted answers, so that the Redux result generalizes?
4. Can a reader recompute Table 3 and the carrying decisions from public inputs with the released scripts, or only verify stored aggregates?
5. Is EvalScope's Redux credit 100 or 95 of 100? Table 4 and Table 13 disagree. Which other Table 13 rows predate the runtime check?

## What would raise your score
- Reframe the uptake result around all 52 post-release copies, with the Built/Other split as explanation. Make the error-fix copies with a usable corrected release the primary opportunity set, and show that the rule recovers known positives.
- Show policy divergence under the same benchmark name for at least one or two families beyond MMLU-Redux, ideally with an actual harness run on current models.
- Remove the rating forms of unknown origin, and either cut the linter section or give it an independently verified reference in a natural setting where ID joins fail.

## Checkable issues
| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 39 (vs 7, 18) | "EvalScope mmlu_redux (task)" | By reading order of the extracted columns, Table 13 gives this row 95% Carried and 25% All rec. Table 4 gives 100/100 and 100/373 (27%), and §5.2 says every replacement was used. Page 18 attributes 95 to "an earlier replay", so Table 13 looks stale. |
| C2 | 39 | "OpenCompass mbpp_plus (file)" | By the same column order, this file has 5% credit and is typed "harness file", so it sits among the 120 "Other" copies. The OpenCompass mbpp_plus task has 100%. A file named for the update is counted as an ordinary non-carrier, without explanation. |
| C3 | 5 (vs 18) | "5,700 including 100 proposed key changes." | Table 1 omits that EvalScope also accepts multiple options on 30 items (page 18). The +34.54-point mean on the 100 relabelled items explains only about 0.61 of the 0.77-point common-set gap, so the body leaves part of it unexplained. |
| C4 | 5 | "Census uptake (carrying/all; columns: §5.1)." | The caption sends readers to §5.1 for column definitions, but %DL is not defined there. It is explained only in Appendix B (page 29). |
| C5 | 8 | "On seven translated copies (2,387 requests, τ = 0.65)" | τ is used in the body without definition. It is the matcher's link threshold, introduced in Appendix C (page 30). |
| C6 | 2 (vs 7, 24) | "We show how inherited identifiers can misdirect patches." | On natural copies the support is one wrong-question edit per Chinese copy and zero per Korean copy (§5.2, Table 18). The large failure counts come from simulated stale row numbers. |
| C7 | 8 (vs 22) | "with a status (disputed, withdrawn, superseded), as advisories do" | OSV is cited here as a precedent, but Appendix B says OSV has "no dispute or supersession field". |
| C8 | 23 | "The CLI defaults to τ = 0.62, whereas our frozen evaluation uses τ = 0.65." | The shipped default is not the evaluated setting, and §5.5's 2,289-edit result uses a third threshold (0.45, Table 22). The body does not state the 0.45 value. |
