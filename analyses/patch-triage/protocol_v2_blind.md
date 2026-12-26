# Protocol V2: two-round blind check of translated patches

**Status.** Drafted on 14 December 2026. No V2 rating has been collected. The protocol is locked by the commit that adds it, together with the confirmed choices in section 7. Later changes need a new version and a reason.

V2 is a new study. It leaves the V1 linter, the V1 ledgers and the archived forms unchanged. V2 ratings are never pooled with the archived W2 or W5 forms, whose [origin is unresolved](results/provenance_audit.json).

## 1. What V2 can answer

The gate was proposed after its authors had seen errors on these seven copies. Results on the same copies are exploratory. A general claim needs translations that nobody used to design the rule, with raters who read those languages.

On the seven copies the gate keeps all 2,151 primary V1 edits, so sample A measures V1 and AUTO at once. It cannot show that the gate improves V1.

## 2. Frames and samples

The unit is one request, a pair of copy and correction. Both frames use the primary policy, V1 at 0.65 and the ID or position join.

| Sample | Frame | Draw | Size |
|---|---|---|---:|
| A | 2,151 AUTO edits | Simple random sample without replacement | 150 |
| B1 | 170 Yoruba requests that only the ID join edits | Simple random sample | 24 |
| B2 | 65 such requests in the other six copies | Simple random sample | 23 |
| B3 | 1 request that neither method edits | Take all | 1 |

No primary request falls in `disagree_row_or_key` or `only_v1_edits` on these copies. On new copies, sample every nonempty reason and record its size and selection probability.

The frames are fixed by their SHA-256 digests. Their encoding is given in [triage_numbers.json](results/triage_numbers.json).

- A `5b946186cb094b690b1e96f6e89ce8a2b6a6c3fe4b20774e83dd671f11584475`
- B `f127532f9b40fb4f7c25e27e5bf59f22c8105c84768ed04d34f0cf17a56969d3`

Rank units by `sha256("ERRATA-V2-BLIND|" + sample + "|" + copy + "|" + correction_id)` in ascending order and take the first n. Do not replace a drawn unit. If no qualified pair of raters can be found for a language, report its units as not assessed.

The design needs 198 requests and 396 ratings. Identical candidates from two methods are rated once and share the result. Different candidates are rated separately in random order.

## 3. Raters

Each unit needs two people who read both languages, preferably people who have not seen it. Record consent, recruitment, pay and self-reported language level before assignment. Raters work alone, without AI tools, benchmark answer keys or contact with each other. They confirm this on every submission.

## 4. Round 1, before any patch is shown

Show the English item, the target item, all options and any needed context under a random code. Hide the method, source ID, score, automated verdict, published key, proposed key and the other rater's answers.

| Field | Values |
|---|---|
| Same question | yes, no, unsure |
| Meaning that affects the answer | preserved, changed, unsure |
| Target letter for each English option | A to D, none, multiple, unsure |
| Enough information to judge | yes, no |
| Reason | short text |

For B3, the rater searches the target copy within the subject or records `not determined`. A skip is never assumed to be correct.

Round 1 closes for a unit when both forms are locked. Round 2 cannot open earlier.

## 5. Round 2, after the Round 1 lock

Show the type of source error and the proposed change, without naming the method.

| Field | Values |
|---|---|
| Does the reason for the change still hold in this translation? | yes, no, unsure |
| Should the change be applied? | yes, no, unsure |
| Problem | wrong row, changed meaning, wrong option, wrong drop, missing dependent field, other, none |
| Reason | short text |

A third qualified person adjudicates disagreements after both rounds are locked. Adjudicated results are stored and reported separately. A unit may stay open.

## 6. Records that must exist

The archived forms could not support a claim of independence because only their last version and contradictory dates survived. V2 counts a rating only if all of these records exist.

1. The rater submits directly through a service that stamps the time on its server. The coordinator does not type, convert or merge ratings by hand.
2. The raw submission is kept unchanged. Its SHA-256, slot code, round and server time go into an append-only log on receipt.
3. The log digest is committed before anyone joins ratings to methods or keys.
4. A correction is a new submission with a reason. The first version stays and is used for agreement.
5. Any AI output or comment about a sampled unit that a rater could have seen is logged. That rating is then reported as exposed.
6. Intake stops if a rating predates its packet, if a Round 2 time precedes the Round 1 lock, or if a register entry disagrees with the log.

## 7. Analysis

**Supported edit.** Both raters independently say yes to the same question and preserved meaning, their mappings give the key and replacement the tool wrote, and both would apply the change. Any confirmed error counts as unsupported. Everything else is open.

**Primary estimate.** The share of supported edits in sample A, with open cases counted as unsupported. The interval is an exact one-sided 95% lower bound for the 2,151 edits, from inverting the hypergeometric distribution.

| Unsupported or open among 150 | Lower bound on support |
|---:|---:|
| 0 | 98.09% |
| 1 | 96.98% |
| 2 | 96.00% |
| 3 | 95.03% |
| 4 | 94.14% |

A bound of at least 99% would need 273 edits with none unsupported or open.

**Secondary estimates.** Confirmed errors, open cases, and results by action and copy, all with counts. Compare methods on the same requests with weights N/n from each stratum. Do not add samples A and B without weights. Report agreement on the first locked forms as a full cross-table, separately for each round, then the adjudicated result.

**Choices to confirm before drawing.** The lead author confirms the acceptance rule in writing. The proposed rule is at most three unsupported or open edits among 150 and no confirmed wrong row or wrong option.

| Result | Sentence the paper may use |
|---|---|
| Rule met on these copies | "In an exploratory check of seven known copies, two raters supported x of 150 sampled automatic edits." |
| Rule not met | "Translated edits need review before use." |
| Rule met on untouched copies | The result may support automatic edits for those languages, actions, versions and conditions only. |
| Too few qualified raters | Report what was assessed. Make no claim for the rest. |

Collection stops when every drawn unit has two locked forms in both rounds, or on a date fixed before the draw. Do not look at results by method before then, and do not change the threshold, the gate or the sample afterwards.

## 8. Source answer keys

This is a separate study of whether the 68 proposed keys are right. If the original W5 submissions cannot be produced, all 68 items need fresh ratings from two subject experts, 136 in total. If they can, the 40 unrated items need 80.

Experts solve each item before seeing either key or any LLM vote. They choose an answer, several answers, no answer, missing information or unsure, and give a checkable source. Lock the form, then compare it with the proposal. Report support, opposition and open cases by group, and show how the rescoring results change without the disputed items.
