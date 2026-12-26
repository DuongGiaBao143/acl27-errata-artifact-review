OVERALL_MERIT: 2 (Weak reject)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 2
PRESENTATION: 2
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.2

## Paper summary
The paper asks whether published benchmark corrections reach public copies and evaluation-harness graders. It has four parts. First, it rescores archived MMLU predictions from 69 Open LLM Leaderboard models under the MMLU-Redux policies of lighteval, lm-eval and EvalScope. Item filtering moves accuracy by up to 2.13 points, and the choice of accepted answer moves it by up to 1.09 points on a common 5,679-item set. Second, it runs a curated Hugging Face census across seven benchmark families: 129 eligible copy entries and 45 harness tasks. No default task loads corrected data, and among 47 post-release copies the only positive is an ambiguous subset, Global-MMLU-Lite. Third, two LLMs adjudicate Redux's 100 proposed key changes and jointly uphold 68; the paper bounds the full-MMLU effect at 0.48 points for relabelling and about 2.1 for relabelling plus drops. Fourth, it releases 9,618 item-level patch records and `errata-lint`, a linter that matches copies to records and writes candidate patches. The linter is evaluated on seven translated copies, in controlled ID and option corruptions, and against encoder-retrieval and ID-join baselines.

## Strengths
- S1 The problem matters and gets too little study. The paper shows concretely that the name "MMLU-Redux" does not identify how a score was computed. Fixing predictions isolates the grading decision, and the constant-predictor runs (Appendix A, p.18) trace which field each harness actually reads. Table 3 (p.6) gives a clean decomposition. The recommendation to report data revision, item filter and accepted answers is practical.
- S2 The census is careful and transparent. It logs a decision for every candidate (247 rows, Table 10), pins commits, assigns typed lineage edges, and does not treat absence as adoption: it credits only excess removal of flagged items, with Holm adjustment (§3.4, Appendix A). Many sensitivity analyses are reported (Table 6, the common removal test, the subset-aware rule). The paper is unusually candid about post-hoc choices: the subset-aware threshold, the ±1-point margin, and the gate designed after seeing errors.
- S3 Score impacts are bounded arithmetically (r/N, and the CLEAN bound in Appendix B, p.20) instead of being overstated. Ranking changes are compared with difficulty-matched placebos (§5.4, p.7–8).
- S4 There is useful multilingual lineage evidence. Global-MMLU inherits the reordered MMMLU world-history rows as IDs, and key-free content matching finds this documentation error independently (§5.2, p.7; Appendix C, p.31–32). Option alignment is shown to be essential under permuted choices (Tables 21–22).
- S5 The resource contribution is concrete: patch records mapped to CVE, CSAF, VEX and OSV (Table 16), and a linter with refusals, dependent-field blocking and byte-level checks on unchanged rows (Appendix B, p.28). The tiered reproducibility statement (Table 28) is honest about what is withheld.

## Weaknesses
- W1 [MAJOR] (§5.5, p.8; Appendix B, p.22–27; Limitations, p.9) The patch-precision evidence is not independent of the methods it evaluates. The "automated reference" for the seven held-out copies uses the documented Global-MMLU ID or MMMLU row position whenever subject-level key agreement is at least 99% (p.25). It is therefore essentially the direct ID join plus a sanity check, so the ID join's 2,372 correct edits are close to circular, as the paper concedes on p.26. For Chinese and Korean, the reference "reuse[s] the matcher's multilingual vectors" (p.24), and the second reading is AI-assisted. The gate was designed after errors on the same copies were known (p.23), and the component comparison was run "after examining the seven copies" (p.26). Only the choice of languages was made before seeing outputs. In the end there is no independent, verified human ground truth for any translated patch, and the Italian global_facts/64 case (p.8, p.23) shows that every automated check can accept a wrong-meaning edit.
- W2 [MAJOR] (§1, p.2; §5.2, p.7; Tables 17–18, p.23–24; Table 22, p.27) The ID baseline is a straw man, and the misdirection claim rests mostly on synthetic data. ID-only "assumes canonical option order" and has no key or anchor sanity check (p.24), yet the paper's own reference applies a 99% per-subject key-agreement check, and §6 recommends storing anchors. An ID join with that check and option-text alignment would plausibly abstain in the stale-row condition (165/170 wrong) and avoid the 11 wrong-option edits after permutation. It is not evaluated. On natural data, ID-only made only one wrong-question edit per Chinese copy and none per Korean copy (Table 18). By the paper's own account, ID or position "remains best while IDs and option order hold" (p.27). Contribution 3 ("We show how inherited identifiers can misdirect patches", p.2) therefore overstates the natural evidence. The retrieval baselines are also handicapped:
  - The encoders get no exact-hash or MinHash prefilter.
  - The thresholds come from German F1, and the linter's selected τ=0.45 is "the lowest value on its grid" (p.27).
  - The linter's lead is 2.9–5.8 correct edits per 100 requests, with intervals that "treat thresholds and copies as fixed" (p.27), and it comes with 6 harmful edits against 3 for the ID join.
- W3 [MAJOR] (Ethics, p.9–10; Appendix B, p.25–26; Appendix D, p.33) The archived rating forms have unresolved provenance, and the paper still reports them. All 276 ratings were blank at 00:27 and filled by 00:29:34, with complete agreement between paired forms. The project log contains an AI assistant's preferred labels, and one key label changed to that preference. The consent register's dates conflict with the packet files. The authors disclose this and do not use the forms as validation, which is to their credit. Still, these numbers should not appear in a submission, even as "sensitivity ranges" (Tables 20 and 27). The AC/ethics chairs may want to be aware of this. The practical consequence is that the paper has no human validation of the 68 keys or of any translated patch.
- W4 [MAJOR] (§5.5, p.8; Appendix B, p.22–23, p.25; Appendix C, p.30–31) Operational behaviour, abstention and multilingual coverage are under-reported in the body.
  - In Yoruba, 169 of 234 skips (160 with no accepted link, p.25) mean the linter abstains on roughly half of the 341 requests. The body never says this.
  - The held-out copies are all Global-MMLU/MMMLU, which have documented IDs; that is exactly the setting where the paper recommends joining on IDs.
  - Where the linter is actually needed (undocumented translations), the cascade's false-link rate is 6.4–10.0%, above the 5% budget. Fourteen translation candidates are not linked at all (p.3, Table 10). There is no ground-truth precision for either group.
  - Three thresholds coexist: the shipped CLI default of 0.62, the frozen 0.65, and the tuned 0.45. At 0.62 a Hindi wrong-question edit appears (p.23, p.27).
  - The default candidate copy "also holds the REVIEW edits," so users "must filter on the decision" (p.23). This default makes it easy to apply unreviewed edits.
- W5 [MAJOR] (§3.4, p.4; §5.1, p.5–6; Table 2, p.5) The uptake headline mixes things that are not comparable, and much of the result is expected.
  - Of the 47 Post copies, 27 are MMLU copies. For those, Redux's fixes live in a field its own card calls a "suggestion" (p.3), so "carrying" requires a loader to override the published key.
  - Another 8 are successor benchmarks (EvalPlus, GoldenSwag). Arguably these are different benchmarks, not errata; GoldenSwag removes about 85% of items through validity filters.
  - The carrying rule credits deletion as carrying a relabel. fxmarty and lm-eval English score 100/100 on wrong-key fixes purely by removal (Table 4, p.7).
  - Only 14 copies had a downloadable corrected dataset (p.5), and "Post" uses repository creation date as a coarse proxy.
  - The finding that defaults stay frozen matches the comparability practice the paper itself endorses (§6).
  - Real-world use rests on download counts that include training use, plus one evaluator's log collection (Swiss AI, p.6, p.30). Which version papers actually report was not counted (p.9).
- W6 [MINOR] (§5.2, Table 3, p.6) The headline 2.13-point gap is largely denominator arithmetic: dropping 370 flagged, harder items. It is computed on archived lm-eval 5-shot predictions from 2023–24 models, not on real runs of each harness's prompts. The scope (one benchmark) is narrow for an abstract-level claim.
- W7 [MINOR] (§3.5, p.4; Appendix D, p.32–33) The LLM adjudication is weak evidence, though the paper says so.
  - The prompt frames the choice as two reviewers disagreeing.
  - The tie-breaker comes from Haiku's model family.
  - The choice of Codex is justified with GPQA scores at xhigh reasoning effort, but the study ran it at low effort.
  - In the hard control, both adjudicators chose the distractor on 2 of 14 items (CI up to 43%).
  - The upheld set closely tracks strong-model preference (2,769 vs 672 picks).
  This weakness is minor only because the score effects are bounded arithmetically.
- W8 [MINOR] (whole paper; body p.1–8 vs a 37-page appendix) Presentation is very dense and split across four loosely connected studies. Core definitions (the carrying formula, τ, the gate, the AUTO/REVIEW semantics) appear only in appendices. Multiple sensitivity variants make the headline counts hard to follow. Figures 1–3 are not visible to me: I relied on captions and Table 2, and some caption text in Figure 1 is garbled in extraction.
- W9 [MINOR] (Appendix E, Table 28, p.44) Reproducibility of the study's results is limited. Tier 3 withholds masked repository names, per-item ledgers, model outputs and transcripts. Tier 1 stores "five rescoring results and two opportunity counts" as values. Hydration "does not rebuild the audited snapshots". The archived vectors and some local models lack recorded revisions (p.25, p.45). A reader cannot independently recheck the patch-precision or census verdicts for masked copies.

## Questions for the authors
1. Can you provide a blind, timestamped evaluation of translated patch precision by bilingual human raters, at least on the 110-pair sample, using a reference that does not share IDs, positions or BGE-M3 vectors with the evaluated methods? Will you remove the forms of unresolved provenance from the paper?
2. How does an ID join perform in the stale-row and permuted conditions (Table 17) if it uses the same ≥99% per-subject key-agreement check as your reference, plus option-text alignment? If it matches the gate or linter there, what is the linter's added value on copies with documented IDs?
3. Given that 225/236 Chinese and 150/237 Korean world-history rows moved and Global-MMLU inherits them as IDs, why did ID-only produce only one wrong-question edit? How many flagged items fall in those rows? Is there any natural copy where ID joins misdirect more than one patch?
4. What are the per-language abstention and precision rates of the shipped default (τ=0.62) on the five undocumented translations and on low-resource languages such as Yoruba? Which threshold do you actually recommend to practitioners?
5. Under a key-only carrying rule, where deletion does not count as carrying a relabel, and excluding the successor benchmarks, what are the Built, Fix and Post counts?

## What would raise your score
- Independent human validation of translated patches, plus removal of the unresolved-provenance rating forms.
- A fair ID baseline (key/anchor check plus option alignment), natural-data evidence of ID misdirection, and per-language abstention and thresholds reported in the body.
- A tighter body: move the carrying definition, τ and the gate into §3/§5, and cut or condense secondary analyses so the main claims and their evidence are self-contained.

## Checkable issues
| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 6 (vs 39) | "lighteval used the published key throughout and EvalScope used every proposed replacement" | Table 13 (p.39) lists the EvalScope mmlu_redux task at 95% carried and 25% over all records. That matches the earlier 95-change Arrow replay (p.18), not the 100/100 and 100/373 (26.8%) in Table 4 (p.7). |
| C2 | 39 | "OpenCompass mbpp_plus (file)" | Table 13 gives this file 5% credit, while "OpenCompass mbpp_plus (task)" gets 100% and counts toward Fix 3/3. It is unclear how the task carries MBPP+ if the file it presumably loads does not; the data source needs explaining. |
| C3 | 8 | "It helps when IDs fail: with stale row numbers the join made 165 wrong edits out of 170" | Table 17 (p.23) shows the gate writes 0 AUTO edits here (626 sent to review), while the linter alone writes 599 with 0 bad. "Helps" holds only relative to the naive ID join. |
| C4 | 8 | "With one threshold rule for all systems, errata-lint made 2,289 correct and 6 harmful edits." | The same section reports 2,138 correct edits at τ=0.65. The body does not say that 2,289 uses τ=0.45, which is the lowest grid value (p.26–27). |
| C5 | 8 | "On seven translated copies (2,387 requests, τ = 0.65)" | τ is used in the body but defined only in Appendix C (p.30). The shipped CLI default is a different value, 0.62 (p.23). |
| C6 | 2 (vs 24) | "We show how inherited identifiers can misdirect patches." | On natural copies, ID-only made 1 wrong-question edit per Chinese copy and 0 per Korean copy (Table 18). The large error counts come from synthetic stale-ID conditions (Table 17). |
| C7 | 32 | "At xhigh reasoning effort, Codex scored 91.5% on GPQA Diamond" | The study ran gpt-5.3-codex at "reasoning effort low" (p.32), so the cited benchmark does not justify the configuration actually used. |
| C8 | 7 | "covers 91% of documented items (85% in the worst configuration)" | I could not find these coverage figures in Appendix C or Tables 25–26, which report agreement (98.9%) but not coverage. |
| C9 | 1 | "gives zero before errata-lint patches the key and one afterwards" | `errata-lint` is used before it is introduced (contributions, p.2). |
