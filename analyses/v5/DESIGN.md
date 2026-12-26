# V5 decision and evaluation plan · 14 December 2026

This experiment covers propagation of supplied question and answer edits. The original V1 and V4 artifacts remain frozen. No translated MMLU results, scores, reviewer package contents or paper claims change.

## Split by source family

* Development includes every previous paper and repair family, the prior external trials (including SimpleQA, GPQA, MMLongBench-Doc, BoolQ, Winograd and ARC), plus AA-LCR, AA-Omniscience, QASC and CommonsenseQA. Use their known failure modes and invented unit cases. The four latter families are replayed for regression diagnostics. No fresh estimate is claimed here.
* Internal validation reserves LiveBench Math and Reasoning from the previously screened sources. Use the earliest and latest pinned snapshots, all shared IDs, excluding additions. Both were visible in V4. Do not tune on these results. For the multiple-choice simulation take the first four distinct nonblank answer strings starting at each position cyclically, then rotate by position. These are constructed options. Real publisher changes and simulated changes are separate.
* Final test starts unselected. Freeze all engine, verifier, input mapping, comparison and scoring code plus thresholds before looking for new benchmarks. Record the SHA-256 digest of this local freeze, then log searches, attempted and excluded sources. Do not tune or select on results. Never recycle this test for evaluating a subsequent repair.

## Selection after freeze

Seek public English benchmarks outside all previous families with a labelled validation or test split. Use the first two accessible independent families with a nonempty standalone question, 3 or more ordered text options and one answer index or label. Prefer validation then test. Keep repeated stems and option strings. Reject a family derived from an excluded family. Use all eligible rows up to 500 per family, selecting by ascending SHA-256 of seed, family and source position. Screen normalized stem overlap against available development and validation inputs and between final families. Report exclusions. Pin file URLs, revisions, digests and row mapping before inspecting any test results. Check for a traceable natural publisher revision separately. Report if none is established. A fresh synthetic test on real choices estimates mechanical behavior only.

## Cases and comparisons

Seed 20261214. Run shuffled copies and shuffled source records without using IDs for V5 linking. Each method sees the same source corrections and the same copies. Native options are available for matching. The fixed legacy interfaces see their equivalent projected representation. Compare frozen V1, frozen V4, normalized exact lookup, direct ID where available, guarded rekey, fuzzy, embedding nearest neighbor, embedding with option alignment, and V5 with and without semantic retrieval. Use the same embedding model and fixed scoring rules across splits. Index-based baselines explicitly use a stable source ID. Preserve local question wording on answer-only edits.

* Rekey shifts the correct position one slot cyclically. Replacement corrupts only the correct answer text. In mixed rekey every third row needs a change, the rest contain an unexpected local gold or a duplicate destination. Controls must remain untouched.
* Drift reorders options, adds a neutral question wrapper and shuffles rows. Competing edits and altered local keys are also tested separately in unit fixtures. Include easy cases. Never pool repeated scenarios. This wrapper is artificial, not a real paraphrase sample.
* Primary outcome is full native restoration per eligible request, retaining abstentions. Measure edits, wrong edits, invalid outputs, protected changes, review and skip counts, and changed rows on a second V5 run. Report precision among edited rows and coverage separately. Show an operating curve by filtering accepted matches at fixed score cutoffs. Do not select a cutoff on test. Assess advantage only against relevant comparators, with paired win/loss counts. No forced winner or general safety claim.
* Corrections require an externally verified ledger hash in the CLI. Even an approved record can be wrong. Evaluate the unsafe ID-ledger stress case both with and without approval. Do not treat automatic refusal of unapproved records as evidence of superior accuracy.

After the development run we added one diagnostic baseline before validation. It ignores the question, requires a unique full option multiset, checks the old gold and aligns by option text. This gives the comparator access to the same full source options as V5. It can match unrelated stems if they reuse options. We also strengthened the independent output check for source identity.

This is a local protocol and digest, without external preregistration. Neither the historical search nor the text screen can exclude all undocumented prior exposure.
