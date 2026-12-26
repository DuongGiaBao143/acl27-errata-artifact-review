# CPU verification

The four checks were run from this review tree on Python 3.12.7. Each result matches the JSON obtained from the frozen submission archives. The checks use saved ledgers. The [reproduction guide](../REPRODUCIBILITY.md) describes what requires pinned upstream inputs.

| Command from the repository root | Output | Result |
| --- | --- | --- |
| python -B reproduce/verify_study.py | [study-replay.json](study-replay.json) | Passed |
| python -B reproduce/verify_copies.py | [copies.json](copies.json) | Passed |
| python -B reproduce/verify_plus.py | [plus-graders.json](plus-graders.json) | Passed |
| python -B reproduce/verify_translations.py | [translation-checks.json](translation-checks.json) | Passed |

The [receipt](replay.json) records the frozen inputs, commands and output digests.
