"""Replay public LoCoMo judgments. Requires Python 3.10+ and pyarrow."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from urllib.request import urlopen


def key(conversation, question, category, answer):
    return conversation, question, int(category), str(answer)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def score(rows, excluded=None, conversation=None):
    pairs = [(label, flag) for k, label, flag in rows if k[0] != excluded
             and (conversation is None or k[0] == conversation)]
    kept = [label for label, flag in pairs if flag in (None, "WRONG_CITATION")]
    no_flags = [label for label, flag in pairs if flag is None]
    before = sum(label for label, _ in pairs)
    return dict(n=len(pairs), correct=before, kept_n=len(kept), kept_correct=sum(kept),
                drop_n=len(pairs)-len(kept), drop_correct=before-sum(kept),
                original_pct=100*before/len(pairs), kept_pct=100*mean(kept),
                delta_pp=100*(mean(kept)-before/len(pairs)),
                drop_all_delta_pp=100*(mean(no_flags)-before/len(pairs)))


def main():
    import pyarrow.parquet as parquet

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Optional directory holding source files by manifest key")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(__file__).with_name("sources.json").read_bytes())

    def get(item):
        name, pin = item
        if args.input:
            data = (args.input / name).read_bytes()
        else:
            with urlopen(pin["url"], timeout=60) as response:
                data = response.read()
        assert hashlib.sha256(data).hexdigest() == pin["sha256"], name
        return name, data

    with ThreadPoolExecutor(8) as pool:
        raw = dict(pool.map(get, manifest.items()))
    load = lambda name: json.loads(raw[name])
    original = load("original")
    lookup = defaultdict(list)
    for i, sample in enumerate(original):
        for j, r in enumerate(sample["qa"]):
            if r["category"] in (1, 2, 3, 4):
                lookup[key(sample["sample_id"], r["question"], r["category"], r["answer"])].append((i, j))
    flags = {}
    for f in load("flags_first"):
        i, j = map(int, re.fullmatch(r"locomo_(\d+)_qa(\d+)", f["question_id"]).groups())
        k = key(original[i]["sample_id"], f["question"], f["category"], f["golden_answer"])
        assert (i, j) in lookup[k] and (i, j) not in flags
        flags[i, j] = f["error_type"]
    assert len(flags) == 156 and sum(f != "WRONG_CITATION" for f in flags.values()) == 99
    assert sum(map(len, lookup.values())) == 1540 and len(lookup) == 1529
    assert all(pos not in flags for positions in lookup.values() if len(positions) > 1 for pos in positions)
    groups = {k: flags.get(positions[0]) for k, positions in lookup.items()}
    expected = Counter({k: len(v) for k, v in lookup.items()})

    results, conversations, leave_one = [], [], []

    samples = [sample["sample_id"] for sample in original]

    def audit(name, source, data, published, digits, dropped_category5=0, index_mismatches=0):
        assert Counter(k for k, _ in data) == expected, name
        assert all(label in (0, 1) for _, label in data)
        rows = [(k, int(label), groups[k]) for k, label in data]
        stats = score(rows)
        assert round(stats["original_pct"], digits) == published, (name, stats, published)
        results.append(dict(config=name, source=source, published_pct=published,
                            source_decimals=digits, excluded_category5=dropped_category5,
                            original_index_mismatches=index_mismatches, **stats))

        for sample in samples:
            conversations.append(dict(config=name, conversation=sample, **score(rows, conversation=sample)))
            leave_one.append(dict(config=name, conversation_omitted=sample, **score(rows, excluded=sample)))

    public_memanto = {
        int(n): float(s) for n, s in re.findall(
            r"\| \x60ablation_(\d)\x60 .*?\*\*(\d+\.\d+)%\*\*", raw["memanto"].decode()
        )
    }
    for i in range(1, 6):
        name = f"memanto_{i}"
        rows = parquet.read_table(io.BytesIO(raw[name])).to_pylist()
        data = [(key(r["sample_id"], r["question"], r["category"], r["ground_truth"]), r["score"]) for r in rows]
        audit(name, "Memanto", data, public_memanto[i], 1)

    narva = load("narva")["systems"]
    for name, published in narva.items():
        rows = load(f"narva_{name}")
        data = []
        index_mismatches = 0
        for r in rows:
            k = key(r["conversation"], r["question"], r["category"], r["gold"])
            declared_pos = samples.index(r["conversation"]), int(r["q_index"])
            index_mismatches += declared_pos not in lookup[k]
            assert isinstance(r["correct"], bool) and r["correct"] == (r["judge"] == "CORRECT")
            data.append((k, r["correct"]))
        assert len(rows) == published["questions"]
        for sample, accuracy in published["by_conversation"].items():
            assert round(mean(label for k, label in data if k[0] == sample), 4) == accuracy
        for cat, accuracy in published["by_category"].items():
            assert round(mean(label for k, label in data if k[2] == int(cat)), 4) == accuracy
        audit(f"narva_{name}", "Narva", data, round(100*published["accuracy"], 2), 2, index_mismatches=index_mismatches)

    primary_rows = load("caura0")["rows"]
    alternate = load("caura1")
    assert all({k: v for k, v in y.items() if k != "correct_gpt-4o"} == x
               for x, y in zip(primary_rows, alternate["rows"], strict=True))
    for n, field in (("caura0", "correct"), ("caura1", "correct_gpt-4o")):
        d = load(n)
        rows = d["rows"]
        data = [(key(samples[r["sample"]], r["question"], r["category"], r["gold_answer"]), r[field])
                for r in rows if r["category"] != 5]
        assert len(data) == d["summary"]["overall"]["n_scored"]
        assert (sum(r["correct"] for r in rows if r["category"] == 5), len(rows)-len(data)) == (342, 446)
        audit(n, "Caura", data, d["summary"]["overall"]["accuracy_cat1_4"], 2, len(rows)-len(data))

    primary = [x for x in results if x["config"] != "caura0"]
    assert len(primary) == 10
    primary_names = {x["config"] for x in primary}
    source_means = {s: mean(x["delta_pp"] for x in primary if x["source"] == s)
                    for s in ("Memanto", "Narva", "Caura")}
    summary = {
        "archive_primary_mean_delta_pp": mean(x["delta_pp"] for x in primary),
        "primary_delta_pp_range": [min(x["delta_pp"] for x in primary), max(x["delta_pp"] for x in primary)],
        "primary_flags_accuracy_pct": 100*sum(x["drop_correct"] for x in primary)/sum(x["drop_n"] for x in primary),
        "primary_kept_accuracy_pct": mean(x["kept_pct"] for x in primary),
        "source_means_delta_pp": source_means,
        "equal_source_delta_pp": mean(source_means.values()),
        "alternate_caura_primary_mean_delta_pp": mean(x["delta_pp"] for x in results if x["config"] != "caura1"),
        "primary_drop_all156_mean_delta_pp": mean(x["drop_all_delta_pp"] for x in primary),
        "primary_min_config_leave_one_conversation_delta_pp": min(x["delta_pp"] for x in leave_one if x["config"] in primary_names),
        "primary_leave_one_conversation_out_mean_delta_pp": {
            sample: mean(x["delta_pp"] for x in leave_one
                         if x["config"] in primary_names and x["conversation_omitted"] == sample)
            for sample in samples
        },
        "primary_per_conversation": {
            sample: dict(
                n=next(x["n"] for x in conversations if x["conversation"] == sample),
                drop_n=next(x["drop_n"] for x in conversations if x["conversation"] == sample),
                mean_delta_pp=mean(x["delta_pp"] for x in conversations
                                   if x["conversation"] == sample and x["config"] in primary_names),
            ) for sample in samples
        },
        "flag_types": dict(Counter(flags.values())),
        "duplicates_extra_rows": 1540-len(lookup),
        "duplicates_conversation": sorted({k[0] for k, v in lookup.items() if len(v) > 1}),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "configurations.csv", results)
    write_csv(args.out / "conversations.csv", conversations)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
