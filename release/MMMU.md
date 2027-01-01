# MMMU validation and an external answer file

This supplementary RQ1 check underlies Section 6 and Appendix B.13, Table 33. It sits outside both the inventory of 45 tasks and the nine historical comparisons. Redux exposes two competing fields in the same record. Here the competing key comes from a file distributed with one scoring script.

## Read the table offline

From the unpacked kit run the following command with Python 3.12.

```sh
python reproduce/verify_mmmu.py
```

The same result is under `mmmu` in `python reproduce/verify_study.py`. The offline check reads [the snapshot ledger](study/mmmu_snapshot.json) and [the saved verdicts](study/mmmu_probes.csv). It checks all four letters per ID and recovers the credited letters below. The offline counts start from saved observations. Recreating them from the two implementations requires the optional public check.

| Question | Earlier record | Revised record | Revised record with official file |
| --- | --- | --- | --- |
| Design 15 | A/A | A/B | B/B |
| Art Theory 4 | B/B | B/C | C/C |
| Design 1 | C/C | C/C | C/C |
| Art Theory 1 | B/B | B/B | B/B |

Each cell lists InternVL/SGLang. The first two conditions retain the file shipped with InternVL. The last condition changes only that file. A corrected key can flip two verdicts, one for each of the old and new letters. The two corrected questions therefore give 0, 4 and 0 disagreements out of eight paired letter probes per condition. The two controls give zero out of eight in each condition.

## Sources and selection

The [dataset announcement](https://huggingface.co/datasets/MMMU/MMMU/blob/876ce5cb130f7f7e290ce4d9984357737d4db5cf/README.md#L1686) and [official answer-file change](https://github.com/MMMU-Benchmark/MMMU/commit/6e0bf33ddd2e4467aaaf6397bb4240fb9c130b2b) identify both corrections. The IDs, text, ordered options and image bytes of those two questions match between [earlier](https://huggingface.co/datasets/MMMU/MMMU/tree/4619a102cf5ad2da1abf7e220fde1258d2434cb7) and [revised](https://huggingface.co/datasets/MMMU/MMMU/tree/876ce5cb130f7f7e290ce4d9984357737d4db5cf) records. Three unrelated Art Theory questions changed wording. We took the first unchanged four-choice record in each subject with matching keys as a control, using the ID, question, options, type and answer fields for this selection.

The revised validation split and the [shipped](https://github.com/OpenGVLab/InternVL/blob/2410d1dbf208f0e799459aff9376e5747dbf41a2/internvl_chat/eval/mmmu/answer_dict_val.json) and [official](https://github.com/MMMU-Benchmark/MMMU/blob/e68841074635dfc9817be17059d747c095427fb7/mmmu/answer_dict_val.json) JSON dictionaries cover the same 900 IDs. All 847 multiple-choice row keys match the official dictionary. Two differ from the shipped dictionary. The 53 other items have different type labels across formats (`unexpected_type_diffs`) and are outside the letter comparison. We executed probes on four questions only.

[InternVL](https://github.com/OpenGVLab/InternVL/blob/2410d1dbf208f0e799459aff9376e5747dbf41a2/internvl_chat/eval/mmmu/evaluate_mmmu.py#L209-L243) initially records the answer from the row. Its validation export keeps predictions by ID, and [the grading script](https://github.com/OpenGVLab/InternVL/blob/2410d1dbf208f0e799459aff9376e5747dbf41a2/internvl_chat/eval/mmmu/main_eval_only.py#L16-L62) takes the key from the answer file. [SGLang](https://github.com/sgl-project/sglang/blob/9ffad5395b260c75ef1352f9b34bbdad89b67923/benchmark/mmmu/eval_utils.py#L603-L624) takes the key from the sample itself. These programs share upstream MMMU utilities. The comparison targets the choice of key source.

## Reconstruct from public inputs

This optional check downloads public data and **executes selected Python source from the pinned repositories**. Review [the code](reproduce/rebuild_mmmu.py) and [the file list](study/mmmu_sources.json) before running it in an isolated environment. It checks the source hashes before execution. The offline verifier never imports or invokes this code.

```sh
python -m pip install requests==2.34.2 pyarrow==26.0.1 PyYAML==6.0.5
python -B reproduce/rebuild_mmmu.py
```

Tested on Python 3.12.7 with assertions enabled. The [row reader](reproduce/mmmu_rows.py) uses HTTP range requests on 30 revised Parquet files and the two earlier subject files. The `metadata_sha256` field hashes the last 65,536 bytes of each file. The image hashes cover the stored image bytes for the two corrected rows. The script checks the snapshot ledger, then compares all 16 rows of probes across three conditions with the released CSV. It uses a temporary directory and leaves the evidence files unchanged.

The reconstruction substitutes local file arguments for the InternVL command line, parses option lists with `ast.literal_eval` and supplies bare letters in place of model responses. It runs the relevant option handling, prediction and scoring code without a model, server or image processing. Design 15 contains one image. Art Theory 4 has two and the systems can expose different images to a model. We make no claim about equivalent rendered prompts, historical cache contents, model accuracy or published scores.
