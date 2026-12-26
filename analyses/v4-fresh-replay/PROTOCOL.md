# Fresh replay protocol · 2026-12-14

Local exploratory design fixed after input inspection and before the first scores. No external preregistration. No change to the manuscript, reviewer release or V1. Keep this evaluation separate from all previous trials. No tuning or second choice of cohorts after scoring.

## Provenance

The V4 archive and native adapter at Git 88f77bf868618b375cec08485fb9b4d95c2720e1 predate selection. Check SHA-256 for each before import. Use the original V1 command for context. All 11 inputs are pinned in inputs.json (SHA-256 caf5818726501bdc774eb94405cf4c65febf2bc72ea94646972e3e23281c70e0 with LF).
Inspect the local archive, tracked code and experiment logs for exposure. Exclude the paper families, SimpleQA and variants, GPQA, MMLongBench-Doc, BoolQ, Winograd, ARC and any previous trial input. The new names have no matching use in the inspected development evidence. Unrecorded exposure cannot be ruled out.

## Scoring rules

Use the same source-only errata-patch/3 question records with full before and after QA payloads for all engines. Test both real CLIs on shuffled projected rows (seed 20261214), no identifier linking. Row IDs are for offline scoring only. Use exact normalized unique-question lookup with full payload overwrite as a simple comparator. For existing-option rekeying also use a native comparator requiring unique normalized stem, expected old gold and unique normalized options, then locate the new key by answer. No semantic inference.

* AA-LCR v1.0.0 to v1.1 is the primary real correction case. Include all 100 rows, 16 corrected keys and 84 unchanged. Score the same 16 records separately on the earlier pre-encoding-fix snapshot, preserving that copy's wording. Also report the cumulative earlier-to-latest diff separately. These scenarios overlap.
* LiveBench Math uses the 232 shared IDs from July 2024 to April 2025. Ten prompt changes keep the answer fixed. Count as wording updates. Ignore new IDs. Later math and both reasoning comparisons yielded zero additional shared QA changes. Exclude zero-target comparisons from performance rates.
* AA-Omniscience-Public is a negative stress test only. Equal ID joins produce 135 question and answer replacements, including reassigned questions. Exact wording joins show 513 shared questions and no changed answer. Feed the unsafe ID-only ledger deliberately to measure how often edits pass through without provenance checks. Report changes, never correction precision. Do not use these patches.
* CommonsenseQA and QASC use every validation row and original option positions. Controlled rekey shifts the gold by one slot cyclically and asks for the original. Controlled replacement substitutes a unique marker for the gold text and asks for the original. Keep ambiguous rows in the denominator. In a separate mixed rekey replay, original index modulo three selects eligible rekey (0), unknown third gold (1), or duplicated destination distractor (2). The latter two must stay exactly as received. Include all requests. No changes to the source files.

Use exact field equality for free responses and full restored option list, question and gold position for multiple choice. Count invalid reconstructions as failures. Count changed protected rows on the projected output even if reconstruction fails. All abstentions stay in the eligible denominator. Report CLI statuses and repeat V4 on its own output with the original ledger. Separate running a second time from the correctness check. Do not pool overlapping conditions. This measures applying supplied changes, without validating the source, detecting errors, testing full documents or simulating independent adoption.
