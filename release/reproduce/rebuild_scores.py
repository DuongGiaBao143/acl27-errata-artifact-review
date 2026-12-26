#!/usr/bin/env python
"""Independently rescore fixed public likelihoods under the three Redux policies."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path

from fetch_predictions import DEFAULT_SOURCES, LL, digest, likelihood_digest, np, pd, require

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study"
GROUPS = dict(ok=5330, single_replacement=100, multiple=30, rewrite=21, published_flagged=219)


def load_alignment(path):
    masks = {name + "_mask": str for name in ["lighteval", "evalscope", "lm_eval"]}
    frame = pd.read_csv(path, dtype=masks, keep_default_na=False).sort_values(["subject", "redux_idx"]).reset_index(drop=True)
    require(len(frame) == frame.uid.nunique() == 5700, "Expected 5700 unique aligned items")
    require(not frame.duplicated(["subject", "redux_idx"]).any(), "Duplicate Redux split position")
    require(frame.policy_group.value_counts().to_dict() == GROUPS, "Unexpected policy partition")
    require(frame.published_index.isin(range(4)).all(), "Invalid published index")
    for name in ["lighteval", "evalscope", "lm_eval"]:
        included = frame[name + "_included"].to_numpy()
        require(np.isin(included, [0, 1]).all(), "Invalid inclusion bit")
        keep = included.astype(bool)
        values = frame[name + "_mask"]
        require(values[keep].str.fullmatch("[01]{4}").all() and values[keep].ne("0000").all(), "Invalid acceptance mask")
        require(values[~keep].eq("").all(), "Excluded items must have blank masks")
    require(frame.lighteval_included.eq(1).all() and frame.evalscope_included.eq(1).all(), "Unexpected exclusions")
    require(frame.lm_eval_included.eq(frame.policy_group.eq("ok").astype(int)).all(), "lm-eval subset differs")
    require(frame.normalized_input_mismatch.isin([0, 1]).all(), "Invalid mismatch flag")
    mismatch = frame.normalized_input_mismatch.eq(1)
    require(frame.loc[mismatch, "policy_group"].value_counts().to_dict() == {"ok": 9, "published_flagged": 1}, "Expected ten mismatches: nine ok and one flagged")
    published = np.eye(4, dtype=bool)[frame.published_index.to_numpy()]
    require(np.array_equal(published, unpack(frame.lighteval_mask)), "Published key disagrees with lighteval")
    require(np.array_equal(published[frame.policy_group.eq("ok")], unpack(frame.loc[frame.policy_group.eq("ok"), "lm_eval_mask"])), "lm-eval original keys differ")
    require(int(frame.empty_target_fallback.sum()) == 4, "Expected four empty-target fallbacks")
    return frame


def unpack(values):
    return np.array([[char == "1" for char in value] for value in values], dtype=bool)


def likelihoods(path, entry, uids):
    frame = pd.read_parquet(path, columns=["uid", *LL])
    require(len(frame) == frame.uid.nunique() == entry["items"] == 14042, "Expected complete unique 14042-item saved predictions")
    require(np.isfinite(frame[LL].to_numpy()).all(), "Nonfinite saved likelihood")
    require(likelihood_digest(frame) == entry["likelihood_sha256"], "Saved likelihood identity mismatch for " + entry["model"])
    require(set(uids).issubset(set(frame.uid)), "Missing Redux UIDs")
    return frame.set_index("uid").loc[uids, LL].to_numpy()


def predict(path, entry, uids):
    return likelihoods(path, entry, uids).argmax(axis=1)


def compare(first, second, first_keep, second_keep, names, units=1):
    x = first[:, first_keep].sum(axis=1).astype(np.int64)
    y = second[:, second_keep].sum(axis=1).astype(np.int64)
    delta = 100 * (y / int(second_keep.sum()) - x / int(first_keep.sum())) / units
    a, b = np.triu_indices(len(names), 1)
    flips = np.flatnonzero((x[a] - x[b]) * (y[a] - y[b]) < 0)
    return dict(before_n=int(first_keep.sum()), after_n=int(second_keep.sum()),
                signed_mean_pp=float(delta.mean()), max_abs_pp=float(np.abs(delta).max()),
                higher=int((delta > 0).sum()), same=int((delta == 0).sum()), lower=int((delta < 0).sum()),
                strict_rank_reversals=len(flips),
                reversed_pairs=[[names[a[i]], names[b[i]]] for i in flips])


def tie_grades(alignment, ll):
    """Yield exact paired grades under each fixed response distribution."""
    maxima = ll == ll.max(axis=2, keepdims=True)
    k = maxima.sum(axis=2)
    old = unpack(alignment.lighteval_mask)
    new = unpack(alignment.evalscope_mask)
    index = np.arange(len(alignment))
    for label, choice in [("first", ll.argmax(2)), ("last", 3 - ll[:, :, ::-1].argmax(2)),
                          ("uniform", None)]:
        if choice is None:
            # Twelfths exactly represent 1/2, 1/3 and 1/4. No rounding of rank ties.
            units = 12
            before = (maxima & old).sum(axis=2) * (units // k)
            after = (maxima & new).sum(axis=2) * (units // k)
        else:
            units = 1
            before, after = old[index, choice], new[index, choice]
        yield label, before, after, units, k


def sensitivity(alignment, ll, names):
    common = alignment.policy_group.ne("rewrite").to_numpy()
    ok = alignment.policy_group.eq("ok").to_numpy()
    fallback = alignment.empty_target_fallback.eq(1).to_numpy()
    require(np.all(common[fallback]) and alignment.evalscope_mask[fallback].eq("1111").all(),
            "Unexpected fallback mask")
    result = {}
    for label, before, after, units, k in tie_grades(alignment, ll):
        if label == "first":
            result.update(tied_maxima=int((k > 1).sum()), predictions=int(k.size))
        result[label] = dict(filter=compare(before, before, np.ones_like(ok), ok, names, units),
                             answers=compare(before, after, common, common, names, units))
        if label == "first":
            restored = np.where(fallback, before, after)
            result["published_on_fallback"] = compare(before, restored, common, common, names)
    return result


def rescore(alignment, predictions, names, actual_hashes):
    n = len(alignment)
    require(predictions.shape == (len(names), n), "Prediction matrix dimensions differ")
    require(np.isin(predictions, range(4)).all(), "Invalid A-D prediction")
    index = np.arange(n)
    old = unpack(alignment.lighteval_mask)[index, predictions]
    native = unpack(alignment.evalscope_mask)[index, predictions]
    ok = alignment.policy_group.eq("ok").to_numpy()
    rewrite = alignment.policy_group.eq("rewrite").to_numpy()
    relabel = alignment.policy_group.eq("single_replacement").to_numpy()
    multi = alignment.policy_group.eq("multiple").to_numpy()
    common = ~rewrite
    mismatch = alignment.normalized_input_mismatch.eq(1).to_numpy()
    all_four = alignment.evalscope_mask.eq("1111").to_numpy()
    fallback = alignment.empty_target_fallback.eq(1).to_numpy()
    require(np.array_equal(old[:, ok], native[:, ok]), "Shared-ok decisions differ")
    score_rows, count_rows, change_rows = [], [], []
    for i, model in enumerate(names):
        before, after = old[i], native[i]
        hits = int(after[common].sum())
        score_rows.append(dict(model=model, old=float(before.mean()), es=float(after.mean()), lm=float(before[ok].mean()),
                               old_common=float(before[common].mean()), es_common=float(after[common].mean()),
                               old_100=float(before[relabel].mean()), es_100=float(after[relabel].mean()),
                               es_lo=hits/n, es_hi=(hits+int(rewrite.sum()))/n))
        changes = dict(model=model)
        for label, mask in [("key", relabel), ("multi", multi)]:
            changes[label + "_gains"] = int((~before[mask] & after[mask]).sum())
            changes[label + "_losses"] = int((before[mask] & ~after[mask]).sum())
        counts = dict(model=model, prediction_sha256=actual_hashes[i], common_n=int(common.sum()),
                      decision_flips=int((before[common] != after[common]).sum()), old_common_hits=int(before[common].sum()),
                      native_common_hits=hits, ok_n=int(ok.sum()), old_ok_hits=int(before[ok].sum()), native_ok_hits=int(after[ok].sum()),
                      all_four_gains=int((~before[all_four] & after[all_four]).sum()),
                      fallback_gains=int((~before[fallback] & after[fallback]).sum()))
        counts.update({key: val for key, val in changes.items() if key != "model"})
        changes["excluded_ok_hits"] = int(before[mismatch & ok].sum())
        changes["excluded_flagged_hits"] = int(before[mismatch & ~ok].sum())
        count_rows.append(counts)
        change_rows.append(changes)
    scores, counts, changes = map(pd.DataFrame, [score_rows, count_rows, change_rows])
    totals = {k: int(counts[k].sum()) for k in ["decision_flips", "key_gains", "key_losses", "multi_gains", "multi_losses", "all_four_gains", "fallback_gains"]}
    totals.update(models=len(names), common_items=int(common.sum()), common_decisions=int(common.sum()*len(names)),
                  net_gain=totals["key_gains"]-totals["key_losses"]+totals["multi_gains"]-totals["multi_losses"])
    report = dict(kind="fixed_prediction_policy_reconstruction", saved_predictions=totals, mismatch_uids=alignment.loc[mismatch, "uid"].tolist())
    for label, keep in [("all", np.ones(n, bool)), ("matched_prompts", ~mismatch)]:
        shared = keep & common
        report[label] = dict(filter=compare(old, old, keep, keep & ok, names),
                             answers=compare(old, native, shared, shared, names),
                             shared_ok=compare(old, native, keep & ok, keep & ok, names))
    return scores, changes, counts, report


def verify_ledgers(scores, changes, counts, study):
    checked = {}
    for file, actual, skip in [("runtime_model_scores.csv", scores, set()),
                               ("grading_changes.csv", changes, set()),
                               ("native_model_counts.csv", counts, {"prediction_sha256"})]:
        expected = pd.read_csv(study / file).set_index("model")
        require(expected.index.is_unique and set(actual.model).issubset(expected.index), "Stored ledger model roster differs")
        got = actual.set_index("model")
        columns = [c for c in expected.columns if c not in skip]
        require(set(columns).issubset(got.columns), "Missing rebuilt ledger columns")
        np.testing.assert_allclose(got[columns].to_numpy(float), expected.loc[got.index, columns].to_numpy(float), atol=1e-12, rtol=0, err_msg=file)
        checked[file] = dict(models=len(got), numeric_columns=len(columns))
    return checked


def atomic_text(path, text):
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--alignment", type=Path, default=STUDY / "redux_alignment.csv")
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--study-dir", type=Path, default=STUDY, help="Reference ledgers for verification, never scoring inputs")
    parser.add_argument("--model", action="append", help="Explicit subset; default all 69 retained models")
    args = parser.parse_args()
    require(args.out_dir.resolve() != args.study_dir.resolve(), "Output must not overwrite reference ledgers")
    source = json.loads(args.sources.read_text(encoding="utf-8"))
    entries = [e for e in source["models"] if e["included"] and (not args.model or e["model"] in args.model)]
    require(bool(entries), "No models selected")
    if args.model:
        require(set(args.model) == {e["model"] for e in entries}, "Unknown/excluded model requested")
    else:
        require(len(entries) == 69, "Expected 69 retained model records")
    alignment = load_alignment(args.alignment)
    arrays, hashes = [], []
    for entry in entries:
        path = args.predictions_dir / (entry["model"].replace("/", "__") + ".parquet")
        arrays.append(likelihoods(path, entry, alignment.uid.tolist()))
        hashes.append(digest(path))
    ll = np.stack(arrays)
    names = [e["model"] for e in entries]
    # NumPy selects the first maximum in archived A-D order.
    scores, changes, counts, report = rescore(alignment, ll.argmax(2), names, hashes)
    report["sensitivity"] = sensitivity(alignment, ll, names)
    for contrast in ("filter", "answers"):
        require(report["sensitivity"]["first"][contrast] == report["all"][contrast], "Tie baseline mismatch")
    report["ledger_verification"] = verify_ledgers(scores, changes, counts, args.study_dir)
    report["alignment_sha256"] = digest(args.alignment)
    report["sources_sha256"] = digest(args.sources)
    report["software_versions"] = {name: version(name) for name in ["numpy", "pandas", "pyarrow"]}
    report["archive_byte_hashes_matched"] = sum(h == e["cached_parquet_sha256"] for h, e in zip(hashes, entries))
    report["likelihood_hashes_matched"] = len(entries)
    if len(entries) == 69:
        expected = dict(decision_flips=5680, key_gains=3721, key_losses=1338, multi_gains=621, multi_losses=0, all_four_gains=189, fallback_gains=149, models=69, common_items=5679, common_decisions=391851, net_gain=3004)
        require(report["saved_predictions"] == expected, "Aggregate grading counts differ")
        require([report["all"]["filter"]["strict_rank_reversals"], report["all"]["answers"]["strict_rank_reversals"], report["matched_prompts"]["filter"]["strict_rank_reversals"], report["matched_prompts"]["answers"]["strict_rank_reversals"]] == [13, 8, 12, 5], "Rank sensitivity differs")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for file, frame in [("runtime_model_scores.csv", scores), ("grading_changes.csv", changes), ("native_model_counts.csv", counts)]:
        atomic_text(args.out_dir / file, frame.to_csv(index=False, lineterminator="\n"))
    atomic_text(args.out_dir / "score_summary.json", json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
