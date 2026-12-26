# API terms and benchmark exposure

Reviewed 13 December 2026 for the MMLU adjudication and controls in Appendix D. This review covers the documented direct API workflow. It cannot certify the private contracts, account settings or data handling of individual historical requests.

## What went to the providers

The [adjudication script](../../artifact/code/adjudicate.py) builds prompts from subjects, questions, ordered choices and two candidate letters. It calls Anthropic Messages and OpenAI Responses. The [controls](../../artifact/code/adjudicate_controls.py) also use distractor pairs and repeat questions with reordered options. The free-answer prompt omits the proposed keys. The scripts use leaderboard predictions locally to choose distractors. The prompts do not include the prediction files.

The archived outputs link to **300 distinct MMLU items**. They cover 100 proposed corrections, 100 random controls and 100 hard controls. The memorisation checks reuse items. The 1,419 cached responses include repeat evaluations and tie-breaking. The cache records outputs and token counts, so it cannot reconstruct exact transmitted requests, retries, server logs or account settings.

Run this offline against the complete 29 November 2026 snapshot with Python 3.12 and PyArrow. Pass the directory containing `artifact/` and `SHA256SUMS.txt`.

```sh
python analyses/api-terms/check_sources.py /path/to/snapshot
```

The check verifies the archived files it reads against the manifest, joins cached IDs to the original MMLU questions and choices, and checks the 100 adjudication keys against the stored Redux mapping and raw annotations. It prints only counts. It does not assess the correctness of the proposed keys.

## Source terms

| Input | Terms declared by the source | Scope of this check |
|---|---|---|
| [MMLU](https://huggingface.co/datasets/cais/mmlu), revision `c30699e8356da336a370243923dbaf21066bb9fe` | The archived dataset card points to the [MIT notice](https://github.com/hendrycks/test/blob/master/LICENSE). | Preserve applicable notices. The card does not establish the chain of rights for every underlying exam question. |
| [MMLU-Redux 2.0](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0), revision `372ea425445d51e1ba1188c56e5e893f8138621f` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the published dataset. Its card credits MMLU for the questions, choices and original keys. | Attribute reused annotations, link the licence and identify changes when sharing adapted material. |

We expect limited additional exposure of the underlying questions and proposed keys because the source datasets were already public. The pairing, ordering and experimental context can still convey new information. We did not measure subsequent training or contamination. Neither public access nor these licence labels alone establish permission for every input or for republication of raw prompts.

## Commercial API terms

| Provider and interface | Training and input rights | Storage and exceptions |
|---|---|---|
| OpenAI Responses | [Services Agreement §§4.1–4.3](https://openai.com/policies/services-agreement/) requires the customer to hold the necessary input rights and evaluate outputs. API training is off by default unless the customer opts in. | [Data controls](https://developers.openai.com/api/docs/guides/your-data) distinguish default response state retention (at least 30 days) from abuse monitoring logs (normally up to 30 days, with exceptions). The code omits `store`. Project or organisation policies such as Zero Data Retention can override defaults. |
| Anthropic Messages | [Commercial Terms §§B, D.3 and L.1](https://www.anthropic.com/legal/commercial-terms) require input permissions and appropriate review of outputs. [API training is off by default](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training). Feedback or explicit sharing, including [Development Partner Mode](https://www.anthropic.com/legal/service-specific-terms), can change that. | [Standard API retention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) generally deletes inputs and outputs within 30 days. Contract terms, service features, legal duties, safety flags and [covered model requirements](https://privacy.claude.com/en/articles/15425996-data-retention-practices-for-covered-models) may change this. |

The linked public agreements display effective dates of 1 January 2026 (OpenAI) and 17 June 2025 (Anthropic). The archive date does not establish the dates or terms of individual calls. The reviewed files contain no evidence sufficient to verify historical project sharing settings, feedback submissions, retention exceptions, or a separate negotiated agreement. For a stronger claim, obtain dated confirmations for the OpenAI project and Anthropic workspace that made the calls, and check that the submitting party held the required permissions. Never attach API keys or full prompts.

For release, distinguish model judgements from independently verified answers. Check any redistributed output for copied benchmark text and retain attribution. Third-party materials retain their own terms under the [project licence scope](../../README.md#code-license).
