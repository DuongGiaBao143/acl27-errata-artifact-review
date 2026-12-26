# MMLU-Pro revision audit

This exploratory check is separate from the 45-task census. It compares
two registered tasks called `mmlu_pro` and looks for both sets of keys in
the benchmark authors' own item-level records. It does not attribute their
runs to either harness.

## Reproduce from public sources

Start in the extracted directory. The offline check in `reproduce/verify_study.py`
reads only the packaged ledgers. A full rebuild downloads 226,111,032 bytes.
The data, 48 archives, two historical scripts and leaderboard stay outside the ZIP.
Use the two environments and source checkouts in [NATIVE.md](NATIVE.md).
The variables LIGHT, SCOPE and N below have the same meanings.

```sh
python reproduce/rebuild_pro.py --cache ../pro-cache
"$LIGHT" reproduce/pro_native.py lighteval --source "$N/light" --cache ../pro-cache --out ../pro-traces
"$SCOPE" reproduce/pro_native.py evalscope --source "$N/scope" --cache ../pro-cache --out ../pro-traces
python reproduce/rebuild_pro.py --cache ../pro-cache --offline --traces ../pro-traces --out ../pro-rebuilt.json
```

Use a new output path. The final command checks every input hash, the
archive records, both native traces and the source module digests against
`study/pro_grades.json`. It permits dependency version strings to differ.
The loader probes require normal Python mode with assertions enabled.
Snapshots are injected at the datasets library boundary and include the
validation split. EvalScope uses an isolated processed cache per revision.
In the additional warm-cache check the newer files are available to the
loader after the earlier cache is built. The test requires zero calls to
the download function and identical old grades.

## Interpretation

- [Dataset and correction note](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/blob/b189ec765aa7ed75c8acfea42df31fdae71f97be/README.md).
  The [Lighteval task](https://github.com/huggingface/lighteval/blob/b97a6533bec22c4184b88526366fdf5d73d502c9/src/lighteval/tasks/tasks/mmlu_pro.py)
  pins 3373e0b. The [EvalScope adapter](https://github.com/modelscope/evalscope/blob/fb61a8ddb4127e56162873d3c3bf1a6293e68ea1/evalscope/benchmarks/mmlu_pro/mmlu_pro_adapter.py)
  requests the same Hub dataset without a revision on its Hugging Face backend.
  We resolve that request to b189ec7 for this audit. Neither choice implies a
  maintainer error. The two other combinations isolate the effect of the file.
- Each endpoint has 12,032 distinct IDs. We exclude 645 changed inputs,
  including the earlier answer/index conflict on 3983. Among the 11,387
  remaining IDs, 14 key edits also occur between 014c8cf and 475d58b.
  We cannot recover the release note's 15 from that exact-input comparison.
  We test every legal letter on those 14 IDs with the response format
  `ANSWER: X`. Both loaders retain 12,032 IDs. Masks list grades in letter
  order. Each grader changes 28 of 138 binary verdicts between revisions.
- [Publisher archives](https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/f418b116db00b065c2aea046518d8fcf74d39872/eval_results).
  `reproduce/pro_sources.json` pins all URLs and SHA-256 hashes. The ledger
  stores IDs, source tags, digests, keys, native grades and provenance.
  Each aligned result is [key version, change in credit, same choice as Gemini].
  The change is later minus earlier credit, or null for an absent prediction.
  Equality is false by convention for the reference archive and null choices.
  We omit individual prediction letters from these derived records.
  Join by unique question_id and exact question and ordered options. The
  Meta-Llama-3-70B-Instruct file has different inputs for all 14 IDs.
  We use all 14 subject files for Gemini 3.1 Pro. Other archives have one
  JSON file each. Only records with a matching ID enter the comparison.
- Of 658 aligned records, 27 lack a prediction. Switching keys on 631
  observed predictions gives 391 gains, 64 losses and 176 unchanged.
  All 14 newer predictions come from one archive. Among 617 earlier
  predictions, 187 match that archive on the same item. Literal agreement
  with each file's own key differs for 180 pairs. These pairs are dependent.
  Seven edited inputs occur twice under different IDs in the old test split.
  Excluding them leaves 123 discordant pairs. We do not extrapolate beyond
  the selected corrections, impute nulls, adjudicate answers or compare model
  ability.

## Two leaderboard rows

The follow-up uses the two models in the paper's worked example. It is
exploratory. The [20 February 2026 board](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4c3b8b408388cef021e55bf591683346b893f82c/results.csv)
reports TIGER-Lab scores as fractions rounded to four decimal places.
The rebuild requires exactly one named TIGER-Lab row per model, verifies
all 14 subjects by column name and computes overall accuracy over records.
The two historical scripts are downloaded as text for inspection and hash
verification. The rebuild implements their extraction rules locally and
never executes downloaded code. Each extracted answer must match the
stored prediction, including nulls.

| Archive | Board | Correct with earlier keys | Correct with later keys | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| GPT-4o (2024-08-06) | 74.68% | **8,985/12,032** | 8,992/12,032 | 10 | 3 |
| Gemini-3.1-Pro | 91.16% | 10,958/12,020 | **10,957/12,020** | 5 | 6 |

Bold counts reproduce the board. The other counts change only the 14
matched keys. Gains and losses go from earlier to later in both rows.
Both Gemini percentages round to 91.16%. The displayed number alone
cannot distinguish these policies.

- [GPT-4o extractor](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/901ca173489560694a1ae30b41fb305e496acef8/evaluate_from_api.py#L172-L196).
  Scoring stored letters against the archived answer field gives no
  credit to 66 nulls and matches all 15 scores. This tests compatibility
  with that scoring convention, including the full denominator.
- [Gemini script at the output commit](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/47de339b004b1b37f1e2e81f3d5b78e1ede904a3/evaluate_gemini_3-1_pro.py#L318-L349).
  Use sorted subjects and stored within-subject order. Draw one option
  index per null with Python Random(12345) and compare to the archived
  answer index. Only ID 1966 among 17 nulls earns credit, raising 10,956
  to 10,957. The entire summary, including unrounded fractions, must match.
- All records match their endpoint by ID, category, question, ordered
  options, key and index. Gemini omits six engineering, five physics and
  one law ID. Their absence is distinct from an extraction failure. The
  archive does not establish the cause. The test file at the
  [January revision](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/tree/527feea0afed1de15a8c115abf7be4c912123315/data)
  has the same SHA-256 as the later endpoint. File agreement does not
  identify the command, cache or revision string used by the publisher.
- The leaderboard block of the ledger stores [correct, evaluated] per
  subject, omitted IDs, fallback hits and the two totals. The offline
  verifier checks the digest, subject sums and net changes against the
  per-item indicators. Rebuild from sources to check extraction and
  agreement with the board. Neither run is attributed to the native
  probes above or to a Redux configuration.
