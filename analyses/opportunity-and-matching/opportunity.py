"""Partial uptake and record-specific opportunity for the 47 post-release Other copies. Offline.

Reads the public census, the common-removal-test credits, the bundled Git histories and inputs/release_history.json.
Masked repositories keep their census mask; no repository name or commit id of a masked copy is written.

  python analyses/opportunity-and-matching/opportunity.py
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HISTORY = ROOT / "analyses/copy-update-history"
STUDY = ROOT / "release/study"
sys.dont_write_bytecode = True
sys.path.insert(0, str(HISTORY))
from timing import trace  # noqa: E402

GROUPS = ["annotation_only", "training_format", "downloadable_release"]
THETAS = [0, .01, .02, .03, .033, .05, .10, .20, .21, .25, .30, .50, .75, .90, .925, .93, .95]


def census(built=False):
    """The 120 Other copies, or the 5 Built copies."""
    c = pd.read_csv(STUDY / "census_copies.csv")
    ref = c.edge.isin(["original", "correction", "correction (annotation layer)"])
    task = c.edge.str.startswith("harness task")
    other = c[~ref & ~task & c.rule_ok & c.applicable & c.edge.eq("built on correction").eq(built)].copy()
    # Two inputs use repository names. Resolve masks in memory on fields the census already publishes.
    key = ["family", "edge", "created", "downloads_30d", "n_items"]
    names = pd.read_csv(HISTORY / "inputs/artifact/results/xfam_table_copies.csv")
    lookup = names.groupby(key)["copy"].agg(list).to_dict()
    source = []
    for r in other.to_dict("records"):
        hits = lookup[tuple(r[k] for k in key)] if r["copy"].startswith("personal copy ") else [r["copy"]]
        assert len(hits) == 1
        source += hits
    other["source_name"] = source
    common = pd.read_csv(ROOT / "analyses/harmonised-removal/results/copies.csv")
    common = common[["family", "copy", "edge", "common", "common_all"]].rename(columns={"copy": "source_name"})
    other = other.merge(common, on=["family", "source_name", "edge"], validate="one_to_one")
    assert len(other) == (5 if built else 120)
    if built:
        return other
    assert other.post_release.sum() == 47
    assert other.post_opportunity_group.isin(GROUPS).eq(other.post_release).all()
    return other


def histories(post):
    """Dates of the commits that introduced the audited contents, as in copy-update-history/timing.py."""
    audit = pd.read_csv(HISTORY / "audit_67.csv", encoding="utf-8-sig", dtype=str)
    paths = pd.read_csv(HISTORY / "audit_paths.csv", encoding="utf-8-sig", dtype=str)
    audit = audit[audit.group == "post"].rename(columns={"copy": "source_name"})
    m = post.merge(audit[["family", "source_name", "pinned_sha", "initial_upload_date", "path_count"]],
                on=["family", "source_name"], validate="one_to_one")
    assert len(m) == 47
    rows = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(HISTORY / "inputs/git-packs.zip") as packs:
        for r in m.itertuples():
            wanted = set(paths[(paths.family == r.family) & (paths["copy"] == r.source_name)
                               & (paths.pinned_sha == r.pinned_sha)].path)
            assert len(wanted) == int(r.path_count) > 0
            days = sorted(d for _, d, _ in trace(Path(tmp), packs, r.pinned_sha, wanted).values())
            inherited = pd.isna(r.initial_upload_date) or days[0] < r.created
            rows.append((r.family, r.copy, len(wanted), days[0], days[-1], inherited))
    return pd.DataFrame(rows, columns=["family", "copy", "files", "earliest_blob_utc", "latest_blob_utc", "inherited"])


def record_opportunity(other, history):
    post = other[other.post_release].copy()
    rel = pd.read_csv(STUDY / "releases.csv")
    release = dict(zip(rel.family, rel.released_utc))
    release["mmlu"] = history["redux_first_data_upload"]
    records = pd.DataFrame(history["mmlu_records"])
    d = post.merge(histories(post), on=["family", "copy"], validate="one_to_one")
    d["specific_release_utc"] = d.family.map(release)
    d["repo_created_after_release"] = d.created > d.specific_release_utc
    ref = pd.to_datetime(d.specific_release_utc)
    lo, hi = (pd.to_datetime(d[c]) for c in ("earliest_blob_utc", "latest_blob_utc"))
    d["file_timing"] = "mixed"
    d.loc[lo > ref, "file_timing"] = "after"
    d.loc[hi < ref, "file_timing"] = "before"
    d.loc[d.inherited, "file_timing"] = "unknown"
    d["days_min"] = (lo - ref).dt.days.mask(d.inherited).astype("Int64")
    d["days_max"] = (hi - ref).dt.days.mask(d.inherited).astype("Int64")
    # MMLU only: how many records had been published when the oldest audited content was uploaded?
    for col, a in [("wrong_key_records_public", records[records.fix == "relabel"]), ("all_records_public", records)]:
        d[col] = pd.array([int(a.records[a.first_public <= day].sum()) if f == "mmlu" and not inh else None
                           for f, day, inh in zip(d.family, d.earliest_blob_utc, d.inherited)], dtype="Int64")
    cols = ["family", "copy", "post_opportunity_group", "specific_release_utc", "created", "repo_created_after_release",
            "files", "earliest_blob_utc", "latest_blob_utc", "file_timing", "days_min", "days_max",
            "wrong_key_records_public", "all_records_public", "carry_rate", "carry_rate_all", "common", "common_all",
            "carries"]
    return d[cols].rename(columns=dict(common="carry_rate_common_test", common_all="carry_rate_all_common_test"))


def distribution(frames):
    rows = []
    for name, d in frames.items():
        for rule, test, col in [("wrong-key", "published", "carry_rate"),
                                ("all records", "published", "carry_rate_all"),
                                ("wrong-key", "common", "carry_rate_common_test"),
                                ("all records", "common", "carry_rate_all_common_test")]:
            x = d[col]
            low, high = x[(x > 0) & (x <= .5)], x[x > .5]
            rows.append(dict(population=name, rule=rule, removal_test=test, n=len(x), zero=int((x == 0).sum()),
                             partial=len(low), partial_min_pct=100 * low.min(), partial_max_pct=100 * low.max(),
                             carrying=len(high), carrying_min_pct=100 * high.min()))
    return pd.DataFrame(rows).round(4)


def ladder(d):
    later = d.file_timing == "after"
    rows = []
    for name, sel in [
        ("Census Post: repository newer than the family reference date", d.created.ne("")),
        ("Repository newer than the specific correction release", d.repo_created_after_release),
        ("Every audited file demonstrably newer than the specific release", later),
        ("Same, evaluation-format copies only", later & d.post_opportunity_group.ne("training_format")),
        ("Same, corrected dataset downloadable", later & d.post_opportunity_group.eq("downloadable_release")),
        ("Corrected dataset downloadable at the census, any file date",
         d.post_opportunity_group.eq("downloadable_release")),
    ]:
        x = d[sel]
        k = int(x.carries.sum())
        assert set(x[x.carries]["copy"]) <= {"CohereForAI/Global-MMLU-Lite"}  # indeterminate when subset-aware
        rows.append(dict(opportunity_definition=name, n=len(x), carriers=k, subset_aware_noncarriers=len(x) - k,
                         subset_aware_indeterminate=k, zero=int((x.carry_rate == 0).sum()),
                         largest_noncarrier_pct=round(100 * x.carry_rate[~x.carries].max(), 4)))
    return pd.DataFrame(rows)


def build():
    history = json.loads((HERE / "inputs/release_history.json").read_text(encoding="utf-8"))
    other = census()
    d = record_opportunity(other, history)
    common = dict(common="carry_rate_common_test", common_all="carry_rate_all_common_test")
    other, built = other.rename(columns=common), census(built=True).rename(columns=common)
    built = built[["family", "copy", "created", "carry_rate", "carry_rate_all", *common.values(), "carries"]]
    later = d.file_timing == "after"
    frames = {"Post": d, **{f"Post: {g}": d[d.post_opportunity_group == g] for g in GROUPS},
              "Post: files demonstrably later": d[later],
              "Post: downloadable_release, files demonstrably later":
                  d[later & d.post_opportunity_group.eq("downloadable_release")],
              "Other": other}
    dist = distribution(frames)
    sweep = pd.DataFrame([dict(population=name, rule=rule, theta=t, carriers=int((x[col] > t).sum()), n=len(x))
                          for name, x in frames.items()
                          for rule, col in [("wrong-key", "carry_rate"), ("all records", "carry_rate_all")]
                          for t in THETAS])
    partial = other[(other.carry_rate > 0) | (other.carry_rate_all > 0)].copy()
    partial["population"] = partial.post_release.map({True: "Post", False: "Other, not post-release"})
    partial = partial[["population", "family", "copy", "edge", "post_opportunity_group", "carry_rate", "carry_rate_all",
                       "carry_rate_common_test", "carry_rate_all_common_test", "carries"]]
    partial = partial.sort_values(["population", "carry_rate", "copy"], ascending=[False, False, True])
    return dict(record_opportunity=d, carry_rate_distribution=dist, threshold_sweep=sweep, partial_entries=partial,
                opportunity_ladder=ladder(d), built_copies=built)


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    for name, frame in build().items():
        frame.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(name, frame.to_string(), sep="\n", end="\n\n")


if __name__ == "__main__":
    main()
