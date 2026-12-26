"""Reproduce the full-policy linter comparison from the shipped study tables.

The rows summarize observed writes against an automated reference. This check
verifies those aggregates offline using the pinned baseline tables.
"""

import json
from pathlib import Path

from verify_baselines import verify_baselines


STUDY = Path(__file__).resolve().parents[1] / "study"
OUTCOMES = {
    "match": "correct",
    "wrong_row": "wrong_question",
    "wrong_option": "wrong_option",
    "unresolved": "unresolved",
    "abstain": "skipped",
}
# Each tuple is in OUTCOMES order.
EXPECTED = {
    "id_or_position": ("id/fixed", None, (2596, 3, 0, 11, 1)),
    "cli_default": ("v1/shipped", 0.62, (2385, 4, 1, 10, 211)),
    "historical": ("v1/frozen", 0.65, (2335, 3, 1, 10, 262)),
}


def verify(study: Path = STUDY) -> dict:
    methods = verify_baselines(study)["original"]["full"]
    result = {}
    for label, (method, tau, expected) in EXPECTED.items():
        row = methods[method]
        outcomes = {name: int(row[column]) for name, column in OUTCOMES.items()}
        if (row["tau"] != tau or row["requests"] != 2611 or row["absent_ok"] != 0
                or tuple(outcomes.values()) != expected or sum(outcomes.values()) != row["requests"]):
            raise ValueError(f"Unexpected full-policy outcome for {label}: {row}")
        result[label] = {"threshold": tau, "requests": row["requests"], **outcomes}
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
