"""Score saved HLE answers with the pinned Evalchemy and AlphaDiana code. Writes counts only."""
import argparse
import csv
import dataclasses
import hashlib
import importlib
import json
import logging
import re
import sys
import types
import urllib.request
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replay import AUDIT, BASE, PARQUET_SHA256, ZENMUX, aligned_text, require, unique  # noqa: E402

SPLITS = {BASE[0]: ("test", BASE[1]), AUDIT[0]: ("train", AUDIT[1])}


def fetch(target):
    """Download the listed source files once and check every hash."""
    sources = json.loads((HERE / "grader_sources.json").read_text(encoding="utf-8"))
    for source in sources.values():
        for name, digest in source["files"].items():
            path = target / source["directory"] / name
            if not path.is_file():
                url = f"https://raw.githubusercontent.com/{source['repo']}/{source['revision']}/{source['prefix']}{name}"
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            require(hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                    f"Pinned source changed: {name}")
    return {name: source["revision"] for name, source in sources.items()}


def use_pinned_data():
    """Serve both repositories from the pinned snapshots, held in memory."""
    import datasets
    import pyarrow as pa
    import pyarrow.parquet as pq
    from huggingface_hub import snapshot_download

    datasets.disable_progress_bars()

    def load(path, name=None, *, split, revision=None, cache_dir=None, streaming=False):
        expected_split, pinned = SPLITS[path]
        require(name is None and split == expected_split and revision in (None, pinned)
                and not streaming, "Unexpected dataset request")
        snapshot = Path(snapshot_download(path, repo_type="dataset", revision=pinned,
                                         allow_patterns="data/*.parquet"))
        files = sorted((snapshot / "data").glob("*.parquet"))
        for file in files:
            with file.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            require(digest == PARQUET_SHA256[file.name], "Dataset hash mismatch")
        return datasets.Dataset(pa.concat_tables([pq.read_table(file) for file in files]))

    datasets.load_dataset = load
    return load


def stub(name, **members):
    module = types.ModuleType(name)
    module.__path__ = []
    module.__dict__.update(members)
    sys.modules[name] = module


def evalchemy(sources):
    """Import the HLE benchmark with stand-ins for the model and the unused judge client."""
    class Instance:
        def __init__(self, kind, doc, arguments, index):
            self.doc = doc

    class BaseBenchmark:
        def __init__(self, logger=None, system_instruction=None):
            self.logger = logger or logging.getLogger("evalchemy")

        def _prepare_messages(self, messages, model):
            return messages

        def compute(self, model, instances):
            return [model.saved[instance.doc["id"]] for instance in instances]

    for name in ("lm_eval", "lm_eval.api", "eval"):
        stub(name)
    stub("lm_eval.api.instance", Instance=Instance)
    stub("lm_eval.api.model", LM=object)
    stub("run_judge_results", judge_all_responses=None)
    stub("eval.task", BaseBenchmark=BaseBenchmark)
    package = types.ModuleType("evalchemy_hle")
    package.__path__ = [str(sources / "evalchemy")]
    sys.modules["evalchemy_hle"] = package
    benchmark = importlib.import_module("evalchemy_hle.eval_instruct").HLESubsetBenchmark()
    questions = benchmark.load_questions()
    benchmark.load_questions = lambda: questions

    def extract(saved):
        model = types.SimpleNamespace(rank=0, saved=saved)
        results = benchmark.evaluate_responses(benchmark.generate_responses(model))
        credit = {row["id"]: row["answer"] == row["model_answers"][0] for row in results["examples"]}
        require(results["run_stats"][0]["num_solved"] == sum(credit.values()), "Evalchemy total mismatch")
        return credit, {row["id"]: row["model_answers"][0] for row in results["examples"]}

    return {row["id"]: (row["question"], row["answer"]) for row in questions}, extract


def alphadiana(sources, load):
    """Import the released loaders and scorers, returning tasks by HLE question ID."""
    sys.path.insert(0, str(sources / "alphadiana"))
    verified = importlib.import_module("alphadiana.benchmarks.hle.verified")
    original = importlib.import_module("alphadiana.benchmarks.hle.benchmark")
    candidates = importlib.import_module("alphadiana.scorer.answer_candidates")
    exact = importlib.import_module("alphadiana.scorer.exact_match")
    revised_tasks = {task.metadata["item_id"]: task for task in
                     verified.HLEVerifiedBenchmark().load_tasks({"answer_types": ["multipleChoice"]})}
    ids = load(BASE[0], split="test")["id"]
    original_tasks = {ids[task.metadata["index"]]: task for task in
                      original.HLEBenchmark().load_tasks({"dataset": BASE[0]})}
    return (revised_tasks, original_tasks, verified.HLEVerifiedScorer(), exact.ExactMatchScorer(),
            candidates.extract_answer_candidate)


def read_predictions(archive, systems):
    root = f"zenmux-benchmark-{ZENMUX}/"
    members = archive.namelist()
    require(all(name.startswith(root) for name in members), "Unexpected ZenMux ZIP revision")

    def read(name):
        matches = [member for member in members if PurePosixPath(member).name == name]
        require(len(matches) == 1, "Missing or duplicate ZenMux file")
        return json.loads(archive.read(matches[0]), object_pairs_hook=unique)

    metadata = read("judge_statistics_20250922_122904.json")["model_statistics"]
    for system in systems:
        yield read(metadata[system]["judged_file"])["judged_predictions"]


def shared_letter(row):
    match = re.match(r"\W*([A-Z])\b", str(row["judge_response"].get("model_answer") or "").strip())
    return "Answer: " + (match.group(1) if match else "None")


def options(question):
    """Option letters printed at the start of a line, required to run from A without gaps."""
    letters = [match.group(1) for match in re.finditer(r"(?m)^\s*\(?([A-Z])[.):]", question)]
    declared = []
    for letter in letters:
        if letter == chr(ord("A") + len(declared)):
            declared.append(letter)
    return set(declared)


def tally(rows):
    """Count verdicts and [original key, revised key] credits under each extraction."""
    return dict(n=len(rows), verdicts=sum(row["verdict"] for row in rows),
                **{name: [sum(row[name][key] for row in rows) for key in (0, 1)]
                   for name in ("letters", "evalchemy", "alphadiana")})


def compare(archive, systems, sources, revisions):
    load = use_pinned_data()
    text, _, replaced = aligned_text()
    questions, score_evalchemy = evalchemy(sources)
    revised, original, score_revised, score_original, extract = alphadiana(sources, load)
    shared = {uid for uid, (question, _) in questions.items()
              if uid in revised and revised[uid].problem == question}
    unchanged = {uid for uid in shared if revised[uid].ground_truth == questions[uid][1]}
    require(replaced.keys() <= shared - unchanged
            and all((questions[uid][1].strip(), revised[uid].ground_truth.strip()) == keys
                    for uid, keys in replaced.items())
            and all(original[uid].ground_truth == key for uid, (_, key) in questions.items()),
            "Loaded keys differ from the aligned snapshots")
    choices = {uid: options(questions[uid][0]) for uid in (*replaced, *unchanged)}
    new_keys = {uid: replaced[uid][1] if uid in replaced else questions[uid][1] for uid in choices}
    normalize = importlib.import_module("alphadiana.scorer.answer_candidates").normalize_math_text

    def label(answer):
        """The single letter AlphaDiana's exact-match scorer would compare, if there is one."""
        match = re.fullmatch(r"\(?([a-z])\)?", normalize(answer))
        return match.group(1).upper() if match else None

    outcomes = ("evalchemy_only", "alphadiana_only", "both", "neither")
    counts = {mode: dict.fromkeys((*outcomes, "unchanged_disagreements",
                                   "original_key_task_disagreements"), 0)
              for mode in ("shared_letters", "raw_responses")}
    by_configuration = {}
    disagreed, evalchemy_only, long_candidate = set(), 0, 0
    valid_labels = {name: dict(both=0, same=0, disagreements=0) for name in ("replaced", "unchanged")}
    for system, predictions in zip(systems, read_predictions(archive, systems), strict=True):
        require(all(predictions[uid]["judge_response"].get("correct_answer") == text[uid]
                    for uid in questions), "Unexpected reference key")
        credit = by_configuration[system] = dict(
            verdicts=sum(predictions[uid]["judge_response"]["correct"] == "yes" for uid in replaced),
            evalchemy=[0, 0], alphadiana=[0, 0], valid_replaced={"evalchemy": 0, "alphadiana": 0})
        graded = {uid: dict(verdict=predictions[uid]["judge_response"]["correct"] == "yes", valid=False)
                  for uid in choices}
        for mode, saved in (
            ("shared_letters", {uid: shared_letter(predictions[uid]) for uid in questions}),
            ("raw_responses", {uid: predictions[uid]["response"] for uid in questions}),
        ):
            first, letters = score_evalchemy(saved)
            answers = {uid: types.SimpleNamespace(answer=extract(saved[uid]), metadata={}) for uid in shared}
            second = {uid: score_revised.score(revised[uid], answers[uid]).correct for uid in shared}
            count = counts[mode]
            for uid, row in graded.items():
                pair = first[uid], letters[uid] == new_keys[uid]
                if mode == "shared_letters":
                    row["letters"] = pair
                    continue
                row["evalchemy"] = pair
                row["alphadiana"] = (score_original.score(original[uid], answers[uid]).correct, second[uid])
                own = letters[uid], label(answers[uid].answer)
                if uid in replaced:
                    for name, choice in zip(("evalchemy", "alphadiana"), own):
                        valid_choice = choice in choices[uid]
                        credit["valid_replaced"][name] += valid_choice
                        require(valid_choice or not any(row[name]), "Credit without a valid option")
                if set(own) <= choices[uid]:
                    row["valid"] = True
                    valid = valid_labels["replaced" if uid in replaced else "unchanged"]
                    valid["both"] += 1
                    valid["same"] += own[0] == own[1]
                    valid["disagreements"] += first[uid] != second[uid]
            count["unchanged_disagreements"] += sum(first[uid] != second[uid] for uid in unchanged)
            for uid, (_, new_key) in replaced.items():
                a, b = first[uid], second[uid]
                count[outcomes[2 if a and b else 0 if a else 1 if b else 3]] += 1
                old = score_original.score(original[uid], answers[uid]).correct
                count["original_key_task_disagreements"] += old != a
                if mode == "shared_letters":
                    if a != b:
                        disagreed.add(uid)
                    continue
                swapped = letters[uid] == new_key
                for name, values in (("evalchemy", (a, swapped)), ("alphadiana", (old, b))):
                    credit[name] = [total + value for total, value in zip(credit[name], values)]
                if swapped and not b:
                    evalchemy_only += 1
                    long_candidate += len(answers[uid].answer) > 12
        credit["unchanged"] = tally([graded[uid] for uid in unchanged])
        credit["both_valid"] = {name: tally([graded[uid] for uid in group if graded[uid]["valid"]])
                                for name, group in (("replaced", replaced), ("unchanged", unchanged))}

    grades = len(replaced) * len(systems)
    totals = {name: [sum(row[name][key] for row in by_configuration.values()) for key in (0, 1)]
              for name in ("evalchemy", "alphadiana")}
    return dict(kind="evalchemy_alphadiana_counts",
                sources=dict(**revisions, hle=BASE[1], hle_verified=AUDIT[1], zenmux=ZENMUX),
                configs=len(systems), shared_questions=len(shared), replaced_items=len(replaced),
                unchanged_items=len(unchanged),
                other_key_changes=len(shared) - len(unchanged) - len(replaced),
                items_with_disagreement=len(disagreed), **counts,
                extraction_by_key_pct={name: [round(100 * value / grades, 2) for value in values]
                                       for name, values in totals.items()},
                revised_key_evalchemy_only=evalchemy_only,
                revised_key_long_alphadiana_candidate=long_candidate,
                items_with_parsed_options=sum(questions[uid][1] in choices[uid] and new_keys[uid] in choices[uid]
                                              for uid in choices),
                valid_labels=valid_labels,
                by_configuration=by_configuration)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="ZenMux ZIP at the pinned revision")
    parser.add_argument("--ledger", type=Path, required=True, help="hle.csv, which lists the configurations")
    parser.add_argument("--expect", type=Path, required=True, help="reference hle_graders.json")
    parser.add_argument("--out", type=Path, required=True, help="output JSON")
    parser.add_argument("--sources", type=Path, default=HERE / "grader_sources",
                        help="directory for the downloaded grader source files")
    args = parser.parse_args()

    # Report stages only so exception messages cannot expose dataset or archive contents.
    stage = "source download"
    try:
        revisions = fetch(args.sources)
        stage = "configuration list"
        with args.ledger.open(encoding="utf-8", newline="") as stream:
            systems = [row["system"] for row in csv.DictReader(stream)]
        require(len(systems) == len(set(systems)) == 42, "Unexpected configuration list")
        stage = "grading"
        with ZipFile(args.zip) as archive:
            result = compare(archive, systems, args.sources, revisions)
        stage = "output"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
        stage = "reference comparison"
        require(result == json.loads(args.expect.read_text(encoding="utf-8")), "Counts differ from reference")
    except Exception as error:
        parser.exit(1, f"HLE grader comparison failed during {stage} ({type(error).__name__}).\n")
    print(f"Verified two graders on {len(systems)} HLE configurations.")


if __name__ == "__main__":
    main()
