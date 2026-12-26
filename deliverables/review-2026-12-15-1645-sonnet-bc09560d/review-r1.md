OVERALL_MERIT: 2 (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: 4 (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 3
EVALUATION: 3
PRESENTATION: 2
RELEVANCE_TO_ACL: 4
P_ACCEPT: 0.25

## Paper summary

The paper examines what happens between a published benchmark correction and the score a harness reports, using MMLU-Redux 2.0 as its main case, where it traces the loaded data and passes every answer letter A–D through three pinned tasks (lighteval, EvalScope and English lm-eval) and finds they treat the same 100 proposed single-key replacements differently: lighteval credits the original key, EvalScope credits the replacement, and lm-eval loads a pre-filtered copy that drops them. On fixed archived five-shot predictions from 69 Open LLM Leaderboard v1 models plus 100 more, it separates a filtering effect (mean +1.37 pp, max 2.13) from an accepted-answer effect (mean +0.77, max 1.09; 5,680 changed decisions, net +3,004). It also replays two public EvalScope runs, a GPT-4o HELM archive, two GSM8K checkpoints and 14 MMLU-Pro key edits, and a bounded Hub census (129 entries, seven families) and a 38-page appendix (lineage matcher, patch linter, LLM adjudication) complete the work. The authors explicitly decline to say which credit rule is correct or how common each is.

## Strengths
- S1. The decomposition is clear and checkable: loaded copy, then retained set, then accepted answers (§3, p. 2–3). The A–D "native probe" reads real grader behaviour rather than inferring it from fields. It exposed a loader-type artefact that would have counted 95 replacements instead of 100 (p. 3). A 69 × 5,330 control shows zero verdict disagreement.
- S2. The accounting is careful, and I could reproduce its arithmetic. Examples: 3,721 + 1,338 + 1,841 = 6,900; 370/5,700 × 21.13 ≈ 1.37; 4,342 − 1,338 = 3,004. The gain/loss split shows that net scores hide churn: 5,680 changed decisions, and two models show zero net change despite 64 and 74 changes (p. 5–6).
- S3. Several replays tie to public artefacts and reproduce reported numbers: HELM GPT-4o at 84.00%, all 684 EvalScope grades, and the MMLU-Pro 14-key revision including a cache-reuse behaviour (p. 6–8).
- S4. Reproducibility and honesty are strong: pinned commits and hashes, an offline verifier, and tiered release (Table 29). Limitations are candid, including that no validity claim is made for the proposed keys.

## Weaknesses
- W1 [MAJOR] (§1, §5, §7, pp. 1, 4–8; Limitations p. 9) The grader-level evidence is narrow and is a what-if decomposition, not an observed harness gap.
  - The three-way grader trace exists for one benchmark, MMLU-Redux. The rest is 14 MMLU-Pro keys, one GSM8K archive with two checkpoints, and a census that scores nothing. The title says "NLP Benchmarks".
  - The headline effects use archived 2023–24 log-likelihood choices, not outputs from the three pipelines. The authors concede there is "no public comparison of all three exact configurations on the same responses" and that prompts and extraction may differ (p. 9).
  - Effects are modest: mean +0.77 and +1.37 pp, with 13 of 2,346 pairs reversing. Their size depends on how often a model picks the replacement (62% vs 41% across ability thirds, App. B.6, p. 29).
  - Recent models appear only in two 342-item EvalScope logs and one GPT-4o replay. I cannot tell whether a practitioner comparing published Redux numbers across harnesses would see this gap above prompt and extraction noise.
- W2 [MAJOR] (§4.1, §5.3, Table 3, pp. 3, 5–6; App. B.3–B.4, pp. 20–22) The panel and aggregation are weak for headline use.
  - The 69-model list is hand-built and "its construction rule … is unknown" (p. 20). It is dominated by Llama (16), Qwen (10) and Mistral (10).
  - Family-equal weighting lowers the filter mean from +1.37 to +1.02 and the target mean from +0.77 to +0.64 (p. 6). One-per-family ranges are [0.78, 1.22] and [0.54, 0.73] (p. 20). The abstract's "up to 2.13" is a panel-specific maximum and is not labelled as such.
  - 12,886 of 393,300 likelihood vectors (3.3%) have tied maxima (p. 21). The first-maximum rule favours A, and changing it moves target reversals from 8 to 3. The body does not disclose the tie rate.
- W3 [MAJOR] (§4.2, Table 3, §5.3, pp. 3, 5–6; App. B.4, p. 22) The reversal counts have no noise reference. "Strict" reversals count any sign flip, including between near-tied models. No paired test or bootstrap says how many of the 13 or 8 pairs were distinguishable beforehand. App. B.4 says "We make no claim that the policy reversals … exceed chance," but the body carries no such caveat. The ranking relevance of the paper is therefore unquantified.
- W4 [MAJOR] (§6.1, Table 7, pp. 6–7; App. A, pp. 13–16) The census estimand and opportunity set are unclear.
  - "Created after a coarse family date" is a weak proxy for exposure. A copy of MMLU has no obligation to adopt Redux, whose card calls its annotations "suggestions". Many of the 17 "Old" MMLU entries are mirrors or personal copies (Table 15, pp. 38–40).
  - Table 7 mixes error corrections (Redux, Platinum, TruthfulQA) with stricter successors. GoldenSwag, for example, drops 8,517 of 10,042 items by validity filters (p. 14).
  - The frame (name query, top 60 by downloads) misses renamed copies, and 14 personal copies are masked, so counts are not independently reproducible.
  - "Global-MMLU-Lite lacks all 100 questions" is presented as an absence finding. App. A (p. 15) shows 66 of the 100 lie outside Lite's annotated sampling pool and 7 more lie in groups with no draws (Fisher p = 0.052; Pr(X=0) ≈ 0.04).
  - The MMLU lineage tracing overlaps with the concurrent Pasha (2026) note (App. C, p. 32). The distinct contribution is the grader trace, which the census does not support.
- W5 [MAJOR] (pp. 1–9; App. pp. 13–46) The body cannot carry the paper.
  - Table 7's columns and the groups "Built", "Other" and "Successors" are defined only in captions or by inference. "Platinum" (p. 2), "errata-lint" (p. 8) and "C LEAN" (p. 9) are used without definition.
  - Limitations (p. 9) discusses analyses never presented in the body: LLM adjudication, a translation probe, local ≤7B models, GPU nondeterminism (172 of 5,703 predictions), and a matcher whose false-link rate exceeds its own 5% budget.
  - The appendix reads as three further studies (lineage matcher, patch-linter evaluation, LLM adjudication). Many elements are post hoc: "added after review" (pp. 20, 31), a margin "set after seeing the estimates" (p. 9), a gate designed "after errors … were known" (p. 24).
  - The "Analysis history" paragraph (p. 3) reads as a changelog. A reader cannot tell which results are the claims.
- W6 [MINOR] (§3.1 p. 2; §7 p. 8; Ethics p. 10; App. D pp. 33–34) Neither credit rule is validated. The only evidence is AI-based: LLM adjudication (68–79 of 100 supported) and AI-assisted readings of 196 patch cases (p. 26). The Ethics statement says human rating forms were excluded because their provenance could not be verified. That is appropriate, but it leaves no human-verified ground truth. It also weakens the advice to "choose one policy in advance".
- W7 [MINOR] (§5.4 p. 6; §6.2 p. 7) The GSM8K and public-score replays illustrate more than they establish.
  - The strict-extraction lead is five answers of 1,319 (0.38 pp) between adjacent checkpoints of one run. The strict-vs-flexible flip is unrelated to corrections, yet §7 generalises it.
  - The −1.46 pp result is 5/342 on two runs sharing sample and configuration. The logs do not identify the dataset revision (p. 18), and the abstract's "each" suggests two findings.
- W8 [MINOR] (§5.1 p. 4; Limitations p. 9) Behaviour is pinned to specific commits, for example EvalScope correction logic "since 2025-08-25". The paper does not say whether any harness documents its rule or whether maintainers see the divergence as a defect. Crediting the original key may be intentional given "suggestions". Maintainer contact was deferred (p. 9), so the practical value is uncertain.

## Questions for the authors
1. Can you run the three pinned tasks end to end, with native prompts and extraction, on a few current models? How much of the observed Redux gap is explained by key policy rather than prompt or extraction?
2. How many of the 13 filter and 8 target reversals (and the 100-model equivalents) involve pairs significantly separated beforehand, by paired bootstrap or McNemar? What are the abstract's headline numbers under family-equal weighting?
3. Does any harness document which field it credits? Did behaviour change across releases? What evidence is there that the divergence is unintended?
4. Can public Redux results (papers, leaderboards, or the EEE datastore you used for GSM8K) be tied to a harness and version, to show real exposure to the +0.77 and +1.37 pp gaps?
5. Which Table 7 findings survive if the opportunity set is limited to copies that claim to track the update? Subset-sampling absences, such as Global-MMLU-Lite, would be reported separately.

## What would raise your score
- Harness-native end-to-end results on current models that decompose the observed Redux gap into key policy and prompt/extraction, with significance-aware reversals and family-weighted headline numbers.
- A refocused, self-contained body: the Redux trace, replays and a minimal census with a defined estimand. The lineage matcher, linter and LLM adjudication would be cut or moved to separate work, and the title narrowed to the evidence.
- Evidence of practical exposure (published results by harness and version, or maintainer confirmation), or a second benchmark traced at the grader level.

## Checkable issues
| ID | Page | Quote from the paper (≤20 words) | Problem |
|---|---|---|---|
| C1 | 1 | "Changing accepted answers on 5,679 shared questions reversed 5,680 grading decisions" | The unit is unstated. 5,680 counts model–item pairs (69 × 5,679 = 391,851, Table 4, p. 5), so the sentence reads as more reversals than questions. |
| C2 | 1 | "Two tasks loaded identical MMLU-Redux 2.0 files" | Identity was verified by SHA-256 only for a local ModelScope snapshot used after a network timeout (p. 3; App. A, p. 16). It was not verified for the live repository, and the public runs do not record the revision (p. 18). |
| C3 | 2 | "three MMLU items rejected by Platinum (Vendrow et al., 2025) outside Redux" | "Platinum" is used before it is introduced. It is described only on p. 7 and in App. A (p. 13). |
| C4 | 6 | "Equal weighting of 18 model families gives +1.02 and +0.64 on all subjects." | App. B.3 (pp. 20–21) gives 17-group equal means (+0.976, +0.624) and one-per-family ranges, but not the 18-group means. The values cannot be checked from the paper. |
| C5 | 7 | "Global-MMLU-Lite lacks all 100 questions with proposed replacements." | App. A (p. 15) says 66 of the 100 lie outside Lite's annotated sampling pool and 7 more lie in groups with no draws. Table 7's "Abs" count does not carry this context. |
| C6 | 9 | "The ±1-point margin for C LEAN was set after seeing the estimates." | C LEAN (and the 68/79 jointly supported sets, errata-lint on p. 8) is never defined in pp. 1–8. Limitations discusses analyses the body never presents. |
| C7 | 22 | "We make no claim that the policy reversals in Section 5 exceed chance." | The body reports reversal counts (Table 3 "Sw.", p. 5; §5.3, p. 6) as results without this caveat or any noise reference. |
| C8 | 21 | "12,886 of the 69 × 5,700 likelihood vectors had multiple maxima" | This is a 3.3% tie rate, disclosed only in the appendix. §4.1 (p. 3) gives only the first-maximum rule, which changes reversals from 8 to 3 (target) and 13 to 10 (filter). |
