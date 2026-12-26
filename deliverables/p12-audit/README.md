# P1.2 review crosswalk

This internal record follows [the December 16 synthesis](../review-synthesis-2026-12-16-d9fe2a86/REPORT.md). The S and A identifiers refer to the earlier simulated panels. Grouped rows cover all 27 checks. No rating forms or reviewer files enter the anonymous kit.

## Scope

The audit traces inclusion and accepted answers (RQ1) and rescores fixed choices (RQ2). The copy inventory describes files. The optional linter locates candidates for inspection. Neither determines the scoring masks. The CLI comparison now leads with 0.62, the existing default. The separate German calibration for the census and the 0.65 comparison retain their original settings. No encoder or grader was retuned.

| Earlier flags | Resolution and evidence |
|---|---|
| A1-C1 | The dagger in Table 13 marks five of the nine translation rows labelled cascade. See the generated table and its generator. |
| A2-C1 | Appendix D, Table 22 separates 9,614 current records and four MMLU flags withdrawn between Redux versions. The archived total stays 9,618. |
| S1-C8, S3-C2 | Ethics identifies the 100 item IDs, the models that voted and the optional legacy policies. No archived rating form or model vote sets a grading target. |
| S1-C9, S2-C1, S2-C2 | The abstract and §5 count 5,680 changes among 391,851 model–item decisions. In §5.4 the gains/losses are 76/18 on EvalScope choices and 75/15 on Lighteval choices. |
| S2-C3 | File identity is conditional on the audited loads. It does not pin the data used for an external score. |
| S1-C1, S1-C2, S2-C5, S2-C6, S3-C8 | Appendix A maps 127 inclusion decisions to 117 eligible Hub entries, 121 with the four below threshold and 133 with twelve harness files. Eligibility leaves 129, applicability 125 and date selection 52. Table 7 splits the 47 Other entries by opportunity. The 12 later-file cases exclude TruthfulQA. |
| S1-C3, S3-C3 | Appendix B reports 18 groups and the 17-group sensitivity pooling Mixtral with Mistral. Both use the same 69 models. |
| S1-C5, S3-C6 | Appendix A separates 2,613 documented edge pairs from 21,893 present item–configuration pairs and four translation matches from the one in the dated Other subset. |
| S1-C7, S2-C7, S3-C1 | §3 accounts for all 106 wrong-key flags. There are 100 different targets, five missing proposals and one unchanged key. |
| S2-C8 | Figure 3 distinguishes retaining a key, replacing it and excluding a question. |
| S3-C5, S3-C6 | Table 18 accounts for 2,611 requests per method. The default adds 50 reference matches and one wrong-row deletion over 0.65. A writable REVIEW can reach a candidate file. No-edit counts differ from disagreement counts. |
| S1-C4, S3-C7 | Table 16 and §5.3 place the two ties in the additional 100-model panel. The original 69 all gained under the combined policy. |
| S2-C4 | Table 5 distinguishes the 2.133-point maximum on 5,700 inputs from 2.139 after excluding ten mismatches. |
| S3-C4 | Appendix C specifies separate German calibrations. Equal optima at 0.75 do not imply shared calibration. |

The two additional typesetting fixes restore the spaces after the 5,700 macro in Appendix A and after the Python executable in the GSM8K command in Appendix D.

## December 17 follow-up

Six independent simulated reviews used the same extraction from the clean build of d59aae2. The submitted PDF had SHA-256 prefix C7B83B29. Astra xhigh returned 3/3/3. Sonnet 5.5 high returned 2/3/3 after the xhigh launcher failed before submission. The difference in settings limits comparison with December 16. No reviewer awarded 4 or 5. These ratings do not apply to the subsequent editing pass (PDF 50674B71).

The follow-up clarifies the 187 equal-letter pairs, the two weighting schemes, the unit of the Okapi count, the MBPP split, translation edges, the historical question-only linter edit and the French ProX denominators. For the last check, the source counts are in [the linkage audit](../../analyses/lineage-audit/counts.json). Queries without a counterpart before masking can contribute a wrong prediction to precision without entering either recall or the deletion false-link denominator. The paired scoring results did not change.

## Verification boundaries

Use the checks in [CODEX.md](../../CODEX.md) and the [release instructions](../../release/README.md). The [linter check](../../release/reproduce/verify_linter_default.py) verifies the shipped aggregates against the pinned baseline ledgers. It does not recompute embeddings or establish translation validity. The seven-checkpoint replay assesses final choices from a multi-pass procedure. The two external key comparisons do not establish that the same snapshot yields different accepted answers outside Redux.
