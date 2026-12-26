"""Repair census measurement on cached data, preserving historical ledgers.

End-state coverage and immediate-parent coverage are separate estimands. A failed join is
never evidence of absence. No network, model inference, or archive writes occur.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

REPO = Path(__file__).resolve().parents[2]
CODE = REPO / "artifact/code"
sys.path.insert(0, str(CODE))
from removal_tests import compute as removal_compute, holm

REDUX = "edinburgh-dawg/mmlu-redux-2.0"
RX_COPIES = ["fxmarty/mmlu-redux-2.0-ok", "Green-Sky/mmlu-redux-2.0-for-llama.cpp",
             "HuggingFaceFW/MMLU-Redux-2.0-Generative", "amias-mx/mmlu-redux-2.0-spanish"]
KEY = ["family", "copy", "config"]
UNRESOLVED = ["missing-link", "missing-parent-link"]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# File-based imports avoid collisions with artifact/code/lineage.py and
# artifact/code/xfam_analysis.py when this API is called by table generators.
HERE = Path(__file__).resolve().parent
compare = load_module("removal_common_compare", HERE / "compare.py")
lineage = load_module("removal_lineage_adapter", HERE / "lineage.py")
supplement = load_module("removal_supplement_adapter", HERE / "supplement.py")
xfam = load_module("removal_xfam_adapter", HERE / "xfam.py")


def fingerprint(row):
    return (row.subject, row.question, tuple(row.choices))


def exact_manifest(source, child, ordered_duplicates=False):
    """Map every child row unambiguously, including ordered choices and key.

    Fail closed on duplicate source fingerprints; no question-only hashes.
    """
    index = {}
    for row in source.itertuples():
        index.setdefault(fingerprint(row), []).append(row.uid)
    child_counts = {}
    for row in child.itertuples():
        fp = fingerprint(row)
        child_counts[fp] = child_counts.get(fp, 0) + 1
    used, ids = {}, []
    for row in child.itertuples():
        match = index.get(fingerprint(row), [])
        fp = fingerprint(row)
        if not match or (len(match) != 1 and not (
                ordered_duplicates and child_counts[fp] == len(match))):
            return None
        occurrence = used.get(fp, 0)
        if occurrence >= len(match):
            return None
        ids.append(match[occurrence])
        used[fp] = occurrence + 1
    return ids if len(set(ids)) == len(ids) else None


def whole_subject_manifest(source, child):
    """A complete multiset of each retained subject proves other subjects absent.
    Duplicate text cannot hide an item because multiplicities are checked.
    """
    ids = []
    for subject, group in child.groupby("subject", dropna=False):
        src = source[source.subject.eq(subject)]
        if len(src) != len(group) or Counter(map(fingerprint, src.itertuples())) != Counter(map(fingerprint, group.itertuples())):
            return None
        ids.extend(src.uid)
    return ids


def correct_lineage(root):
    """Return private, text-free corrected item ledger; never mutate archive.

    Added fields: archive_status, absence_evidence, parent, parent_presence,
    opportunity. Use `resolved_opportunities` for removal tests.
    """
    root = Path(root)
    items = pd.read_parquet(root / "results/propagation_items.parquet")
    items["archive_status"] = items.status
    items["absence_evidence"] = "linked-row"
    items["parent_presence"] = "present"
    items["opportunity"] = True
    items["parent"] = "cais/mmlu"
    rx = pd.read_parquet(root / "data/errata/redux2_all.parquet")
    can = pd.read_parquet(root / "data/items/canonical.parquet")
    registry = json.loads((root / "data/copies/registry.json").read_text())
    ll = load_module("parent_lineage_metadata", CODE / "lineage_loss.py")
    manifests, evidence = {}, []
    for copy, group in items.groupby("copy", sort=False):
        print(f"Verify manifest: {copy}", flush=True)
        info = registry[copy]
        child = pd.read_parquet(root / info["file"])
        if info["kind"] in ("original", "mirror", "mirror-shuffled", "redux-derivative") and child.lang.eq("en").all():
            child = child.assign(config="all")
        parent = ll.PARENT.get(copy, ("cais/mmlu", ""))[0]
        if copy == "cais/mmlu":
            parent = "cais/mmlu"
        items.loc[group.index, "parent"] = parent
        for config, cg in child.groupby("config", sort=False):
            cg = cg.reset_index(drop=True)
            indices = group.index[group.config.eq(config)]
            if not len(indices):
                continue
            ids, method = None, "unresolved alignment"
            if copy in RX_COPIES and copy != RX_COPIES[-1]:
                ordered_rx = rx.sort_values(["subject", "redux_idx"])
                ids = exact_manifest(ordered_rx, cg, ordered_duplicates=True)
                if ids is None:
                    raise ValueError(f"Incomplete exact Redux join: {copy}")
                method = "exact Redux question + ordered choices; original key checked"
                answers = rx.set_index("uid").answer.reindex(ids).astype(int).to_numpy()
                if not np.array_equal(answers, cg.answer_idx.to_numpy()):
                    raise ValueError(f"Redux key mismatch: {copy}")
                ranks = ordered_rx.set_index("uid").redux_idx.reindex(ids).to_numpy()
                for subject in cg.subject.unique():
                    positions = ranks[cg.subject.eq(subject)]
                    if (np.diff(positions) <= 0).any():
                        raise ValueError(f"Redux retained row order differs: {copy}/{subject}")
                if copy == RX_COPIES[0]:
                    ok = rx.loc[rx.error_type.eq("ok")].sort_values(["subject", "redux_idx"])
                    if len(cg) != 5330 or list(ok.uid) != ids:
                        raise ValueError("fxmarty is not the ordered 5,330-row Redux-ok projection")
                # Rebuild all links from the source UID, never via canonical near-duplicate text.
                by_uid = {uid: i for i, uid in enumerate(ids)}
                present = items.loc[indices, "uid"].isin(by_uid)
                pi = indices[present]
                mapped_rows = items.loc[pi, "uid"].map(by_uid)
                items.loc[pi, "rowi"] = mapped_rows.to_numpy()
                items.loc[pi, "mapped"] = cg.answer_idx.iloc[mapped_rows].to_numpy()
                items.loc[pi, "copy_answer_raw"] = cg.answer_idx.iloc[mapped_rows].to_numpy()
                items.loc[pi, "method"] = "validated Redux UID via exact content/options"
                m = items.loc[pi]
                items.loc[pi, "status"] = np.where(m.error_type.eq("ok"), "consistent",
                    np.where(m.fix_action.eq("relabel") & m.mapped.eq(m.fixed_answer), "forwarded", "preserved"))
            elif cg.doc_uid.notna().all() and cg.doc_uid.is_unique:
                ids, method = cg.doc_uid.tolist(), "complete documented UID manifest"
            elif cg.lang.eq("en").all():
                ids = exact_manifest(can, cg)
                if ids is None:
                    ids = whole_subject_manifest(can, cg)
                if ids is not None:
                    method = "complete exact canonical question + ordered choices manifest"
            manifests[(copy, str(config))] = None if ids is None else set(ids)
            absent = items.loc[indices, "rowi"].isna()
            ai = indices[absent]
            if ids is None:
                items.loc[ai, "status"] = "missing-link"
                items.loc[ai, "absence_evidence"] = "no complete UID/content manifest; cached non-link is inconclusive"
            else:
                known_absent = ~items.loc[ai, "uid"].isin(ids)
                bad = ai[~known_absent]
                items.loc[bad, "status"] = "missing-link"
                items.loc[bad, "absence_evidence"] = "UID exists in child but archived link failed or was excluded"
                good = ai[known_absent]
                items.loc[good, "status"] = np.where(items.loc[good, "error_type"].eq("ok"), "absent-ok", "removed")
                items.loc[good, "absence_evidence"] = method
            if copy in ["li-lab/MMLU-ProX", "li-lab/MMLU-ProX-Lite"]:
                # ID linkage through Pro is positive evidence even though the
                # canonical-to-Pro map is incomplete. Its unknown complement
                # remains unknown, never inherited absence.
                raw_pro = pd.read_parquet(root / registry["TIGER-Lab/MMLU-Pro"]["file"])
                pro = items[items["copy"].eq("TIGER-Lab/MMLU-Pro") & items.rowi.notna()]
                qids = {r.uid: int(json.loads(raw_pro.meta.iloc[int(r.rowi)])["question_id"]) for r in pro.itertuples()}
                retained_qids = {int(json.loads(m)["question_id_src"]) for m in cg.meta}
                proved = ai[items.loc[ai, "uid"].map(qids).notna() & ~items.loc[ai, "uid"].map(qids).isin(retained_qids)]
                items.loc[proved, "status"] = np.where(items.loc[proved, "error_type"].eq("ok"), "absent-ok", "removed")
                items.loc[proved, "absence_evidence"] = "complete question_id_src manifest; positive canonical-to-Pro parent link"
            evidence.append(dict(copy=copy, config=str(config), parent=parent,
                                 complete_manifest=ids is not None, manifest_method=method,
                                 manifest_items=0 if ids is None else len(ids)))
    # A derived copy has opportunity only for items in its own immediate parent.
    # A missing parent alignment is reported separately from proved inherited absence.
    parent_indices = items.groupby("copy").indices
    for (copy, config), group in items.groupby(["copy", "config"], sort=False):
        parent = group.parent.iloc[0]
        if parent == "cais/mmlu":
            continue
        if parent == REDUX:
            parent_ids = set(rx.uid)
        else:
            parent_groups = items.iloc[parent_indices.get(parent, [])]
            candidates = [str(config), str(config).replace("_", "-"), "all"]
            chosen = next((c for c in candidates if (parent, c) in manifests), None)
            if chosen is None and parent_groups.config.nunique() == 1:
                chosen = str(parent_groups.config.iloc[0])
            parent_ids = manifests.get((parent, chosen))
            if parent_ids is None:
                pg = parent_groups if chosen is None else parent_groups[parent_groups.config.eq(chosen)]
                linked = set(pg.loc[pg.rowi.notna(), "uid"])
                proved_absent = set(pg.loc[pg.status.isin(["removed", "absent-ok", "inherited-absence"]), "uid"])
                missing = group.index[~group.uid.isin(linked)]
                items.loc[missing, "opportunity"] = False
                items.loc[missing, "parent_presence"] = "unknown"
                # Present child rows remain present; only the action opportunity is unknown.
                unresolved = missing[items.loc[missing, "rowi"].isna()]
                items.loc[unresolved, "status"] = "missing-parent-link"
                inherited = missing[items.loc[missing, "uid"].isin(proved_absent)]
                items.loc[inherited, "parent_presence"] = "absent"
                absent_child = inherited[items.loc[inherited, "rowi"].isna()]
                items.loc[absent_child, "status"] = "inherited-absence"
                items.loc[absent_child, "absence_evidence"] = "complete parent question-ID manifest excludes UID"
                continue
        outside = group.index[~group.uid.isin(parent_ids)]
        items.loc[outside, "opportunity"] = False
        items.loc[outside, "parent_presence"] = "absent"
        absent_child = outside[items.loc[outside, "rowi"].isna()]
        items.loc[absent_child, "status"] = "inherited-absence"
        items.loc[absent_child, "absence_evidence"] = "complete immediate-parent manifest excludes UID"
    items.attrs["manifest_evidence"] = evidence
    return items


def resolved_opportunities(items):
    selected = items[items.opportunity & ~items.status.isin(UNRESOLVED + ["inherited-absence"])].copy()
    return selected.assign(flagged=selected.error_type.ne("ok"),
                           removed=selected.status.isin(["removed", "absent-ok"]))


def lineage_parts(items, pooled=False):
    tests, credits = [], []
    grouping = ((copy, "__pooled__", g) for copy, g in items.groupby("copy")) if pooled else (
        (copy, config, g) for (copy, config), g in items.groupby(["copy", "config"]))
    for copy, config, group in grouping:
        key = dict(family="mmlu", copy=copy, config=config)
        resolved = resolved_opportunities(group)
        if pooled:
            by_uid = resolved.groupby("uid").agg(flagged=("flagged", "first"), removed=("removed", "mean"))
            cells, excess = lineage._cells_and_excess(by_uid.flagged, by_uid.removed.gt(.5))
        else:
            cells, excess = lineage._cells_and_excess(resolved.flagged, resolved.removed)
        if cells:
            tests.append(dict(key, **cells))
        # Redux descendants' measurement scope is their 5,700-item source, not
        # the expanded 5,703-item sensitivity inventory.
        scope = group[group.parent_presence.ne("absent")] if group.parent.iloc[0] == REDUX else group
        counts = lineage._credit(scope, excess)
        nconfigs = group.config.nunique() if pooled else 1
        credits.append(dict(key, **{k: v / nconfigs for k, v in counts.items()}))
    return pd.DataFrame(tests, columns=lineage.TEST_COLUMNS), pd.DataFrame(credits)


def inherited_drops(copies, items):
    """Validate whole upstream drop sets before removing a child test.

    This archive has only complete inherited filters. A mixed or ambiguous
    filter needs a new contingency table, never a copy-wide subtraction.
    """
    drops = items[items.fix_type.eq("drop")]
    sources = drops[drops.status.eq("removed")].groupby(["family", "copy"]).uid.agg(set)
    edges = {}
    for row in copies.itertuples():
        parent = (row.family, row.parent)
        if parent not in sources.index:
            continue
        upstream = copies[copies.family.eq(row.family) & copies["copy"].eq(row.parent)]
        if len(upstream) != 1 or upstream.iloc[0].n_linked != upstream.iloc[0].n_rows:
            raise ValueError("Ambiguous or incomplete upstream manifest")
        ids = sources[parent]
        for name, config in [(row.parent, upstream.iloc[0].config), (row.copy, row.config)]:
            g = drops[drops.family.eq(row.family) & drops["copy"].eq(name) & drops.config.eq(config)]
            if (len(g) != len(ids) or set(g.uid) != ids or not g.status.eq("removed").all()
                    or len(ids) != row.drop_n or len(ids) != upstream.iloc[0].drop_n):
                raise ValueError("Partial or inconsistent inherited drop set")
        edges[(row.family, row.copy, row.config)] = len(ids)
    return pd.Series(edges, index=pd.MultiIndex.from_tuples(list(edges), names=KEY), dtype=float)


def xfam_parts(root):
    tests, credits = xfam.prepare(root)
    copies = pd.read_csv(root / "results/xfam_copies.csv", dtype={"config": str})
    items = pd.read_parquet(root / "results/xfam_items.parquet")
    # Completeness is required before interpreting non-links as absent. Exact
    # question joins with unresolved child rows cannot prove removal.
    uncertain = copies[~copies.edge.str.startswith("harness task") &
                       ~copies.link_method.str.contains("documented|row-position", na=False) &
                       (copies.n_linked < copies.n_rows)]
    # TruthfulQA's in-place correction is defined by a pinned before/after
    # question manifest. One newly added question is intentionally not linkable
    # to v1; that is not uncertainty about the 28 specified old questions.
    norm = lambda q: re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(q))).strip().lower()
    new = pd.read_csv(root / "data/raw/xfam_gh/truthfulqa_2025.csv")
    old = pd.read_csv(root / "data/raw/xfam_gh/truthfulqa_v1.csv")
    old_ids = {f"truthfulqa/{i}": norm(q) for i, q in enumerate(old.Question)}
    new_questions = list(map(norm, new.Question))
    drops = items[items["copy"].eq("sylinrl/TruthfulQA (GitHub, 2025)") & items.fix_type.eq("drop")]
    if len(drops) != 28 or any(old_ids[u] in set(new_questions) for u in drops.uid):
        raise ValueError("TruthfulQA's 28 explicitly published drops do not match the before/after snapshots")
    verified = {"sylinrl/TruthfulQA (GitHub, 2025)"}
    for path in sorted((root / "data/raw/xfam/rahmanidashti__truthful-qa").glob("*/*.parquet")):
        child = pd.read_parquet(path)
        if list(map(norm, child.question)) != new_questions:
            raise ValueError("TruthfulQA re-upload differs from the complete ordered corrected question manifest")
        # Dropped-question inclusion is established by the complete question
        # manifest. Existing per-item answer comparisons remain the direct-key
        # evidence; matching questions alone never establishes answer equality.
        verified.add("rahmanidashti/truthful-qa")
    uncertain = uncertain[~uncertain["copy"].isin(verified)]
    unknown_keys = set(map(tuple, uncertain[KEY].to_numpy()))
    uncertain_mask = pd.Series([tuple(k) in unknown_keys for k in tests[KEY].to_numpy()], index=tests.index)
    tests.loc[uncertain_mask, ["a", "c"]] = 0
    # The old possible credit is inapplicable when missing outcomes are unknown.
    cm = pd.Series([tuple(k) in unknown_keys for k in credits[KEY].to_numpy()], index=credits.index)
    credits.loc[cm, ["possible", "possible_rel"]] = 0
    inherited = inherited_drops(copies, items)
    tests = tests[~pd.MultiIndex.from_frame(tests[KEY]).isin(inherited.index)].copy()
    extra = inherited.reindex(pd.MultiIndex.from_frame(credits[KEY]), fill_value=0).to_numpy()
    if (extra > 0).sum() != len(inherited):
        raise ValueError("Unmatched inherited drop configuration")
    for col in ["direct", "direct_rel"]:
        credits[col] += extra
    credits.loc[extra > 0, ["possible", "possible_rel"]] = 0
    credits.loc[extra > 0, ["test_copy", "test_config"]] = None
    return tests, credits, uncertain, copies, items, inherited.groupby(level=["family", "copy"]).mean()


def supplement_parts(root):
    """Archived English exact-text joins are incomplete, including 29 ok
    non-links in full mirrors. Preserve denominators and direct states, but
    never treat the unresolved flag/control complements as absent.
    """
    tests, credits = supplement.prepare(root)
    copies = pd.read_csv(root / "results/mmlu_supplement_copies.csv", dtype={"cfg": str})
    bad = copies[copies.linkable.eq(True) & copies.method.str.contains("exact text", na=False)]
    keys = set(zip(bad["copy"], bad.cfg))
    mask = pd.Series([(c, k) in keys for c, k in zip(tests["copy"], tests.config)], index=tests.index)
    uncertain = tests.loc[mask, KEY + ["a", "c"]].rename(columns={"a": "missing_link_flags", "c": "missing_link_ok"})
    raw = pd.read_parquet(root / "results/mmlu_supplement_items.parquet")
    missing = raw[raw.fix_action.eq("relabel") & raw.status.eq("removed")].groupby(["copy", "config"]).size()
    uncertain["missing_link_relabels"] = missing.reindex(
        pd.MultiIndex.from_frame(uncertain[["copy", "config"]]), fill_value=0).to_numpy()
    tests.loc[mask, ["a", "c"]] = 0
    cm = pd.Series([(c, k) in keys for c, k in zip(credits["copy"], credits.config)], index=credits.index)
    credits.loc[cm, ["possible", "possible_rel"]] = 0
    return tests, credits, uncertain


def apply_scores(tests, credits):
    gate = tests.set_index(KEY)["pass"]
    credits = credits.copy()
    tc = credits.get("test_copy", credits["copy"]).fillna(credits["copy"])
    tf = credits.get("test_config", credits.config).fillna(credits.config)
    passed = gate.reindex(pd.MultiIndex.from_arrays([credits.family, tc, tf])).eq(True).to_numpy(bool)
    credits["carried"] = credits.direct + credits.possible * passed
    credits["carried_rel"] = credits.direct_rel + credits.possible_rel * passed
    return credits.groupby(["family", "copy"])[["n_fix", "n_fix_rel", "carried", "carried_rel"]].mean()


def primary_gate(line_tests, supp_tests, other_tests, removal):
    """Recompute the original heterogeneous policy on repaired opportunities."""
    all_tests = pd.concat([line_tests.assign(source="lineage"), supp_tests.assign(source="supplement"),
                           other_tests.assign(source="xfam")], ignore_index=True)
    all_tests["pass"] = False
    rm = removal.set_index("copy")
    line_mask = all_tests.source.eq("lineage")
    passing = rm.index[(rm.OR > 1) & (rm.p_holm_joint < .05)]
    all_tests.loc[line_mask, "pass"] = all_tests.loc[line_mask, "copy"].isin(passing)
    sm = all_tests.source.eq("supplement")
    all_tests.loc[sm, "pass"] = compare.common_gate([all_tests.loc[sm, KEY + compare.CELLS]])["pass"].to_numpy()
    for family in all_tests.loc[all_tests.source.eq("xfam"), "family"].unique():
        fm = all_tests.source.eq("xfam") & all_tests.family.eq(family)
        all_tests.loc[fm, "pass"] = compare.common_gate([all_tests.loc[fm, KEY + compare.CELLS]])["pass"].to_numpy()
    return all_tests


def opportunities(items):
    rows = []
    for (copy, config), g in items.groupby(["copy", "config"]):
        f = g.error_type.ne("ok")
        rel = g.fix_action.eq("relabel")
        rows.append(dict(family="mmlu", copy=copy, config=config, parent=g.parent.iloc[0],
            inventory_items=len(g), inventory_flags=int(f.sum()),
            opportunity_items=int(g.opportunity.sum()), opportunity_n_fix=int((f & g.opportunity).sum()),
            opportunity_n_fix_rel=int((rel & g.opportunity).sum()),
            inherited_absent_flags=int((f & g.status.eq("inherited-absence")).sum()),
            inherited_absent_ok=int((~f & g.status.eq("inherited-absence")).sum()),
            missing_parent_flags=int((f & g.parent_presence.eq("unknown")).sum()),
            missing_link_flags=int((f & g.status.isin(UNRESOLVED)).sum()),
            missing_link_relabels=int((rel & g.status.isin(UNRESOLVED)).sum()),
            missing_link_ok=int((~f & g.status.isin(UNRESOLVED)).sum()),
            supported_removed_flags=int((f & g.status.eq("removed")).sum()),
            supported_removed_ok=int((~f & g.status.eq("absent-ok")).sum()),
            retained_ok=int((~f & g.rowi.notna()).sum()),
            recovered_links=int((g.archive_status.isin(["removed", "absent-ok"]) & g.rowi.notna()).sum())))
    return pd.DataFrame(rows)


def recompute(root, items=None):
    root = Path(root)
    items = correct_lineage(root) if items is None else items
    print("Corrected lineage joins and parent opportunities", flush=True)
    removal = removal_compute(resolved_opportunities(items), root)
    lt, lc = lineage_parts(items)
    pooled_tests, pooled_credit = lineage_parts(items, pooled=True)
    st, sc, uncertain_supp = supplement_parts(root)
    xt, xc, uncertain, xcopies, xitems, inherited = xfam_parts(root)
    combined = [lt.assign(source="lineage"), st.assign(source="supplement"), xt.assign(source="xfam")]
    common = compare.common_gate(combined)
    primary = primary_gate(pooled_tests, st, xt, removal)
    gate_only = compare.common_gate([pooled_tests.assign(source="lineage"), combined[1], combined[2]])
    # Keep separate corrected end-state scores under both policies.
    def frame(parts):
        all_credits = []
        for c in parts:
            c = c.copy()
            if "test_copy" not in c:
                c["test_copy"], c["test_config"] = c["copy"], c.config
            all_credits.append(c)
        return pd.concat(all_credits, ignore_index=True)
    perconfig_frame = frame([lc, sc, xc])
    pooled_frame = frame([pooled_credit, sc, xc])
    op = opportunities(items)
    historical = pd.read_csv(root / "results/xfam_table_copies.csv").set_index(["family", "copy"])
    xunknown = []
    for row in uncertain.itertuples():
        g = xitems[xitems.family.eq(row.family) & xitems["copy"].eq(row.copy) & xitems.config.astype(str).eq(str(row.config))]
        xunknown.append(dict(family=row.family, copy=row.copy, config=str(row.config),
                             missing_link_flags=int(g.status.eq("removed").sum()),
                             missing_link_ok=max(0, int((xfam.FAMILY_SCOPE[row.family] if pd.isna(row.n_scope) else row.n_scope) - row.n_linked - g.status.eq("removed").sum()))))
    xu = pd.DataFrame(xunknown)
    tables = {}
    for policy, tests in [("primary", primary), ("common", common), ("gate_only", gate_only)]:
        scores = apply_scores(tests, perconfig_frame if policy == "common" else pooled_frame)
        table = historical.copy()
        table["parent"] = ""
        for copy, parent in items.groupby("copy").parent.first().items():
            table.loc[("mmlu", copy), "parent"] = parent
        for (family, copy), parent in xcopies.groupby(["family", "copy"]).parent.first().items():
            if (family, copy) in table.index:
                table.loc[(family, copy), "parent"] = parent
        table.loc[table.supplement.eq(True), "parent"] = "cais/mmlu"
        for col in ["n_fix", "n_fix_rel", "carried", "carried_rel", "carry_rate", "carry_rate_all"]:
            table["historical_" + col] = table[col]
        for col in ["n_fix", "n_fix_rel", "carried", "carried_rel"]:
            table.loc[scores.index, col] = scores[col]
        # Source correction and native harnesses use the same 5,700-row scope.
        for task in [REDUX, "lighteval mmlu_redux_2 (task)", "EvalScope mmlu_redux (task)"]:
            table.loc[("mmlu", task), "n_fix"] = 370
        for task, copy in compare.INHERITED.items():
            table.loc[("mmlu", task), ["n_fix", "n_fix_rel", "carried", "carried_rel"]] = table.loc[("mmlu", copy), ["n_fix", "n_fix_rel", "carried", "carried_rel"]].to_numpy()
        table.loc[("mmlu", REDUX), "carried"] = 370
        table["carry_rate"] = table.carried_rel / table.n_fix_rel.replace(0, np.nan)
        table["carry_rate_all"] = table.carried / table.n_fix.replace(0, np.nan)
        table["carries"], table["carries_all"] = table.carry_rate.gt(.5), table.carry_rate_all.gt(.5)
        table["attributable"] = table.carries & table["attributable"]  # coverage cannot establish intent
        opcols = op.groupby(["family", "copy"]).mean(numeric_only=True)
        table = table.join(opcols.drop(columns=["inventory_flags"], errors="ignore"))
        supp_unknown = uncertain_supp.groupby(["family", "copy"])[["missing_link_flags", "missing_link_ok", "missing_link_relabels"]].mean()
        for col in supp_unknown:
            table.loc[supp_unknown.index, col] = supp_unknown[col]
        if len(xu):
            xagg = xu.groupby(["family", "copy"])[["missing_link_flags", "missing_link_ok"]].mean()
            for col in ["missing_link_flags", "missing_link_ok"]:
                table.loc[xagg.index, col] = xagg[col]
        # Root-parent supplement and cross-family rows retain their complete
        # declared scope. Unresolved outcomes stay in this denominator.
        for denom, source_col in [("opportunity_n_fix", "n_fix"), ("opportunity_n_fix_rel", "n_fix_rel")]:
            table[denom] = table[denom].fillna(table[source_col])
        # Subtract only verified inherited exclusions, once per edge.
        for suffix in ("", "_rel"):
            table["opportunity_carried" + suffix] = table["carried" + suffix]
        for k, count in inherited.items():
            parent = table.loc[(k[0], table.at[k, "parent"])]
            table.loc[k, ["opportunity_items", "inherited_absent_flags", "supported_removed_flags"]] = [
                parent.n_items, count, 0]
            for suffix in ("", "_rel"):
                table.at[k, "opportunity_n_fix" + suffix] = table.at[k, "n_fix" + suffix] - count
                table.at[k, "opportunity_carried" + suffix] -= count

        # Start each task at its actual input. The 3 Platinum-only records
        # are outside the Redux task inventory, even for direct loaders.
        inputs = {**compare.INHERITED, "lighteval mmlu_redux_2 (task)": REDUX,
                  "EvalScope mmlu_redux (task)": REDUX}
        source = table.loc[("mmlu", REDUX)]
        for task, copy in inputs.items():
            k = ("mmlu", task)
            parent = table.loc[("mmlu", copy)]
            absent = source.n_items - parent.n_items
            if parent.n_items != table.at[k, "n_items"] or (copy != REDUX and
                    (parent.supported_removed_flags != absent or parent.retained_ok != source.n_items - source.n_fix)):
                raise ValueError("Unverified Redux task input")
            table.at[k, "parent"] = copy
            table.loc[k, ["inventory_items", "opportunity_items", "inherited_absent_flags", "retained_ok"]] = [
                source.n_items, parent.n_items, absent, source.n_items - source.n_fix]
            table.loc[k, ["inherited_absent_ok", "missing_parent_flags", "missing_link_flags",
                          "missing_link_relabels", "missing_link_ok", "supported_removed_flags",
                          "supported_removed_ok", "recovered_links"]] = 0
            for suffix in ("", "_rel"):
                excluded = 0 if copy == REDUX else parent["carried" + suffix]
                table.at[k, "opportunity_n_fix" + suffix] = source["n_fix" + suffix] - excluded
                table.at[k, "opportunity_carried" + suffix] = table.at[k, "carried" + suffix] - excluded
        for suffix in ("", "_rel"):
            denom = table["opportunity_n_fix" + suffix]
            hits = table["opportunity_carried" + suffix]
            if (hits.lt(0) | hits.gt(denom + 1e-9)).any():
                raise ValueError("Impossible immediate-parent coverage")
            table["opportunity_rate" + suffix] = hits / denom.replace(0, np.nan)
        table["opportunity_carries"] = table.opportunity_rate_rel.gt(.5).where(
            table.opportunity_rate_rel.notna(), pd.NA).astype("boolean")
        table["coverage_is_adoption"] = False
        table["unresolved_flags"] = table.missing_link_flags.fillna(0)
        table["unknown_parent_flags"] = table.missing_parent_flags.fillna(0)
        table["rate_interpretation"] = np.where(table.unresolved_flags.gt(0), "lower bound; unresolved links retained in denominator", "descriptive coverage; intent unverified")
        table["opportunity_interpretation"] = np.where(table.unknown_parent_flags.gt(0),
            "conditional on verified parent presence; unknown parent links reported separately",
            "eligible child-edge coverage; inherited absence excluded; intent unverified")
        table.loc[table.opportunity_n_fix.eq(0), "opportunity_interpretation"] = "no parent item opportunity; rate undefined"
        table["live_fix"] = table.n_fix - table.carried
        tables[policy] = table.reset_index()
    return dict(items=items, opportunity=op, removal_tests=removal, common_tests=common,
                primary_tests=primary, census_copies=tables["primary"], common_copies=tables["common"],
                gate_only_tests=gate_only, gate_only_copies=tables["gate_only"],
                uncertain_xfam=uncertain, uncertain_supplement=uncertain_supp)


def cohort_counts(copies, rate="carry_rate"):
    ordinary = ~copies.edge.isin(["original", "correction", "correction (annotation layer)", "built on correction"]) & ~copies.edge.str.startswith("harness task") & copies.rule_ok & copies.applicable
    masks = {"ordinary": ordinary, "post": ordinary & copies.post_release,
             "built": copies.rule_ok & copies.edge.eq("built on correction")}
    masks["post_plus_built"] = masks["post"] | masks["built"]
    return {name: dict(rows=int(m.sum()), measured=int(copies.loc[m, rate].notna().sum()),
                       carrying=int(copies.loc[m, rate].gt(.5).sum())) for name, m in masks.items()}


def anonymize(frame, mapping):
    frame = frame.copy()
    for col in ("copy", "repo", "parent", "test_copy"):
        if col in frame:
            frame[col] = frame[col].map(lambda v: mapping.get(str(v), v))
    return frame


def export_public(root, output, release_dir=None, private_output=None, corrected_items=None):
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    data = recompute(root, corrected_items)
    exporter = load_module("census_release_masking", REPO / "release/export_study_ledgers.py")
    mapping = exporter.build_name_map(root)
    summary = {"schema_version": 1, "definition": "descriptive end-state coverage; separate immediate-parent item opportunity (neither establishes new maintainer action)",
               "historical_preserved": True, "policies": {}}
    for name in ["census_copies", "common_copies", "gate_only_copies", "opportunity", "removal_tests", "common_tests", "gate_only_tests", "primary_tests", "uncertain_xfam", "uncertain_supplement"]:
        anonymize(data[name], mapping).to_csv(output / (name + ".csv"), index=False, lineterminator="\n")
    for policy, name in [("primary", "census_copies"), ("common", "common_copies"), ("gate_only", "gate_only_copies")]:
        c = data[name]
        summary["policies"][policy] = {"end_state": cohort_counts(c), "child_action": cohort_counts(c, "opportunity_rate_rel")}
    archived = pd.read_csv(root / "results/xfam_table_copies.csv").set_index(["family", "copy"])
    for policy in ["common", "gate_only"]:
        tests = data[policy + "_tests"]
        summary[policy] = {"tests": int(tests.testable.sum()), "passing": int(tests["pass"].sum()),
                           "not_testable": int((~tests.testable).sum()),
                           "per_source": tests.groupby("source").testable.sum().astype(int).to_dict(),
                           "inclusion_rule_only": compare.inclusion_sensitivity(tests, archived)}
    summary["lineage_joint_family_tests"] = int(data["removal_tests"].n_tests_joint_family.iloc[0])
    summary["lineage_status_counts"] = data["items"].status.value_counts().astype(int).to_dict()
    summary["recovered_links"] = int(data["opportunity"].recovered_links.sum())
    summary["source_sha256"] = {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [root / "results/propagation_items.parquet", root / "results/xfam_copies.csv", root / "results/xfam_items.parquet",
                  root / "results/mmlu_supplement_items.parquet", root / "data/errata/redux2_all.parquet", root / "results/xfam_table_copies.csv"]}
    summary["limits"] = ["Incomplete UID/content manifests produce unresolved links, not removals.",
        "Supplement exact-text non-links are unresolved; they receive no removal credit and remain in the coverage denominator.",
        "Coverage and excess removal do not establish maintainer intent or actual evaluation use."]
    registry = json.loads((root / "data/copies/registry.json").read_text())
    for copy in data["items"]["copy"].unique():
        summary["source_sha256"]["normalized:" + mapping.get(copy, copy)] = hashlib.sha256((root / registry[copy]["file"]).read_bytes()).hexdigest()
    for name in ["data/items/canonical.parquet", "data/copies/registry.json", "data/olb/manifest.json",
                 "data/raw/xfam_gh/truthfulqa_v1.csv", "data/raw/xfam_gh/truthfulqa_2025.csv"]:
        summary["source_sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
    evidence = data["items"].attrs.get("manifest_evidence", [])
    if evidence:
        anonymize(pd.DataFrame(evidence), mapping).to_csv(output / "manifest_evidence.csv", index=False, lineterminator="\n")
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if release_dir:
        release_dir = Path(release_dir)
        # Preserve opportunity group labels from the existing public ledger.
        c = anonymize(data["census_copies"], mapping)
        old = pd.read_csv(release_dir / "census_copies.csv")
        groups = old.set_index(["family", "copy"]).post_opportunity_group
        c["post_opportunity_group"] = groups.reindex(pd.MultiIndex.from_frame(c[["family", "copy"]])).to_numpy()
        c.to_csv(release_dir / "census_copies.csv", index=False, lineterminator="\n")
        anonymize(data["opportunity"], mapping).to_csv(release_dir / "census_opportunity.csv", index=False, lineterminator="\n")
    if private_output:
        private_output = Path(private_output)
        if private_output.resolve().is_relative_to(REPO.resolve()) or private_output.resolve().is_relative_to(root.resolve()):
            raise ValueError("Private corrected item ledger must be outside repository and archive")
        private_output.mkdir(parents=True, exist_ok=True)
        data["items"].to_parquet(private_output / "corrected_lineage_items.parquet", index=False)
        data["removal_tests"].to_csv(private_output / "removal_tests.csv", index=False)
        data["census_copies"].to_csv(private_output / "census_copies.csv", index=False)
    print(json.dumps(summary["policies"], indent=2))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifact", required=True, type=Path)
    ap.add_argument("--output", type=Path, default=Path(__file__).with_name("results-parent-aware"))
    ap.add_argument("--release-dir", type=Path)
    ap.add_argument("--private-output", type=Path, help="PRIVATE artifacts location outside the repository")
    ap.add_argument("--corrected-items", type=Path, help="Previously verified private corrected item ledger, for rendering only")
    args = ap.parse_args()
    items = pd.read_parquet(args.corrected_items) if args.corrected_items else None
    export_public(args.artifact, args.output, args.release_dir, args.private_output, items)
