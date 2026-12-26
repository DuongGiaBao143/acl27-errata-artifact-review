OVERALL_MERIT: 2
REVIEWER_EXPERTISE: 4
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 2
PRESENTATION: 2
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.18

## Paper summary
The paper asks whether published benchmark corrections (error fixes such as MMLU-Redux and GSM8K-Platinum, and stricter successors such as EvalPlus and GoldenSwag) reach public copies and evaluation harnesses. It audits 129 copy entries and 45 harness tasks across seven families. No default task (0/34) loads a correction, and one of 47 other post-release copies meets a content-based "carrying" rule, a case the authors call ambiguous. Rescoring archived predictions from 69 models under three harness policies for MMLU-Redux moves accuracy by up to 2.13 points when the item set differs, and by up to 1.09 points on a common set. The paper also estimates the effect of applying proposed MMLU fixes, using agreement between two LLMs to select keys. It releases patch records and a linter that writes candidate patches.

## Strengths
- S1 The fixed-prediction design in Table 3 (§5.2, page 6) is clean. It separates the item filter from the accepted answers, includes a common-denominator comparison and an ok-only zero check, and bounds the 21 rewritten items. Its conclusions do not depend on which proposed keys are right.
- S2 The finding that tasks sharing the MMLU-Redux name grade different fields is concrete and useful. It is verified end to end with a constant predictor (Appendix A, page 18), including the "0" string versus integer detail.
- S3 The denominators are explicit and reconcile. I checked the family totals in Table 2, the candidate log in Table 10 (247 rows), the audit-scope reconciliation in Table 7 and the patch-outcome totals. All add up.
- S4 The authors distinguish LLM agreement from correctness, decline to use leaderboard agreement as evidence (Appendix D, pages 32–33), and label the subset-aware rule and the ±1-point margin as post hoc. They also decline to report CIs for an enumerated frame.
- S5 The uptake count is robust to the cutoff (any value from 3.29% to just below 93.03%) and to several definitions of opportunity (Table 6, page 17).

## Weaknesses
- W1 [MAJOR] (§5.4 and §6, pages 7–8; Tables 3 and 5) The "stakes" conclusion that "Subject and harness effects are larger" compares quantities on different denominators.
  - The 0.36 and 0.76 figures are maxima over 14,042 full-MMLU items. The 2.13 and 1.09 harness figures are maxima over about 5,700 Redux items. The scale factor alone is about 2.5.
  - On the Redux scale the means are close: 0.61 for all-100 relabelling against 0.77 for lighteval→EvalScope, and 1.23 for Clean against 1.37 for lighteval→lm-eval.
  - EvalScope's policy largely is the all-100 relabelling, and lm-eval's is a drop policy. The paper therefore presents much the same intervention once as a small "correction" effect and once as a larger "harness" effect.
- W2 [MAJOR] (§3.4, page 4; Appendix A, pages 15–17) The carrying rule is never calibrated against known carriers and non-carriers, and the evidence given suggests weak construct validity.
  - Under the common removal test, a multilingual copy of GSM8K-Platinum itself falls from 95.37% to 44.44% and becomes a non-carrier. Built then drops from 2/5 to 1/5. This is an apparent false negative on a copy built on the correction, and the body does not report it.
  - The only positive among other copies rests on 1 survivor out of 373 flagged items, so its credit is sensitive to a handful of items. No uncertainty is attached to the credit.
  - Removal credit is gated by significance, so it depends on copy size. The test differs by family: two-sided pooled for the MMLU lineage frame, one-sided per configuration elsewhere.
  - Changing the denominator from 100 to 373 records reverses which MMLU policies qualify (Table 4).
- W3 [MAJOR] (§5.1, pages 5–6) The 1/47 result is hard to interpret as failed uptake.
  - The denominator mixes faithful mirrors, translations of the original and training-format derivations, for which retaining the source is arguably the intended behaviour. For 27 of the 47, Redux is only an annotation layer.
  - Only 14 entries had a downloadable corrected dataset, spread over several families.
  - There is no reference rate, such as how often copies pick up any upstream change. The 9/11 rate for correction-specific tasks is close to true by construction.
  - The authors acknowledge much of this, but the framing in Figure 1 and §6 still reads as a propagation failure.
- W4 [MAJOR] (§5.5, page 8; Appendix B, pages 23–27) The patch evaluation is not independent of the methods it scores, and the body reports it selectively.
  - The automated reference uses the same IDs and positions as the direct join and cannot judge meaning. Limitations says so, but §5.5 still says "correct edits" without qualification.
  - The body reports 2,289 correct edits for errata-lint at a retuned τ=0.45. It does not say that the frozen setting (τ=0.65, 2,138 correct) trails unaligned MEXMA (2,184) and BGE-M3 (2,200), as Table 21 shows.
  - The 0.45 threshold is at the edge of its grid, was chosen after the seven copies had been examined, and is neither the frozen value nor the CLI default of 0.62.
  - The gate's claimed benefit under stale row numbers is complete abstention. It writes zero edits, while the linter alone writes 599 with none flagged bad (Table 17).
- W5 [MAJOR] (Appendices B and D, pages 25–26 and 33; Ethics, pages 9–10) There is no usable independent human validation of either the keys or the translated patches.
  - The authors report that all 276 ratings were blank at 00:27 and filled by files last written at 00:29:34, with complete initial agreement and an AI assistant's preferred labels in the log.
  - Disclosing this is right. Data with this history should not then appear as support counts, ranges and standard-error caps in Tables 20 and 27, even when labelled as sensitivity only.
  - What remains is agreement between two LLMs. The most relevant control has 14 items, on which both LLMs endorse the wrong option for 2 (95% CI up to 43%).
- W6 [MAJOR] (§3.7/§4 statistics and §5.4, pages 5 and 7–8; Table 24) The subject-cluster intervals are fragile because one cluster dominates.
  - Virology supplies 22 of the 68 agreed relabels. From the reported 14.0-point gain on 100 questions, I estimate it contributes about 0.25 of the 0.53-point mean Redux relabel gain.
  - Roughly 37% of resamples of 57 subjects contain no virology, so percentile intervals may behave poorly. The "41 of 69 models within ±1 point" count inherits this problem and also uses a margin set after seeing the estimates.
  - No leave-virology-out result is given. The body's local effect is the most extreme subject, chosen after the fact.
- W7 [MINOR] (§5.2, page 6; Table 3) The headline numbers are maxima over 69 models, with no interval. The swap counts (13, 5, 16 and 8) have no placebo, although the paper uses one for Clean. Dropping 370 hard or mis-keyed items will move accuracy and reorder close pairs in any case, so the counts need a reference.
- W8 [MINOR] (§5.2, page 6; Appendix A, page 18) The body attributes the common-set gap to the 100 key changes. Appendix A gives a mean of +34.54 points on those items, which is about 0.61 of the 0.77-point gap. The remainder presumably comes from the 30 items on which EvalScope accepts several options. The body never mentions these.
- W9 [MINOR] (whole paper) Presentation is very dense. The body packs in a census, a rescoring study, LLM adjudication, a linter, a gate and an encoder comparison. Several results that change interpretation appear only in a 30-page appendix. I could not see the figures and do not judge them.

## Questions for the authors
1. On a common Redux denominator, with the same statistic (mean and maximum), are harness effects still larger than Relabel and Clean effects?
2. What are the carrying rule's sensitivity and specificity on copies with documented status, or on simulated subsets of varying size with and without the fix applied?
3. How do the Clean and Relabel estimates, the intervals, the 41/69 count and the swap results change when virology is left out?
4. What are the placebo swap counts and subject-cluster intervals for each row of Table 3, and how does the 0.77-point gap split between the 100 relabels and the 30 multi-answer items?
5. Which five rescoring results are only "stored values" in Tier 1 (Table 28)? Can a reader recompute 2.13 and 1.09 from public predictions with the released scripts?

## What would raise your score
- A same-denominator restatement of the harness versus correction comparison, with uncertainty, placebo swaps and leave-virology-out results in the body.
- A validation of the carrying rule on known carriers and non-carriers, using one test for all families, with the 2/5 to 1/5 sensitivity reported in the main text.
- A small, properly documented human validation of keys and translated patches to replace Tables 20 and 27, plus a body account of the linter that reports the frozen setting against the baselines.

## Checkable issues
| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 8 | "Subject and harness effects are larger." | Compares full-MMLU maxima (14,042 items) with harness maxima on about 5,700 Redux items. On the Redux scale the means are 0.61 vs 0.77 and 1.23 vs 1.37 (Tables 3 and 5). |
| C2 | 8 | "with stale row numbers the join made 165 wrong edits out of 170, and the gate made none" | Table 17 and page 23 show that the gate wrote no edits at all in this condition. The linter alone wrote 599 with 0 bad. The body omits both facts. |
| C3 | 27 | "The smallest leads are over encoders restricted to the same subject" | The text gives 2.9 (Harrier) and 3.3 (MEXMA). Table 22's unrestricted Harrier (2,213 correct) gives (2,289−2,213)/2,387 = 3.2 per 100, which is smaller than 3.3. |
| C4 | 5 | "5,700 including 100 proposed key changes." | EvalScope also accepts several options on 30 items (page 18). The 100 changes account for about 0.61 of the 0.77-point mean common-set gap, and the body does not say so. |
| C5 | 5 | "2 of 5 copies built on one (Built)" | Page 16 reports that this falls to 1 of 5 under the common removal test, because a GSM8K-Platinum copy drops to 44.44%. The body does not mention this. |
| C6 | 27 | "no tested setting exceeds 0.62%" | Page 31 says MEXMA exceeds a 5% false-link budget at every tested threshold on mmlux de, and the frozen cascade has 6.4–10.0%. The datasets differ, but the order-of-magnitude gap is unexplained. |
| C7 | 6 | "HELM pins the pre-update GitHub file by commit" | Table 15 gives d71c110 as the TruthfulQA update commit, and page 44 gives the same commit for HELM's data/v1 file. It is unclear whether HELM pins an old commit or an old path at the updated commit. |
| C8 | 23 | "In the frozen V1 replay reported in this paper" | "V1" is used here and in Tables 20 and 23, but I found no definition of it. |
| C9 | 42 | "Ours (sw, seed 0)" | Table 25 gives F1 92.1 here and 95.8 without anchors. Table 26 appears to give 92.2 and 95.9 for the same configuration, seed and deletion rate. This is minor and may be an extraction or rounding issue. |
