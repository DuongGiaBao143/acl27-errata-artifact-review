# P05 ERRATA — four reviews and meta-review

**Paper:** “Errata Propagation: Auditing Benchmark Updates in Public Copies and Evaluation Harnesses” (the title in the current PDF; earlier drafts asked “Do Published Benchmark Corrections Reach the Copies People Actually Evaluate On?”)  
**Date:** 2026-11-29. **Target:** ACL 2027 main conference via ARR (deadline 4 January 2027, 23:59 AoE), with automatic Findings consideration.  
**Mode:** These are AI-generated simulated reviews written for the author. They are not human reviews and not a real ARR or ACL decision. Probability bands are subjective calibration, not forecasts.

## Scope and scoring

**What was read**
- `manuscript/main.pdf`: 32 pages, built 2026-11-24 18:42, SHA-256 `5286effb1e2ca640cc68d7b71628ef612fd903c3171cf00dce825c7de24cb571`. Text was extracted with `pdftotext -layout`, and pages 1 and 5 were rendered and inspected.
- All section and table sources under `manuscript/sections/`, and the macro values in `numbers.tex`.
- `STATUS.md`, `CHECKPOINT.md`, `README.md`, `artifact/README.md`, `artifact/PROVENANCE.md` (partly) and `reviews/citation_audit.md`.
- The round-6 meta-review and response, the round-6 weakness lists, and `review_2026-11-22.md`.
- `manuscript/suggestions.md`: an external review applied in the 24 November revision, read for context only.

**Spot checks against the artefact**
- I recomputed about 40 quoted numbers from `artifact/results/*.json|csv` and from the paper's own tables. All matched. They include:
  - the Table 1 column sums;
  - the Global-MMLU-Lite removal rates and credit;
  - 0.36, 0.76, 0.53 and 0.88;
  - the placebo values 10.2 and p = 0.11;
  - the reweighted 0.65;
  - the translation-probe values;
  - the `final_consolidation.json` counts.
- Figure PDFs were checked with pdfminer. Text is ≥ 7 pt apart from check/cross glyphs and rotated axis labels. The PDF has no Type 3 fonts and no author metadata.

**Not done:** no LaTeX build, no code execution, no model inference, no live Hub re-query and no maintainer contact. Census statements refer to the paper's 10 and 19 November 2026 snapshots.

**Scales** (current [ARR review form](https://aclrollingreview.org/reviewform), retrieved today)
- **Overall:** 5 Consider for Award · 4.5 Borderline Award · 4 Conference · 3.5 Borderline Conference · 3 Findings · 2.5 Borderline Findings · 2 Resubmit next cycle · 1.5 Resubmit after next cycle · 1 Do not resubmit.
- **Soundness, Excitement, Confidence and Reproducibility:** 1–5, higher is better.

The [ACL 2027 call](https://2027.aclweb.org/calls/main/) (retrieved today) confirms the 4 January 2027 ARR deadline. It also confirms that negative findings are welcome and that papers not taken for the main track go automatically to Findings.

## Contribution and evidence map

| Claim | Evidence in the manuscript | Evidential limit |
|---|---|---|
| Published updates rarely reach independently maintained copies | Census of 129 eligible entries and 45 harness tasks over 7 families. *Other* 1/120, *Post* 1/47 (the sole positive is an ambiguous subset), *Built* 2/5, *Fix* 9/11 (Table 1, Fig. 2, §5.1) | *Post* excludes copies built on the correction by definition (abstract; §3.4). 27 of the 47 are MMLU copies, which can carry Redux only by applying annotations, because Redux keeps the published key in `answer` (§3.1). 6 more are GSM8K training-format derivations (App. A). Only 14 post-release copies had a downloadable corrected release to copy from: 5 GSM8K evaluation copies, 1 TruthfulQA copy and 8 successor-benchmark copies |
| Default harness tasks keep the original data | Def. 0/34. 16 tasks are versioned or pinned, 4 of them with lighteval's `version=0`. Corrected sibling tasks exist for 4 of 7 families (§5.1) | Keeping old data is often deliberate, for comparability. The actionable gap is the three families with no corrected alternative |
| An in-place fix is invisible downstream | The January 2025 TruthfulQA GitHub update is absent from the HF copy (817 questions) that 4 of 5 harnesses load. HELM pins the pre-update file (§5.1) | A single but clean case |
| A benchmark name does not fix its grading policy | lighteval's `mmlu_redux_2` grades `answer`. The EvalScope label replay applies 95 corrections, 11 of them rejected by both LLMs. The lm-eval task loads an ok-only filter (§5.2, Tables 3–4) | Label logic is inspected or replayed, not executed. The quoted 0.88-point “difference between harnesses” compares lighteval with a 68-key policy that no harness implements |
| Inherited row ids misdirect patches | MMMLU zh/ko `high_school_world_history`: 225/236 and 150/237 linked rows are reordered. Global-MMLU's `sample_id`s inherit the order. The key-free matcher agrees with documented ids on 98.9% of 31,768 linked items (§5.2) | The MMMLU reordering was reported publicly in 2024 (cited). The number of patches an id-only join would misapply is not quantified |
| Aggregate stakes are bounded and local stakes larger | Relabelling 68 keys changes at most 68 of 14,042 items, so the bound is 0.48 points. Observed maxima: 0.36 (Relabel) and 0.76 (Clean). Clean swaps 14 of 2,346 pairs against a placebo mean of 10.2 (p = 0.11). Virology +20.4 on Redux's 100-item sample (§5.4, Table 2) | Conditional on the LLM-selected keys. Clean gains are partly mechanical, since it drops items models miss. Predictions come from 2023–24 Open LLM Leaderboard v1 models |
| Two LLMs support 68 of 100 proposed key changes | κ = 0.66. Ok-item and hard controls. Memorisation test (§5.3, App. D) | Agreement tracks strong-model preferences (2,769 vs 672 picks, App. D). The hard control is easier than the target set (20% vs 62% strong-model preference), so it does not establish correctness |
| Item-level records and a linter | 9,618 records, 1,101 without GoldenSwag's drops. MMLU-Pro: 35 linked, 32 live, 31 re-keyed, 1 refused. One demonstration per family, plus an MBPP anchor refusal (§5.6, App. B) | Demonstrations only: no fixture suite, no held-out patch precision, no baseline patcher. A clean TruthfulQA re-lint “passes” partly because a changed question becomes unrecognisable |
| Translation might repair wording | The gap shrinks by 5.4 points [−7.8, −3.1]. The excess over a difficulty-matched placebo is −2.4 [−5.6, 1.2] (§5.5) | Inconclusive, and tangential to the main claim |

**Earlier concerns, status in this version (my reading)**
- **Resolved or largely resolved:**
  - The subset-aware reading is stated in the abstract.
  - Error fixes and successor benchmarks are separated everywhere.
  - Downloads are labelled as including training use.
  - A sensitivity excluding the embedding-only copies is in the body (1/115, 1/45).
  - The translation-probe conclusion is restrained.
  - “Upheld” means the 68 throughout.
  - The Clean mask (273 + 7 = 280) is in §3.6.
  - The templates and the letter-prior test are specified (App. B).
  - The 0.48 bound sits next to the 0.65 extrapolation.
- **Still open:**
  - There is no evaluation-side measurement (what reported results actually use).
  - The headline is near-tautological for most families.
  - The tool is evaluated by demonstration only.
  - There are no audit-only versus patch modes.
  - Elapsed time and data-changing commits are not analysed.
  - There is no end-to-end trace.
  - Adjudication is LLM-only.
  - The paper is dense.

---

## Reviewer 1 — evaluation and benchmark methodology (Resources and Evaluation area)

**Overall: 3.5/5 (Borderline Conference). Soundness: 3.5. Excitement: 3.5. Reproducibility: 4. Confidence: 4.**

### Summary

The paper asks whether published benchmark updates reach the copies and harness tasks that produce reported scores.
- It enumerates a bounded Hub-plus-harness frame for seven families, four with error fixes and three with stricter successors.
- It goes deeper on MMLU: where Redux's annotations stop, how harness adapters read them, and how three correction policies change scores on fixed predictions from 69 leaderboard models.
- It releases item-level patch records and a linter.

The most useful findings concern evaluation infrastructure, not the low uptake counts:
- the stale TruthfulQA mirror;
- Redux tasks that load the same data and grade different fields;
- id-joins inherited from a reordered translation.

### Strengths

1. The question matters to anyone reading a leaderboard. A score labelled “MMLU-Redux” or “TruthfulQA” does not identify which data and which key were graded. The A→C example in §1 makes this concrete in five sentences.
2. The audit goes down to the grading field. Separating the copied item from the scoring field (Table 3; Table 4, “Live errata”) is what exposes the lighteval and Spanish lm-eval behaviour. A dataset-level provenance audit would miss it.
3. The paper keeps its claims in proportion. It bounds aggregate effects arithmetically (0.48 points for 68 of 14,042 items) instead of over-testing. It reports that rankings barely move: 14 of 2,346 pairs against a placebo mean of 10.2. It moves the argument to comparability and local effects.
4. Reproducibility is unusually strong for an audit: commit-pinned snapshots, a 247-row candidate log with reasons (Table 6), harness commits (App. A), and macros generated from result files.

### Weaknesses

**R1-W1 — The headline estimand is close to zero by construction, and the stated primary quantity is not reported.**

*Why the population can hardly be positive*
- The abstract's population is post-release copies “not built on” the correction. Copies that adopted an update by starting from it are excluded by definition.
- For MMLU, Redux keeps the published key in `answer` and stores suggestions in `correct_answer` (§3.1). A plain copy therefore cannot carry Redux unless its maintainer re-implements the annotations. Yet MMLU supplies 27 of the 47 post-release entries (Table 1).
- After removing those 27 and the 6 GSM8K training-format derivations (App. A), only 14 post-release copies had a downloadable corrected release to copy: 5 GSM8K, 1 TruthfulQA and 8 successor copies.
- “0 (or 1) of 47” is therefore an expected result, not a finding. The round-6 reviews said the same; the framing has improved but the estimand has not changed.

*The primary quantity is missing.* §3.4's analysis plan names the primary quantity as post-release carrying counts separately for error fixes and successors. From Table 1 these are 1/39 and 0/8. §5.1 reports only the all-eligible split (1/97 and 0/23).

*A more informative statistic exists.* All five *Built* entries are dated after their reference release: Table 9 gives 2025-02-13 to 2026-04-10 against 2024-08-17 for MMLU and 2025-03-06 for GSM8K. So of 52 post-release copies, 5 started from the corrected release (9.6%) and 2 carry it under the primary rule.

**R1-W2 — The between-harness claim does not match the computation, and the cheap experiment that would make it a headline is missing.**

*The mismatch.*
- §5.4 says a score labelled “MMLU-Redux” “differs between harnesses by up to 0.88 points (§5.2)”.
- §5.2's 0.53/0.88 compares lighteval (5,700 items graded on `answer`) with grading under the 68 LLM-agreed keys. That is a counterfactual policy, not another harness.
- The actual harness policies differ in data as well as keys:
  - lm-eval's `mmlu_redux` loads the ok-only filter, which drops all 373 flagged items (Tables 7 and 10);
  - EvalScope relabels 95 items, accepts several answers on 26 and rewrites the gold option of 22 (App. A);
  - lighteval grades the original key on all items.

*The fix.* Applying these three label/data policies to the archived predictions of the 69 models is CPU-only work with data already in `artifact/results/`. It would give the real “same name, different score” number together with rank swaps. Clean already gains 1.23 points on average over Redux items (Table 2), so the true harness gap is plausibly larger than 0.88. Either way it is the result that ACL readers would cite.

**R1-W3 — Nothing is measured on the evaluation side, although the title is about what people evaluate on.**
- The two proxies are 30-day Hub downloads, which include training use and are 69% the originals (App. B), and the configuration of default harness tasks.
- Limitations says: “We did not count which version papers report after each correction.” This is the round-6 meta's stated route to the main track.
- Frontier reports do report “MMLU-Redux”. For example, the DeepSeek-V3 report (arXiv 2412.19437, retrieved today) lists “MMLU-Redux (EM)”, scored with an internal perplexity-based framework. Which grading policy such numbers use is exactly the paper's question.

**R1-W4 — Main-text economy and self-containment.**
- Essential definitions sit in appendices:
  - the carrying formula, its gate and the reference dates (App. A);
  - the Redux-consumer breakdown (Table 3);
  - the harness data sources (Table 4).
- Meanwhile §5.5 (an inconclusive translation probe) and the adjudication controls take main-text space.
- Table 1's bottom row is labelled “All”, but its Other and Post cells (1/120, 1/47) cover only “other” copies. The 4 programming-language translation entries appear in no column. A label such as “Total per column” would be clearer.
- The paper has 15 tables and 7 figures over 32 pages. ARR reviewers are not obliged to read appendices.

### Questions and revision requests
- Report the harness-policy comparison of R1-W2 (mean and maximum difference and swaps for each pair of harness policies), and replace the 0.88 sentence.
- Report 1/39 and 0/8 in §5.1. Add the 52-copy view (5 built on the update, 2 carry it). Mark in Table 1 that MMLU's correction exists only as annotations.
- Can any evaluation-side measurement be added without annotation? See the meta-review for concrete options.
- Move §5.5 to the appendix. Bring a compact version of Table 3 into §5.2.

**Recommendation:** Borderline Conference. The infrastructure findings are useful and well documented, and the R1-W2 experiment could make the paper memorable. As written, the headline the abstract leads with is the least informative result. Main-conference prospects: **35–50%**.

---

## Reviewer 2 — measurement, statistics and data provenance

**Overall: 3/5 (Findings). Soundness: 3. Excitement: 2.5. Reproducibility: 4. Confidence: 4.**

### Summary

The paper builds a census with an explicit inclusion rule and dates each copy against a family reference date. It credits carrying through retained corrections or excess removal of flagged items, and it reports census counts as enumerations without confidence intervals. The MMLU consequence analysis uses fixed predictions, arithmetic bounds, subject-cluster bootstraps and difficulty-matched placebos. The statistics are mostly appropriate and honestly qualified. The problems lie in how a few decisive cases are reported and in a gate that differs across families.

### Strengths

1. The paper does not put CIs on census counts and states why: these are enumerations of choices clustered by maintainer (§3.4; 78 maintainers for the 120 other copies). It reports the bound rather than a test where arithmetic suffices (§4).
2. The credit formula's denominator includes absent items, and a worked example explains it (App. A). The saved rates reproduce the reported credit: for Global-MMLU-Lite, e = 0.92783 and w = 0.93033 from r_B = 0.997319 and r_O = 0.962852. I recomputed both.
3. Rescoring is paired, and the placebos are difficulty-matched and drawn inside each bootstrap replicate (§4, §5.4).
4. The paper discloses the post-hoc ±1-point margin, the encoder-specific threshold and the GPU-type effect (Limitations; App. B).

### Weaknesses

**R2-W1 — Global-MMLU-Lite: the decisive case is reported selectively, and its “indeterminate” status rests on a post-hoc rule.**

*What §5.1 says.* The removal test “does not survive difficulty stratification (p_Holm = 0.08)”.

*What Table 10 shows for this copy*
- unstratified OR 14.35, p_Holm = .002;
- subject-stratified 15.08, p_Holm = .014;
- subject×difficulty 16.12, p_Holm = .042;
- only the difficulty-stratified test misses, at .080.

*Raw counts.* The copy keeps 1 of 373 flagged items. Its ok-item retention rate (1 − 0.962852) implies about 13.9 would be kept under untargeted removal (`removal_tests.csv`).

*Interpretation.* The evidence favours targeted omission. What remains open is attribution: Redux, Redux 1.0 (June 2024), or Global-MMLU's own quality filtering. Targeting itself is not in doubt.

*The rule.* The subset-aware threshold (fewer than 5 expected survivors) entered in the final consolidation, after this case was seen (STATUS; `reviews/round6/meta.md` item 3). It is fine as a sensitivity analysis. It should not decide what the abstract reports.

*Requests*
- Report all four tests.
- Say whether Global-MMLU's released annotation fields or its Lite selection criteria exclude problematic items. This is a CPU check on data already pinned.
- Test overlap with the Redux 1.0 flags specifically.

If Global-MMLU removed the items independently, that is itself an interesting finding: an uncoordinated parallel repair.

**R2-W2 — The carrying gate differs by family.**
- MMLU lineage frame: two-sided Fisher plus Mantel–Haenszel, one Holm family of 74 tests.
- Other families: one-sided Fisher, Holm within family.
- MMLU supplement: within-configuration, greater-tail tests.
- App. A says the authors “retain these analysis-specific test families rather than retrospectively harmonising them”.

The same evidence can therefore be classified differently depending on family. Add one harmonised gate as a sensitivity analysis and state whether any credit or classification changes. MMLU-STEM's 20% credit and the Spanish Redux copy's ∞ (.017) show that the gate does bind in practice.

**R2-W3 — Opportunity is a coarse proxy.**
- *Post* compares repository creation with one family reference date. For HumanEval this is 2023-05-02, while the records use HumanEval+ v0.1.10 (Table 11; 2024-05-01 per `reviews/citation_audit.md`).
- “Created or modified after” counts any commit (App. A).
- The data needed for something better is on hand: the distribution of elapsed time since the correction, and whether any commit changed data files (Hub commit APIs list the touched files). Both are CPU work, and they would show whether the result reflects lag or never.

**R2-W4 — The download exposure is a distribution statistic that the paper's own Figure 1 treats as a headline.**
- Panel 5 draws 94.9% as 20 pages.
- The originals supply 69 of those points, and downloads include fine-tuning use (App. B, “Download exposure”).
- No step links downloads to evaluations.
- Either demote it or replace it with evaluation-side counts. The Open LLM Leaderboard's public result repositories would show how many evaluations graded GSM8K (v1) or BBH (v2) with the Platinum-rejected items still in place. The paper already re-scores 69 v1 models and 73 GSM8K models from those archives.

**R2-W5 — Validity of the adjudication, and policy consistency.**

*Adjudicator choice*
- One adjudicator is gpt-5.3-codex, a code-specialised model run at low reasoning effort, judging law, virology and history items (App. D).
- The tie-breaker comes from the same family as the other adjudicator.
- Agreement mirrors strong-model preferences: 2,769 versus 672 picks (App. D).
- The hard control is easier than the target set (20% vs 62% strong-model preference). Its 2/14 comes with a CI reaching 43%.

The paper says all of this, which is to its credit. It nevertheless keeps the 68 as the “primary” set for consequences.

*Policy inconsistency.* The local-model results (Table 13, Figure 6) use the all-100 policy, while the leaderboard results use the 68 (App. B).

*Request.* Lead §5.4 with the policy range Table 2 already holds (68 / 79 / 100), and run the local models under the same primary policy.

### Questions and revision requests
- Give all Table 10 tests for Global-MMLU-Lite in §5.1, and say whether the threshold of 5 was fixed before seeing this case.
- Report a harmonised-gate sensitivity analysis.
- Show elapsed time since the correction and the post-release copies with data-changing commits.
- Why gpt-5.3-codex rather than a general model of comparable cost? Does using two general models change the agreed set?

**Recommendation:** Findings. The measurement is careful and auditable. The reporting of its most decisive case, and the near-zero informative population, keep me from the main track. Main-conference prospects: **20–35%**.

---

## Reviewer 3 — lineage matching, patch records and tooling

**Overall: 3/5 (Findings). Soundness: 3. Excitement: 3. Reproducibility: 3.5. Confidence: 4.**

### Summary

Linking works through a cascade: documented ids, audited row positions, exact or normalised hashes, MinHash and cross-lingual bge-m3 retrieval, all checked against language-independent anchors and followed by option alignment. Patch records combine advisory lifecycle fields with item hashes, anchors and correction payloads. `errata-lint` reports live fixes, returns non-zero for CI, and writes patched copies.

### Strengths

1. The paper finds real failure modes that a naive patcher would hit and documents them concretely:
   - inherited reordering in Global-MMLU ids;
   - an MBPP prompt collision across tasks, refused by the anchor check;
   - a corrected option that MMLU-Pro removed.
2. The key-free census check uses content linking to find the documentation error independently of keys: 98.9% agreement on 31,768 items, with 72% of the 203 disagreements in the flagged subject (App. C). This answers the circularity worry from earlier rounds.
3. The matcher is evaluated honestly:
   - recall at a pre-fixed 5% false-link budget (Table 15);
   - deletion regimes up to 90%;
   - encoder sensitivity, where e5 gives 70.5% false links at the same τ;
   - an admission that the frozen operating point exceeds budget.
4. The records map onto CVE, CSAF, OpenVEX and OSV field by field (Table 12), and only item granularity is claimed as new. That is appropriately modest.

### Weaknesses

**R3-W1 — The tool is shown working on one copy per family, not evaluated.**
- §5.6 and App. B report one copy per family.
- The success criterion is mostly a clean re-lint with the same matcher, which checks internal consistency. App. B concedes that for TruthfulQA “a zero exit is not an independent validation”, because the edited question becomes absent to the matcher.
- Missing:
  - a fixture suite with expected outputs (reordering, option permutation, duplicate stems, a deleted corrected option, an edited question, withdrawn or superseded records, repeat application);
  - patch precision on held-out copies;
  - a comparison with a deterministic id/hash-only patcher.

These are CPU tasks on existing data.

**R3-W2 — The strongest argument for the tool is not quantified.**
- §5.2 says an id-joined patch “lands on the wrong question” in Global-MMLU.
- The paper does not say how many of the 373 records an id-only patcher would misapply in Global-MMLU zh/ko (and MMMLU zh/ko), or how many of those `errata-lint`'s anchor check refuses.
- One small table (misapplied, refused and correctly applied records for each method) would turn an anecdote into an evaluation.

**R3-W3 — The operating point is above the stated budget, and there is no abstaining mode.**
- At the frozen τ = 0.65 the false-link rate on deleted items is 6.4% to 10.0% per configuration (App. C), 21.2% on the 10-option ProX transfer (Table 14), and precision is 84.2% at 90% deletion (Table 15).
- The anchor term lowers recall at matched false links in every configuration, yet it is kept (App. C).
- The census is protected: dropping the 5 embedding-only copies leaves 1/115 and 1/45.
- The linter's `--embed` path, however, mutates labels. It needs a separate high-precision patch mode that abstains, with a review queue for the rest.

**R3-W4 — Interface and record hygiene.**
- App. B keeps a “legacy `--upheld-only`” selector meaning the 79-key tie-break set, while the paper defines “upheld” as the 68. `artifact/README.md` still shows `--upheld-only` in its usage example.
- 8,517 of the 9,618 records (89%) are GoldenSwag validity-filter drops. The HumanEval and MBPP “fixes” are payload pointers to EvalPlus releases.
- The resource is therefore mostly a pointer index. That is useful, but the record count should not be presented as scale.
- EvalScope was replayed, not executed (§5.2). A CPU run of the actual task with a mock model would confirm both the source it loads and the field it grades.

### Questions and revision requests
- Add the fixture suite and the id-only versus anchored comparison (R3-W1, R3-W2).
- Define audit-only and patch modes. Make patch mode refuse embedding-only links and missing corrected options.
- Rename `--upheld-only` (or drop it) and update the README.
- Execute EvalScope's `mmlu_redux` and lighteval's `mmlu_redux_2` end to end on CPU with a constant predictor, to confirm the data source and the graded field.

**Recommendation:** Findings. The engineering is careful and the failure cases are valuable. The tool claim (“check and patch copies across seven families”) currently rests on demonstrations. Main-conference prospects: **20–35%**.

---

## Reviewer 4 — skeptical area chair: claims, ethics and reproducibility

**Overall: 3/5 (Findings). Soundness: 3.5. Excitement: 2.5. Reproducibility: 4. Confidence: 4.**

### Summary

This is a careful, heavily qualified audit with six result subsections, each ending in an “Answer” box. Almost every claim is bounded or hedged, and the numbers I checked are right. My concerns are that the paper does not say clearly why its contribution matters, that a few claims still outrun the computation, and that compliance details need tightening before submission.

### Strengths

1. The paper is honest about its limits:
   - Limitations covers LLM adjudication, census scope, small populations, matcher error and unevaluated families;
   - Ethics covers anonymisation of personal copies and the release of only ids and hashes;
   - API cost is disclosed (1,419 calls, US$1.86).
2. Numbers are traceable from macros to scripts to result files (`artifact/PROVENANCE.md`), and the values I recomputed matched.
3. The paper resists inflating its stakes, and states explicitly that agreement with leaderboard models is not independent evidence (App. D).

### Weaknesses

**R4-W1 — The contribution is spread too thin.**
- The paper offers six contributions of modest individual weight: a census with an expected headline, a deep dive, LLM adjudication, bounded consequences, an inconclusive translation probe, and a demonstrated tool.
- The round-6 internal reviews rated Excitement 2.5 three rounds in a row, for this reason.
- The material a reader would remember is about evaluation infrastructure: the stale TruthfulQA mirror, Redux tasks that grade different fields, and id inheritance. Yet it is a handful of cases spread over §5.1–5.2.
- For the main track the paper needs one sharp, quantified claim. “A benchmark's name does not determine what is graded, and here is by how much” is the obvious candidate (see R1-W2).

**R4-W2 — Some claims still outrun the evidence.**
1. “Differs between harnesses by up to 0.88 points” (§5.4): see R1-W2.
2. Global-MMLU-Lite is “ambiguous” on the basis of the one failing stratified test (R2-W1).
3. The analysis plan's primary quantity (§3.4) is not reported (R1-W1).
4. “Large locally”: the +20.4 virology gain comes from Clean dropping or relabelling 50 of Redux's 100 virology items (§5.4). Much of it is mechanical, since removing items that models miss raises accuracy by construction. Say so where the number appears.

**R4-W3 — Gaps in the Responsible NLP checklist** (full table below)
- **B2:** there is no licence or terms statement for each artefact. Ethics says only “used under their licences”, and the release licence is not named.
- **B1:** several datasets in the census or demonstrations are not cited, although verified entries for them sit unused in `refs.bib`: MGSM, MMLU-SR (shown in Figure 3), HumanEvalPack, HumanEval-X and EU20/mmlux. MMMLU is referenced only through a Hub discussion.
- **E1:** the paper does not disclose AI-assistant use in writing or coding. The project folder shows extensive AI-assisted drafting and polishing (`manuscript/suggestions.md`, `manuscript/review/`). This must be answered honestly in the checklist.
- **A2:** two risks are not discussed:
  - sending test items to commercial APIs adds contamination exposure;
  - a linter that applies LLM-selected keys could spread unvalidated label changes or be used selectively to raise scores.

**R4-W4 — Author paper rules and submission hygiene**

*Numbers typed rather than generated.* All of these are correct, but none is a macro:
- in §5.1, “38 of the 47”, “1/115 … 1/45” and “119 non-carriers … (46 and one …)”;
- in App. C, “114 … 44”;
- in §3.4, “74 … tests”;
- in §3.6, “280 … 273 … seven”;
- in App. A, “0.997319”, “0.930325” and “2.1421”;
- in App. B, “−0.04273” and “12,032 … 176/341”.

PROVENANCE says “All in-text numbers are LaTeX macros”. That statement is currently untrue.

*Internal labels.* The template codes “t1”/“t2” appear in the Table 2 caption (main text), Table 13 and Figure 6. App. B also has a “legacy” CLI selector.

*Anonymity of anything uploaded.* `manuscript/suggestions.md` and files under `manuscript/review/` (request and revision reports, `session.json`, `.fls` and `.log` files) contain the author's account name, an external chat URL and home paths. They must not go into any source or supplement upload. STATUS's “anonymity sweep 0 hits” predates them. The PDF itself is clean.

*Build state.*
- `main.pdf` was built in an isolated directory on 24 November at 18:42.
- `manuscript/main.bbl` and `main.log` are from 18:03, and they still list AVID and Crossmark, which the current PDF no longer cites. STATUS's final consolidation lists these citations as part of the positioning.
- STATUS reports 26–30 pages, while the PDF has 32.
- Rebuild in place and re-verify.

**R4-W5 — Release scope.**
- Ethics promises “never benchmark text”, yet `artifact/data/` holds about 1.3 GB of raw test splits and patched copies are written during checks. A release manifest stating exactly what ships is needed.
- The artefact keeps the public ids of “personal copies” (Ethics). Justify this against the PII item, or hash the ids with a lookup available on request.

### Questions and revision requests
- What single sentence should an ACL reader take away? Restructure §1 and §5 around it.
- Fix the four claim slips in R4-W2.
- Complete B1, B2, E1 and A2.
- Clear the paper-rule items in R4-W4 before the final build.

**Recommendation:** Findings. The paper is sound for its bounded claims and a useful community resource. As framed, it is not a main-track paper. Main-conference prospects: **15–30%**.

---

## Diagnostic score matrix

| Dimension (1–5) | R1 | R2 | R3 | R4 |
|---|---:|---:|---:|---:|
| Originality | 3.5 | 3 | 3 | 3 |
| Importance of the question | 4.5 | 4 | 4 | 4 |
| Claim support | 3.5 | 3 | 3 | 3 |
| Experimental and statistical soundness | 3.5 | 3 | 3 | 3.5 |
| Writing clarity and self-containment | 3 | 3 | 3 | 2.5 |
| Community value (resource, tooling) | 4 | 3.5 | 3.5 | 3.5 |
| Prior-work contextualisation | 4 | 3.5 | 3.5 | 3.5 |
| Reproducibility | 4 | 4 | 3.5 | 4 |
| **Overall** | **3.5** | **3** | **3** | **3** |

## Related-work, baseline and framework audit

**Verification legend**
- **R**: page retrieved in this session.
- **A**: listed as verified in `reviews/citation_audit.md`.
- **U**: not verified (search snippet only).

| Source | Ver. | Relevance and suggested action |
|---|---|---|
| [Are We Done with MMLU? (NAACL 2025)](https://aclanthology.org/2025.naacl-long.262/) and the [MMLU-Redux 2.0 card](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0) | A | Correction source. The card treats `correct_answer` as a suggestion, which supports the A→C example. Say explicitly that this makes “carrying” for MMLU an act of re-implementation (R1-W1) |
| [Do LLM Benchmarks Test Reliability? (Platinum)](https://arxiv.org/abs/2502.03461) | A | Source for GSM8K and BBH. Correctly cited |
| [EvalPlus (NeurIPS 2023)](https://proceedings.neurips.cc/paper_files/paper/2023/hash/43e9d647ccd3e4b7b5baab53f0368686-Abstract-Conference.html) and [GoldenSwag, arXiv 2504.07825v1](https://arxiv.org/abs/2504.07825v1) | A | Successor benchmarks. Freezing the original is legitimate. Keep the v1 citation for GoldenSwag |
| [Auditing LLM Benchmarks with IRT (EMNLP 2026)](https://aclanthology.org/2026.emnlp-main.775/) | A | Discusses labels inherited along derivation chains. The distinction drawn (detecting inherited errors vs measuring whether repairs propagate) is correct |
| [benchmark-lineage-maintenance repository](https://github.com/pashaSIR/benchmark-lineage-maintenance) | A | Closest overlap: non-archival, MMLU→Redux→Pro only, translations not joined, no patching. The comparison in §2 is adequate |
| [Position: A Score Should Travel With Its Repair History (NeurIPS 2026)](https://neurips.cc/virtual/2026/164092) | A | Provides evaluation-side evidence: qualification rates per reporting event, per the audit note. It is the natural complement to R1-W3. Use its numbers or replicate its measure for the seven families |
| [Towards Evaluation Engineering (arXiv 2605.24213)](https://arxiv.org/abs/2605.24213) and [OLMES (Findings NAACL 2025)](https://aclanthology.org/2025.findings-naacl.282/) | A | Harness reliability and standardisation. Supports the “name ≠ policy” framing |
| [OSV schema 1.9.2](https://ossf.github.io/osv-schema/) | A | The advisory-lifecycle precedent. The novelty claim limited to item granularity is appropriate |
| [MMMLU discussion #13](https://huggingface.co/datasets/openai/MMMLU/discussions/13) | A | The 2024 public report of the zh/ko reordering. The paper's added value is the Global-MMLU id inheritance and its consequence for patching. Quantify it (R3-W2) |
| [DeepSeek-V3 technical report (arXiv 2412.19437)](https://arxiv.org/abs/2412.19437) | A, R | Reports “MMLU-Redux (EM)” from an internal perplexity-based framework, with no grading-field detail. A concrete instance of the paper's thesis and a seed for an evaluation-side study. Not currently cited (the entry exists in `refs.bib`) |
| [Benchmarks as Software: Terminal-Bench 2.1 (arXiv 2611.08417, 5 Nov 2026)](https://arxiv.org/abs/2611.08417) | R | Concurrent 2026 work on release-side continuous maintenance. Repairs to about 30% of tasks moved accuracy by more than 10 points. Worth one sentence as the producer-side complement to this consumer-side audit. Contemporaneous under ARR's three-month rule, so optional |
| [Doomed to Re-Annotate, Forever: The ImageNet Story (arXiv 2608.13783, Aug 2026)](https://arxiv.org/abs/2608.13783) | R | Its abstract notes that ImageNet-1k issues carry into derivative test sets. Optional addition to “Finding and fixing benchmark errors” |
| [Benchmark Data Repositories for Better Benchmarking (arXiv 2410.24100, NeurIPS 2024 D&B)](https://arxiv.org/abs/2410.24100) | R | The abstract (retrieved) does not discuss deprecation. A search snippet claimed it recommends linking deprecation reports to DOIs, which is unconfirmed. Low priority |
| Icelandic benchmark audit (arXiv 2603.16406) | U | Search snippet only: flawed items in machine-translated benchmarks. Not verified, so do not cite on this basis |

**2026 novelty check.** Topic-only searches today found no archival 2026 paper that measures whether published corrections reach downstream copies and harness grading fields. The two 2026 items above are complements, not competitors.

**Missing baselines and frameworks**
1. A deterministic id- or hash-only patcher, as the comparator for `errata-lint` (R3-W1, R3-W2).
2. A harness-policy comparison on fixed predictions (R1-W2).
3. An evaluation-side adoption measure, for example the qualification-rate measure in the cited position paper (R1-W3).
4. An opportunity-time view: elapsed time and data-changing commits (R2-W3). It need not become a causal model.

## Meta-review

**Scores:** 3.5, 3, 3, 3. Mean **3.125**.  
**Decision: Findings. Meta Overall: 3/5. Confidence: 4/5.**

**Where the reviewers agree**
- The paper is sound for what it claims.
- It is unusually reproducible and honest.
- It addresses a real evaluation-maintenance problem. The absence of a new model is not a weakness here.
- The census headline is the weakest part even though the abstract leads with it. Its informative population is small: 14 post-release copies had a corrected release they could have copied. Its zero is largely expected from how corrections are released (R1-W1, R4-W1).

**How the disagreement is resolved.** R1 (3.5) weighs the infrastructure findings as actionable for the community; R2–R4 (3) weigh the estimand, the decisive-case reporting and the demonstration-only tool. I side with the majority for the current version and with R1 on direction: the main-track case should rest on harness and grading-policy evidence, not on uptake counts.

The disagreement is narrower than the scores suggest. The disputed items are already partly available in `artifact/results/`:
- the harness-policy experiment needs only archived predictions;
- the Global-MMLU-Lite question needs only the pinned data;
- the id-join misdirection count needs only existing links.

**Problems shared by all four reviewers**
1. The between-harness 0.88 claim does not match its computation (R1-W2).
2. Global-MMLU-Lite is reported selectively (R2-W1).
3. The primary quantity named in the analysis plan is missing (R1-W1).
4. The tool's claims rest on demonstrations (R3-W1).

None of these invalidates the paper; all four are fixable with CPU work. The LLM-only adjudication cannot be fixed before the deadline. It is acceptable for a Findings paper if the consequence analysis is presented as a range across policies, and it should not carry the main-track case.

**Acceptance calibration (subjective)**
- **As is:** main conference **20–35%**; Findings-or-main **65–80%**.
- **After the P0 items below, all CPU-only or cheap API, no new human annotation:** main **35–50%**. This assumes the harness-policy experiment shows a multi-point gap between same-name tasks, and an evaluation-side measurement is added and becomes the second pillar.
- **Reaching a reliable 3.5 average** probably also needs what cannot be done by 4 January without people:
  - blinded expert adjudication of a pre-specified sample of the 100 proposed keys (two domain experts per item, about 30–40 consequential items as a minimum, or all 100 for the full protocol in App. D);
  - a human precision audit of any automated paper or model-card extraction.

  With both, main prospects of about 45–60% are realistic. Maintainer contact is also deferred until after review for anonymity, and it is not needed for the main-track case.

**Is it achievable before 4 January 2027?** The P0 work is about 1 week of CPU analysis plus about 1–2 weeks for the evaluation-side measurement, then a rewrite. The page budget requires moving §5.5 and most of §5.3 to the appendix. This is tight but feasible if P05 is the active paper (per the one-paper-at-a-time pacing). If only the P0 analyses happen without the reframing, expect another 3.

## Prioritized revision checklist

- [ ] **P0 — R1-W2:** Run the harness-policy comparison on the 69 archived leaderboard predictions:
  - lighteval `mmlu_redux_2`: 5,700 items graded on `answer`;
  - lm-eval `mmlu_redux`: the ok-only filter;
  - EvalScope's replayed policy, including multi-answer acceptance and gold rewrites;
  - lm-eval Spanish, where applicable.

  Report the mean and maximum difference and the swaps for each pair. Replace “differs between harnesses by up to 0.88 points” (§5.4) with the measured value. Make this the lead result of §5.2.
- [x] **P0 — R1-W3, R2-W4:** Add an evaluation-side measurement that needs no human annotation. Options, each automated:
  1. Open LLM Leaderboard results and details configurations: how many evaluations graded the uncorrected GSM8K, BBH, TruthfulQA and MMLU data.
  2. Hugging Face `model-index` metadata: the reported dataset ids and revisions.
  3. A regex-only scan of 2025–2026 arXiv LaTeX sources for variant names and harness task names (`mmlu_redux`, `gsm8k_platinum`, `humaneval_plus`), giving the share of papers reporting GSM8K that also or instead report Platinum.

  State the extraction's unvalidated precision honestly. Demote the download statistic in Figure 1.
- [ ] **P0 — R1-W1:**
  - Report the analysis plan's primary split (1/39 error fixes, 0/8 successors).
  - Add the 52-copy view (5 built on the update, 2 carry it) and the 14-copy population that had a corrected release to copy.
  - Mark MMLU as annotation-only in Table 1.
  - Rename the “All” row.
- [ ] **P0 — R2-W1:** Global-MMLU-Lite.
  - Report all four Table 10 tests and the counts (1 flagged item kept against about 13.9 expected).
  - Reword “does not survive difficulty stratification”.
  - Check Global-MMLU's own annotation and selection fields and the overlap with Redux 1.0.
  - State that the subset-aware threshold was introduced after this case was seen.
- [x] **P0 — R4-W4** [Manuscript checks](README.md#public-software-and-manuscript-checks)
  - The [number generator](artifact/code/make_numbers.py) supplies the values flagged in R4-W4. Appendix B names each prompt template.
  - The submission consists of the PDF alone. The software ZIP uses an explicit allowlist. Repeat the build, anonymity, citation, page and overflow checks on the exact files submitted.
- [ ] **P1 — R3-W2:** Compare an id-only patcher with `errata-lint` on Global-MMLU and MMMLU zh/ko, counting misapplied, refused and correct records.
- [ ] **P1 — R3-W1:** Build a fixture suite with expected outputs covering reordering, option permutation, duplicate stems, a missing corrected option, an edited question, withdrawn or superseded records, and idempotence. Add an independent postcondition check for each demonstration.
- [x] **P1 — R3-W3, R3-W4:**
  - Keep the automatic patch policy after testing blanket deferral of embedding-based edits. The deferral loses all primary translated repairs; Appendix B records that trade-off. Offline tests cover automatic embedding relabels and drops.
  - Use --upheld-after-tiebreak for the 79-key sensitivity and document it in README.md.
  - Completed both pinned native tasks on CPU, including a paired rerun on all 5,700 items. See analyses/redux-runtime/paired-rerun-98f3c74d.json and Appendix A.
- [x] **P1 — R2-W2:** Replayed the common removal test and the inclusion-rule sensitivity. [Per-copy results and reproduction](analyses/harmonised-removal/README.md).
- [x] **P1 — R2-W3:** Appendix A reports elapsed time and data changes for the 67 copies, including the HumanEval release-date check. [Audit and reproduction](analyses/copy-update-history/README.md).
- [x] **P1 — R2-W5:**
  - Reported the 68/79/100 English relabel comparison at the start of §5.4.
  - Regenerated the detailed [local-model table](manuscript/sections/tab_local.tex) using the 68-key policy and saved predictions.
  - Documented the cross-domain benchmarks, reasoning settings and hard-control result in Appendix D.
- [x] **P1 — R4-W3** (checklist items B1, B2, E1 and A2; documented 13 December 2026, limits below):
  - [x] License the original project software under [MIT](LICENSE) and state its [scope](README.md#code-license).
  - [x] Record the declared terms of third-party assets (B2): [asset inventory](analyses/asset-terms/README.md), [census inventory](analyses/asset-terms/census.md) and [Appendix E](manuscript/sections/appendix_e_terms.tex). These are publisher declarations, not rights clearance.
  - Open before any data release, outside the code-only submission: choose terms for correction records and other research data; clarify which components the separate source and annotation or translation declarations cover for Platinum and MGSM; settle whether the MMLU-ProX statement covers Lite and whether HellaSwag-derived text may be shared; obtain terms where none were located.
  - [x] [Appendix A](manuscript/sections/appendix_a_copies.tex) cites MGSM, MMLU-SR, HumanEvalPack, HumanEval-X, EU20/mmlux and the MMMLU release.
  - [x] Disclose AI-assistant use in research, coding and writing (E1): [Ethics Statement](manuscript/sections/11_ethics.tex) and Appendix E. Review versions may not carry an Acknowledgments section ([ACL formatting](https://acl-org.github.io/ACLPUB/formatting.html#acknowledgments)). **Camera-ready:** move the disclosure to Acknowledgements, as §3.2.1 of the [ACL Publication Ethics Policy](https://www.aclweb.org/adminwiki/images/f/fe/ACL_Publication_Ethics_Policy.pdf) asks.
  - [x] Discuss API exposure and selective patching in Ethics and Appendix D. See the [API terms review](analyses/api-terms/README.md).
- [x] **P1 — R1-W4:** §3.4 states the removal tests and the carrying threshold. §5.2 includes the compact Redux table. Appendices B and D give the translation probe and adjudication controls.
- [x] **P2 — R4-W2 (item 4):** §5.4 reports the [virology score breakdown](analyses/virology.json) on the same predictions. Relabelling 22 of 100 items added 14.0 points. Dropping 28 others left 72 items and added 6.4 points.
- [x] **P2** [Related Work](manuscript/sections/03_related_work.tex) compares downstream adoption with the Terminal-Bench 2.1 release and label errors in ImageNet derivatives. The DeepSeek-V3-Base example distinguishes answer selection from the unspecified grading key (Table 3 of the report).
- [x] **P2 — R4-W5** [Software manifest](release/manifest.json) and [builder](release/build_release.py). The private lookup for masked personal repositories stays outside the release. The example uses synthetic inputs.
- [x] **P2:** The Introduction and Appendix A trace [EP-MMLU-00097](analyses/redux-runtime/item-trace.json) through the mirror, grading field, fixed prediction and written patch. [Reproduction](analyses/redux-runtime/README.md#one-correction-from-source-to-score).
- [ ] **P2 (after the deadline, needs people):** Blinded expert adjudication of a pre-specified sample of the proposed keys, and maintainer reports after review.

## ARR Responsible NLP checklist audit

Item wording follows the [ARR Responsible NLP Research checklist](https://aclrollingreview.org/responsibleNLPresearch/) (retrieved today).

| Item | Status | Evidence and gap |
|---|---|---|
| **A1** Limitations | met | The section follows the conclusion without a forced page break (pp. 8–9). It covers LLM adjudication, census scope, small populations, matcher error and unevaluated families. |
| **A2** Risks | addressed | Ethics and Appendix D discuss additional test exposure, unverified API settings, propagation of incorrect keys and selection of patches after seeing scores. |
| **B1** Creators cited, with version | partly | Appendix A cites the six releases flagged in B1. Correction versions and harness commits are documented. The [census inventory](analyses/asset-terms/census.md) records copy revisions, except that those of personal copies stay private. Not every census copy is cited in the paper. |
| **B2** Licences and terms | addressed, with open limits | Appendix E and the [asset inventory](analyses/asset-terms/README.md) list declared terms by asset; the [census inventory](analyses/asset-terms/census.md) covers all 192 census rows, including rows where no terms were located or none were archived. Ethics names MIT for original software only. Source terms and annotation or translation terms are recorded separately where declared; their scope is not always clear, some declarations are missing, rights in underlying content are not cleared, and terms for correction records and research data are undecided. |
| **B3** Intended use | partly | Appendix D and the [API terms review](analyses/api-terms/README.md) describe evaluation use, input rights and provider defaults; the [asset inventory](analyses/asset-terms/README.md) gives per-asset conditions. Account-specific API terms at collection, gated-access conditions and source website terms remain unverified. |
| **B4** PII and offensive content | partly | Personal copies are pseudonymised in the paper and the public inventory. Their ids remain in the private study archive; the [code-only release](release/manifest.json) includes none. Offensive-content screening is not mentioned; it is largely n.a. for these benchmarks, but say so. A third-party notebook in `artifact/data/harness/` of the private archive contains an upstream home path (STATUS) |
| **B5** Documentation | partly | Edge types, configurations and languages are given through Tables 7 and 9 (configurations pooled). There is no compact table of languages and domains for the translated copies |
| **B6** Data statistics | met | Item counts (14,042; 5,700 and 370 flagged; 9,618 records), census counts (Tables 1, 6, 7, 9) and splits (test or validation per family, §3.1) |
| **C1** Parameters, compute, infrastructure | met | Local models with sizes (§4); about 1.6 GPU-hours on GB10 plus an Apple M5 Max (App. B); the census on CPU; 1,419 API calls costing US$1.86 |
| **C2** Setup and hyperparameters | met | Templates (App. B), τ tuned on Global-MMLU de and frozen at 0.65 (App. C), the adjudication prompt and reasoning effort (App. D), and the ±1 margin flagged as post hoc |
| **C3** Descriptive statistics and variance | met | Subject-cluster bootstrap CIs, Clopper–Pearson intervals, Holm adjustment and placebos. Local runs are single runs with a determinism check (App. B). Census counts are given without CIs, with a stated reason |
| **C4** Packages and settings | partly | lm-eval, bge-m3, MinHash and rapidfuzz are named. Versions appear only in `artifact/requirements.txt` and the harness commits. Name the key package versions in the appendix |
| **D1–D5** Human annotators | n.a. | No human annotators. The App. D protocol is “specified, not run” |
| **E1** AI assistants | addressed | Ethics and Appendix E name Anthropic Claude, OpenAI Codex and Google Gemini for coding, tests, audits, data analysis and writing, and separate this from LLM adjudication (§3.5, App. D) and AI readings of translated patches (App. B). Camera-ready placement is noted under R4-W3 above. |
