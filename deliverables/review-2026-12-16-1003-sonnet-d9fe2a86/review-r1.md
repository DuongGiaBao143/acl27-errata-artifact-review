OVERALL_MERIT: 3 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 4 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 3
PRESENTATION: 3
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.30

## Paper summary
The paper audits how proposed corrections to MMLU-Redux 2.0, which flags 370 questions (100 with a single proposed replacement key), reach evaluation scores, by tracing loaded data and passing all four letters through each native grader. The Lighteval and EvalScope tasks use identical files but grade them differently: Lighteval credits the original key, while EvalScope credits the replacement, accepts several answers on 30 items and rewrites options on 21. The third task, English lm-eval, instead loads a filtered copy that drops all 370 flagged items. With archived five-shot predictions from 69 Open LLM Leaderboard v1 models held fixed (100 more in an appendix), the authors separate a selection effect (mean +1.37, max 2.13 points) from an accepted-answer effect (mean +0.77, max 1.09 points; 5,680 changed decisions, net +3,004), then add a one-checkpoint Qwen2.5-14B run across the three tasks, a replay of public EvalScope, GSM8K and MMLU-Pro scores, and a Hub and harness census of about 129 entries across seven benchmark families, and they release an offline verifier and a copy-linting tool while recommending that papers report retained IDs, accepted answers and the aggregation rule.

## Strengths
- S1. The mechanism is verified at item level rather than inferred from code reading (§3.2, §5.1, App. B.1). The authors probe every letter A–D through each native scorer, and all 66,920 verdicts match the reconstruction. File-edit interventions show which field controls credit. This is strong evidence for a surprising finding: identical Redux files, opposite credit on all 100 single replacements.
- S2. The identification strategy is clean (§4.2, Tables 3–4). Predictions are held fixed, and selection is separated from accepted answers. The 5,330-item control gives identical verdicts for all 69 models. Gains and losses are accounted for exactly (4,342 gains, 1,338 losses, net 3,004 over 391,851 pairs), and I could re-derive these figures. The paper shows that net scores hide churn: two models have zero net change with 64 and 74 changed decisions, and the GSM8K totals stay tied while eight grades change.
- S3. The sensitivity work is extensive and candid (§5.3, App. B.4–B.5). It covers subject omission (virology concentration is reported), model-family regrouping, tie-breaking, the ten input mismatches and bounds for the 21 rewrites. A second 100-model panel was screened by a rule fixed beforehand.
- S4. Scoping is disciplined. The paper separates "which answer is credited" from "which answer is valid" and avoids prevalence claims. Limitations are explicit, and the Ethics statement discloses that rating forms of unverifiable provenance were excluded.
- S5. The paper is useful to practitioners. It gives a concrete reporting checklist (§7). The Qwen example shows a task-score comparison pointing the wrong way for the grading effect (§5.4). Releases are tiered by what can be reproduced (Table 18), with licence terms recorded.

## Weaknesses
- W1 [MAJOR] (§5.1–5.3, §7; pp. 4–8) The "grading decision" result rests on one benchmark and one mechanism: Redux's answer/correct_answer column pair across three harness tasks.
  - The magnitudes are modest. The target effect is +0.77 points (max 1.09). The filter effect is +1.37 (max 2.13). The 13 filter reversals involve under 0.6% of 2,346 model pairs.
  - The Redux card calls the annotations "suggestions" (§3.1). Lighteval's behaviour may therefore be a policy choice rather than a propagation failure, and no maintainer was asked (Limitations, p. 9).
  - GSM8K is two checkpoints from one archive, with a five-item lead (5/1,319 ≈ 0.38 points) that becomes a tie. MMLU-Pro is 14 items, and the reproduced leaderboard score moves 74.68→74.73 (§6.2–6.3).
  - The paper never shows a published comparison, ranking or headline claim that actually flips. The answer to "is correction propagation a practical problem?" is "a real ≈1-point discrepancy for one dataset". That is thin for ACL main.
- W2 [MAJOR] (§4.1, §5.2, §5.4; App. B.3–B.5; pp. 3–6, 19–20) The predictions limit what the magnitudes mean.
  - The 69 models are a hand-built convenience list of 2023–24 log-likelihood runs with an unknown construction rule (App. B.4). The 100-model extension comes from the same archive.
  - The target effect depends on how often a model picks the proposed key versus the published one (3,721 versus 1,338 of 6,900 replacement choices). That should vary with capability and with generative or chain-of-thought decoding. The abstract's "up to" maxima are panel statistics.
  - The Qwen2.5-14B run is a single checkpoint with constrained letter scoring. Its −166 (−2.93 points) input contrast bundles wording, chat template and answer boundary (§5.4, Limitations). It is quoted in the abstract without that caveat and says little about corrections.
  - Ties are frequent: 12,886 of 393,300 likelihood vectors (≈3.3%, App. B.5) have multiple maxima. The cause is not explained. Reversal counts move from 8 to 3 under a different tie rule.
- W3 [MAJOR, for the census as a contribution] (§6.1, App. A, Tables 7, 12–15; pp. 6–7, 12–14, 25–30) The census estimand and opportunity set are weakly defined.
  - "Post-reference" copies are defined by Hub creation date against coarse family dates. The frame is a family-name search (top 60 or 200) with 30-day downloads that include training use.
  - Of the 47 "Other" entries, 27 are MMLU mirrors or translations, and 31 of the 47 preserve every record. Most of these copy MMLU, not Redux, so "original state" is not clearly a propagation failure. The paper itself says dates show neither exposure nor intent (p. 7).
  - The five undocumented translations rely on a matcher whose false-link rate (6.4–10.0%) exceeds the authors' own 5% budget (App. C). The Arabic match is the only non-inherited match.
  - There is no use-weighted denominator, so the census cannot tell a practitioner how likely a given score is to be affected. It is only loosely connected to the grading audit and gets about one page in the body.
- W4 [MINOR] (§4.2, §5.3, App. B.5; pp. 3, 5, 20) Statistical reasoning is thin. Means and "Sw." counts carry no intervals or tests. A reversal counts for any nonzero unrounded difference with opposite sign, including trivially small ones. Models share questions and checkpoints (acknowledged). With fixed predictions the panel quantities are exact, but inference to models in general is not addressed beyond sensitivity checks.
- W5 [MINOR] (§7, App. B.6, App. C; pp. 8, 21–24) The "tools for auditing new copies" claim is only partly supported.
  - The direct join beats errata-lint (2,596 versus 2,335 edits matched), and the reference shares matching evidence with the methods.
  - There is no bilingual validation. The default τ = 0.62 produced a wrong deletion, and false links reached 21.2% on the MMLU-Pro→ProX transfer.
  - The lint tool is described mainly in appendices. The more portable idea, the four-letter acceptance probe, is not packaged as a harness-agnostic utility, and its manual cost per new benchmark is not stated.
- W6 [MINOR] (§4.2 "Analysis history", App. B.1, B.4, B.8, Limitations; pp. 3, 9, 16–23) Much of the evidence was added retrospectively or after review. Case studies were found by targeted search (App. B.2), and the Fig. 1 example was "selected to illustrate a score change" (App. A). The grader behaviour is version-fragile. EvalScope 1.9.0 mis-accepts all four letters on two international-law items (net 3,033 versus 3,004; App. B.1), and the body does not mention this. Results are a snapshot of pinned commits.
- W7 [MINOR] (Abstract, §6.1, Table 7, §7; pp. 1, 6, 8) The body is not self-contained.
  - "Other" and "Built" are never defined in the body, and the Table 7 column codes appear only in the caption. "Other" (47 entries) versus "other copies" (120, p. 9) collide.
  - errata-lint appears on p. 8 without a description.
  - The abstract ends with seven numbers on different denominators.
  - The reporting-entry box with hash prefixes uses space that definitions need.
- W8 [MINOR] (Ethics, Table 18; pp. 9–10, 33) Verification is partly authors-only. Model responses and prompts are withheld, personal repositories are masked, and the census mapping is private. The Ethics statement says rating forms were excluded because provenance could not be verified and items were once sent to external providers. This is handled responsibly. It also means no human validation of any proposed key exists (Limitations), and the "historical vote IDs" in the kit are unexplained.

## Questions for the authors
1. Table 15 lists 11 correction-specific tasks (gsm8k_platinum, humaneval_plus, mbpp_plus and others). Did you run the native acceptance probe on any besides the three Redux tasks? If those tasks credit the corrected answers as intended, say so. If any diverge, quantify the divergence.
2. What do the target and filter effects look like for current instruction-tuned or reasoning models, with fresh predictions or archived ones? How does the share of choices matching proposed versus published keys change with accuracy?
3. Have the Lighteval, EvalScope or lm-eval maintainers, or the Redux authors, confirmed whether crediting `answer` or `correct_answer` is intentional? If it is a design choice, what do you advise evaluators to do?
4. Of the 52 post-reference entries, how many derive from Redux or Platinum, as opposed to MMLU or GSM8K, and so should carry a fix under any reasonable policy? Can the census be restricted to entries with evaluation use (harness tasks, or downloads excluding training)?
5. Can the Qwen input contrast (−166) be decomposed by fixing the prompt template across graders? Can you give paired intervals (for example bootstrap over items and subjects) for the mean shifts and reversal counts?

## What would raise your score
- Evidence of generality: a second benchmark and harness pair with a quantified fixed-prediction divergence, or one case where a published ranking or claim changes.
- Fresh predictions from a few modern models, generative as well as likelihood-based, with uncertainty estimates for the effects and reversals.
- A self-contained body that defines the census population and a use-weighted denominator, and either narrows the tool claims or evaluates the tool independently of the shared reference. Maintainer confirmation of intent would also help.

## Checkable issues
| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---|---|---|
| C1 | 6 | "Five derive directly from updates (Built)." | Table 15 (pp. 28–29) lists six "built on correction" rows: four Redux copies, ellamind GSM8K and LumiOpen goldenswagx. The GoldenSwag row carries the below-threshold mark. The body does not say which row is excluded. Fig. 3 uses a separate "2 of 6". Unclear, not proven wrong. |
| C2 | 9 | "78 maintainers for the 120 other copies" | Population sizes 129 and 125 (§6.1), 120 (here), 121 (App. D "121 copy rows") and 52 and 47 (Table 7) are not reconciled. "Other" (47 entries) and "other copies" (120) are different populations with near-identical wording. |
| C3 | 5 | "Equal weighting of 18 model families gives +1.02 and +0.64 on all subjects." | App. B.4 gives equal-group means only for 17 groups (+0.976, +0.624) plus one-per-family ranges. I could not find the 18-family means. |
| C4 | 5 | "Two models show zero net target change despite 64 and 74 individual decisions changing" | These two models are in the 100-model panel (App. B.4, p. 20), but the sentence does not say so. Read against §5.2 ("all 69 models gain credit"), it looks contradictory. |
| C5 | 7 | "matches one proposal under automated alignment" | Table 14 (p. 27) shows 4 forward-keyed pairs for undocumented translations. The units (pairs versus distinct IDs) and the link to the single Arabic match are not reconciled. Unclear. |
| C6 | 15 | "99.9% of 2,613 pairs keep their parent's key state across 30 documented edges" | The 2,613 pairs and 30 edges do not map to Tables 13–14 (21,893 wrong-key pairs, 58,365 no-key pairs, 42 copies). The denominator is untraceable. |
| C7 | 25 | "Of 106 items flagged for a wrong key, 100 propose a different key." | §3.1 and Table 1 account for 100 single replacements and 270 other flags. The six remaining wrong-key flags and their Table 1 group are never stated. |
| C8 | 9 | "The kit retains historical vote IDs for compatibility with earlier tool settings." | The body never describes voting. The term is used before it is defined, and the reader cannot tell what was voted on. |
| C9 | 1 | "Changing accepted answers on 5,679 shared questions changed 5,680 grading decisions" | This is not an error: 5,680 = 4,342 + 1,338 model–item pairs out of 391,851. The near-identical numbers and the missing unit (pairs versus questions) invite misreading in the abstract. |