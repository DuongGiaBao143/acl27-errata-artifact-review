# Frozen V4 on fresh QA data · 14 December 2026

**Internal exploratory evaluation.** The strongest result is a real paired question-and-answer change in AA-LCR. V1 rewrites the question and leaves the answer stale. V4 restores both. A simple lookup also succeeds. None of these runs establishes general patch safety or an advantage over a competent task-specific baseline.

[Design fixed before scoring](PROTOCOL.md) · [11 input hashes and URLs](inputs.json) · [37 case and method combinations](results.csv) · [Replay](replay.py) · [Diagnostics](check.py)

## Independence and scope

The inspected V2–V4 archive, trial protocols, Git history of the patch code and release, and tracked analysis files contained no evidence that these datasets were used to repair the tool. The manuscript cites Artificial Analysis for model scores, a different use. No claim is made about undocumented work. Inputs were examined for schema, revision overlap and suitability before fixing the scenarios. The engine and option adapter were frozen before selection. This is an internal protocol, with no external registration or blind data selection. These examples have now been seen. Hold out different sources for any future tuning.

V4 receives the corrected content in a supplied record. Scoring tests delivery to a copy. It cannot establish that the answer is true or the proposed patch is authorized. All rates below use complete edits divided by eligible requests, including abstentions. Each cohort stands alone.

## Real publisher revisions

| Comparison | Eligible | V1 complete | Unique lookup | V4 complete | V4 changed unrelated rows |
|---|---:|---:|---:|---:|---:|
| AA-LCR 1.0 to 1.1 | 16 | 0 | 16 | 16 | 0/84 |
| Same 16 records on the earlier copy | 16 | 0 | 15 | 15 | 0/84 |
| AA-LCR cumulative changes from the earlier copy | 20 | 4 | 20 | 20 | 0/80 |
| LiveBench Math prompt updates | 10 | 10 | 10 | 10 | 0/222 |

[AA-LCR history](https://huggingface.co/datasets/ArtificialAnalysis/AA-LCR/commits/main) documents an encoding fix and [16 answer corrections](https://huggingface.co/datasets/ArtificialAnalysis/AA-LCR/commit/9a77ef56b717057ade24ceab4d273712a0b4f19e). The snapshots are 65b2b10, bdae010 and 9a77ef5. Question 21 differs by one garbled apostrophe sequence between the first two. On the older copy the answer-only ledger misses it because the question no longer matches. With a cumulative ledger the original form is known, and V4 fixes all four wording-only, 15 answer-only and one paired change. The three comparisons reuse rows. Only the question and answer were scored, excluding document contents and judge behavior.

[LiveBench Math](https://huggingface.co/datasets/LiveBench/math) had 232 shared IDs between e03b5af and bb66571. Ten AMPS_Hard prompts changed and their answer strings stayed the same. These are observed revisions with no claim that the earlier wording was erroneous. An intermediate math snapshot and two [reasoning](https://huggingface.co/datasets/LiveBench/reasoning) snapshots yielded no additional changes on shared IDs. Added items were outside scope.

For comparability V1 received the same question records as V4. Its question handler only writes question text. A zero on answer-only edits reflects that interface and does not evaluate other V1 record types. All positive real tests used versions of a single publisher's own data, without an independent downstream maintainer.

## Controlled native multiple choice

The [CommonsenseQA](https://huggingface.co/datasets/tau/commonsense_qa) and [QASC](https://huggingface.co/datasets/allenai/qasc) validation rows and option ordering are real. The errors were deliberately injected. Rekeying restores the original index. Replacement must restore the original text at the original position. Mixed controls simulate a conflicting local answer or duplicate destination.

| Dataset and task | V4 complete | V4 blocked on eligible | Wrong edits | Protected rows changed | Guarded rekey baseline |
|---|---:|---:|---:|---:|---:|
| CommonsenseQA rekey | 1,197/1,221 (98.03%) | 24 | 0 | — | 1,197/1,221 |
| CommonsenseQA replace | 1,197/1,221 (98.03%) | 18 | 6 | — | — |
| CommonsenseQA mixed | 400/407 (98.28%) | 7 | 0 | 0/814 | 400/407 |
| QASC rekey | 865/926 (93.41%) | 61 | 0 | — | 865/926 |
| QASC replace | 865/926 (93.41%) | 61 | 0 | — | — |
| QASC mixed | 287/309 (92.88%) | 22 | 0 | 0/617 | 287/309 |

* CommonsenseQA has 24 rows with duplicate normalized options. On six replacement cases the target text already exists at another position. V4 moves the key to that option and leaves the injected marker in the list. The output can be read back, but the original row was not restored. Zero-based positions 22, 177, 247, 661, 840 and 1085 were checked individually.
* QASC contains 26 pairs and three triples of repeated normalized questions. V4 blocks all 61 rows in the full tests. The conservative policy trades coverage for fewer ambiguous edits.
* Guarded rekey matches V4 on both full and mixed rekey tasks and also leaves the mixed controls intact. This comparator only supports a target already among the options. V1 and free-response lookup recover no complete native edits. Lookup overwrites the distractors, so it is a diagnostic comparator for these tasks.
* No second V4 pass made an additional change. In blocked-only reruns the CLI refused to write a file. The scorer treated a refusal as no change and reports it separately. A stable result can still contain errors.

## Unsafe upstream ledger

The [AA-Omniscience public update](https://huggingface.co/datasets/ArtificialAnalysis/AA-Omniscience-Public/discussions/5) was screened separately. Among 600 rows in each version, 513 identical question strings share the same answer across releases. Of those, 48 moved to a different ID. Joining by ID alone yields 135 pairs with different prompts and answers. These lack verified correction links.

Given those 135 deliberately unsafe proposals, V4 blocked 66 and applied 69 (51.11%). V1 and lookup applied all 135. No unrelated row changed. This measures exposure to an unverified ledger. The 69 are neither confirmed corrections nor a measured population error count. Validate record provenance before authorizing edits.

## Reproduction

Run from the repository root with Python 3.12, the release dependencies and the original private archive. The tested environment used Python 3.12.14, pandas 3.1.2, NumPy 2.5.5 and PyArrow 26.0.1. The default cache is ignored by Git. Add `--download` on the first command if any pinned files are missing. Keep the archive and benchmark content private.

```powershell
$archive = Join-Path $HOME 'openresearch/files/acl27-p05-errata-ce761f/archive/ERRATA-tool-v2-v4-private.zip'
python analyses/v4-fresh-replay/replay.py --archive $archive --output tmp/p0qa/new-holdout/replica.csv
python analyses/v4-fresh-replay/check.py --archive $archive --replica tmp/p0qa/new-holdout/replica.csv
```

Two complete runs matched byte for byte. Results SHA-256 with LF is `3c76a825443bd7bad9fcb3946881980206df4f321262999e3568e6be22344864`. Individual projected rows and patch files are temporary. The reviewer ZIP, manuscript and V1 results were left unchanged.
