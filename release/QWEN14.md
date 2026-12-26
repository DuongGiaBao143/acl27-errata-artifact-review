# Which part of the score gap comes from grading?

Run the following from the unpacked archive with Python 3.12.

    python reproduce/verify_qwen14.py
    python -m pytest -q test_qwen14.py

The same results appear under `qwen14` in the study-wide offline report. Table 6 uses `qwen14.paired`. This check recomputes scores from binary grades. It does not run inference or validate the proposed answers.

## Design

This additional comparison is separate from both archived five-shot panels and the retrospective public replays. We used [Qwen2.5-14B-Instruct at revision cf98f3b3](https://huggingface.co/Qwen/Qwen2.5-14B-Instruct/tree/cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8). The three registered Redux tasks supplied their own included items, zero-shot prompts and grading functions at the revisions in [NATIVE.md](NATIVE.md). One shared Transformers backend evaluated 16,730 task inputs. This compares task pipelines under a constrained answer protocol. It cannot predict each command-line tool's default free-form accuracy.

For each prompt use the checkpoint tokenizer with no added special tokens. Move Lighteval's final space from the prompt to the candidate continuation. Keep the English lm-eval prompt as rendered. For EvalScope, wrap the rendered prompt in one user message, apply the tokenizer chat template with the generation prompt enabled and append `ANSWER:`. The model is scored immediately at that boundary, even though the question includes a reasoning instruction. No rationale tokens precede the choice.

Each continuation consists of one space and one of A through D (token IDs 362, 425, 356, 422). Verify that each continuation adds exactly that one token to the input. Use the last-position logits, compute log-softmax in float32 and select the first maximum in A–D order. The run used BF16, SDPA, PyTorch 2.11.0+cu128 and Transformers 5.27.1. It sorted each task by increasing token length, used left padding, at most 24 items and at most 4,096 padded tokens per batch. Different numerical implementations can affect ties.

Pass the four log probabilities to the Lighteval likelihood metric. Send the bare letter to English lm-eval and the letter prefixed with `ANSWER: ` to EvalScope. Both native extractors retained every selected letter. Any change between input conditions combines prompt wording, formatting and answer boundaries. The two-column contrasts within each row use the same selected letters.

## Ledger and checks

The ledger `study/qwen14_grades.csv` contains identifiers and binary grades only. The release omits the model files, logits, selected letters, prompts and benchmark text. The verifier joins the ledger to the released Redux alignment and checks membership, blank cells, attainable grade pairs under the four native verdicts, counts and the digest of the original ledger with LF line endings.

| Column | Choices | Grading rule | Coverage |
|---|---|---|---|
| light_original | Lighteval | Original key | All 5,700 |
| lm_original | English lm-eval | Original key | 5,330 retained |
| scope_revised | EvalScope | EvalScope acceptance | All 5,700 including rewritten options |
| light_revised | Lighteval | EvalScope acceptance | 5,669 aligned items |
| scope_original | EvalScope | Original key | 5,669 aligned items |

For the paired contrast exclude the 21 option rewrites and ten mismatches after input normalisation. Compare the two rules on the same choices before comparing task totals. Starting with Lighteval choices under original keys, changing inputs first gives 4,539 → 4,373 → 4,431. Changing grading first gives 4,539 → 4,599 → 4,431. The intermediate scores depend on the order. The net difference of 108 fewer hits is common to both paths.

For filtering, first score Lighteval choices on all items and on the 5,330 items included by English lm-eval. Then compare choices under the same original keys on those 5,330 items. Removing the nine retained input mismatches gives a separate comparison of all three tasks on 5,321 items. A blank in the ledger indicates an excluded comparison and never counts as an incorrect answer.
