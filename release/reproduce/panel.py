"""Check the two fixed-prediction contrasts separately by panel and omission."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_predictions import require
from rebuild_scores import STUDY, load_alignment, predict, unpack
from select_panel import eligible, REPACKS


def manifest(study):
    original = json.loads((study/"model_sources.json").read_text())
    extension = json.loads((study/"extension_sources.json").read_text())
    require(extension["canonical_source"] == original["canonical_source"], "MMLU pin changed")
    log = extension["selection"]
    ordered = eligible(extension["pool"], original["models"])
    require(len(extension["pool"]) == 7055 and len(log) <= len(ordered), "inventory")
    included = iter(extension["models"])
    taken = set()
    old = [r for r in original["models"] if r["included"]]
    hashes = {r["likelihood_sha256"] for r in old}
    subjects = set(pd.read_csv(study/"redux_alignment.csv", usecols=["subject"]).subject)
    for r, rec in zip(ordered, log):
        require(all(rec[k] == v for k, v in r.items()), "selection order")
        require((r["publisher"] in taken) == (rec["decision"] == "publisher already included"),
                "publisher cap")
        reason = rec["decision"]
        if r["model"] in REPACKS:
            require(reason == "quantized copy of " + REPACKS[r["model"]], "checkpoint repackage")
            continue
        if reason != "included":
            require(reason in {"publisher already included", "no complete five-shot run",
                               "repeated numeric checkpoint", "ambiguous duplicate",
                               "Archived query has no unused canonical match",
                               "Incomplete subject coverage", "Unrecognized archived MMLU query format",
                               "Expected four finite likelihoods", "coverage"}, "invalid exclusion")
            continue
        m = next(included, None)
        require(m and all(m[k] == v for k, v in r.items()), "selection mismatch")
        require(m["likelihood_sha256"] not in hashes, "reused likelihoods")
        hashes.add(m["likelihood_sha256"])
        taken.add(r["publisher"])
        require(m["items"] == 14042 and m["included"] and len(m["files"]) == 57
                and all(f["path"].startswith(m["run"]+"/") for f in m["files"]), "run")
        require(re.fullmatch("[a-f0-9]{40}", m["revision"]) and
                re.fullmatch("[a-f0-9]{64}", m["likelihood_sha256"]), "invalid pin")
        observed = set()
        for f in m["files"]:
            hit = re.search(r"/details_harness\|hendrycksTest-([a-z_]+)\|5_.+\.parquet$", f["path"])
            require(hit and re.fullmatch("[a-f0-9]{64}", f["sha256"]) and f["size"] > 0,
                    "invalid subject pin")
            observed.add(hit.group(1))
        require(observed == subjects, "subject coverage")
    require(len(taken) == len(extension["models"]) == 100 and len(old) == 69, "panel size")
    require(log[-1]["decision"] == "included", "stopping rule")
    audit = json.loads((study/"weight_audit.json").read_text())
    require([r["model"] for r in audit] == [m["model"] for m in old + extension["models"]],
            "weight audit coverage")
    weights = [r["weights_digest"] for r in audit if r["files"]]
    require(len(weights) == len(set(weights)) == 140 and all(weights), "weight list mismatch")
    return {"original": old, "extension": extension["models"]}


def rebuild(align, entries, folder):
    """Per-subject sufficient statistics. No item text or predictions are exported."""
    subjects = align.subject.to_numpy()
    ok = align.policy_group.eq("ok").to_numpy()
    common = align.policy_group.ne("rewrite").to_numpy()
    va, vb = unpack(align.lighteval_mask), unpack(align.evalscope_mask)
    rows = []
    for entry in entries:
        name = entry["model"]
        path = folder/(name.replace("/", "__")+".parquet")
        chosen = predict(path, entry, align.uid)
        idx = np.arange(len(align)), chosen
        a, b = va[idx], vb[idx]
        require(np.array_equal(a[ok], b[ok]), "control failed")
        for subject in sorted(set(subjects)):
            keep = subjects == subject
            c = keep & common
            rows.append([name, subject, (keep & a).sum(), (keep & ok & a).sum(),
                         (c & a).sum(), (c & ~a & b).sum(), (c & a & ~b).sum()])
    return pd.DataFrame(rows, columns="model subject old ok common gains losses".split())


def shifts(counts, sizes):
    f = 100 * (counts.ok / sizes.ok - counts.old / sizes.old)
    t = 100 * (counts.gains - counts.losses) / sizes.common
    return pd.DataFrame(dict(filter_pp=f, target_pp=t))


def describe(x):
    return dict(mean=round(float(x.mean()), 8), max_abs=round(float(x.abs().max()), 8),
                higher=int((x > 0).sum()), tied=int((x == 0).sum()), lower=int((x < 0).sum()))


def family_stats(x, groups):
    g = x.groupby(groups)
    return dict(sizes=g.size().to_dict(), equal=round(float(g.mean().mean()), 8),
                one_per=[round(float(v), 8) for v in (g.min().mean(), g.max().mean())],
                omit={k: describe(x[groups != k]) for k in sorted(groups.unique())})


def panel_stats(counts, sizes, labels=None):
    totals = counts.groupby(level="model").sum()
    n = sizes.sum()
    base = shifts(totals, n)
    omitted = {s: shifts(totals-counts.xs(s, level="subject"), n-sizes.loc[s])
               for s in sizes.index}
    result = {}
    for key, x in base.items():
        info = dict(full=describe(x), subjects={s: describe(v[key]) for s, v in omitted.items()})
        if labels is not None:
            for col in ("family", "broad"):
                info[col] = family_stats(x, labels.loc[x.index, col])
            info["smallest_means"] = {str(k): round(float(x.nsmallest(k).mean()), 8)
                                      for k in (59, 49, 35)}
            info["smallest_35_after_omission"] = min(round(float(v[key].nsmallest(35).mean()), 8)
                                                       for v in omitted.values())
        result[key] = info
    return result


def check_counts(table, models, sizes):
    index = pd.MultiIndex.from_product([models, sizes.index], names=["model", "subject"])
    indexed = table.set_index(["model", "subject"])
    require(indexed.index.is_unique and indexed.index.sort_values().equals(index.sort_values()),
            "model-subject coverage")
    require(all(pd.api.types.is_integer_dtype(t) for t in indexed.dtypes) and
            (indexed >= 0).all().all(), "invalid count")
    bounds = sizes.loc[indexed.index.get_level_values("subject")].set_axis(indexed.index)
    require(((indexed.ok <= bounds.ok) & (indexed.old <= bounds.old)
             & (indexed.common <= bounds.common) & (indexed.common >= indexed.ok)
             & (indexed.old >= indexed.common)
             & (indexed.old-indexed.common <= bounds.old-bounds.common)
             & (indexed.common-indexed.ok <= bounds.common-bounds.ok)
             & (indexed.losses <= indexed.common-indexed.ok)
             & (indexed.gains <= bounds.common-indexed.common)
             & (indexed.gains+indexed.losses <= bounds.changed)).all(), "impossible count")
    return indexed


def verify_panel(study=STUDY, folders=None, export=None):
    align = load_alignment(study/"redux_alignment.csv")
    sizes = pd.DataFrame(dict(subject=align.subject, old=1, ok=align.policy_group.eq("ok"),
                              common=align.policy_group.ne("rewrite"),
                              changed=align.policy_group.isin(["single_replacement", "multiple"])))
    sizes = sizes.groupby("subject").sum().astype(int)
    require(len(sizes) == 57, "subject count")
    labels = pd.read_csv(study/"model_families.csv").set_index("model")
    require(labels.index.is_unique and len(labels) == 69 and labels.family.nunique() == 18
            and labels.broad.nunique() == 17, "family coverage")
    summary = {}
    for panel, entries in manifest(study).items():
        models = [x["model"] for x in entries]
        file = study/(panel+"_subject_counts.csv")
        if folders:
            table = rebuild(align, entries, folders[panel])
            if export:
                table.to_csv(export/file.name, index=False, lineterminator="\n")
            else:
                pd.testing.assert_frame_equal(table, pd.read_csv(file))
        else:
            table = pd.read_csv(file)
        counts = check_counts(table, models, sizes)
        if panel == "original":
            ref = pd.read_csv(study/"runtime_model_scores.csv").set_index("model").loc[models]
            a = counts.groupby(level="model").sum().loc[models]
            for values, expected in [(a.old/5700, ref.old), (a.ok/5330, ref.lm),
                                     (a.common/5679, ref.old_common),
                                     ((a.common+a.gains-a.losses)/5679, ref.es_common)]:
                require(np.allclose(values, expected, atol=1e-12, rtol=0), "historical score")
        else:
            a = counts.groupby(level="model").sum()
            require((a.gains.sum(), a.losses.sum()) == (5724, 2006), "extension credit totals")
            require(sorted(a.loc[a.gains == a.losses, "gains"]) == [32, 37], "net ties")
        summary[panel] = panel_stats(counts, sizes, labels if panel == "original" else None)
    if export:
        (export/"panel_summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    else:
        require(json.loads((study/"panel_summary.json").read_text()) == summary, "panel summary")
    return {k: {c: v["full"] for c, v in panel.items()} for k, panel in summary.items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--original", type=Path)
    cli.add_argument("--extension", type=Path)
    cli.add_argument("--export", type=Path)
    args = cli.parse_args()
    if bool(args.original) != bool(args.extension) or (args.export and not args.original):
        cli.error("supply both prediction folders for replay or export")
    dirs = dict(original=args.original, extension=args.extension) if args.original else None
    print(json.dumps(verify_panel(folders=dirs, export=args.export), indent=2))
