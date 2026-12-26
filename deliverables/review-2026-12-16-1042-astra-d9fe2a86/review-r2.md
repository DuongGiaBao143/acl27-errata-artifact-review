OVERALL_MERIT: 3 (Weak accept)
REVIEWER_EXPERTISE: 4 (Expert)
NOVELTY: 3
TECHNICAL_SOUNDNESS: 4
EVALUATION: 4
PRESENTATION: 4
RELEVANCE_TO_ACL: 5
P_ACCEPT: 0.43

## Paper summary

The paper investigates how published benchmark corrections propagate through evaluation data loaders and grading functions, and quantifies their effects on fixed model predictions. Three MMLU-Redux tasks implement substantially different policies for the same 100 proposed answer replacements, including retaining original keys, accepting replacements and excluding questions. Across 69 archived models, changing accepted answers alters 5,680 grading decisions, with a net gain of 3,004 credits, while filtering changes accuracy by up to 2.13 percentage points. Additional experiments examine 100 further models, a controlled Qwen evaluation, public evaluation archives, benchmark revisions and a broader inventory of benchmark copies. The authors propose an item-level auditing and reporting procedure for benchmark maintainers.

## Strengths

- S1 The distinction between stored annotations, included questions and accepted answers is compelling. The exhaustive four-choice probes and field-editing interventions establish which source fields actually determine credit. The discrepancy between integer zero and string `"0"` in the EvalScope loader is an especially convincing demonstration of why inspecting adapter code alone can produce incorrect conclusions (§3.2, pp. 2–3, Appendix B.1, p. 18).

- S2 The principal estimands are well defined. The authors explicitly handle exclusions through denominator changes, isolate answer acceptance on unchanged options, and decompose net score changes into gains and losses. The additional decomposition of filtering into within-subject changes and subject reweighting is particularly useful for interpreting the result (§4.2, p. 3, Appendix B.1, p. 18).

- S3 The sensitivity analysis is unusually thorough for a descriptive audit. It covers input mismatches, extreme assignments to rewritten options, tied predictions, family weighting, subject omissions, joint omissions and a separately screened extension panel. I particularly appreciate the finite-panel bounds over subsets of 35 models. These provide meaningful robustness information without assuming that related checkpoints are independent observations (Appendices B.4–B.5, pp. 19–20).

- S4 The public score reconstructions materially strengthen the contribution. Reproducing logged grades and published aggregates establishes practical relevance beyond hypothetical rescoring. The MMLU-Pro example also demonstrates that revision choice can explain discrepancies even when two grading implementations agree. The GSM8K example illustrates how offsetting gains and losses can conceal consequential differences in credit (§§5.5–6.3, pp. 6–7).

- S5 The manuscript exercises appropriate restraint about correctness and provenance. It distinguishes proposed replacements from verified corrections, acknowledges the limitations of automated translation references, excludes questionable historical human ratings, and avoids interpreting downloads as evaluation frequencies. The descriptive treatment of dependent model observations is appropriate for the stated research questions (pp. 9–10, 21–24).

- S6 The reporting recommendation is concrete and actionable. The proposed scoring digest, item-level masks, source reconstruction procedures and explicit reproducibility tiers provide a useful foundation for future benchmark audits (§7, p. 8, Appendix D, pp. 32–33).

## Weaknesses

- W1 [MAJOR] (§§5.2–5.5, pp. 4–6, Appendices B.1 and B.4, pp. 16–20) The evidence for the magnitude of grading effects in ordinary evaluations remains narrower than the extensive experimental coverage initially suggests. Both large prediction panels reuse historical five-shot MMLU predictions on the same Redux questions. The extension improves model coverage but leaves the item population and response-generation procedure essentially fixed. The two public EvalScope runs share the same six questions per subject and encounter only five single replacements, all answered in the direction favouring the revised key. The controlled three-task experiment uses one checkpoint with constrained responses. These limitations are acknowledged, and the finite-panel effects are convincing. However, the evidence is insufficient to establish how consequential these discrepancies typically are across deployed evaluation protocols. This limits the significance I would assign to the quantitative findings.

- W2 [MINOR] (§5.2, pp. 4–5, Appendix A, p. 15, Appendix B.5, p. 20) The main text emphasizes that all 69 models gain under revised targets, but this result combines two substantively different mechanisms. Single replacements can transfer credit in either direction, whereas expanding an accepted-answer set can only increase or preserve credit here. Appendix A reports a minimum change of −6 points on the 100 replacement questions, establishing that at least one model loses under replacements alone. The main text should report how many models gain, tie or lose under each mechanism separately. The distinction matters when interpreting whether the apparent unanimity reflects proposed key corrections or permissive grading.

- W3 [MINOR] (§§5.2–5.3, pp. 5–6, Appendices B.4–B.5, p. 20) The practical ranking evidence is fragile. Eight strict target reversals fall to five after excluding ten input mismatches, three under last-maximum tie breaking and six after removing the prose fallback. The manuscript gives the marginal counts but does not establish whether any particular reversal persists across these reasonable specifications. Similarly, removing virology reduces the mean target effect by 46%. A model-pair stability analysis would help distinguish durable changes in comparative conclusions from changes affecting exceptionally close scores. I would not require conventional significance tests on the 2,346 dependent pairs.

- W4 [MINOR] (§6.1, pp. 6–7, Appendix A, pp. 13–16, Appendix C, p. 24) The copy inventory combines heterogeneous opportunities to incorporate corrections. Repository creation dates, availability of specific revisions, annotation-only updates, downloadable replacements and stricter successor benchmarks define different opportunities for adoption. The paper usefully narrows the comparison to 12 entries with suitable file dates, of which only five concern error corrections, all in GSM8K. Consequently, the broader count of 47 Other entries offers little evidence about correction uptake across benchmark families. The distinction between an inventory of observed states and an adoption study should be apparent when Table 7 first appears.

- W5 [MINOR] (Appendix B.6, pp. 21–22, Appendix C, p. 24, Table 17, p. 31) The translated-copy tooling has limited independent validation. The automated reference shares identifiers, positional assumptions and some matching evidence with the procedures being evaluated. Its documented errors demonstrate that agreement counts cannot serve as reliable patch-precision estimates. The cascade's 7.1% mean false-link rate among deleted counterparts exceeds the stated 5% budget, and the transfer result reaches 21.2%. Moreover, the CLI defaults to 0.62 despite the evaluation using 0.65 and identifying a wrong deletion at the default threshold. The manuscript acknowledges these problems, but the operational safeguards remain weaker than I would want for a tool capable of writing candidate deletions and relabels.

- W6 [MINOR] (§7, p. 8, Appendix D, pp. 32–33) The reproducibility tiers are clearly described, but the distinction between recomputing quantities from released summaries and independently recovering the underlying observations is consequential. Private copy alignments cannot be reconstructed from the released census summaries. The controlled Qwen comparison can be checked from binary grades offline, while independently regenerating its predictions requires a substantially different level of effort. The manuscript provides little information about runtime, memory requirements or the cost of performing a comparable audit on a new benchmark. These omissions reduce the practical value of the resource contribution.

## Questions for the authors

1. Across both archived panels, how many models gain, tie and lose when only the 100 single replacements are applied? How do these counts change when virology is omitted?
2. Which model pairs, if any, exhibit the same strict reversal across the matched-input restriction, alternative tie rules and removal of the four prose fallback cases?
3. Can you provide an additional full-length public Redux evaluation using unconstrained generated responses, or an independently selected evaluation protocol, that permits reconstruction of both original and revised grading outcomes?
4. Can the translated-copy evaluation establish independent estimates of incorrect link, incorrect option and inappropriate deletion rates on a blinded sample, particularly for edits classified as AUTO?
5. Why does the released CLI default to 0.62 when the frozen evaluation uses 0.65, and what proportion of candidate edits changes between these thresholds?

## What would raise your score

- Demonstrate that the central grading effects persist in an additional independently sourced, full-length evaluation using realistic response generation and extraction.
- Report replacement-only model outcomes and the stability of individual ranking reversals across the existing sensitivity specifications. These analyses appear feasible using the existing archived predictions.
- Strengthen the maintenance resource through independent validation of proposed edits, alignment of operational defaults with evaluated settings, and a documented computational cost for a representative audit.

## Checkable issues

| ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem |
|---|---:|---|---|
| C1 | 33 | “9,618 patch records.” | The inventories described on pp. 12–13 sum to 9,614 records: 373 MMLU + 120 GSM8K + 31 TruthfulQA + 10 BBH + 164 HumanEval + 399 MBPP + 8,517 HellaSwag. Four additional records or a different counting convention require explanation. |