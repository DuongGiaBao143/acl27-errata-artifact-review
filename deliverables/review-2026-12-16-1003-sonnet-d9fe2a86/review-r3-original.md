OVERALL_MERIT: 3 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 4 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 3
PRESENTATION: 3
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.30

## Paper summary
The paper follows the MMLU-Redux 2.0 corrections from the source records into three harness tasks: Lighteval, EvalScope and English lm-eval. The tasks load the same data but handle the corrections differently. Lighteval grades against the original key. EvalScope credits the 100 proposed single replacements, accepts several answers on 30 items and rewrites options on 21. English lm-eval loads a copy that has dropped all 370 flagged items. Using fixed archived predictions from 69 Open LLM Leaderboard v1 models, plus a 100-model extension, the authors separate a filtering effect (mean +1.37 points, max 2.13) from an accepted-answer effect (mean +0.77, max 1.09 on 5,679 shared items). They decompose the 5,680 changed decisions into gains and losses. The paper adds a Qwen2.5-14B three-task run, replays of public EvalScope scores, a two-checkpoint GSM8K case study and an MMLU-Pro revision case. It also adds a census of benchmark copies with a lineage matcher and a patching tool ("errata-lint"), most of which is in the appendices.

## Strengths
- S1. The central trace is well controlled and checkable. It passes A–D through each native scorer (66,920 verdicts), edits the original-key and correction fields separately, and uses a 5,330-item control with identical verdicts. The loader finding is a real operational insight: raw Arrow integers would have yielded 95 replacements instead of 100 (§3.2, p.3).
- S2. The gain/loss decomposition (Table 4, Table 6, Table 8) shows that equal net scores can hide many changed decisions. Two models show zero net change despite 64 and 74 decisions changing. I recomputed about 25 derived numbers: 3,721+1,338+1,841 = 6,900, 3,004/391,851 = 0.7666, the 166/60/58/108 Qwen reconciliation, the GSM8K counts, and the 74.68/74.73% MMLU-Pro figures. They reconcile.
- S3. The sensitivity work is unusually thorough and candid. It covers subject omission (virology), model-family weighting, a pre-specified 100-model extension, tie handling, subject-weighting conventions, bounds on the 21 option rewrites and the ten input mismatches. The paper also states which analyses were added retrospectively (§4.2, p.3).
- S4. The framing is useful to practitioners. It gives a reporting-entry template and a "locate the disagreement" procedure (§7, p.8). It documents tiered reproducibility, terms and licences (App. D), and keeps validity of the corrections out of scope.
- S5. The provenance observations bear on multilingual evaluation. English lm-eval and its Spanish task treat the same Redux annotations differently. Global-MMLU-Lite lacks all 100 replacement items. MMLU-ProX inherits only three keys from MMLU-Pro. Unresolved links are reported rather than forced.

## Weaknesses
- W1 [MAJOR] (§4–5, pp.3–6; §5.4 p.6; Limitations p.9) The significance of the grading effects is narrower than the title ("NLP Benchmarks") implies.
  - The grading evidence comes from one benchmark and three tasks.
  - The main panels are 2023–24 five-shot likelihood outputs. The 69 models are a hand-built convenience list whose construction rule is "unknown" (App. B.4, p.19), with accuracies of roughly 20–80% (Fig. 2).
  - Effects are modest: mean +0.77/+1.37, and only 8/13 strict reversals among 2,346 pairs (<0.6%). The abstract and conclusion lead with "up to" maxima.
  - The only modern-ish run is one Qwen2.5-14B checkpoint, constrained to A–D. Its Lighteval-vs-EvalScope contrast bundles wording, chat template and the "ANSWER:" boundary (p.6; App. B.3).
  - GSM8K (two checkpoints, one archive) and MMLU-Pro (two model files) are case studies, not evidence of prevalence.
  - The paper never shows how many public Redux numbers came from each policy, or from which EvalScope version.
- W2 [MAJOR] (§7 p.8; App. B.6 pp.21–22; App. C pp.23–24; Table 17 p.31) The lineage matcher and patch tool are advertised as contributions in §1 but are under-validated, and the body barely describes them.
  - The patch-audit reference is not independent. It uses the same documented IDs and row positions as the direct join, and it infers option order from subject-level key agreement. The paper concedes that a shared error counts as agreement.
  - The direct join (2,596 matching edits) beats the linter (2,335). No denominator is given. I infer 7×373 = 2,611, which would be about 99.4% versus about 89.4%.
  - I found no breakdown by AUTO/REVIEW/SKIP, no AUTO precision, no abstention rate and no per-language numbers. The failures are anecdotal: Yoruba abstract algebra item 24 (B→C where the proposal says D), and a Hindi wrong deletion at the shipped default τ=0.62 (frozen τ=0.65).
  - AUTO marks ID-confirmed edits even where translated meaning drifts (Italian global_facts/64). The paper admits there is no bilingual validation, so wrong-question edits cannot be bounded.
  - The matcher's false-link rate (7.1% mean; 21.2% on 10-option MMLU-Pro→ProX) exceeds the authors' own 5% budget. τ is tuned on German only. Matcher evaluation (sw, ar, zh, ja) and patch audit (bn, hi, id, it, pt, yo) use different languages. Results are pooled over 5,700 queries, not the 373 flagged items that matter.
  - The baselines are not on equal footing. Exact hash and MinHash cannot work cross-lingually by construction. The three NN baselines appear to share one threshold (0.75), while the text says thresholds were "calibrated separately". F1 gaps of 0.5–2 points come with no variance.
- W3 [MINOR] (§6.1 pp.6–7; App. A pp.13–14; Limitations p.9) The census sampling frame and interpretation are weak for the claims made.
  - The frame is a Hub name query (top 60/200 by downloads) plus hand additions. It excludes script-loaded repos and some entries rely on embedding links.
  - "Absence" lumps deliberate subsetting (Global-MMLU-Lite) with failure to propagate. The 273 "no-key" flagged items are treated as drop records although Redux calls them suggestions.
  - Creation date versus a coarse "reference date" does not show exposure to a correction. Personal copies are masked and the mapping is private, so the census cannot be independently verified.
  - The census is a headline contribution but gets about one page of body text.
- W4 [MINOR] (Table 3 p.4; App. B.1 pp.18–19; App. B.1 p.18) Version and weighting dependence is underexplored.
  - Headline gaps use pooled weighting that no harness reports. B.1 gives 0.80 (Lighteval equal weights vs EvalScope count weights), 0.78 and 0.77.
  - EvalScope v1.9.0 and the pinned commit differ (3,033 vs 3,004 net gains; space-separated index parsing). The correction logic dates only from Aug 2025 (reference list).
  - No maintainer was contacted, so it is unclear whether the behaviours are intended.
- W5 [MINOR] (§1, §7, Ethics pp.9–10, App. B passim) Presentation and process clarity.
  - Many analyses are "added after review". The Ethics section refers to discarded rating forms and LLM "vote IDs" that are never described.
  - "Lineage frame", "Other", "no-key" and "106 items" are used without definition in the body.
  - Table 3/5/7 are very dense. The core evidence for the matcher and patcher lives only in the appendices.
- W6 [MINOR] (§6, Table 14 p.27) Multilingual coverage is thin where it matters.
  - The grading analysis is English-only. There is no score-level effect on any translated benchmark.
  - Ten eligible translations are "not linked" and four lack anchors, so translation conclusions rest on a subset.

## Questions for the authors
1. For the seven audited copies, what are the counts and precision for AUTO, REVIEW and SKIP edits? How many AUTO edits are semantically wrong when judged by a bilingual annotator, even on a small sample (including Yoruba and Hindi)? What changes at the shipped default τ=0.62?
2. Is there any reference independent of IDs and row position, such as shuffled copies with known mappings or human alignment? How does the matcher perform on the 373 flagged items alone rather than all 5,700 queries?
3. Do the grading contrasts persist for full generative or CoT pipelines of current models (even a handful) on all three tasks? Do pairwise rankings change beyond the 0.3–0.6% reversal rate?
4. Did you check whether EvalScope's use of `correct_answer` is intentional (docs, issues, maintainers)? How do releases before commit e2c6caf4 behave, and which version did public EvalScope Redux scores come from?
5. How robust is "31 of 47 preserve every inspected record" to other reference dates and to excluding the five embedding-linked entries? How many of the 47 plausibly serve evaluation rather than training?

## What would raise your score
- An independent (bilingual or human) precision, recall and abstention evaluation of links and patches on low-resource languages, at shipped defaults. It should compare against equally tuned ID/position and retrieval/reranker baselines.
- Evidence that the grading effects matter beyond the 2023–24 likelihood panels: modern generative runs, or a survey of which task and version produced public Redux scores.
- A body that centres the grading trace and states the census inference and scope precisely, with the tool claims either validated or demoted.

## Checkable issues
| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 25 | "Of 106 items flagged for a wrong key, 100 propose a different key." | The count 106 appears nowhere else. §3.1 splits 370 flagged items into 100 + 270, so the six wrong-key items without a different key are unexplained. |
| C2 | 9 | "The kit retains historical vote IDs for compatibility with earlier tool settings." | "Vote" procedures (and rating forms) are never described. The body only says "No model vote determines the targets", so the term is used without definition. |
| C3 | 6 | "Equal weighting of 18 model families gives +1.02 and +0.64 on all subjects." | App. B.4 (p.20) gives ranges and a 17-group mean (+0.976/+0.624) but not these 18-family values, so they cannot be traced. |
| C4 | 24 | "thresholds calibrated separately on German development data" | The same paragraph states one τ*=0.75 for all three NN methods. It is unclear whether the thresholds were tuned per method, which affects baseline fairness. |
| C5 | 21 | "2,596 edits from the direct join and 2,335 from the frozen linter matched this reference." | No denominator, per-language or per-decision (AUTO/REVIEW/SKIP) breakdown is given, so precision and abstention cannot be computed. |
| C6 | 21 | "The default CLI threshold of 0.62 also allowed a wrong deletion in Hindi MMMLU." | The shipped default differs from the evaluated frozen τ=0.65 and has a demonstrated wrong deletion, yet the default is not changed or flagged elsewhere. |
| C7 | 6 | "Two models show zero net target change despite 64 and 74 individual decisions changing" | The sentence follows the 100-model panel (B.4 attributes the 32/32 and 37/37 cases to it). p.5 says all 69 original models gain, so the panel is ambiguous. |
| C8 | 7 | "Only five concern error corrections, all in GSM8K." | The "remaining 14" include a TruthfulQA copy, and App. A (p.13) lists TruthfulQA as an error-fix family. The sentence seems to refer only to the 12 dated copies, but this is not stated. |