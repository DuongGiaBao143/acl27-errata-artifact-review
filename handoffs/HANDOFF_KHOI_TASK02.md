# Which GSM8K version did Swiss AI evaluate?

**Owner:** Khôi · **Task:** #2 · **Review:** R1-W3 and R2-W4

Count published GSM8K-family test evaluations in the Swiss AI Apertus collection from the time GSM8K-Platinum became available on Hugging Face. Report how many evaluations identify the original dataset, how many identify Platinum, and how many leave the version undetermined. [Review checklist](../review.md)

**Completed.** All 16 models had a recorded evaluation on each version (16 original, 16 Platinum, 0 undetermined). [Run ledger](../deliverables/khoi_r1w3/eee_gsm8k_runs.csv) | [Report](../deliverables/khoi_r1w3/REPORT.md)

## Start with two known evaluations

Both records below identify `swiss-ai/Apertus-v1.5-8B` and the same evaluation timestamp on 14 July 2026 UTC. They count as **two evaluations** because the model ran on two different tasks.

| Logged dataset ID | Test items | Expected class | Source |
|---|---:|---|---|
| `openai/gsm8k` | 1,319 | Original | [Evaluation record](https://huggingface.co/datasets/evaleval/EEE_datastore/resolve/0337090c95406ef3eaaf376c689887d38de2b9b0/flat/objects/08/58/0858e3f3-dd92-4424-b274-dd8dcb6f12e0.json) |
| `madrylab/gsm8k-platinum` | 1,209 | Platinum | [Evaluation record](https://huggingface.co/datasets/evaleval/EEE_datastore/resolve/0337090c95406ef3eaaf376c689887d38de2b9b0/flat/objects/fa/b0/fab09aab-45e5-4027-9317-dfe66f54a1d2.json) |

## Count the collection

1. Read the pinned JSONL index. Each row gives an `object_path` relative to the dataset root and a `sha256` checksum. Fetch the objects at that same revision. [Swiss AI collection index](https://huggingface.co/datasets/evaleval/EEE_datastore/resolve/0337090c95406ef3eaaf376c689887d38de2b9b0/flat/indexes/by_collection/swissai_apertus_evals.jsonl)
2. Inspect each object's `evaluation_results[]`. Look for GSM8K-family test evaluations using the evaluation name, dataset name, repository ID and candidate aliases. This lets a recognisable GSM8K task enter the denominator even if its version is unclear. Compare the logged `evaluation_timestamp` in UTC with the Hub creation time of **6 March 2025 at 18:41:25 UTC**. Report unreadable objects and missing evaluation dates separately. [Platinum repository metadata](https://huggingface.co/api/datasets/madrylab/gsm8k-platinum)
3. Count one execution of one model on one task once. Collapse repeated metrics and duplicate exports of the same execution. Retain distinct runs when the records identify them. Save the identifiers and the deduplication rule so another reader can reconstruct the count.
4. Classify each eligible evaluation using its result-level `source_data.hf_repo`. For an alias, record the evidence linking it to a version. Assign **undetermined** when the evidence is missing or conflicting. Use `source_data.samples_number` as a cross-check.

## Deliverables

- An extraction script, a command to reproduce the count and a CSV with one row per evaluation. Include the model, task, UTC timestamp, evaluation ID, dataset ID, split, sample count, class, reason and pinned source link.
- A table in which **original + Platinum + undetermined = all eligible evaluations**. Report how many duplicate exports were collapsed and what could not be inspected or dated. Check that the two example records receive the expected labels.
- A sentence for §5.1 and a short appendix methods paragraph. Scope the finding to the logged dataset IDs in this Swiss AI collection, describe the validation performed and state the limits of extraction. Suggest how Figure 1 should give download counts less prominence once the evaluation counts are available. [Results](../manuscript/sections/06_results.tex) · [Figure 1](../manuscript/sections/01_introduction.tex)
