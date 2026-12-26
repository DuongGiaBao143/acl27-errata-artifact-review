"""Error anatomy, subject blocking and paired contrasts from the private per-request ledgers. CPU only, no encoding.

Writes aggregates only. Per-request rows, row numbers and benchmark text stay in the private inputs.

  python ledger_analysis.py --ledgers <PRIVATE-B04 unpacked>/comparison --snapshot <study archive>/artifact \
                            --vectors <cached Harrier and MEXMA vectors>

1. Error anatomy. Map each linked destination to its subject and split wrong links into cross-subject and
   within-subject. The old key stored in the ledger must equal the key at the mapped row for every link.
2. Subject blocking. Rerun the recorded matcher (match.py at 5a4822a) on cached vectors, once over the whole copy and
   once within subjects, and choose the threshold on German in both cases. The whole-copy replay must reproduce the
   ledger before the blocked result is written. Options keep the original order, because the BGE-M3 option vectors
   needed for alignment are not cached.
3. Paired contrasts. Compare correct edits on identical requests, resampling the 341 MMLU items as clusters.
"""
import argparse
import hashlib
import json
import subprocess
import types
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANELS = {"natural": ["bn", "hi", "HI-IN", "id", "it", "pt", "yo"],
          "subset": ["zh_subset", "ko_subset"],
          "permuted": ["zh_permuted", "ko_permuted"]}
# Order in which the local encoder wrote its files, taken from run.py; checked below by replaying the ledgers.
FILES = ["en", "de", "zh", "ko", "bn", "hi", "HI-IN", "id", "it", "pt", "yo",
         "zh_shuffle", "zh_subset", "zh_permuted", "ko_shuffle", "ko_subset", "ko_permuted"]
GRID = {"harrier": [x / 100 for x in range(45, 101, 5)], "mexma": [x / 100 for x in range(90, 151, 2)]}
OUTCOMES = ["correct", "wrong_question", "wrong_option", "unresolved", "skipped", "absent_ok"]
# Appendix B: both bilingual reviewers supported these three flagged Yoruba drops.
HUMAN_SUPPORTED = ["business_ethics/69", "business_ethics/92", "business_ethics/94"]
DRAWS, SEED = 10_000, 20261214


class Study:
    def __init__(self, ledgers, snapshot):
        self.ledgers, self.snapshot = ledgers, snapshot
        self.pins = json.loads((ledgers / "manifest.json").read_text())["snapshot"]
        self.can = pd.read_parquet(self.file("data/items/canonical.parquet")).reset_index(drop=True)
        self.subject = self.can.subject.to_numpy()
        self.position = {u: i for i, u in enumerate(self.can.uid)}
        lines = self.file("results/errata_records.jsonl").read_text(encoding="utf-8").splitlines()
        self.records = {r["source_id"]: r for r in map(json.loads, lines)}

    def file(self, rel):
        path = self.snapshot / rel
        assert hashlib.sha256(path.read_bytes()).hexdigest() == self.pins[rel], rel
        return path

    def order(self, config):
        """Row order of the controlled copies (seeds 421 and 422 in cases.py)."""
        order = np.random.RandomState(421).permutation(len(self.can))
        return order[np.random.RandomState(422).rand(len(order)) >= .2]

    def copy(self, config):
        """Subject and stored key for each row, plus the documented item id."""
        base, _, condition = config.partition("_")
        if "-" in base:
            raw = pd.read_csv(self.file(f"data/raw/openai__MMMLU/test/mmlu_{base}.csv"), keep_default_na=False)
            subject = raw.Subject.str.replace(r"_test\.csv_.*\.csv$", "", regex=True)
            key, ids = raw.Answer, self.can.uid
        else:
            raw = pd.read_parquet(self.file(f"data/raw/CohereForAI__Global-MMLU/{base}/test-00000-of-00001.parquet"))
            subject, key, ids = raw.subject, raw.answer, raw.sample_id.str.replace("/test/", "/")
        subject, ids = subject.to_numpy(), ids.to_numpy()
        key = np.array(["ABCD".index(x) for x in key])
        if condition:
            order = self.order(config)
            subject, key, ids = subject[order], key[order], ids[order]
            if condition == "permuted":
                rng = np.random.RandomState(423)
                key = np.array([int(np.argsort(rng.permutation(4))[k]) for k in key])
        return subject, key, ids

    def ledger(self, config):
        d = pd.read_csv(self.ledgers / f"{config}.csv")
        d = d[(d.policy == "primary") & d.setting.isin(["fixed", "frozen", "budget"]) & (d.method != "id_missing")].copy()
        subject, key, _ = self.copy(config)
        linked = d.row.notna()
        rows = d.row[linked].astype(int)
        assert (key[rows] == d.old[linked]).all(), config
        d["cross"] = False
        d.loc[linked, "cross"] = subject[rows] != d.uid[linked].map(dict(zip(self.can.uid, self.subject))).to_numpy()
        return d

    def outcome(self, uid, row, key, truth):
        """Shared writer gate and scoring rule, for links that keep the original option order."""
        fix = self.records[uid]
        absent = truth.known and pd.isna(truth.expected)
        if row < 0 or key[row] != fix["published_key"]:
            return "absent_ok" if absent else "skipped"
        if not truth.known:
            return "unresolved"
        if absent or truth.expected != row:
            return "wrong_question"
        return "correct" if fix["fix"] == "drop" or fix["key"] == truth.key else "wrong_option"


def anatomy(ledgers):
    v1 = ledgers["yo"].query("method == 'v1' and setting == 'frozen'").set_index("uid").row
    rows = []
    for panel, configs in PANELS.items():
        d = pd.concat([ledgers[c] for c in configs])
        for (setting, method), x in d.groupby(["setting", "method"]):
            wrong = x.wrong_link.astype(str) == "True"
            harmful = x.outcome.isin(["wrong_question", "wrong_option"])
            human = (x.config == "yo") & x.uid.isin(HUMAN_SUPPORTED) & (x.outcome == "wrong_question")
            assert (x.row[human] == x.uid[human].map(v1)).all()  # same rows the reviewers saw
            question = x.outcome == "wrong_question"
            rows.append(dict(
                panel=panel, regime=setting, method=method, requests=len(x), links=int(x.row.notna().sum()),
                cross_subject_links=int(x.cross.sum()), wrong_links=int(wrong.sum()),
                wrong_links_cross=int((wrong & x.cross).sum()), wrong_links_within=int((wrong & ~x.cross).sum()),
                correct=int((x.outcome == "correct").sum()), correct_cross=int((x.outcome.eq("correct") & x.cross).sum()),
                harmful=int(harmful.sum()), wrong_question_cross=int((question & x.cross).sum()),
                wrong_question_within=int((question & ~x.cross).sum()),
                wrong_option=int((x.outcome == "wrong_option").sum()),
                harmful_after_subject_check=int((harmful & ~x.cross).sum()),
                flagged_but_human_supported=int(human.sum()), harmful_excluding_human_supported=int((harmful & ~human).sum())))
    return pd.DataFrame(rows)


def matcher():
    code = subprocess.check_output(["git", "-C", str(ROOT), "show", "5a4822a:analyses/patch_baselines/match.py"])
    module = types.ModuleType("recorded_match")
    exec(compile(code, "match.py", "exec"), module.__dict__)
    return module


def search(m, method, src, tgt, src_subject, tgt_subject, block):
    if not block:
        return m.candidates(src, tgt, method)
    index, score = np.full(len(src), -1), np.full(len(src), -np.inf)
    for s in np.unique(src_subject):
        a, b = np.flatnonzero(src_subject == s), np.flatnonzero(tgt_subject == s)
        i, v = m.candidates(src[a], tgt[b], method)
        index[a[i >= 0]], score[a] = b[i[i >= 0]], v
    return index, score


def blocking(study, ledgers, vectors):
    m = matcher()
    rows, links, used = [], {}, {}
    for method, grid in GRID.items():
        files = dict(zip(FILES, sorted(vectors.glob(method + "-*.npy"), key=lambda p: p.stat().st_mtime)))
        used[method] = {k: p.name for k, p in files.items()}
        src = np.load(files["en"])
        subject, _, ids = study.copy("de")
        keep = np.random.RandomState(0).rand(len(subject)) >= .2
        new = dict(zip(ids[keep], range(keep.sum())))
        gold = np.array([new.get(u, -1) for u in study.can.uid])
        chosen = {}
        for block in (False, True):
            index, score = search(m, method, src, np.load(files["de"])[keep], study.subject, subject[keep], block)
            dev = []
            for tau in grid:
                pred = m.unique(index, score, tau)
                hit, false = ((pred == gold) & (gold >= 0)).sum(), ((pred >= 0) & (gold < 0)).sum()
                dev.append(dict(tau=tau, f1=2 * hit / ((gold >= 0).sum() + (pred >= 0).sum()),
                                false_rate=false / (gold < 0).sum()))
            chosen[block] = max((r for r in dev if r["false_rate"] <= .05), key=lambda r: (r["f1"], -r["false_rate"], r["tau"]))
        for panel, configs in PANELS.items():
            for config in configs:
                base = config.partition("_")[0]
                if config in files:
                    tgt = np.load(files[config])
                elif panel == "subset":
                    tgt = np.load(files[base])[study.order(config)]  # same texts in another order
                else:
                    continue  # no MEXMA vectors for permuted options
                subject, key, _ = study.copy(config)
                led = ledgers[config].query("method == @method and setting == 'budget'").set_index("uid")
                assert led.tau.eq(chosen[False]["tau"]).all()
                old = led.row.fillna(-1).astype(int)
                assert all(study.outcome(u, old[u], key, led.loc[u]) == led.outcome[u] for u in led.index)
                for block in (False, True):
                    index, score = search(m, method, src, tgt, study.subject, subject, block)
                    pred = m.unique(index, score, chosen[block]["tau"])
                    row = pd.Series({u: int(pred[study.position[u]]) for u in led.index})
                    agree = int((row == old).sum())
                    assert block or agree >= .99 * len(row), (method, config, agree)
                    result = pd.Series({u: study.outcome(u, row[u], key, led.loc[u]) for u in led.index})
                    links[method, block, config] = result
                    rows.append(dict(panel=panel, config=config, method=method, search="subject" if block else "whole copy",
                                     tau=chosen[block]["tau"], german_f1=chosen[block]["f1"],
                                     german_false_link_pct=100 * chosen[block]["false_rate"], requests=len(row),
                                     links=int((row >= 0).sum()), links_equal_to_ledger=agree,
                                     **{o: int((result == o).sum()) for o in OUTCOMES}))
    per_copy = pd.DataFrame(rows)
    keys = ["panel", "method", "search", "tau", "german_f1", "german_false_link_pct"]
    total = per_copy.groupby(keys, sort=False).agg(copies=("config", "size"), **{
        c: (c, "sum") for c in ["requests", "links", "links_equal_to_ledger", *OUTCOMES]}).reset_index()
    total["harmful"] = total.wrong_question + total.wrong_option
    return total, links, used


def paired(ledgers, replay):
    rng = np.random.default_rng(SEED)
    rows = []
    for panel, configs in PANELS.items():
        table = {}
        for c in configs:
            for (setting, method), x in ledgers[c].groupby(["setting", "method"]):
                table[setting, method, c] = x.set_index("uid").outcome
        uids = sorted(table["frozen", "v1", configs[0]].index)
        weights = rng.multinomial(len(uids), np.full(len(uids), 1 / len(uids)), size=DRAWS)

        def correct(get):
            return np.stack([(get(c).reindex(uids) == "correct").to_numpy() for c in configs])
        for regime in ("frozen", "budget"):
            ours = correct(lambda c: table[regime, "v1", c])
            others = {name: correct(lambda c: table["fixed" if name == "id" else regime, name, c])
                      for name in ["id"] + [e + a for e in ("harrier", "mexma", "bge") for a in ("", "_aligned")]}
            if regime == "budget":
                for (method, block, _) in [k for k in replay if k[1] and k[2] == configs[0]]:
                    others[method + "_subject"] = correct(lambda c: replay[method, block, c])
            for name, other in others.items():
                diff = (ours.astype(int) - other).sum(0)
                boot = 100 * (weights @ diff) / ours.size
                lo, hi = np.percentile(boot, [2.5, 97.5])
                rows.append(dict(panel=panel, regime=regime, comparator=name, requests=ours.size, items=len(uids),
                                 v1_correct=int(ours.sum()), other_correct=int(other.sum()),
                                 only_v1=int((ours & ~other).sum()), only_other=int((other & ~ours).sum()),
                                 diff_per_100=100 * diff.sum() / ours.size, ci_low=lo, ci_high=hi))
    return pd.DataFrame(rows).round(4)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("ledgers", "snapshot", "vectors"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--out", type=Path, default=HERE / "results")
    a = ap.parse_args()
    study = Study(a.ledgers, a.snapshot)
    ledgers = {c: study.ledger(c) for configs in PANELS.values() for c in configs}
    blocked, replay, used = blocking(study, ledgers, a.vectors)
    for name, frame in [("error_anatomy", anatomy(ledgers)), ("subject_blocking", blocked.round(4)),
                        ("paired_vs_linter", paired(ledgers, replay))]:
        frame.to_csv(a.out / f"{name}.csv", index=False, lineterminator="\n")
        print(name, frame.to_string(), sep="\n")
    meta = dict(matcher="5a4822a:analyses/patch_baselines/match.py", bootstrap_draws=DRAWS, bootstrap_seed=SEED,
                ledger_manifest_sha256=hashlib.sha256((a.ledgers / "manifest.json").read_bytes()).hexdigest(),
                vector_files=used)
    (a.out / "ledger_run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
