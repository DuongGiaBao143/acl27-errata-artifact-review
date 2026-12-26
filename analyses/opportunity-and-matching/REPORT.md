# Opportunity, matched matcher comparison and reproducibility tiers

Three follow-up analyses of the census and the translated-patch comparison. They use the archived census, the bundled Git
histories and the recorded matcher run. No model was run and no text was encoded. All outputs are aggregates or copy-level
rows, with `personal copy N` masks as in `release/study/census_copies.csv`. [README.md](README.md) is the short overview.

## 1. Opportunity and partial uptake

`carry_rate` is the share of a family's applicable changes found in a copy. The primary rule counts the 100 wrong-key
records for MMLU, the all-record rule counts all 373. A copy carries the changes when the rate exceeds 1/2.

| How opportunity is defined | Copies | Carry | Rate exactly 0 | Largest rate among the rest |
|---|---:|---:|---:|---:|
| Repository newer than the family date (*Post*) | 47 | 1 | 42 | 3.29% |
| Repository newer than the specific release | 46 | 1 | 41 | 3.29% |
| Every audited file demonstrably newer than the specific release | 44 | 1 | 39 | 3.29% |
| Same, evaluation-format copies only | 38 | 1 | 33 | 3.29% |
| Same, corrected dataset downloadable | 12 | 0 | 11 | 1.59% |
| Corrected dataset downloadable at the census, any file date | 14 | 0 | 13 | 1.59% |

The one carrier is always Global-MMLU-Lite (93.03%), through omission from a subset. The subset-aware rule makes it
indeterminate, which leaves 46 non-carriers of 47.

**By group.** Annotation only: 1/27 (23 at zero, 3 partial). Training format: 0/6 (all zero). Corrected dataset
downloadable: 0/14 (13 at zero, 1 partial).

**Partial uptake is small.** Four Post copies score between 1.00% and 3.29%. Two of them keep one and three corrected keys
(`MBZUAI/human_translated_arabic_mmlu`, `li-lab/MMLU-ProX`). The other two get credit only for removed items and fall to
zero under the common removal test.

**The cutoff does not matter.** With any cutoff from 3.29% up to, but excluding, 93.03%, 1 of 47 Post copies carries the
changes (all-record rule: up to 92.78%). The downloadable group stays at 0/14 from 1.59% upward. Among all 120 Other copies
the count stays at one from 20.31% (29.07% for all records).

**Dates.** The 47 copies have 3,148 audited files. File histories place 44 copies after the specific release and one
before it (`codeparrot/instructhumaneval`, 329 days). Two have inherited histories without a reliable local date. All 100
wrong-key MMLU records were public on 17 August 2024, the family date, so no MMLU copy changes group. Four of the 273
drops were added in February 2025.

**Built copies.** Two of five carry the wrong-key changes and three of five carry all records. With the common removal test
the counts are one and two (`built_copies.csv`).

## 2. Matcher comparison with shared components

All systems use the linter's patch writer and its old-key check. `_aligned` rows reuse the encoder's links and add only the
linter's BGE-M3 option alignment. *Harmful* means a wrong question or a wrong option under the automatic reference.

Correct / harmful edits:

| System | Threshold | Seven copies (2,387) | Shuffled subset (682) | Same, options permuted (682) |
|---|---:|---:|---:|---:|
| ID or position | none | 2,372 / 3 | 518 / 0 | 123 / 11 |
| *Frozen thresholds* | | | | |
| Linter | 0.65 | 2,138 / 3 | 470 / 0 | 466 / 0 |
| Harrier | 0.75 | 1,934 / 3 | 475 / 0 | 110 / 8 |
| Harrier + alignment | 0.75 | 1,909 / 5 | 468 / 1 | 460 / 1 |
| MEXMA | 1.00 | 2,184 / 4 | 504 / 0 | 117 / 11 |
| MEXMA + alignment | 1.00 | 2,151 / 4 | 494 / 1 | 490 / 1 |
| BGE-M3 | 0.50 | 2,200 / 6 | 495 / 1 | 116 / 11 |
| BGE-M3 + alignment | 0.50 | 2,161 / 8 | 486 / 2 | 483 / 2 |
| *One German selection rule for all* | | | | |
| Linter | 0.45 | 2,289 / 6 | 507 / 1 | 504 / 1 |
| Harrier | 0.55 | 2,213 / 4 | 496 / 1 | 115 / 11 |
| Harrier + alignment | 0.55 | 2,168 / 5 | 487 / 1 | 484 / 1 |
| MEXMA and BGE-M3, with or without alignment | same | as above | as above | as above |
| *Same rule, search limited to the subject* | | | | |
| Harrier | 0.55 | 2,219 / 4 | 497 / 2 | 117 / 11 |
| MEXMA | 1.00 | 2,211 / 3 | 504 / 1 | not available |

The rule picks the threshold with the highest German link F1 among those that link at most 5% of removed rows. The limit
never binds. No tested threshold exceeds 0.62%, so this is a comparison at each method's best German F1. The linter's 0.45
is the lowest value on its grid.

**Alignment.** When options keep their order, alignment costs 25 to 45 correct edits and does not reduce harm overall. After
permutation it adds 350 to 373 correct edits of 682 and cuts harmful edits from 8–11 to 1–2. Most of this gain comes from
drops, because an unaligned key fails the old-key check (270 to 289 of the added edits).

**Linter against retrieval.** Differences in correct edits per 100 requests on the seven copies, with 95% intervals from
10,000 bootstrap draws over the 341 items:

| Comparator | Frozen thresholds | One German rule | Same rule, within subject |
|---|---:|---:|---:|
| ID or position | −9.8 [−11.2, −8.5] | −3.5 [−4.4, −2.6] | |
| Harrier | +8.5 [5.8, 11.4] | +3.2 [1.1, 5.5] | +2.9 [0.9, 5.2] |
| MEXMA | −1.9 [−3.9, 0.2] | +4.4 [2.6, 6.4] | +3.3 [1.5, 5.3] |
| BGE-M3 | −2.6 [−4.6, −0.5] | +3.7 [1.9, 5.7] | not available |

The linter's lead under the common rule comes with six harmful edits, against four for Harrier and MEXMA and six for BGE-M3.
At its frozen threshold it has three harmful edits and lower coverage than MEXMA and BGE-M3. The intervals treat thresholds
as fixed and the seven copies as given.

**Where harmful edits come from** (seven copies, one German rule):

| System | Harmful | Wrong question, other subject | Wrong question, same subject | Wrong option | Excluding three edits both readers supported |
|---|---:|---:|---:|---:|---:|
| ID or position | 3 | 0 | 3 | 0 | 0 |
| Linter, 0.45 | 6 | 0 | 4 | 2 | 3 |
| Linter, 0.65 | 3 | 0 | 3 | 0 | 0 |
| Harrier | 4 | 0 | 4 | 0 | 1 |
| MEXMA | 4 | 1 | 3 | 0 | 3 |
| BGE-M3 | 6 | 2 | 4 | 0 | 3 |

The archived rating forms, whose origin is unresolved, support three Yoruba drops that the automatic reference flags. MEXMA
makes one of the three, the others make all three. No correct edit crosses subjects. Rejecting cross-subject links would therefore leave BGE-M3 with
four harmful edits and MEXMA with three, at no cost in correct edits.

**Subject-limited search** reruns the recorded matcher on cached vectors (CPU). The unrestricted MEXMA replay matches the
ledger on every link. The Harrier replay matches 2,370 of 2,387 (2,215 correct edits against 2,213), because its cached
vectors come from a different GPU. BGE-M3 vectors, MEXMA vectors for permuted options and BGE-M3 option vectors were not
cached, so those cells and the combination of subject limit and alignment remain untested.

## 3. Reproducibility tiers

| Tier | Needs | Command | Observed time | Checks |
|---|---|---|---|---|
| 1. Offline | release archive | `python reproduce/verify_study.py` | about 3 s | 22 listed results |
| 2. Pinned hydration | public network, no token | `python reproduce/hydrate_records.py --work-dir . --family all` | 53 s, about 32 MB | 14,042 MMLU items, 373 and 9,618 patch records |
| 3. Withheld | authors only | none | | public aggregates with fixed digests |

- **Tier 1** recomputes 17 of the 22 results in `reproducibility_results.csv` from copy rows, votes, per-model scores or
  per-copy counts. It reads the other five back from `rescoring_summary.json` (constant-A hits, full-MMLU and virology gains).
- **Tier 2** ran from an empty cache. Items and ids match the study archive. Hydrated seven-family records leave `affected`
  empty and store `null` where 273 archived MMLU drops hold `NaN`. The audited snapshots of public copies are not rebuilt.
- **Tier 3** covers masked repository names, per-request matcher ledgers, patched copies, per-question model outputs, LLM
  transcripts and archived rating forms. `reproducibility_withheld.csv` gives a digest for each public stand-in. A digest fixes the
  published aggregate. It does not let a reader recheck the withheld rows.
- The counts from the archived rating forms (103/110 and 25/28) ship in the 33-file release archive with
  `evidence_status = provenance_unresolved`. `verify_study.py` checks only that they add up.

Digests are SHA-256 after converting CRLF to LF. Times were observed once on a Windows 11 laptop with Python 3.12.

## Reproduce

From the repository root, with `pandas`, `pytest` and Git available:

```sh
python analyses/opportunity-and-matching/opportunity.py
python analyses/opportunity-and-matching/matching.py
python analyses/opportunity-and-matching/tiers.py
python -m pytest -q analyses/opportunity-and-matching/test_opportunity_matching.py
```

The tests rebuild every public table offline and compare it with the committed file. `ledger_analysis.py` also needs the
private ledgers, the study archive and the cached vectors, so its test is skipped unless `B04_LEDGERS`, `PATCH_SNAPSHOT` and
`PATCH_VECTORS` are set. Without them the tests still check its totals against the public aggregates. `release_dates.py`
rebuilds `inputs/release_history.json` from public Hub histories and needs the study archive.

| Output in `results/` | Content |
|---|---|
| `record_opportunity.csv` | The 47 Post copies: release date, file dates, records public at that time, carry rates |
| `opportunity_ladder.csv`, `carry_rate_distribution.csv`, `threshold_sweep.csv` | Counts by definition, distribution and cutoff |
| `partial_entries.csv`, `built_copies.csv` | Every Other copy with a nonzero rate, and the five Built copies |
| `matched_regimes.csv`, `alignment_effect.csv`, `budget_check.csv` | Matcher comparison from public aggregates |
| `error_anatomy.csv`, `subject_blocking.csv`, `paired_vs_linter.csv`, `ledger_run.json` | Aggregates from the private ledgers |
| `reproducibility_tiers.csv`, `reproducibility_results.csv`, `reproducibility_withheld.csv` | The three tiers |

## LaTeX tables

They need only `booktabs`.

```latex
\begin{table}[t]
\centering\small
\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lrrr@{}}
\toprule
Published after & Copies & Carry & Next \\
\midrule
Family date (repository) & 47 & 1 & 3.3\% \\
Specific release (repository) & 46 & 1 & 3.3\% \\
Specific release (all files) & 44 & 1 & 3.3\% \\
\quad with downloadable dataset & 12 & 0 & 1.6\% \\
\bottomrule
\end{tabular}
\caption{Uptake under stricter definitions of opportunity. The single carrier, Global-MMLU-Lite, omits the flagged items as a subset and is indeterminate under the subset-aware rule. \emph{Next} is the highest share of changes found in any other copy.}
\label{tab:opportunity}
\end{table}
```

```latex
\begin{table}[t]
\centering\footnotesize
\setlength{\tabcolsep}{2.2pt}
\begin{tabular}{@{}lrrrrr@{}}
\toprule
 & & \multicolumn{2}{c}{Original order} & \multicolumn{2}{c}{Permuted} \\
\cmidrule(lr){3-4}\cmidrule(l){5-6}
System & $\tau$ & Correct & Harm & Correct & Harm \\
\midrule
ID or position & -- & 2372 & 3 & 123 & 11 \\
\midrule
Linter & .45 & 2289 & 6 & 504 & 1 \\
Harrier & .55 & 2213 & 4 & 115 & 11 \\
\quad + alignment & .55 & 2168 & 5 & 484 & 1 \\
\quad + same subject & .55 & 2219 & 4 & 117 & 11 \\
MEXMA & 1.00 & 2184 & 4 & 117 & 11 \\
\quad + alignment & 1.00 & 2151 & 4 & 490 & 1 \\
\quad + same subject & 1.00 & 2211 & 3 & -- & -- \\
BGE-M3 & .50 & 2200 & 6 & 116 & 11 \\
\quad + alignment & .50 & 2161 & 8 & 483 & 2 \\
\bottomrule
\end{tabular}
\caption{One component added at a time, with a shared patch writer and old-key check. Every threshold maximises German link F1 subject to at most 5\% false links, a limit that never binds. The seven original copies have 2,387 requests and the permuted Chinese and Korean subset has 682. Harm counts edits to a wrong question or option under the automatic reference. Dashes mark a missing threshold or missing vectors.}
\label{tab:components}
\end{table}
```

```latex
\begin{table}[t]
\centering\small
\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}llp{0.42\columnwidth}@{}}
\toprule
Tier & Needs & Reproduces \\
\midrule
1 Offline & Archive only & Census counts, file dates, LLM votes, grading spreads and patch totals in a few seconds. Five rescoring aggregates are read back. \\
2 Hydration & Public network & 14,042 MMLU items and all 9,618 patch records from pinned sources in about 1\,min. \\
3 Withheld & Authors & Masked names, per-item ledgers, model outputs, transcripts and reviewer forms. Public aggregates carry fixed digests. \\
\bottomrule
\end{tabular}
\caption{What a reader can reproduce. Neither of the first two tiers needs credentials.}
\label{tab:tiers}
\end{table}
```

## Text for the paper

**Opportunity (R1-W1).** Dating each audited file against the specific release leaves 44 of the 47 post-release copies
demonstrably later, and only Global-MMLU-Lite carries the changes. Twelve of these copies could have downloaded a corrected
dataset and none carries it. Forty-two of the 47 contain none of the changes. Apart from Lite, the largest share is 3.3%, so
every cutoff from 3.3% to 93% gives the same count. These dates show that a correction was available. They do not show that
a maintainer knew of it.

**Matcher components (R3-W3).** With a shared patch writer, option alignment matters only when options move. It costs
external encoders 25 to 45 correct edits on the seven original copies and adds 350 to 373 of 682 after permutation. When all
thresholds follow one German rule, the linter makes 2,289 correct edits against 2,184 to 2,213 for plain retrieval, with six
harmful edits against four to six. Limiting Harrier and MEXMA to the same subject leaves a lead of 2.9 [0.9, 5.2] and 3.3
[1.5, 5.3] correct edits per 100 requests. Direct ID joins remain best while IDs and option order are intact.

**Error sources (R3-Q3).** Cross-subject links cause two of BGE-M3's six harmful edits, one of MEXMA's four and none for
Harrier or the linter. The rest stay within the subject, where a subject check cannot catch them.

**Reproducibility (R1-W4).** The archive recomputes the census, vote, grading-spread and patch totals offline. Pinned public
sources rebuild all 9,618 patch records without credentials. Five rescoring aggregates are stored values, and reviewer
forms, per-item ledgers and masked names are withheld.
