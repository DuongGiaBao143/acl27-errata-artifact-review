"""Check the survey of published MMLU-Redux scores and the twelve-model replay.

  python reproduce/redux_survey.py                         # offline, saved codes and counts
  python reproduce/redux_survey.py --cache DIR --download  # recompute from the public responses

The offline check needs the standard library only. The replay downloads 17 pinned files, never runs
upstream code and leaves the responses in DIR. See SURVEY.md.
"""
import argparse
import csv
import hashlib
import json
import re
import urllib.request
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean

STUDY = Path(__file__).resolve().parents[1] / "study"
BASIS = dict(replay="replayed", text="text", code="linked code", partial="open", conflict="open")
BORDERLINE = {8, 43, 48}


def main_sample(rows):
    """Restrict the frozen screen after coding, without drawing a replacement."""
    controls = [(r["rank"], r["id"]) for r in rows if r["scope"] == "English control"]
    check(controls == [("48", "10.63317/3cy68duew55b")], "English control in frozen sample")
    return [r for r in rows if r["scope"] != "English control"]



# Error percentages printed to one decimal in Table 38 of the source paper, in its order.
TABLE = {
    "haiku": ("Claude Haiku 5.5", "10.2", "9.3"), "sonnet": ("Claude Sonnet 5.5", "6.8", "5.9"),
    "opus": ("Claude Opus 5.5", "4.3", "3.4"), "fable": ("Claude Fable 5.2", "3.1", "2.5"),
    "g_carbon": ("Gemini 4 Carbon", "4.9", "4.1"), "g_argon": ("Gemini 4 Argon", "5.0", "4.0"),
    "g_hydrogen": ("Gemini 4 Hydrogen", "4.7", "3.8"), "g_flash38": ("Gemini 3.8 Flash", "5.1", "4.3"),
    "o_astra": ("GPT-6.2 Astra", "4.8", "3.8"), "o_sol": ("GPT-6.2 Sol", "5.0", "4.1"),
    "o_terra": ("GPT-6.1 Terra", "6.1", "5.4"), "o_luna": ("GPT-6 Luna", "13.7", "12.9"),
}
RETRIED = ("haiku", "sonnet", "opus", "fable")


def check(condition, label):
    if not condition:
        raise ValueError(label)


def read(study, name):
    with (study / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def survey(study=STUDY):
    """Recount the frozen screen and the coded result of each paper."""
    frame, rows = read(study, "redux_survey_screen.csv"), read(study, "redux_survey.csv")
    check([int(r["rank"]) for r in frame] == list(range(1, 122)), "Screen order")
    check(len({r["id"] for r in frame}) == 121, "Duplicate candidate")
    check([r["rank"] for r in frame if r["status"] == "included"] == [r["rank"] for r in rows], "Included ranks")
    check(len(rows) == 24 and int(rows[-1]["rank"]) == 53, "Stopping rule")
    check(all((int(r["rank"]) > 53) == (r["status"] == "reserve") for r in frame), "Reserve ranks")
    for r in rows:
        check(r["id"] == frame[int(r["rank"]) - 1]["id"], "Identifier " + r["rank"])
        check(all(r[k] for k in ("page", "locator", "system", "score", "metric")), "Locator " + r["rank"])
        check(bool(r["n"]) == (r["count_basis"] != "NR"), "Count basis " + r["rank"])
        check(BASIS[r["support"]] == "open" or "NR" not in (r["inclusion"], r["accepted_answer"]),
              "Settled rules " + r["rank"])
        check(all(re.search(r"/blob/[a-f0-9]{40}/", u) for u in r["source_checks"].split()), "Unpinned code")

    def tally(sample):
        return dict(Counter(BASIS[r["support"]] for r in sample))

    main = main_sample(rows)
    return dict(
        candidates=len(frame), screened=dict(Counter(r["status"] for r in frame[:53])),
        original_basis=tally(rows), main_n=len(main), basis=tally(main),
        without_borderline=tally(r for r in main if int(r["rank"]) not in BORDERLINE),
        count_basis=dict(Counter(r["count_basis"] for r in main)),
        names_release_2=sum(r["release_in_text"] == "2.0" for r in main),
        linked_code_inspected=sum(bool(r["source_checks"]) for r in main))


def replay_summary(study=STUDY):
    """Recompute the twelve-model contrasts from saved counts."""
    rows = read(study, "redux_survey_replay.csv")
    check([r["model"] for r in rows] == list(TABLE), "Model order")
    totals, keys, omit, scores = Counter(), [], [], {}
    for r in rows:
        n, old, new, gain, loss, kept, hits = (int(r[k]) for k in (
            "n", "original_errors", "corrected_errors", "gains", "losses", "ok_n", "ok_hits"))
        check((n, kept) == (5406, 5321) and gain + loss <= n - kept, "Item counts")
        check(old - new == gain - loss and n - old == hits + loss and n - new == hits + gain, "Credit balance")
        check(tuple(f"{100 * e / n:.1f}" for e in (old, new)) == TABLE[r["model"]][1:], "Printed error rate")
        keys.append(100 * (old - new) / n)
        omit.append(100 * (hits / kept - (n - old) / n))
        totals.update(gains=gain, losses=loss, invalid=int(r["invalid"]), decisions=n, matched_cells=2)
        scores[r["model"]] = (-old, -new, hits)

    def flips(i):
        return [[TABLE[a][0], TABLE[b][0]] for a, b in combinations(scores, 2)
                if (scores[a][0] - scores[b][0]) * (scores[a][i] - scores[b][i]) < 0]

    def spread(x):
        return dict(mean=mean(x), minimum=min(x), maximum=max(x))
    return dict(totals, net=totals["gains"] - totals["losses"], replace_keys_pp=spread(keys),
                omit_items_pp=spread(omit), pairs=66, reversed_by_keys=flips(1), reversed_by_omission=flips(2))


def membership(study=STUDY):
    """Apply two published inclusion rules to the same 5,700 rows."""
    ledger = read(study, "redux_alignment.csv")
    missing = hashlib.sha256(b"null").hexdigest()

    def draft(r):
        return r["error_type"] not in ("expert", "no_correct_answer")

    def latent(r):
        return r["error_type"] != "no_correct_answer" and not (
            r["error_type"] == "wrong_groundtruth" and r["correction_sha256"] == missing)
    c = Counter((draft(r), latent(r)) for r in ledger)
    result = dict(rows=len(ledger), both=c[True, True], draft_kv_only=c[True, False],
                  latentcommbench_only=c[False, True], neither=c[False, False])
    check(result == dict(rows=5700, both=5627, draft_kv_only=5, latentcommbench_only=32, neither=36), "Membership")
    return result


def parse(text):
    """Follow the released parser: the last standalone capital A-D counts."""
    letters = re.findall(r"\b[ABCD]\b", text or "")
    return "ABCD".index(letters[-1]) if letters else -1


def align(items, study=STUDY):
    """Match the public items to our ledger by subject, question and ordered options."""
    def sha(s):
        return hashlib.sha256(s.encode()).hexdigest()

    def mask(i):
        return "0" * i + "1" + "0" * (3 - i)
    theirs = Counter((r["subject"], sha(r["question"]),
                      sha(json.dumps(r["choices"], ensure_ascii=False, separators=(",", ":"))),
                      r["error_type"], mask(r["key"]), mask(r["corrected"])) for r in items)
    ours = Counter((r["subject"], r["question_sha256"], r["ordered_options_sha256"], r["error_type"],
                    r["lighteval_mask"], r["evalscope_mask"]) for r in read(study, "redux_alignment.csv"))
    check(not theirs - ours, "Item outside the ledger")
    repeats = Counter(Counter(k[:3] for k in theirs.elements()).values())
    check(repeats == {1: 5380, 2: 13}, "Repeated inputs")
    return sum(theirs.values())


def replay(cache, download=False, study=STUDY):
    """Regrade the public responses under both keys and compare with the saved counts."""
    source = json.loads((study / "redux_survey_sources.json").read_text(encoding="utf-8"))

    def records(path):
        local = cache / ("raw16_" + Path(path).name)
        if not local.exists() and download:
            cache.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(source["base"] + path, timeout=60) as response:
                payload = response.read()
            check(hashlib.sha256(payload).hexdigest() == source["files"][path], "Unexpected download " + path)
            local.write_bytes(payload)
        data = local.read_bytes()
        check(hashlib.sha256(data).hexdigest() == source["files"][path], "Unexpected input " + path)
        return [json.loads(line) for line in data.splitlines()]

    items = records("mmlu_items_S.jsonl")
    keys = {"m" + str(x["n"]): (x["key"], x["corrected"]) for x in items}
    check(len(keys) == len(items) == 5406 and sum(a != b for a, b in keys.values()) == 85, "Item set")

    def answers(stem):
        rows = records("frontier/" + stem + ".jsonl")
        parsed = {r["custom_id"]: parse(r.get("text")) for r in rows}
        check(len(rows) == len(parsed) and parsed.keys() <= keys.keys(), "Response identifiers " + stem)
        return parsed

    saved = {r["model"]: r for r in read(study, "redux_survey_replay.csv")}
    for model in TABLE:
        pred = answers(model)
        check(pred.keys() == keys.keys(), "Missing responses " + model)
        if model in RETRIED:
            pred.update({k: v for k, v in answers(model + "_r").items() if v != -1})
        old = {k for k, (a, _) in keys.items() if pred[k] == a}
        new = {k for k, (_, b) in keys.items() if pred[k] == b}
        kept = {k for k, (a, b) in keys.items() if a == b}
        found = dict(original_errors=5406 - len(old), corrected_errors=5406 - len(new), gains=len(new - old),
                     losses=len(old - new), ok_hits=len(old & kept), invalid=list(pred.values()).count(-1))
        check(all(int(saved[model][k]) == v for k, v in found.items()), "Replay differs for " + model)
    return dict(models=len(TABLE), files=len(source["files"]), aligned_items=align(items, study))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, help="directory for the public responses, outside this kit")
    ap.add_argument("--download", action="store_true", help="fetch missing files at the pinned revision")
    args = ap.parse_args()
    if args.download and not args.cache:
        ap.error("--download needs --cache")
    report = dict(survey=survey(), twelve_models=replay_summary(), membership=membership())
    if args.cache:
        report["replay"] = replay(args.cache, args.download)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
