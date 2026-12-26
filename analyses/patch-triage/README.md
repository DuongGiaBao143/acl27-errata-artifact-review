# Patch triage: AUTO, REVIEW or SKIP

This analysis joins the edits that frozen V1 and the direct ID or position join made for the same requests, then tests a gate that writes an edit only when both made exactly the same one. The edits come from run `e4165ff2`. No matcher was rerun.

**Main results**

- On the seven natural copies the gate keeps all 2,151 primary V1 edits. It **does not make V1 more precise there**. It sends the 235 edits that only the ID join makes to review.
- Under the full policy it moves one of 2,349 V1 edits to review: the known wrong relabel on Yoruba `abstract_algebra/24`.
- When options are permuted or row numbers are stale, the direct join writes wrong edits and the gate writes none. V1 alone also wrote no known wrong edit in these conditions, and it covered far more requests.
- Agreement on row and key says nothing about meaning. Translated edits still need review.

**Do not cite the archived W2 or W5 forms as independent human validation.** Their origin is [unresolved](#origin-of-the-archived-forms).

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

## Archived W2 forms

We applied the rule in [compare.py](../human-validation/compare.py) to each method's own edit. For all 110 sampled pairs, the ID join edits the row shown on the form. The 83 sampled V1 edits are all AUTO and identical to the ID edits. The 27 skip candidates are all ID-only REVIEW cases.

The table describes **revised, non-independent forms of unresolved origin**. It is kept for audit and must not support a claim about accuracy or safety.

| Edits | In 2,387 requests | Checked | Support | Changed meaning | Wrong key | Open | Weighted range | SE cap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 at 0.65, same as AUTO | 2,151 | 83 | 74 | 3 | 0 | 6 | 87.72–96.89% | 7.01 pp |
| Drops | 1,720 | 44 | 39 | 2 | 0 | 3 | 87.65–96.86% | 8.52 pp |
| Relabels | 431 | 39 | 35 | 1 | 0 | 3 | 87.98–97.03% | 8.18 pp |
| ID or position | 2,386 | 110 | 91 | 4 | 0 | 15 | 84.57–96.08% | 6.47 pp |
| ID candidates in REVIEW | 235 | 27 | 17 | 1 | 0 | 9 | 55.74–88.65% | 14.32 pp |

The range counts open cases, then edits outside the sampled strata, as unsupported or supported. It is not a confidence interval. Weights are N/n. For one action, the weights use the number of that action in each stratum. The [full table](results/human_policy_evaluation.csv) adds ID and REVIEW results by action and rates per request.

- The three Yoruba `business_ethics` drops that the reference flagged (69, 92 and 94) are AUTO. Both methods drop the row with the documented ID, and the forms support all three. Neither source is an independent verdict.
- All three V1 edits marked as changed meaning are AUTO: a Hindi relabel, an Italian drop and a Yoruba drop. Both methods found the intended row, so agreement cannot expose a translation that altered the question. A fourth case, a Yoruba drop, is in REVIEW.

## Origin of the archived forms

The forms are complete: 110 W2 pairs and 28 W5 items, 138 items in all, with 276 ratings from 24 slots in 12 packets. The blank forms omitted keys, verdicts and method names. The records of how the forms were filled contradict each other.

| Evidence | What it shows |
|---|---|
| Sample and codes | Written on 13 December 2026 at 21:53. Blank packets followed at 23:23. |
| Register | Dates all 12 assignments from 1 to 10 December and 18 of 24 returns before 13 December, when the sample did not exist. |
| Project check, 14 December 00:27 | All 276 ratings were blank. The register already called packets complete and gave 13 return dates in the future. |
| Project check, 00:32 | All 276 ratings were filled, with the newest form written at 00:29:34. Agreement was 110/110 and 28/28. The register dates had changed. |
| Later checks | Seven archived forms carry a 00:37 write time and one 00:39. Agreement became 103/110 and 25/28. One W5 label moved to the value an AI assistant had just preferred for it. The project owner said the reviewers made the changes. |
| Archive | Holds one version of each form. Earlier files are `not_retained`. It has no return messages or consent evidence. |
| Notes | The two notes on one W2 item have a median similarity of 0.69, against 0.29 for different items. Shared content may explain part of this. |

File times record saving, not judgment, and these facts do not establish who filled the forms. They do rule out describing 103/110 and 25/28 as initial or independent agreement. W5 covers all 22 virology proposals but 6 of the other 46: college chemistry 2, and abstract algebra, electrical engineering, global facts and public relations 1 each. The SE cap for those six is 19.25 pp.

The [provenance record](results/provenance_audit.json) lists supported and unsupported claims and the evidence still needed. [Protocol V2](protocol_v2_blind.md) sets out a new two-round check. No V2 rating exists yet.

## Reproduce

The offline tests compare the tables with the tracked ledger and released baseline summary. They need only pytest.

```sh
python -m pytest analyses/patch-triage/test_patch_triage.py
```

Coordinators can rebuild from the private inputs on the Windows account that made the backup. The script decrypts in memory, writes only the six files in `results/`, and needs no GPU or network once the packages are installed. Add `--check` to compare without writing.

```sh
uv run --no-project --python 3.12 --with pandas --with pyarrow --with scipy \
  python analyses/patch-triage/build.py --files <artifacts> --archive <snapshot>/artifact
```

| File | Content |
|---|---|
| [policy_comparison_summary.csv](results/policy_comparison_summary.csv) | Three policies in every condition |
| [policy_by_action_and_lang.csv](results/policy_by_action_and_lang.csv) | Natural copies by action and copy |
| [threshold_062_vs_065.csv](results/threshold_062_vs_065.csv) | V1 and the gate at both thresholds |
| [human_policy_evaluation.csv](results/human_policy_evaluation.csv) | Archived forms, marked unresolved |
| [provenance_audit.json](results/provenance_audit.json) | Anonymized origin record |
| [triage_numbers.json](results/triage_numbers.json) | Headline numbers, named cases and V2 frames |
