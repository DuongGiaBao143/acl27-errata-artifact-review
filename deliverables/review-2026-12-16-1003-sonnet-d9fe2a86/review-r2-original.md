OVERALL_MERIT: 3 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 3 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 3
PRESENTATION: 3
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.30

## Paper summary
The paper follows published corrections to benchmark items, mainly MMLU-Redux 2.0, through dataset copies and loaders to the answers a grader credits. Lighteval grades the original key, EvalScope grades the replacement key, and English lm-eval loads a copy from which all 370 flagged questions were removed. The three behaviours are established by passing A–D through each native scorer and by editing source fields. With archived five-shot predictions fixed for 69 Open LLM Leaderboard v1 models (plus 100 more), the paper separates a denominator effect from an accepted-answer effect. Filtering gives a mean of +1.37 pp and a maximum of 2.13 pp. Accepted answers give +0.77 pp, with 5,680 changed decisions out of 391,851 and a net of +3,004. Smaller case studies cover one Qwen checkpoint, two public EvalScope runs, GSM8K (two checkpoints) and MMLU-Pro. A descriptive census of 129 copies, a lineage matcher and an "errata-lint" tool are added, with an offline verifier released.

## Strengths
- S1 The decomposition is exact and the accounting reconciles. I rechecked the identity Δfilter = |F|/|U|·(a(O) − a(F)) (§4.2, p.3), the 69×5,679 = 391,851 denominator, the 4,342 + 1,338 = 5,680 decisions, and the 76/18, 75/15, 166 and 108 paths (Table 6, App. B.3) (pp.4–6, 19). I found no arithmetic errors in the main results.
- S2 The grader attribution is interventional. The authors edit the original key and the correction field separately, clear them, reload with fresh caches and test all four letters (App. B.1, p.18). They also run a null control on 5,330 unflagged items, and they catch the adapter type artefact (95 vs 100 replacements, §3.2, p.3). This is stronger than reading the code.
- S3 Robustness reporting is unusually thorough. It covers leave-one-subject-out, model-family grouping, tie rules, aggregation conventions, option-rewrite bounds, ten input mismatches, and a 100-model extension whose screening rule was fixed before scoring (App. B.4–B.5, pp.19–20). The authors disclose the concentration in virology and the retrospective analysis history.
- S4 The Qwen decomposition shows that a task-level score comparison can have the opposite sign to the grading effect (Table 6, §7). This is a useful and concrete lesson for people comparing leaderboard numbers.
- S5 Reproducibility is good. Commits and hashes are pinned, 684 public grades and the GSM8K and MMLU-Pro scores are replayed, and there is an offline verifier with stated tiers (Table 9, Table 18, pp.8, 33). The reporting recommendation (retained IDs, accepted answers, aggregation) is actionable.

## Weaknesses
- W1 [MAJOR] (§4.1, §5.2–5.3, Table 3, App. B.4; pp.3–6, 19–20) The headline means come from a convenience, family-clustered panel with no uncertainty quantification.
  - Equal weighting of 18 families gives +1.02 (filter) and +0.64 (target). The panel means are +1.37 and +0.77.
  - The exact one-model-per-family ranges are [0.780, 1.220] and [0.539, 0.734]. The panel means lie above both ranges.
  - The independently screened 100-model, one-per-publisher panel gives +1.03 and +0.65, which matches the family-adjusted figures and not the headline ones.
  - Table 3 reports the unadjusted means, and the abstract reports only "up to" maxima. The population these means describe, Open LLM Leaderboard v1 archives from 2023–24, is never stated as the estimand.
- W2 [MAJOR] (§4.2, §5.3, Table 3 and Table 5, App. B.5; pp.4–6, 20) Rank reversals carry the "grading changes rankings" message, but the statistic is noise-blind and unstable.
  - Dropping ten items whose decisions never change moves the target reversals from 8 to 5.
  - Tie rules move them from 8 to 3 or 4, and the filter count from 13 to 10 or 11.
  - A reversal is any sign flip of unrounded differences. No test checks whether the pair was distinguishable on 5,700 items, and there is no noise floor.
  - The GSM8K narrative ("led by five", "cut to two", "a tie", §6.2, p.7) is on margins of 2–5 questions out of 1,209–1,319. It has no paired test.
- W3 [MAJOR] (§1, §5.2, Table 4, App. A p.15, App. B.5 p.20, Ethics pp.9–10) The estimand of "more responses receiving credit" mixes policy with artefact, and validity is untouched.
  - 189 of the 621 multi-target gains come from five accept-all items, and 149 of them arise only from EvalScope's fallback on four unparseable prose annotations. The abstract's +3,004 includes these.
  - No validation of the proposed keys is offered. The only attempt, the rating forms, was discarded for provenance problems.
  - The paper says it leaves validity open, which is fair. But "gain" and "credit" then read as directional, and the 3,721 / 1,338 / 1,841 split of model choices is never discussed as even a weak, non-authoritative signal.
- W4 [MAJOR] (§6.1, Table 7, App. A, Tables 13–15; pp.6–7, 12–16, 26–30) The census is descriptive, and the identification behind its numbers is weak.
  - "Created after the reference date" is a coarse proxy for exposure to the correction.
  - Entry counts are not reconciled in one flow: 129 audited, 125 applicable, 52 post-release, 47 Other, 120 other copies, 121 copy rows and 127 included.
  - Pair-level percentages (99.9% of 2,613 pairs; 99.6% of 21,893) pseudo-replicate 100 items across copies and up to 29 configurations. For example, 87 of 94 "fwd" pairs come from 3 IDs inherited by ProX.
  - There is no baseline for what a copier who consciously applied the correction would show.
  - The abstract is silent on the census, and some claims lack a base rate in the body. "Global-MMLU-Lite lacks all 100" (p.7) is explained only in App. A (p.14), where 66 of 100 fall outside the English annotated pool.
  - Figure 3's extracted text ("fix kept in 2 of 6" with a ✓ on the ok-only filter) suggests deletion is counted as carrying a fix, which §5.1 explicitly distinguishes. This is ambiguous because of the extraction.
- W5 [MAJOR] (§5.4, §5.5, §6.2–6.3; pp.6–7) External validity of the score effects is thin.
  - The Redux panels use 2023–24 base-model log-likelihood predictions. They use a first-maximum tie rule on 3.3% of vectors (12,886/393,300, p.20).
  - The only realistic multi-task pipeline run is one checkpoint with letter-constrained scoring. Its −2.93 pp input effect has no replicates or paired uncertainty.
  - The GSM8K, MMLU-Pro and public-score checks are each two models or two checkpoints from one archive.
  - The Limitations section says as much, but the abstract does not.
- W6 [MINOR] (§5.3, App. B.1 p.18, B.4 p.20) The effect is concentrated. Omitting virology cuts the target shift by 46%. In the GPT-4o HELM check, virology contributes 25 of the 48 net single-key gains. "Benchmark-level" statements should carry this caveat in the headline.
- W7 [MINOR] (App. C, Table 17, Limitations; pp.9, 23–24, 31) The matcher for five undocumented translations exceeds the paper's own 5% false-link budget (6.4–10.0% in deletion tests, 7.1% in Table 17, 21.2% on the 10-option transfer). τ = 0.65 is tuned on one language, and the 20% deletion rate is arbitrary. A false link makes an absent item look present. The authors flag this and set Arabic aside, which mitigates it. The errata-lint evaluation (B.6, p.21) uses a reference that shares IDs and position evidence with the methods under test, so it is not independent.
- W8 [MINOR] (Intro p.1, App. A p.14, B.1 p.16) "Match byte for byte" is stated as a property of what both tools loaded. The evidence is a hash match of a later local snapshot after a network timeout. The public-run logs "do not identify the dataset revision". The ModelScope source is not pinned.
- W9 [MINOR] (whole paper, esp. pp.6–8, 16–23) The presentation depends heavily on appendices. "Other" and the Table 7 columns are not defined in the body. "errata-lint" first appears on p.8. Appendices repeat "after review" and "post-review" phrasing. About 31 personal copies are masked and the mapping is withheld (Table 18), so part of the census cannot be externally verified.

## Questions for the authors
1. Can you report model-level uncertainty and a noise floor? Please give family-clustered bootstrap intervals for the headline means, and for each reversed pair a paired test of the pre-correction margin. Please also state which of the 8/5/3/4 reversal counts you consider the result.
2. What do the headline results look like with the 149 fallback gains separated? Please also say whether any independent adjudication of the 100 replacements exists, even for a sample. If not, would you reframe "gain" as "credit under policy X"?
3. What is the census estimand? Please provide one flow table that reconciles 129, 125, 127, 121, 120, 52 and 47. Please give an expected-behaviour baseline, for example copies actually derived from Redux after its release. Please also say whether the conclusions survive using documented-ID links only.
4. Do the three-task contrasts hold for at least a few modern instruct models under native generation and extraction on full Redux? Alternatively, how large is the input effect across checkpoints, given that one model gave −2.93 pp?
5. How sensitive are the Abs and Match counts in Table 7 to τ over a grid and to the deletion rate? For five undocumented translations, what does the census show if only documented links are kept?

## What would raise your score
- Uncertainty-aware headline results. These would be family-clustered intervals, noise-aware reversal analysis, and abstract numbers that separate the fallback artefact from replacement-key effects.
- Some independent evidence on the replacement keys, or an explicit reframing as credit policy, plus a replication of the three-task contrast on several modern models under generation.
- A tighter census presentation: the estimand and one reconciled count flow in the body, link-threshold sensitivity, and an expected-behaviour baseline. Alternatively, move the census to a secondary role and focus the paper on the Redux trace and its two effects.

## Checkable issues
| ID | Page | Quote from the paper (≤20 words) | Problem |
|---|---|---|---|
| C1 | 1 | "Changing accepted answers on 5,679 shared questions changed 5,680 grading decisions" | The unit is missing. The 5,680 decisions are model–item pairs (69 × 5,679 = 391,851, Table 4). As written, it looks like more changes than questions. |
| C2 | 1 | "Regrading those choices added 76 hits and removed 18." | The antecedent is ambiguous. 76/18 (net +58) holds only for EvalScope's choices. Lighteval's choices give 75/15 (net +60) per Table 6 and App. B.3 (p.19). |
| C3 | 1 | "The Redux files that Lighteval and EvalScope loaded match byte for byte." | Support is a hash match of a locally fetched snapshot after a network timeout (p.14). Public-run logs "do not identify the dataset revision" (p.16). |
| C4 | 1 | "Filtering out 370 flagged questions changed accuracy by up to 2.13 percentage points." | Table 5 (p.5) gives a maximum of 2.139 (rounds to 2.14) on the matched set. The "up to" value depends on which set is used. |
| C5 | 6 | "Of the 47 Other entries, 31 preserve every inspected record." | "Other" is never defined in the body. It is implied as the 52 post-release entries minus the 5 Built, and is only enumerated in App. A (p.13). |
| C6 | 6 | "The 129 audited entries are repositories, files or groups of configurations." | Not reconciled with Table 12 (p.25), where Included rows sum to 127, with Appendix D's 121 copy rows (p.33), or with "120 other copies" (p.9). Units may differ, but this is not explained. |
| C7 | 25 | "Of 106 items flagged for a wrong key, 100 propose a different key." | The 106 figure appears only here. The six wrong-key flags without a different key are not placed in Table 1's 30/21/219 partition, and the main text states only 100 vs 270. |
| C8 | 15 | "Built on Redux: fix kept in 2 of 6" | Figure 3's extracted text seems to count the ok-only filter (deletion) as a kept fix, while §5.1 separates filtering from changing answers. Ambiguous because of the figure extraction. |