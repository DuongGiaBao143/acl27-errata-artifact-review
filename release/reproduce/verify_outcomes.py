"""Check the descriptive census and the English Lite conditional sampling model."""
import hashlib
from math import comb, prod

import pandas as pd
from scipy.stats import fisher_exact

INDEX = ["family", "copy"]
STATES = ["match", "preserved", "changed", "documented", "inherited",
          "unexplained", "unlinked", "undetermined"]


def require(ok, msg):
    if not ok:
        raise ValueError("Post-release audit: " + msg)


def unique_index(frame, keys):
    table = frame.set_index(keys)
    require(table.index.is_unique, f"duplicate records for {keys}")
    return table


def counts(table):
    require(all(pd.api.types.is_integer_dtype(dtype) for dtype in table.dtypes)
            and table.ge(0).all().all(), "expected nonnegative integer counts")


def conditional(cells):
    counts(cells[["pool", "targets", "draws", "hits"]])
    require(not cells.duplicated(["subject", "cultural_sensitivity_label"]).any(),
            "duplicate sampling cell")
    expected, probabilities = 0.0, []
    for row in cells.itertuples():
        n, k, d, h = row.pool, row.targets, row.draws, row.hits
        require(n > 0 and max(k, d) <= n and max(0, k+d-n) <= h <= min(k, d),
                "impossible sampling cell")
        expected += d * k / n
        probabilities.append(comb(n-k, d) / comb(n, d))
    return expected, prod(probabilities)


def summary(g):
    # Entry counts, not sums of language-specific occurrences.
    return [len(g), int(g.match.gt(0).sum()), int(g.preserved.eq(g.pairs).sum()),
            int(g.changed.gt(0).sum()), int(g.documented.gt(0).sum()), int(g.inherited.gt(0).sum()),
            int(g.unexplained.gt(0).sum()), int((g.unlinked + g.undetermined).gt(0).sum())]


def dated_gsm8k(study, entries):
    """Split the dated evaluation copies by action before counting repeated translations."""
    path = study / "dated_gsm8k.csv"
    digest = hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
    require(digest == "5294cb621de253508ed1da791b98a3e5a80ec99d7ed7aa521f4d0ffb8aa939f7", "GSM8K action ledger")
    actions = unique_index(pd.read_csv(path), "copy")
    groups = entries.droplevel("family")
    require(set(actions.index) == set(groups.index), "GSM8K dated copies")
    counts(actions)
    actions = actions.loc[groups.index]
    keys = actions.relabel_preserved + actions.relabel_removed
    drops = actions.drop_preserved + actions.drop_removed
    require((keys == 10 * groups.configs).all() and (drops == 110 * groups.configs).all() and
            (actions.relabel_preserved + actions.drop_preserved == groups.preserved).all() and
            (actions.relabel_removed + actions.drop_removed == groups.unexplained).all(),
            "GSM8K record partition by action")
    # Only count distinct copy-key pairs if retained across all configurations or absent throughout.
    kept = actions.relabel_preserved
    require((kept.eq(keys) | kept.eq(0)).all(), "Mixed retention within a GSM8K copy")
    return dict(copies=len(groups), configurations=int(groups.configs.sum()),
                copies_with_keys=int(kept.gt(0).sum()), distinct_keys=10,
                copy_key_pairs=int(10 * kept.gt(0).sum()), key_slots=int(keys.sum()),
                retained_key_slots=int(kept.sum()), drop_slots=int(drops.sum()),
                retained_drop_slots=int(actions.drop_preserved.sum()))


def sensitivity(study, other, dated, src):
    """Restrict whole entries first. Only the final item check drops individual links."""
    path = study / "post_linkage.csv"
    digest = hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
    require(digest == "abce4c152da0fc7086e03dc8f6765c347455ef1c3f6ef677668e9a90336a25a2",
            "linkage ledger")
    ledger = pd.read_csv(path).set_index(INDEX)
    require(ledger.index.is_unique and set(ledger.index) == set(other.index), "linkage population")
    ledger = ledger.loc[other.index]
    methods = ledger.method
    require(methods.value_counts().to_dict() == dict(
        text=24, id=14, position=4, transitive=2, embedding=2, entry_point=1), "linkage methods")
    direct = methods.eq("id")
    without_embed = methods.ne("embedding")
    without_position = without_embed & methods.ne("position")
    slices = {
        "all_other": other,
        "no_embedding": other[without_embed],
        "also_no_position": other[without_position],
        "also_no_transitive": other[without_position & methods.ne("transitive")],
        "id_based": other[direct],
        "id_only_entries": other[direct & ledger.id_content_relinks.eq(0)],
        "dated_fixes": dated,
    }
    # This row-level comparison is confined to the same 100 proposals in MMLU.
    # No replacements match anywhere in these ID-based entries, including relinks.
    sel = direct & (other.index.get_level_values("family") == "mmlu")
    subset = other[sel]
    repaired = ledger.loc[sel, "id_content_relinks"]
    require((repaired <= subset.preserved).all() and
            subset[["match", "changed"]].to_numpy().sum() == 0, "MMLU ID-only states")
    hits = src.loc[other.index, "hits"]
    return dict(entries={name: summary(frame) for name, frame in slices.items()},
                mmlu_direct_ids=dict(entries=len(subset), entries_with_rows=int(
                    (subset.preserved > repaired).sum()), relinks_removed=int(repaired.sum()),
                    retained_original=int((subset.preserved - repaired).sum()),
                    matching=int(subset.match.sum())),
                source_screen=dict(entries_with_hits=int(hits.gt(0).sum()), hits=int(hits.sum()),
                                   entries_without_hits=int(hits.eq(0).sum())))


def verify_outcomes(study, post):
    ref = unique_index(post, INDEX)
    g, src = (unique_index(pd.read_csv(study / name), INDEX)
              for name in ("post_outcomes.csv", "post_sources.csv"))
    require(set(g.index) == set(src.index) == set(ref.index), "entry population")
    ref, src = ref.loc[g.index], src.loc[g.index]
    counts(g[STATES + ["pairs", "matched_ids", "configs", "mmlu_parent_matches",
                       "mmlu_embedding_matches"]])
    counts(src[["card", "scripts", "commits", "hits"]])
    require((g[STATES].sum(axis=1) == g.pairs).all() and g.configs.gt(0).all(),
            "record partition")
    require((g.pairs - g.undetermined == g.configs * ref.n_fix_rel).all(), "scope")
    require((g.matched_ids <= g.match).all() and (g.match <= g.matched_ids*g.configs).all(),
            "matched ID count")
    require(g.group.isin(["Other", "Built"]).all() and
            (g.group.eq("Built") == ref.edge.eq("built on correction")).all(), "group")
    private = g.index.get_level_values("copy").str.startswith("personal copy ")
    require(src.loc[private, "revision"].eq("withheld").all() and
            src.loc[private, "card_sha256"].isna().all(), "personal source identifiers")
    require(src.loc[~private, "revision"].str.fullmatch("[a-f0-9]{40}").all() and
            src.card.isin([0, 1]).all() and src.commits.gt(0).all(), "revision coverage")
    other = g[g.group.eq("Other")]
    source = src.loc[other.index, ["card", "scripts", "commits"]].sum().to_dict()
    require(source == dict(card=45, scripts=7, commits=1627), "source coverage")
    groups = {"Built": g[g.group.eq("Built")], "Other": other,
              "successors": other[ref.loc[other.index, "kind"].ne("error fix")]}
    groups.update({k: other.loc[[k]] for k in ("mmlu", "gsm8k", "truthfulqa")})
    table = {name: summary(frame) for name, frame in groups.items()}
    require(table == {"Built": [5, 1, 3, 0, 1, 1, 1, 0], "Other": [47, 2, 31, 1, 0, 1, 10, 9],
                      "mmlu": [27, 2, 17, 1, 0, 1, 5, 8], "gsm8k": [11, 0, 9, 0, 0, 0, 2, 0],
                      "truthfulqa": [1, 0, 0, 0, 0, 0, 0, 1], "successors": [8, 0, 5, 0, 0, 0, 3, 0]},
            "entry counts")
    # Restrict the date comparison to copies with downloadable updates.
    timing = unique_index(pd.read_csv(study / "timing.csv"), INDEX)
    files = ref.loc[other.index]
    opportunity = files.post_opportunity_group
    downloadable = opportunity.eq("downloadable_release")
    split = {
        "annotations": opportunity.eq("annotation_only"),
        "training_format": opportunity.eq("training_format"),
        "downloadable_fixes": downloadable & files.kind.eq("error fix"),
        "successors": downloadable & files.kind.ne("error fix"),
    }
    require(sum(mask.astype(int) for mask in split.values()).eq(1).all(),
            "update groups must partition Other")
    by_update = {key: summary(other[mask]) for key, mask in split.items()}
    require(by_update == {
        "annotations": [27, 2, 17, 1, 0, 1, 5, 8],
        "training_format": [6, 0, 6, 0, 0, 0, 0, 0],
        "downloadable_fixes": [6, 0, 3, 0, 0, 0, 2, 1],
        "successors": [8, 0, 5, 0, 0, 0, 3, 0],
    }, "update group counts")
    table.update(by_update)
    require(set(timing.index) == set(files[files.post_opportunity_group.eq("downloadable_release")].index),
            "file timing population")
    later = other.loc[timing.index[timing.timing.eq("after")]]
    fixes = ref.loc[later.index, "kind"].eq("error fix")
    dated = {"gsm8k": summary(later[fixes]), "successors": summary(later[~fixes])}
    require(set(later[fixes].index.get_level_values("family")) == {"gsm8k"} and
            dated == {"gsm8k": [5, 0, 3, 0, 0, 0, 2, 0], "successors": [7, 0, 4, 0, 0, 0, 3, 0]},
            "dated copy outcomes")
    require(other.loc[("mmlu", "OVHaiLLM/MMLU_ru"), "changed"] == 1, "other key")
    matches = other[other.match.gt(0)].droplevel("family")
    require(matches[["matched_ids", "match", "mmlu_parent_matches",
                     "mmlu_embedding_matches"]].T.to_dict("list") == {
        "li-lab/MMLU-ProX": [3, 87, 3, 0], "MBZUAI/human_translated_arabic_mmlu": [1, 1, 0, 1]},
        "direct matches")
    require(g.loc[("mmlu", "fxmarty/mmlu-redux-2.0-ok"), "documented"] == 100 and
            g.loc[("gsm8k", "ellamind/gsm8k-platinum-multilingual"), "inherited"] == 990 and
            g.loc[("mmlu", "li-lab/MMLU-ProX-Lite"), "inherited"] == 29, "exclusion evidence")
    lite = ("mmlu", "CohereForAI/Global-MMLU-Lite")
    require(g.loc[lite, "unexplained"] == 2300 and g.loc[lite, "configs"] == 23,
            "Lite coverage")
    cells = pd.read_csv(study / "lite_cells.csv")
    expected, p_zero = conditional(cells)
    require(cells[["pool", "targets", "draws", "hits"]].sum().tolist() == [2850, 34, 400, 0]
            and cells.loc[cells.draws.eq(0), "targets"].sum() == 7
            and round(expected, 5) == 2.64532 and round(p_zero, 8) == 0.03966235, "Lite strata")
    # The archived control retention is averaged over configurations. Use the
    # majority-UID counts from the original, integer-valued contingency table.
    retention = unique_index(pd.read_csv(study / "lite_retention.csv"), "fix_action")
    counts(retention)
    require(retention.T.to_dict("list") ==
            {"none": [5330, 5132], "drop": [273, 272], "relabel": [100, 100]}, "Lite IDs")
    direct = retention.loc[["relabel", "none"]].copy()
    direct["kept"] = direct.total - direct.absent
    p_key = float(fisher_exact(direct[["absent", "kept"]], alternative="two-sided")[1])
    require(round(p_key, 4) == 0.0523, "key-only Fisher test")
    return {"columns": ["entries", "match", "all_original", "other_edit", "filter", "inherited",
                        "other_absence", "unknown"], "entries": table, "other_sources": source,
            "files_after_release": dated, "dated_gsm8k": dated_gsm8k(study, later[fixes]),
            "sensitivity": sensitivity(study, other, later[fixes], src),
            "lite_expected": expected, "lite_zero_probability": p_zero, "lite_key_p_raw": p_key}


def redux_states(study):
    """Count the same 100 items in four stored copies and three native grading traces."""
    copies = pd.read_csv(study / "post_outcomes.csv")
    built = copies[copies.family.eq("mmlu") & copies.group.eq("Built")]
    stored = {}
    for row in built.itertuples():
        states = [row.preserved, row.match, row.documented]
        require(sum(states) == row.pairs == 100, "unclassified Redux copy item")
        stored[row.copy] = states
    require(len(stored) == 4 and stored["fxmarty/mmlu-redux-2.0-ok"] == [0, 0, 100]
            and list(stored.values()).count([100, 0, 0]) == 3, "Redux copy states")

    links = pd.read_csv(study / "redux_alignment.csv", dtype={"evalscope_mask": str})
    keys = unique_index(links[links.policy_group.eq("single_replacement")], "uid")
    original = keys.published_index.map(lambda i: "0" * i + "1" + "0" * (3-i))
    new = keys.evalscope_mask
    require(len(keys) == 100 and new.ne(original).all() and
            new.isin(["1000", "0100", "0010", "0001"]).all(), "replacement mask")
    traces = pd.read_csv(study / "native_acceptance_masks.csv", dtype={"actual_mask": str})
    graded = {}
    for harness, rows in traces.groupby("harness"):
        trace = unique_index(rows, "uid").reindex(keys.index)
        kept = trace.included.eq(1)
        omitted = trace.included.eq(0) & trace.actual_mask.isna()
        old = kept & trace.actual_mask.eq(original)
        replaced = kept & trace.actual_mask.eq(new)
        require((old | replaced | omitted).all(), "unclassified native verdict")
        graded[harness] = [int(x.sum()) for x in (old, replaced, omitted)]
    require(graded == {"lighteval": [100, 0, 0], "evalscope": [0, 100, 0], "lm_eval": [0, 0, 100]},
            "native key states")
    return {"columns": ["original", "replacement", "excluded"], "copies": stored, "tasks": graded}
