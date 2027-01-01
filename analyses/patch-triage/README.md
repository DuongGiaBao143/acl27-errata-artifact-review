# Patch triage: AUTO, REVIEW or SKIP

This analysis joins the edits that frozen V1 and the direct ID or position join made for the same requests, then tests a gate that writes an edit only when both made exactly the same one. The edits come from run `e4165ff2`. No matcher was rerun.

**Main results**

- On the seven natural copies the gate keeps all 2,151 primary V1 edits. It **does not make V1 more precise there**. It sends the 235 edits that only the ID join makes to review.
- Under the full policy it moves one of 2,349 V1 edits to review: the known wrong relabel on Yoruba `abstract_algebra/24`.
- When options are permuted or row numbers are stale, the direct join writes wrong edits and the gate writes none. V1 alone also wrote no known wrong edit in these conditions, and it covered far more requests.
- Agreement on row and key says nothing about meaning. Translated edits still need review.


## The gate

| Decision | Condition |
|---|---|
| AUTO | V1 at 0.65 and the ID join both edit, with the same row, original key and action, and the same replacement for a relabel |
| REVIEW | Both edit but differ (`disagree_row_or_key`), or only one edits (`only_id_edits`, `only_v1_edits`) |
| SKIP | Neither edits: no row (`absent`), correction present (`already_corrected`), other key (`changed_key`), or the methods report different states (`mixed_status`) |

[triage.py](triage.py) sees only what each method wrote. It uses no reference verdict and no rating. The gate was proposed after errors on these copies were known, so these results are exploratory.

## Seven natural copies

The primary policy has 7 × 341 = 2,387 requests and the full policy 7 × 373 = 2,611. Every method has one row per request. The last four columns give automated verdicts on written edits.

| Policy | Method | AUTO | REVIEW | SKIP | Correct | Wrong question | Wrong option | Unresolved |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Primary | ID or position | 2,386 (99.96%) | 0 | 1 | 2,372 | 3 | 0 | 11 |
| | V1 at 0.65 | 2,151 (90.11%) | 0 | 236 | 2,138 | 3 | 0 | 10 |
| | Gate | 2,151 (90.11%) | 235 (9.84%) | 1 (0.04%) | 2,138 | 3 | 0 | 10 |
| Full | ID or position | 2,610 (99.96%) | 0 | 1 | 2,596 | 3 | 0 | 11 |
| | V1 at 0.65 | 2,349 (89.97%) | 0 | 262 | 2,335 | 3 | 1 | 10 |
| | Gate | 2,348 (89.93%) | 262 (10.03%) | 1 (0.04%) | 2,335 | 3 | 0 | 10 |

The automated reference uses the same IDs and positions as the direct join. It can therefore confirm transfer to the documented row, but it is not an independent test of the ID join or the gate.

Of the 235 primary review cases, V1 found no row for 210, linked another row for 7, and found the same row but could not match the original key for 18. The reference accepts the ID edit in 234 of them. Yoruba accounts for 170.

By action, the primary gate writes 1,720 of 1,911 drops and 431 of 476 relabels. By copy it writes between 50.15% (Yoruba) and 99.12% (Indonesian). See [all actions and copies](results/policy_by_action_and_lang.csv).

V1 leaves 236 requests unedited and the older ledger lists 234 skips. The ledger omits Italian `public_relations/105`, where the copy's key differs from the source, and Yoruba `business_ethics/6`, where the reference found no row.

## When IDs or options break

These are Chinese and Korean copies, 682 primary requests per condition. "Wrong" counts wrong questions and wrong options.

| Condition | ID edits | ID wrong | V1 edits | V1 wrong | AUTO | AUTO wrong | REVIEW |
|---|---:|---:|---:|---:|---:|---:|---:|
| Natural | 682 | 1 | 599 | 0 | 599 | 0 | 83 |
| Rows shuffled, IDs move with rows | 682 | 1 | 599 | 0 | 599 | 0 | 83 |
| Also 20% of rows removed | 534 | 0 | 470 | 0 | 470 | 0 | 64 |
| Also options permuted | 142 | 11 | 466 | 0 | 108 | 0 | 383 |
| IDs missing, rows shuffled | 0 | 0 | 599 | 0 | 0 | 0 | 599 |
| Stale row numbers, rows shuffled | 170 | 165 | 599 | 0 | 0 | 0 | 626 |
| Stale row numbers, 20% removed | 137 | 135 | 470 | 0 | 0 | 0 | 501 |

Shuffling alone does not break the direct join in run `e4165ff2`, because that run moves each ID with its row. The two stale rows are a new replay. It applies the old row numbers to the same shuffled files, whose hashes match the run, and uses the V1 write rule. It adds no model output.

The gate is safe here because it stops. After permutation it writes 108 edits where V1 writes 466 that the reference accepts. A user who lacks reliable IDs gets no AUTO edits at all. See [every condition, copy and policy](results/policy_comparison_summary.csv).

## Thresholds 0.62 and 0.65

The CLI matcher defaults to 0.62. The paper's frozen setting is 0.65. Evidence at one threshold does not cover the other.

| Policy | Setting | Edits | Correct | Wrong question | Wrong option | Unresolved | Gate AUTO | Gate REVIEW |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Primary, 2,387 | Shipped 0.62 | 2,194 | 2,180 | 4 | 0 | 10 | 2,193 | 193 |
| | Frozen 0.65 | 2,151 | 2,138 | 3 | 0 | 10 | 2,151 | 235 |
| Full, 2,611 | Shipped 0.62 | 2,400 | 2,385 | 4 | 1 | 10 | 2,398 | 212 |
| | Frozen 0.65 | 2,349 | 2,335 | 3 | 1 | 10 | 2,348 | 262 |

Lowering the threshold changes no existing edit. It adds 43 primary edits, 42 correct and one wrong, and 51 full edits, 50 correct and one wrong.

- **Hindi `logical_fallacies/93`, MMMLU copy.** At 0.62 V1 drops row 6706 instead of row 6765. At 0.65 it finds no row. The gate sends it to review at both thresholds.
- **Yoruba `abstract_algebra/24`, full policy only.** Both methods find row 24. V1 changes B to C at both thresholds, while the ID join writes the specified D. The gate sends it to review. It is not one of the primary requests.

The [threshold table](results/threshold_062_vs_065.csv) lists each copy and action. Do not choose a new threshold from these rows.

## Verification

Run `python -m pytest -q analyses/patch-triage/test_patch_triage.py` for the machine-policy checks. This review copy excludes the historical rating forms and their dependent analyses.
