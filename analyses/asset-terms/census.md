# Licence and terms inventory of the census

One row per census entry in [census_entries.csv](census_entries.csv): family, class, edge, source, recorded version, declared terms, basis, use scope and redistribution scope. The inventory is generated offline from the study archive by [census_terms.py](census_terms.py), with the exception listed below. The archive is private, so only the author can regenerate it.

## Coverage

192 of 192 rows of `results/xfam_table_copies.csv` have an inventory row: 121 copies, 12 harness files (together the 133 census copies and files), 45 harness tasks and 14 reference releases (originals and corrections). A row is covered even when no terms were found. **47 rows have no licence located and 11 are unavailable.** 31 rows are masked. A repository split by configuration has one row per part.

## Declared terms

| Declared terms | Copy | Reference | Harness file | Harness task | All |
|---|---|---|---|---|---|
| mit | 45 | 4 | 0 | 21 | 70 |
| none located | 44 | 3 | 0 | 0 | 47 |
| apache-2.0 | 14 | 3 | 1 | 24 | 42 |
| unavailable | 0 | 0 | 11 | 0 | 11 |
| cc-by-nc-4.0 | 8 | 0 | 0 | 0 | 8 |
| cc-by-4.0 | 5 | 2 | 0 | 0 | 7 |
| cc-by-4.0 (translations); mit (EN_GB) | 1 | 0 | 0 | 0 | 1 |
| cc-by-nc-sa-4.0 | 1 | 0 | 0 | 0 | 1 |
| cc-by-sa-4.0 | 1 | 0 | 0 | 0 | 1 |
| mit (original GSM8K); cc-by-sa-4.0 (added annotations) | 0 | 1 | 0 | 0 | 1 |
| other | 1 | 0 | 0 | 0 | 1 |
| per source dataset (mit, cc-by-4.0, cc-by-sa-4.0); cc-by-sa-4.0 (added annotations) | 0 | 1 | 0 | 0 | 1 |
| unclear (card states MIT for MMLU-ProX) | 1 | 0 | 0 | 0 | 1 |
| **Total** | 121 | 14 | 12 | 45 | 192 |

## Basis

| Basis | Rows |
|---|---|
| Hub tag | 43 |
| card metadata | 39 |
| checked Hub tags; card not archived | 39 |
| harness repository licence file | 35 |
| repository LICENSE at the pinned commit, checked online (not in archive) | 12 |
| no terms file archived for this download | 11 |
| checked card and Hub tags | 8 |
| card body | 5 |

Hugging Face rows: 134 rows from 130 repositories; 134 rows have a recorded commit.

## Evidence from outside the archive

The archive holds no licence file for two repositories. Their `LICENSE` files at the pinned commits were checked online (Apache-2.0); these rows carry the basis `repository LICENSE at the pinned commit, checked online (not in archive)`:

| Repository | Rows | Evidence |
|---|---|---|
| modelscope/evalscope | 10 | [LICENSE](https://raw.githubusercontent.com/modelscope/evalscope/fb61a8ddb4127e56162873d3c3bf1a6293e68ea1/LICENSE) |
| sylinrl/TruthfulQA | 2 | [LICENSE](https://raw.githubusercontent.com/sylinrl/TruthfulQA/d71c110897f5d31c5d7f309e7bc316c152f6f031/LICENSE) |

The EvalScope rows cover code and task files only. The two TruthfulQA rows (the correction release and the `data/v1` file that HELM downloads) carry the terms of the source repository only; third-party content inside the dataset is not reviewed. Data files that a harness downloads never receive the licence of its code. The script records this check and does not repeat it.

## Reading the table

- `declared_terms` is what the entry's own card, Hub tags or licence file declare. A parent's licence is never carried over. A declared licence does not show that the publisher had the right to grant it.
- Where one card gives different terms to different parts, each part is listed and the scopes apply per part. `unclear` means a statement exists but does not say that it covers this repository.
- `none located` means the named places were checked and hold no licence. `unavailable` means the archive has nothing to check. Neither grants permission to use or redistribute.
- `use_scope` and `redistribution_scope` are a short reading of the licence family, not legal advice.
- A harness task row gives the licence of the harness code. The dataset it loads has its own terms.
- This project redistributes none of these entries: the software release is [code only](../../release/README.md).

## Limitations

- Snapshot of the archived cards and tags, not of the publishers' current pages. Only the two licence files above were checked online.
- Cards were not archived for every repository; those rows rest on Hub tags, as their basis says.
- Card bodies were read by hand only for the notes on public organisations' repositories; other prose terms may be missed.
- Gated-access conditions, website terms of service and the terms of upstream sources inside a dataset are not reviewed.
- Correction records, excluded candidates and research outputs are not census entries and are not covered.

## Masking

Personal copies keep the paper's `personal copy N` labels ([display_names.py](../../artifact/code/display_names.py)). Their ids, links and commits, and their free-text notes, appear only in the private inventory.

## Reproduce

```sh
python analyses/asset-terms/census_terms.py --archive <archive>/artifact --private-out <outside-the-repository>/census_private.csv
python analyses/asset-terms/census_terms.py --archive <archive>/artifact --check
python -m pytest -q analyses/asset-terms/census_test.py
```

The script needs Python 3.12 and pandas. The tests use invented data and need no archive.
