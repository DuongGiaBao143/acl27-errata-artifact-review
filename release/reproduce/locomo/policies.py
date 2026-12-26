"""Reproduce public LoCoMo aggregate and exact-item checks. Python 3.10+."""
import hashlib
import json
import re
from collections import Counter
from decimal import Decimal
from urllib.request import urlopen

RAW = "https://raw.githubusercontent.com"
AUDIT = "dial481/locomo-audit"
FEATHER = "feather-store/feather/1d2aee838f8bd78bffb9d440ba0c6e443a818ef1"
EVER = "EverMind-AI/EverOS/4a023623d8b4dc6c239b722b0010d5af05d433e7"


def get(path):
    with urlopen(f"{RAW}/{path}", timeout=30) as response:
        return response.read()


def text_key(conversation, question):
    return conversation, " ".join(question.split()).lower()


def counts(scored):
    return [sum(row["llm_score"] for row in scored), len(scored)]


def main():
    revisions = [
        "ded8d0f08903d72b5a5eeda4fee5ced76126e7bc",
        "35ec91f846612e4b312857f7b46ef283a50571ec",
        "9493fb4b4af4256ed17a18e8fd0b3cfdeec29539",
    ]
    files = [get(f"{AUDIT}/{rev}/errors.json") for rev in revisions]
    assert files[0] == files[1] == files[2]
    flags = json.loads(files[0])
    assert len(flags) == 156
    errors = [flag for flag in flags if flag["error_type"] != "WRONG_CITATION"]
    assert Counter(flag["error_type"] for flag in errors) == {
        "HALLUCINATION": 33, "TEMPORAL_ERROR": 26, "ATTRIBUTION_ERROR": 24,
        "AMBIGUOUS": 13, "INCOMPLETE": 3,
    }
    corpus = json.loads(get(
        "snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json"
    ))
    eligible = {}
    normalized = Counter()
    masks = set()
    for i, conversation in enumerate(corpus):
        for j, row in enumerate(conversation["qa"]):
            if int(row["category"]) in (1, 2, 3, 4):
                eligible[conversation["sample_id"], j] = row
                normalized[text_key(i, row["question"])] += 1
    for flag in errors:
        i, j = map(int, re.fullmatch(r"locomo_(\d+)_qa(\d+)", flag["question_id"]).groups())
        key = (corpus[i]["sample_id"], j)
        row = eligible[key]
        assert row["question"] == flag["question"]
        assert int(row["category"]) == int(flag["category"])
        assert str(row["answer"]) == str(flag["golden_answer"])
        assert normalized[text_key(i, flag["question"])] == 1
        masks.add(key)
    assert len(eligible) == 1540 and len(masks) == 99
    assert all(flag["correct_answer"].strip() for flag in errors)

    feather = [
        json.loads(line) for line in get(
            f"{FEATHER}/bench/results/locomo__locomo10_facts__20261108_105416__questions.jsonl"
        ).splitlines()
    ]
    by_id = {(row["sample_id"], row["qa_index"]): row for row in feather}
    assert len(by_id) == len(feather) == 1540 and by_id.keys() == eligible.keys()
    for key, row in by_id.items():
        assert row["question"] == eligible[key]["question"]
        assert str(row["gold"]) == str(eligible[key]["answer"])
        assert row["llm_score"] in (0, 1)
        assert "llm_score_audited" not in row and "strict_score_audited" not in row
    test_ids = set(json.loads(get(f"{FEATHER}/bench/datasets/locomo_split.json"))["test"])
    sound = [row for key, row in by_id.items() if key not in masks]
    test_sound = [row for row in sound if row["sample_id"] in test_ids]

    lines = get(f"{EVER}/benchmarks/locomo.md").decode().splitlines()

    def run_pairs(start, end, take):
        for line in lines[start - 1:end]:
            pairs = re.findall(r"(\d+\.\d+)\s*/\s*\**(\d+\.\d+)", line)
            for original, revised in pairs[:take]:
                yield [recover_hits(original), recover_hits(revised)]

    groups = {
        "agentic": list(run_pairs(194, 200, 3)),
        "hybrid": list(run_pairs(206, 211, 3)),
        "vector_keyword": list(run_pairs(217, 221, 2)),
    }
    pairs = [pair for rows in groups.values() for pair in rows]
    delta = [after - before for before, after in pairs]
    assert len(pairs) == 49
    print(json.dumps({
        "audit_sha256": hashlib.sha256(files[0]).hexdigest(),
        "unique_joined_non_citation_items": len(masks),
        "identical_original_and_revised_reference_strings_within_99": sum(
            str(flag["golden_answer"]).strip() == flag["correct_answer"].strip()
            for flag in errors
        ),
        "feather_original": counts(feather),
        "feather_sound": counts(sound),
        "feather_test_sound": counts(test_sound),
        "everos_pairs_by_group": {name: len(rows) for name, rows in groups.items()},
        "everos_net_hits": sum(delta),
        "everos_net_hit_range": [min(delta), max(delta)],
        "everos_mean_shift_pp": sum(delta) * 100 / (1540 * len(delta)),
        "everos_positive_pairs": sum(d > 0 for d in delta),
        "everos_best_step_example": groups["agentic"][2],
    }, indent=2))


def recover_hits(published):
    value = Decimal(published)
    hits = round(value * 1540 / 100)
    assert f"{100 * Decimal(hits) / 1540:.2f}" == published
    return hits


if __name__ == "__main__":
    main()

