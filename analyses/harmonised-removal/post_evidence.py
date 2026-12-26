"""Rebuild post-release outcomes from the archived joins, independently of carrying."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

import parent_aware as pa


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check_sources(root, mask):
    hashes = read(pa.HERE / "results-parent-aware/summary.json")["source_sha256"]
    registry = read(root / "data/copies/registry.json")
    paths = {"normalized:" + mask.get(k, k): v["file"] for k, v in registry.items()}
    for key, expected in hashes.items():
        path = root / paths.get(key, key)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Archive mismatch for {key}")


def sample_cells(root, lineage):
    """Treat the English sample as one draw. Condition on its realized quotas."""
    def english(suffix):
        path = root / ("data/raw/CohereForAI__Global-MMLU" + suffix) / "en"
        data = pd.read_parquet(sorted(path.glob("test*.parquet")))
        data["uid"] = data.sample_id.str.replace("/test/", "/", regex=False)
        return data.set_index("uid", verify_integrity=True)

    full, lite = english(""), english("-Lite")
    keys = lineage[(lineage["copy"] == "CohereForAI/Global-MMLU") &
                   (lineage.config == "en") & (lineage.fix_action == "relabel")]
    pool = full[full.is_annotated].copy()
    fields = ["subject", "cultural_sensitivity_label"]
    if not (len(full) == 14042 and keys.uid.nunique() == len(keys) == 100 and
            keys.uid.isin(full.index).all() and pool.loc[lite.index, fields].equals(lite[fields])):
        raise ValueError("Global-MMLU and Lite IDs or strata disagree")
    pool["key"] = pool.index.isin(keys.uid)
    pool["selected"] = pool.index.isin(lite.index)
    pool["hit"] = pool.key & pool.selected
    return pool.groupby(fields).agg(pool=("key", "size"), targets=("key", "sum"),
                                    draws=("selected", "sum"), hits=("hit", "sum")).reset_index()


def lite_retention(lineage):
    lite = lineage[lineage["copy"].eq("CohereForAI/Global-MMLU-Lite")]
    resolved = pa.resolved_opportunities(lite)
    uids = resolved.groupby(["fix_action", "uid"]).removed.mean()
    return uids.gt(.5).groupby(level=0).agg(total="size", absent="sum").reset_index()


def match_origins(lineage, matches):
    """Only the two Other entries with matches have a single-config mapped parent."""
    origins = {}
    for parent, part in matches.groupby("parent"):
        source = lineage[lineage["copy"].eq(parent)].set_index("uid", verify_integrity=True)
        prior = source.loc[part.uid]
        if not prior.status.isin(["preserved", "forwarded"]).all():
            raise ValueError("Unknown parent answer")
        origins.update(zip(part.uid, prior.status))
    if set(origins) != set(matches.uid):
        raise ValueError("Incomplete parent linkage")
    return (sum(v == "forwarded" for v in origins.values()),
            matches.loc[matches.method.eq("cascade:embed"), "uid"].nunique())


def outcomes(root, lineage, mask):
    entries = pd.read_csv(root / "results/xfam_table_copies.csv")
    refs = entries.edge.isin(["original", "correction", "correction (annotation layer)"])
    post = entries[~refs & ~entries.edge.str.startswith("harness task") &
                   entries.rule_ok & entries.applicable & entries.post_release.eq(True)]
    supp = pd.read_parquet(root / "results/mmlu_supplement_items.parquet")
    _, _, uncertain = pa.supplement_parts(root)
    weak = set(zip(uncertain["copy"], uncertain.config))
    _, _, unknown, _, other, inherited = pa.xfam_parts(root)
    weak_other = set(map(tuple, unknown[pa.KEY].to_numpy()))
    results = []
    for row in post.itertuples():
        mmlu = row.family == "mmlu"
        if mmlu:
            src = supp if row.supplement else lineage
            g = src[(src["copy"] == row.copy) & (src.fix_action == "relabel")].copy()
            g["fix_type"] = "relabel"
            if row.supplement:
                incomplete = g.config.map(lambda cfg: (row.copy, cfg) in weak)
                g.loc[incomplete & g.status.eq("removed"), "status"] = "missing-link"
        else:
            g = other[(other.family == row.family) & (other["copy"] == row.copy) &
                      other.status.ne("out_of_scope")].copy()
            incomplete = g.config.map(lambda cfg: (row.family, row.copy, cfg) in weak_other)
            g.loc[incomplete & g.status.eq("removed"), "status"] = "missing-link"
            if (row.family, row.copy) in inherited.index:
                g.loc[g.fix_type.eq("drop") & g.status.eq("removed"), "status"] = "inherited-absence"
        if g.empty or g.duplicated(["config", "uid"]).any():
            raise ValueError("Missing or duplicated opportunity")
        # The published filter is corroborated by the complete ordered projection
        # in correct_lineage. Its scope is not inferred from an absence test.
        if row.copy == "fxmarty/mmlu-redux-2.0-ok":
            if len(g) != 100 or not g.status.eq("removed").all():
                raise ValueError("Unexpected Redux filter projection")
            g["status"] = "documented"
        states = g.status.replace({"forwarded": "match", "published": "preserved",
                                   "missing-parent-link": "unlinked", "missing-link": "unlinked",
                                   "inherited-absence": "inherited", "removed": "unexplained"})
        cols = ["match", "preserved", "changed", "documented", "inherited",
                "unexplained", "unlinked", "undetermined"]
        if not states.isin(cols).all():
            raise ValueError("Unexpected item status")
        in_parent, embedded = 0, 0
        if mmlu and states.eq("match").any():
            in_parent, embedded = match_origins(lineage, g[states.eq("match")])
        results.append(dict(family=row.family, copy=mask.get(row.copy, row.copy),
                            group="Built" if row.edge == "built on correction" else "Other",
                            configs=g.config.nunique(), pairs=len(g),
                            matched_ids=g.loc[states == "match", "uid"].nunique(),
                            mmlu_parent_matches=in_parent, mmlu_embedding_matches=embedded,
                            **{s: int(states.eq(s).sum()) for s in cols}))
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    exporter = pa.load_module("masking", pa.REPO / "release/export_study_ledgers.py")
    mask = exporter.build_name_map(args.archive)
    check_sources(args.archive, mask)
    lineage = pa.correct_lineage(args.archive)
    data = outcomes(args.archive, lineage, mask)
    cells = sample_cells(args.archive, lineage)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, table in [("post_outcomes", data), ("lite_cells", cells),
                        ("lite_retention", lite_retention(lineage))]:
        table.to_csv(args.output / (name + ".csv"), index=False, lineterminator="\n")
    print(data.groupby("group").sum(numeric_only=True).T)


if __name__ == "__main__":
    main()
