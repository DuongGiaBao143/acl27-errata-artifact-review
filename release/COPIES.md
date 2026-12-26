# Copies from other publishers

Appendix B.8, Table 25 evaluates the proposal rule now used by `--translated`. Harrier proposes a row and replacement option. When MEXMA also proposes an edit but selects a different row or option, the tool withholds the proposal. If MEXMA makes no proposal, the Harrier proposal stands. Both use V1 at 0.55. The table comes from an experiment on stored links. It does not count writes produced by the current CLI after its additional content and file checks.

## Check the counts offline

```
python reproduce/verify_copies.py
python -m pytest -q test_copies.py
```

`study/third_party_links.csv` holds the same 100 Redux single-key replacements for each of 53 copies. Each row records item IDs, row numbers, option indexes, link scores and stages without question text. The verifier checks the 100 distinct source IDs in each copy and recomputes Table 25. `with_item_ids` covers the 47 copies with reference IDs. `judged_without_ids` covers the other six copies using `study/third_party_judged.csv`, which holds 632 model judgements including 58 decoy rows.

The test checks the CLI's veto function against a separate implementation at 0.55 on all 5,300 saved requests and at 0.62 on the 4,700 with a structural reference. It does not regenerate embeddings. A fresh linking run requires the original copies, the canonical data, correction records, model weights and preprocessing for each source. The archive includes no third-party text.

## Compare the veto at fixed thresholds

The original comparison used Veto at 0.55, Harrier and MEXMA at 0.62, and a join by row number. The starred rows in Table 25 add three post hoc controls on the same 4,700 okapi and EU-MMLU requests. We replayed the stored V1 links, applying each threshold to both encoders' embedding scores. Earlier matching stages retain their proposals. A proposal matches only if both the row and the replacement option agree with the structural reference.

| Threshold | Harrier alone | Harrier with MEXMA veto | MEXMA alone |
|---|---:|---:|---:|
| 0.62 | 3,120 / 15 | 3,117 / 9 | 3,025 / 7 |
| 0.55 | 3,185 / 18 | 3,181 / 10 | 3,124 / 10 |

Each cell gives matches / disagreements. Each setting also has one unresolved proposal. The verifier reports abstentions and confirmed absences separately. Only Veto at 0.55 and MEXMA at 0.62 received model judgements on the six FreedomIntelligence copies.

The verifier pairs decisions by request in `post_hoc_with_item_ids`. Only nonzero counts appear under `added` and `withheld`.

- At 0.55 the veto withheld four matches, one row disagreement and seven option disagreements. At 0.62 it withheld three matches and six option disagreements.
- Lowering the threshold for both encoders with the veto active added 65 matches and two option disagreements. It also withheld one match and one option disagreement because MEXMA can now propose a conflicting edit. The net changes were 64 more matches and one more disagreement.

These comparisons leave the original selection rule and evaluation criteria unchanged.

## Inputs

| Source | Copies | Revision |
|---|---:|---|
| `jon-tow/okapi_mmlu` | 31 | `8d7eedb1462c7e310b566d776bb159eb5d627b20` |
| `EC-DGT-AI/EU-MMLU` (non-English test splits) | 16 | `6bf04b0030783b3c9074c8d59416ff761962568a` |
| `FreedomIntelligence/MMLU_Arabic` | 1 | `b89ff6f7eb689c078f4340779f416f5f79e87cf4` |
| `FreedomIntelligence/MMLU_Chinese` | 1 | `8190970ed3cbd255c8fbeb6884b695d1175e9fb1` |
| `FreedomIntelligence/MMLU_Hindi` | 1 | `93fc550a8c8a046cc0cd769a6f01d41ac740d060` |
| `FreedomIntelligence/MMLU_Indonesian` | 1 | `c2773166b459b33e75440f3fb3237f0d6d1886a7` |
| `FreedomIntelligence/MMLU_Portuguese` | 1 | `8074f661be5ed331f11b0f19b2c7d3c1a5f08133` |
| `FreedomIntelligence/MMLU_Spanish` | 1 | `1a70c4272d49d942164d3ad62d90b9d4773e65bb` |

Models: `microsoft/harrier-oss-v1-0.6b` at `f9b9dc8d367d443f2479d27aa5d8d2850c0774ee` and `facebook/MEXMA` at `c23e4c68ecc94a32c483fed8e947ccd0caaa3e58`. Judge: `gemini-4-neon-medium` through the Antigravity CLI, in batches of 20 pairs.

## Order of decisions

The veto idea arose after inspecting the 100 replacements. We used those requests for development. [The development grid](study/veto_development.csv) records 13,000 requests per setting (100 replacements across 41 Global-MMLU translations in three conditions and seven MMLU-Indic translations). The verifier selects among seven shared thresholds from 0.45 to 0.70 and one two-stage alternative (`tiered`). The alternative applies the MEXMA veto at 0.62 and allows additional Harrier proposals below 0.62 down to 0.45 with BGE confirmation. Single-encoder rows are controls. Of settings with at most 0.5% disagreements among resolved proposals, we selected the most matches, breaking ties by fewer disagreements and then a stricter threshold. The check uses the recorded totals, not the underlying development links.

The rule, the 53 copies and two pass conditions were fixed before any of these copies was linked: on okapi and EU-MMLU pooled, at most 0.5% of compared edits disagree with the reference, and more edits match than with V1 and MEXMA at 0.62. A first launch on a laptop GPU crashed before linking any copy; the run that produced these decisions used an A100 and reproduced stored German links on 2,098 of 2,100 requests for each encoder.

## Reading the counts

- With item IDs, the reference is the row with the requested ID; the IDs were hidden from the linker. A missing ID counts as a removed item, and any edit for it counts against the policy. Repeated IDs leave a request unresolved.
- One Hungarian EU-MMLU row carries an extra translated word in its ID. The edit on it is correct by inspection and is still counted as a disagreement.
- The judge saw neither the policy nor the other proposals. No person checked its judgements. The decoys are rows assigned to another item, so they do not measure how often the judge accepts a near-duplicate.
- Requests repeat 100 replacements across languages. Agreement with a reference does not show that a proposed key is correct.

## Check the actual files written by the CLI

This separate follow-up uses the default translated writer and recomputes both encoders. The saved links in Table 25 omit the item and option margins needed for write decisions. Do not interpret that table as a count of changes to files.

Run `python reproduce/verify_writes.py` offline. It checks all 5,300 request identities and the digest of `study/third_party_writes.json`, compares fresh and archived proposals and recomputes agreement for proposed and written edits. Each ledger entry identifies a source item and a copy. Each non-null edit contains a zero-based row and option. The verifier uses the recorded write decision. Reopening the candidate files requires the full run below.

| Reference | Requests | Fresh proposals | Writes | Writes matching reference | Withheld matches | Withheld disagreements | Withheld unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| IDs on 47 copies | 4,700 | 3,179 | 1,980 | 1,979 | 1,189 | 9 | 1 |
| Archived model judgements on six copies | 600 | 565 | 374 | 374 | 187 | 4 | 0 |

Relative to the archived veto proposals at 0.55, 17 proposals disappeared and four appeared before file checks. We make no attribution to a particular runtime setting. In the fresh run all 2,354 writes were AUTO. The sole written disagreement was EU-MMLU Hungarian `college_chemistry/12` (row 216), counted as a row mismatch under the ID rule above. The `correct` outcome denotes agreement with the indicated reference. It does not certify the translation or the source correction.

To check repeated failures, the verifier groups requests by source UID within each reference and takes the union of UIDs across references. See `source_items` in each group and `source_union` in the output.

| Reference | UIDs proposed | UIDs written | Proposal disagreements | UIDs with a disagreement | UIDs with a written disagreement |
|---|---:|---:|---:|---:|---:|
| IDs | 97 | 84 | 10 | 8 | 1 |
| Model | 100 | 83 | 4 | 4 | 0 |
| Both sets of copies | 100 | 88 | 14 | 11 | 1 |

The 14 disagreements cover nine single occurrences, three instances of `high_school_biology/114` and two of `virology/62`. The biology UID occurs under both references. The unresolved proposal does not count as a disagreement. A UID counts as written if at least one copy received its edit. These numbers describe recurrence across copies of the same source items. They cannot establish performance on previously unseen corrections.

We ran up to three CLI processes concurrently on one Colab A100 (40 GB) with Python 3.13.18, PyTorch 2.14.1+cu130, Transformers 4.51.1 and bfloat16 inference at batch size 16. Processing the copies took 11,248.9 seconds. The public driver runs one copy at a time. The following commands create new per-copy records. Recompute outcomes within that run if the proposals change.

Hydrate MMLU in the extracted kit and install the translated matcher dependencies as described in the README. Download the publisher test files at the revisions above. Inside a separate RAW directory, preserve repository paths below each owner and dataset name joined by two underscores (for example, `jon-tow__okapi_mmlu/data/de_test.json` and `EC-DGT-AI__EU-MMLU/data/test/CS_CZ/`). Put the Arabic, Chinese and Hindi FreedomIntelligence directories directly under RAW, and the Indonesian, Portuguese and Spanish ones under `RAW/xfam_mmlu/`. Each contains `mmlu_LANGUAGE/test/` with 57 headerless CSVs. The driver reads them in filename order into a temporary JSONL while retaining row order, all four options and the original key. The EU comparison uses logical columns, excluding pandas index metadata.

```sh
python reproduce/hydrate_records.py --work-dir . --family mmlu
python reproduce/write_copies.py --raw RAW --out NEW_OUTPUT
python -m pytest -q test_write_copies.py
```

Each invocation uses all 14,042 English items, all 373 requests, and `--translated --fix` with no threshold override. No ID column is supplied for matching. Exit code 1 can indicate live issues. We require both the report and the candidate file. The driver reopens each candidate, checks the row count, order, values and answer types, and rejects any change outside the reported AUTO relabels. It discards the temporary copy and records hashes, time and decisions on the 100 single replacements. An archived proposal and a fresh proposal may differ even before the writer checks. The ledger separates this difference from withheld proposals.

We compare the 47 identified copies against the same structural reference as Table 25. It assumes that the option order is unchanged. For the six other copies the driver reuses a non-decoy judgement only for the identical language, source ID, row and option. It leaves any other proposed edit unjudged. Neither reference establishes independent bilingual accuracy.

## Blinded comparison of questions and options (Appendix B.8, Table 26)

From the unpacked kit, run the following commands offline.

```sh
python reproduce/verify_translations.py
python -m pytest -q test_translations.py
```

The verifier checks the writer ledger, joins every proposed edit by suite, language and source UID, checks the recorded row and option, and recomputes the three decision rules. It recovers the table, the overlap of flags on written edits and the two source IDs flagged by all three procedures. It starts from normalized model decisions. It cannot regenerate model outputs, validate the underlying text or verify a translation.

### Inputs and blinding

We used every proposal from the separate file run above. The 2,354 written edits and 1,390 withheld proposals share source questions. They span 88 and 87 source UIDs respectively, with 100 distinct source UIDs in their union. The proposal rule had been developed with the same 100 replacements. A pilot on 116 pairs from these copies informed judge selection. The first CLI protocol preceded full judging. The two API checks followed inspection of the CLI results.

For the initial judges we interleaved 300 decoys with 3,744 real proposals in 135 batches of at most 30 pairs. Each English UID occurs at most once per batch. The API checks reused the same user messages. Judges saw opaque IDs, the English and translated questions, both ordered lists of four options and two zero-based selected indices. We supplied no previous judgements, structural reference, indication of decoy status or write decision. The two checks asked whether the row translated the same item even if poorly, and whether the indicated option expressed the English option. We asked for a JSON array with an ID and two booleans per pair. A judge accepted a pair only if both were true. The task did not assess the factual correctness of the English key.

Decoy construction used Python's random seed 20261225. We shuffled proposals that matched their earlier reference. An option decoy retained the row and substituted another option with different English and translated strings, preferring greater token overlap with the intended English choice. A row decoy retained the index and substituted an available question from the same subject in a copy with IDs. We chose the largest eligible Jaccard similarity between sets of lowercased word tokens in the English questions and options (0.2 to 0.9 inclusive). The two types each contributed 150 pairs. They test sensitivity to constructed changes. A different index alone need not imply different meaning.

### Three configurations

- **Panel (CLI)** used Gemini 4 Hydrogen (low, Antigravity CLI) and Claude Haiku 5.5 (medium, Claude Code), with Gemini 4 Neon (medium) deciding disagreements on the combined pass decision. We repeated 77 Haiku batches with strict connector configuration after observing excess input token counts. We used the replacement batches regardless of their verdicts. We rechecked all disagreements for a deciding Neon vote. The preliminary and cleaned runs flagged the same number of written edits (12) and respectively 61 and 58 withheld proposals.
- **Panel (API)** requested `gemini-4-hydrogen` (low) and `claude-haiku-5-5` (medium), with `gemini-4-neon` (medium) on disagreements. We used chat completions for Gemini and the messages interface for Claude. In both panels, Neon also saw agreed pairs without seeing the earlier votes. Its decisions on such controls never replaced agreements. Neon had also supplied the earlier reference for six copies without IDs.
- **GPT (API)** requested `gpt-6.1-terra` alone through chat completions, with the service's default reasoning setting and a 5,000-token output limit. No GPT vote affected either panel.

API model names identify requests and returned identifiers. We could not independently verify routing, hidden instructions or model weights. These procedures share inputs, and both panels share model families. They do not constitute three independent replications or isolate the effect of the access method.

### Ledger and interpretation

`study/translation_checks.csv` gives zero-based batch and position, kind (`real`, `option`, `neardup`), source and copy identifiers, the row and option shown, and seven two-bit fields. Read these fields as strings. The first bit is question identity and the second is option correspondence. A value of `11` passes. A blank Neon field means no recorded vote was needed. Only real pairs inherit a written or withheld status from `study/third_party_writes.json`. The verifier checks the digest after normalizing CRLF to LF.

The two panels and GPT flagged 12, 6 and 10 written edits respectively. Of 2,354 writes, 2,333 passed all checks. Among the 21 flagged writes (15 English source items), 16 drew one flag, three drew two and two drew three. All 21 matched the earlier row and option reference. The Spanish okapi example is `virology/130` (row 3108, index 2), and the other unanimous flag is Kannada `virology/64` (row 8717, index 2). The model checks concern what the text conveys. No bilingual reviewers adjudicated them. Because we only check proposals remaining after the veto, this comparison cannot isolate its effect. Table 25 compares the proposal rules at fixed thresholds.
