"""Recover linkage methods for the 47 Other entries from the original archived joins.

This is a local rebuild step. The public verifier starts at the masked CSV.
"""
import argparse
import hashlib
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "release"))
from export_study_ledgers import build_name_map


def rebuild(archive, study):
    results = archive / "results"
    mask = build_name_map(archive)
    inputs = {
        "lineage_edges.csv": "259ddfa070672f53dc9b9657e8ba3adc600109bfa86a5f9548ebc35be6e8a373",
        "mmlu_supplement_copies.csv": "d1e9809a87389365676a36a88e28d843f9949ee7ac612fc70c1abd9e0287760c",
        "xfam_copies.csv": "796973e9e8c7de6eac9b97f10e98e7e3ae47badf38e7caaa89abc2218f6e842e",
        "propagation_items.parquet": "211d76b7aba6f57dba0054186d614931f60ba8c45bb1ec2e2dbe0923fd49c4ae",
    }
    for name, digest in inputs.items():
        with (results / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Archive mismatch: {name}")
    edges = pd.read_csv(results / "lineage_edges.csv")
    embed = set(edges.loc[edges.undocumented, "child"].replace(mask))
    items = pd.read_parquet(results / "propagation_items.parquet",
                            columns=["copy", "config", "method", "status"],
                            filters=[("fix_action", "=", "relabel")])
    supp = pd.read_csv(results / "mmlu_supplement_copies.csv")
    extra = pd.read_csv(results / "xfam_copies.csv")
    for df in (items, supp, extra):
        df["copy"] = df["copy"].replace(mask)
    post = pd.read_csv(study / "post_outcomes.csv")
    methods = {
        "documented-id": "id", "documented-id+content-relinked": "id",
        "cascade:exact": "text", "cascade:norm": "text", "cascade:embed": "embedding",
        "transitive:MMLU-Pro+question_id": "transitive",
        "row-position": "position", "row-position+content-relinked": "position",
        "row position (key-validated)": "position", "exact text": "text",
        "entry point": "entry_point", "exact": "text",
        "documented-id (label agreement 1.000)": "id",
    }
    evidence = pd.read_csv(ROOT / "analyses/harmonised-removal/results-parent-aware/manifest_evidence.csv")
    records = []
    for r in post[post.group.eq("Other")].itertuples():
        selected = items[items["copy"].eq(r.copy)]
        relinked = 0
        if r.family != "mmlu":
            rows = extra[extra.family.eq(r.family) & extra["copy"].eq(r.copy)]
            raw = rows.link_method
            configs = len(rows)
        elif selected.empty:
            rows = supp[supp["copy"].eq(r.copy) & supp.linkable]
            raw = rows.method
            configs = len(rows)
        else:
            raw = selected.method.dropna()
            configs = selected.config.nunique()
            if raw.empty:
                # An empty subset can have a complete UID manifest but no retained key.
                rows = evidence[evidence["copy"].eq(r.copy)]
                if len(rows) != r.configs or not rows.manifest_method.eq(
                        "complete documented UID manifest").all() or r.unexplained != r.pairs:
                    raise ValueError("Unverified subset")
                raw = pd.Series(["documented-id"])
            relinked = int(raw.eq("documented-id+content-relinked").sum())
        method, = {methods[m] for m in raw.unique()}
        if configs != r.configs or (r.copy in embed) != (method == "embedding"):
            raise ValueError(f"Inconsistent linkage for {r.copy}")
        records.append(dict(family=r.family, copy=r.copy, method=method,
                            id_content_relinks=relinked))
    if len(embed) != 5 or len(records) != 47:
        raise ValueError("Unexpected census scope")
    return pd.DataFrame(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    table = rebuild(args.archive, ROOT / "release/study")
    table.to_csv(args.output, index=False, lineterminator="\n")
    print(table.groupby("method").size())
