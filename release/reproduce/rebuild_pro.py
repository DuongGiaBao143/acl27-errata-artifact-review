"""Rebuild and check the MMLU-Pro follow-up. See PRO.md for scope and commands."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import random
import re
import string
import tempfile
import unicodedata
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study"
SOURCES = json.loads((HERE / "pro_sources.json").read_text(encoding="utf8"))
LETTERS = string.ascii_uppercase
OLD, NEW = "3373e0b", "b189ec7"
EXAMPLE = "model_outputs_gpt-4o-2024-08-06_5shots.zip"
RECENT = "model_outputs_gemini-3.1-pro_5-shots.zip"
MODELS = {EXAMPLE: "GPT-4o (2024-08-06)", RECENT: "Gemini-3.1-Pro"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def obtain(cache, name, offline):
    path = cache / name
    pin = SOURCES[name]
    if path.exists():
        require(sha(path.read_bytes()) == pin["sha256"], name)
        return
    require(not offline, f"Missing {name}")
    with urllib.request.urlopen(pin["url"], timeout=120) as response:
        data = response.read()
    require(sha(data) == pin["sha256"], name)
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)


def inputs(r):
    return r["question"], tuple(r["options"])


def read_test(cache, tag):
    import pyarrow.parquet as pq
    rows = pq.read_table(cache / (tag + ".parquet")).to_pylist()
    table = {r["question_id"]: r for r in rows}
    require(len(table) == len(rows) == 12032, tag)
    return table


def align(cache):
    a, pre, post, b = [read_test(cache, t) for t in (OLD, "014c8cf", "475d58b", NEW)]
    require(a.keys() == pre.keys() == post.keys() == b.keys(), "ID mismatch")
    counts = Counter(inputs(r) for r in a.values())
    same = [i for i in sorted(a) if inputs(a[i]) == inputs(b[i])]
    ids = [i for i in same if a[i]["answer"] != b[i]["answer"]]
    require(len(same) == 11387 and len(ids) == 14, "Unexpected matched set")
    for table in (a, b):
        bad = [i for i, r in table.items() if r["answer_index"] not in range(len(r["options"]))
               or LETTERS[r["answer_index"]] != r["answer"]]
        require(bad == ([3983] if table is a else []) and not set(bad).intersection(same), "Key fields")
    items = {}
    for i in ids:
        for table, endpoint in ((pre, a), (post, b)):
            require(inputs(table[i]) == inputs(a[i]) and table[i]["answer"] == endpoint[i]["answer"]
                    and table[i]["answer_index"] == endpoint[i]["answer_index"], f"April edit {i}")
        q, options = inputs(a[i])
        norm = " ".join(unicodedata.normalize("NFKC", q).split())
        items[str(i)] = dict(old=a[i]["answer"], new=b[i]["answer"], choices=len(options),
                             multiplicity=counts[inputs(a[i])], source=a[i]["src"],
                             question_sha256=sha(norm.encode()),
                             input_sha256=sha(json.dumps([q, options], ensure_ascii=False).encode()))
    return a, items


def extract(rows, table, items):
    hits = defaultdict(list)
    for r in rows:
        if isinstance(r, dict) and str(r.get("question_id")) in items:
            hits[str(r["question_id"])].append(r)
    result = {}
    for uid, item in items.items():
        matches = hits[uid]
        if len(matches) != 1:
            result[uid] = "duplicate" if matches else "absent"
            continue
        r = matches[0]
        if inputs(r) != inputs(table[int(uid)]):
            result[uid] = "different_input"
            continue
        key = r["answer"]
        require(key in (item["old"], item["new"]) and LETTERS[r["answer_index"]] == key, uid)
        pred = r["pred"]
        require(pred is None or pred in list(LETTERS[:item["choices"]]), f"{uid} invalid {pred}")
        result[uid] = [key, pred]
    return result


def parse_letter(text, gemini):
    """Reimplement the pinned extractors without executing downloaded code."""
    colon = r"[aA]nswer:\s*([A-J])"
    match = (re.search(r"answer is \(?([A-J])\)?", text)
             or re.search(colon if gemini else ".*" + colon, text)
             or re.search(r"\b([A-J])\b(?!.*\b[A-J]\b)", text, re.DOTALL))
    return match[1] if match else None


def compare_board(counts, board, summary=None):
    """Match each published fraction, including the micro-average."""
    require(len(counts) == 15 and "total" in counts, "Subject coverage")
    if summary is not None:
        require(summary.keys() == counts.keys(), "Summary subjects")
    for subject, (correct, n) in counts.items():
        column = "Overall" if subject == "total" else subject.title()
        require(round(correct / n, 4) == float(board[column]), f"Leaderboard {column}")
        if summary is not None:
            require(summary[subject] == dict(corr=correct, wrong=n-correct, acc=correct/n),
                    f"Summary {subject}")


def replay(name, rows, table, items, board, summary):
    """Score the actual archive denominator, then switch only the 14 matched keys."""
    gemini = name == RECENT
    require(gemini == (summary is not None), "Archive summary")
    ids = {r["question_id"] for r in rows}
    require(len(rows) == len(ids) and ids <= table.keys(), "Archive IDs")
    missing = sorted(table.keys() - ids)
    require(len(missing) == (12 if gemini else 0), "Archive coverage")
    require(set(map(int, items)) <= ids, "Missing correction")
    rng = random.Random(12345)
    counts = defaultdict(lambda: [0, 0])
    nulls, hits = 0, []
    changes = Counter()
    for r in rows:
        i = r["question_id"]
        require(all(r[k] == table[i][k] for k in
                    ("category", "question", "options", "answer", "answer_index")), f"Input {i}")
        pred = parse_letter(r["model_outputs"], gemini)
        require(pred == r["pred"], f"Extraction {i}")
        if pred is None:
            nulls += 1
            correct = gemini and rng.randrange(len(r["options"])) == r["answer_index"]
            if correct:
                hits.append(i)
        else:
            correct = pred == r["answer"]
        for subject in (r["category"], "total"):
            counts[subject][0] += int(correct)
            counts[subject][1] += 1
        if str(i) in items:
            item = items[str(i)]
            require(pred is not None and r["answer"] == item["new" if gemini else "old"],
                    f"Edited key {i}")
            changes[int(pred == item["new"]) - int(pred == item["old"])] += 1
    compare_board(counts, board, summary)
    net = changes[1] - changes[-1]
    original = counts["total"][0]
    return dict(counts=dict(counts), missing_ids=missing,
                missing_by_subject=dict(Counter(table[i]["category"] for i in missing)),
                nulls=nulls, fallback_hits=hits, old_correct=original-net if gemini else original,
                new_correct=original if gemini else original+net)


def archive(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".json") and not n.startswith("__MACOSX/")]
        parts = [n for n in names if not n.endswith("/summary.json")]
        require(len(parts) == (14 if path.name == RECENT else 1), path.name)
        # The publisher merges in sorted subject order, preserving order within files.
        rows = [r for n in sorted(parts) for r in json.loads(z.read(n))]
        summary = json.loads(z.read("eval_results/summary.json")) if path.name == RECENT else None
        return rows, summary


def indicators(items, outputs):
    """Keep only key version, score change and equality with the newer archive."""
    later = outputs[RECENT]
    compact = {}
    for name, records in outputs.items():
        compact[name] = {}
        for uid, pair in records.items():
            if isinstance(pair, str):
                compact[name][uid] = pair
                continue
            item = items[uid]
            key, pred = pair
            side = "new" if key == item["new"] else "old"
            delta = None if pred is None else int(pred == item["new"]) - int(pred == item["old"])
            equal = name != RECENT and pred is not None and pred == later[uid][1]
            compact[name][uid] = [side, delta, equal]
    return compact


def rebuild(cache, traces):
    table, items = align(cache)
    with (cache / "results.csv").open(encoding="utf8", newline="") as f:
        board = list(csv.DictReader(f))
    outputs, scores = {}, {}
    for name in SOURCES:
        if not name.endswith(".zip"):
            continue
        rows, summary = archive(cache / name)
        outputs[name] = extract(rows, table, items)
        if name in MODELS:
            model = MODELS[name]
            matches = [r for r in board if r["Models"] == model and r["Data Source"] == "TIGER-Lab"]
            require(len(matches) == 1, model)
            endpoint = read_test(cache, NEW) if name == RECENT else table
            scores[model] = replay(name, rows, endpoint, items, matches[0], summary)
    native = {engine: json.loads((traces / (engine + ".json")).read_text())
              for engine in ("lighteval", "evalscope")}
    return dict(items=items, outputs=indicators(items, outputs), native=native, leaderboard=scores)


def summarize(data, study=STUDY):
    items, outputs = data["items"], data["outputs"]
    require(set(outputs) == {n for n in SOURCES if n.endswith(".zip")} and len(outputs) == 48, "Archive coverage")
    require(len(items) == 14 and all(d.keys() == items.keys() for d in outputs.values()), "Item coverage")
    with (study / "redux_alignment.csv").open(encoding="utf8") as f:
        redux = {r["normalized_redux_question_sha256"]: r["policy_group"] for r in csv.DictReader(f)}
    for engine, tags in (("lighteval", [OLD, NEW]), ("evalscope", [OLD, NEW, "warm"])):
        masks = data["native"][engine]["masks"]
        require(set(masks) == set(tags), engine)
        for tag, trace in masks.items():
            require(trace.keys() == items.keys(), engine)
            for uid, grades in trace.items():
                item = items[uid]
                key = item["new" if tag == NEW else "old"]
                require(grades == [int(x == key) for x in LETTERS[:item["choices"]]]
                        and sum(grades) == 1 and item["old"] != item["new"], f"{engine}/{tag}/{uid}")
    counts = Counter()
    by_file = {}
    same_letter = Counter()
    paired_items, paired_files = set(), set()
    for name, rows in outputs.items():
        c = Counter()
        for uid, entry in rows.items():
            if isinstance(entry, str):
                require(entry in {"absent", "different_input", "duplicate"}, entry)
                counts[entry] += 1
                continue
            side, delta, equal = entry
            item = items[uid]
            require(side == ("new" if name == RECENT else "old"), f"Archived key {name} {uid}")
            counts["linked"] += 1
            if delta is None:
                require(not equal and name != RECENT, uid)
                counts["null"] += 1
                continue
            require(delta in (-1, 0, 1) and type(equal) is bool, uid)
            outcome = {1: "gain", -1: "loss", 0: "unchanged"}[delta]
            counts[outcome] += 1
            c[outcome] += 1
            if item["multiplicity"] == 1:
                counts["unique_" + outcome] += 1
            if item["source"] == "stemez-Genetics":
                counts["genetics_" + outcome] += 1
            if equal:
                require(name != RECENT and delta == outputs[RECENT][uid][1], uid)
                same_letter["same"] += 1
                if delta:
                    same_letter[outcome] += 1
                    paired_files.add(name)
                    paired_items.add(uid)
                    if item["multiplicity"] == 1:
                        same_letter["unique_flips"] += 1
                    if name == EXAMPLE:
                        same_letter["gpt4o_flips"] += 1
                    if uid == "3011":
                        same_letter["genetics_flips"] += 1
        by_file[name] = dict(c)
    same_letter.update(items=len(paired_items), old_files=len(paired_files))
    for name, model in MODELS.items():
        score = data["leaderboard"][model]
        totals = score["counts"]["total"]
        subjects = [v for k, v in score["counts"].items() if k != "total"]
        require(len(subjects) == 14 and list(map(sum, zip(*subjects))) == totals, "Subject totals")
        expected = [10957, 12020] if name == RECENT else [8985, 12032]
        require(totals == expected and totals[1] + len(score["missing_ids"]) == 12032, model)
        require(score["new_correct" if name == RECENT else "old_correct"] == totals[0]
                and score["new_correct"] - score["old_correct"] ==
                by_file[name]["gain"] - by_file[name]["loss"], "Leaderboard delta")
    return dict(items=len(items), options=sum(x["choices"] for x in items.values()),
                unique=sum(x["multiplicity"] == 1 for x in items.values()),
                redux_overlap=dict(Counter(redux[r["question_sha256"]] for r in items.values()
                                           if r["question_sha256"] in redux)),
                archives_with_matches=sum(bool(c) for c in by_file.values()),
                changes=dict(counts), paired_with_gemini=dict(same_letter),
                gpt4o=by_file[EXAMPLE], gemini=by_file[RECENT],
                published={k: v["counts"]["total"] for k, v in data["leaderboard"].items()})


def verify_pro(study=STUDY):
    data = json.loads((study / "pro_grades.json").read_text(encoding="utf8"))
    result = summarize(data, study)
    require(sha(json.dumps(data, sort_keys=True).encode()) == "928f14ea927361b632c7e67dab1aa24e921d842c8e4836229726ea9c0d747087", "MMLU-Pro ledger digest")
    require(result == data["summary"], "MMLU-Pro counts")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--traces", type=Path, help="Directory with the two native JSON files")
    parser.add_argument("--out", type=Path, help="New text-free ledger")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda n: obtain(args.cache, n, args.offline), SOURCES))
    print("Verified", len(SOURCES), "source files")
    if not args.traces:
        return
    data = rebuild(args.cache, args.traces)
    data["summary"] = summarize(data)
    print(json.dumps(data["summary"], indent=2))
    serialized = json.dumps(data, indent=2, sort_keys=True) + "\n"
    reference = STUDY / "pro_grades.json"
    if reference.exists():
        expected = json.loads(reference.read_text(encoding="utf8"))
        for record in (expected, data):
            for trace in record["native"].values():
                trace["provenance"].pop("environment", None)
        require(expected == data, "Reconstruction differs from the released ledger")
        print("Reconstruction matches")
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            f.write(serialized)


if __name__ == "__main__":
    main()
