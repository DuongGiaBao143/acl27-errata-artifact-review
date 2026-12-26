# Parent-specific opportunities and descriptive correction coverage

The current census is `results-parent-aware/census_copies.csv`. The old `results/`
folder and the external study archive are historical records, preserved unchanged.
`parent_aware.py` repairs the measurement without changing predictions, running
models, downloading data, or writing to the archive.

## Two estimands

`n_fix`, `carried`, and `carry_rate_all` describe the correction state reaching a
copy; `n_fix_rel`, `carried_rel`, and `carry_rate` give the primary wrong-key
denominator for MMLU. Verified upstream filters remain part of this descriptive
end state. The Redux source and its descendants use the actual 370 flagged items
in the 5,700-row parent. The earlier 373-record expanded inventory is preserved in
the `historical_*` columns. EvalScope therefore carries 100/370 in the parent
scope, while its historical inventory sensitivity is 100/373. Both round to 27%.

`opportunity_n_fix`, `opportunity_n_fix_rel`, `opportunity_carried`,
`opportunity_carried_rel`, `opportunity_rate`, and `opportunity_rate_rel` describe
eligible coverage on the immediate-parent item set. They exclude inherited
absence. Zero opportunity has an undefined (empty) rate, not a zero success
rate. Unknown parent links are counted separately; those conditional denominators
must not be represented as complete parent inventories. Coverage on a child edge
can include preservation of an already corrected parent key. Neither estimand
establishes a new maintainer action, intent, or real evaluation use. The JSON key
`child_action` is a short compatibility name for this eligible-coverage cohort,
not an attribution claim.

The corrected descriptive headline is still 3/52 (Built 2/5 plus Post 1/47).
Eligible child-edge coverage exceeds half on 2/52 (Built 1/5 plus Post 1/47).
These are different numerators with explicitly different estimands, not evidence
that the descriptive headline became 2/52.

## Identity, absence and unresolved links

The original ledger's non-links are not presumed to be removals. The private
corrected item ledger retains `archive_status` and adds `absence_evidence`,
`parent`, `parent_presence`, and `opportunity`.

* A complete documented UID manifest, a complete exact content manifest, a
  verified whole-subject multiset, or a complete documented question-ID manifest
  can establish absence. The last requires a positive canonical-to-parent link.
* `inherited-absence` is absence already proved at the immediate parent.
* `missing-link` is an unresolved child alignment. `missing-parent-link` is an
  unresolved upstream alignment. They receive no removal credit and are not
  silently counted as retained. Unknown outcomes stay in the end-state coverage
  denominator and are excluded from the observed 2x2 removal table.
* Incomplete exact-text joins in the MMLU supplement also receive no removal
  credit for their unresolved complements, including the 29 ok non-links in
  each full English mirror. Their direct key states and denominators remain.

For the three English Redux descendants, links are reconstructed against Redux
itself, using subject, exact question, ordered choices, original key and retained
source row order. Repeated content requires all occurrences and verified order;
question hashes alone cannot disambiguate duplicate rows. This recovers 28 false
ok non-links in each of fxmarty, Green-Sky and HF Generative, 84 total. The raw
Arrow regression separately compares every ordered option and original key in
the exact 5,330-row fxmarty projection.

Spanish Redux's three extra high-school-mathematics items are outside its parent:
they earn zero credit. The same three outside-parent records are excluded from
the other Redux descendants' denominators. Spanish retains all 370 flags and
has no supported child removal. HF Generative carries 269 removed flags out of
370; fxmarty carries all 370 while retaining all 5,330 ok items.

ProX has 194 flags (53 relabels) with verified parent presence, plus 179 flags
whose parent alignment is unresolved. ProX-Lite has 193 flags (52 relabels) in
its verified immediate parent, plus the same 179 unknown-parent flags and one
proved inherited absence. Both retain the full 373-record end-state denominator.

For Ellamind GSM8K, 110 drops are verified upstream in Platinum, leaving ten
relabel item opportunities in the child. End-state coverage is 114.4444/120
(95.3704%), while eligible child-edge coverage is 4.4444/10 (44.4444%).
The English GSM8K-Platinum task loads the same filter and retains 10/10 keys.
The OpenCompass MBPP file and the three MBPP+ tasks each inherit 21 drops.
They have 378 test updates in scope. The file preserves the old tests, while
the three tasks carry the updated tests. In each non-MMLU configuration the
generator checks the complete set of removed drop IDs against the immediate
parent before excluding the child test. A partial match stops generation.
The common analysis now has 735 testable configurations and 58 passes. The
pooled alternative has 472 tests and 38 passes.
GoldenSwagX inherits all 8,517 specified removals and has zero remaining item
opportunity for those fixes. Its end-state coverage remains full.

TruthfulQA's pinned old/new files explicitly establish the 28 published drops.
Both audited configurations of its updated re-upload match all 790 corrected
questions in order. One newly added question has no v1 link; this does not make
the 28 specifically identified old-question deletions unresolved. Direct answer
edit evidence remains separate from the question manifest. The corrected source
and re-upload retain 100% end-state coverage.

For Redux tasks the inventory starts at 5,700. The filtered English input
already lacks 370 flagged items. Its 5,330 remaining items give the task no
flagged opportunity. Its own recovered links and supported removals are zero.
The three Platinum-only items belong to the historical expanded inventory.
A zero denominator leaves both the rate and majority label empty.

The public verifier also assigns full credit to every unresolved proposed key
at fixed denominators and fixed removal weights. Eight post-release copies
contain such links. Only personal copy 20 could cross half under that assignment
(54 unresolved, 46 unchanged), giving 4/52 versus the observed 3/52.

## Post-release evidence audit

After review we separated the outcomes of the 52 post-release copies. The new descriptive table uses no removal weights. Rebuild it from the full archive with the following commands. The second command requires network access and requests. Keep its source cache outside the checkout and release.

```powershell
python analyses/harmonised-removal/post_evidence.py "$env:ERRATA_ARCHIVE" release/study
python analyses/harmonised-removal/source_screen.py "$env:ERRATA_ARCHIVE" "$env:TEMP/errata-private-screen" release/study
python release/reproduce/verify_study.py
```

The first command verifies the parent-analysis digests and rebuilds the lineage joins. The second reads public cards, scripts and commit messages at the archived revisions. Inspect the matching lines in the private cache against the named update before interpreting any hits. Raw source text and personal identifiers stay out of the public ledgers. See the release README for the English conditional draws, distinct source IDs, overlapping entry counts and screening limitations. The earlier combined measure below remains available for comparison.

## Removal policies and reproduction

The primary policy retains the historical pooled per-item majority calibration
and its one pooled credit weight per MMLU copy. All four finite original tests
(Fisher, difficulty MH, subject MH and crossed MH) are recalculated, together
with both corrected-key sensitivities and the joint Holm family. The common
policy uses per-configuration greater-tail Fisher tables with one global Holm
family. The gate-only sensitivity preserves pooled calibration but applies the
global common gate. Complete zero-removal tables remain in the latter families;
inherited absence never supplies a child-removal hypothesis. Inclusion-rule-only
Holm is recalculated separately.

From the repository root:

```sh
python analyses/harmonised-removal/parent_aware.py --artifact /path/to/artifact --release-dir release/study
python -m pytest -q -p no:cacheprovider analyses/harmonised-removal/test_parent_aware.py
```

Set `ERRATA_ARCHIVE` for the raw Arrow regression. `--private-output` may point
only outside the repository and archive; it writes corrected, text-free private
item Parquet and unmasked aggregates for local diagnosis. `--corrected-items`
can replay a previously verified private item ledger for rendering. A complete
manifest re-audit uses the first command without that option.

`correct_lineage(archive)` is the reusable in-memory API for a corrected item
ledger. `resolved_opportunities(items)` supplies only eligible, observed outcomes
for removal tests. `recompute(archive, items=None)` returns all three census
views, removal tables, opportunity counts, and unresolved-link ledgers. The CLI
exports anonymized tables; private item data never enters those CSVs.

Regression checks compare every common and pooled Fisher p-value with an
independent hypergeometric tail, and every Holm adjustment with statsmodels,
including the primary joint family. Historical results are not overwritten.
This is a measurement repair on saved snapshots, not an independent validation
of translated semantics or of all positive links in the original cascade.

### Linkage sensitivity in Appendix A.2

Run `python analyses/harmonised-removal/post_sensitivity.py ARCHIVE NEW.csv` to regenerate the masked `release/study/post_linkage.csv` from the original join methods. Check the output against the released CSV before running the offline verifier. The script uses the five undocumented edges for a cross-check and the complete ID manifests for the empty Global-MMLU-Lite subset. It reads only the 100 relabel requests per MMLU configuration. Other families retain the archived scope. To audit the intention screen, inspect the nonempty Other hits regenerated by `source_screen.py` alongside the pinned cards, scripts and commit messages. A change to training data, to the translation or to a file name does not by itself identify a commitment to the audited evaluation update.
