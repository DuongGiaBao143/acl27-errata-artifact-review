"""Reconstruct the MMMU table from a snapshot ledger and paired letter probes."""

import csv
import hashlib
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "study"
SNAPSHOT_SHA = "f2902dd583ab0fbfdf504864e8eff18a2c342d0a97b281af58e31a659078256e"
FIELDS = (
    "id",
    "set",
    "input_letter",
    "before_iv",
    "before_sg",
    "after_iv_shipped",
    "after_sg",
    "after_iv_if_refreshed",
    "after_sg_control",
)
CONDITIONS = ("earlier", "revised", "file_updated")


def verify_mmmu(study_dir=STUDY):
    """Count differences once per (question, letter) within each condition."""
    study_dir = Path(study_dir)
    text = (study_dir / "mmmu_snapshot.json").read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != SNAPSHOT_SHA:
        raise ValueError("MMMU snapshot ledger has changed")
    data = json.loads(text)
    amended, controls = data["cases"], data["controls"]
    if (
        data["ids"] != 900
        or data["mc"] != 847
        or data["hf_mc_vs_official"]
        or data["hf_mc_vs_internvl"] != sorted(amended)
        or data["official_vs_internvl_json_diffs"] != sorted(amended)
    ):
        raise ValueError("MMMU answer-file comparison is inconsistent")

    items = {**amended, **controls}
    pending = {(uid, letter) for uid in items for letter in "ABCD"}
    keys = {uid: [""] * 6 for uid in items}
    groups = {"amended": amended, "control": controls}
    counts = {group: dict.fromkeys(CONDITIONS, 0) for group in groups}
    with (study_dir / "mmmu_probes.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        if tuple(next(rows, ())) != FIELDS:
            raise ValueError("Unexpected MMMU header")
        for row in rows:
            if len(row) != len(FIELDS):
                raise ValueError("MMMU row has the wrong number of fields")
            uid, group, letter, *bits = row
            if (uid, letter) not in pending or uid not in groups.get(group, {}):
                raise ValueError(f"Unexpected or repeated MMMU probe {row[:3]}")
            pending.remove((uid, letter))
            old, new = items[uid]["old"], items[uid]["new"]
            if bits != [str(int(letter == k)) for k in (old, old, old, new, new, new)]:
                raise ValueError(f"Unexpected MMMU verdict for {uid} {letter}")
            for i, bit in enumerate(bits):
                if bit == "1":
                    keys[uid][i] += letter
            for name, iv, sg in zip(CONDITIONS, bits[::2], bits[1::2]):
                counts[group][name] += int(iv != sg)
    if pending:
        raise ValueError(f"Missing MMMU probes {sorted(pending)}")
    table = {
        uid: dict(zip(CONDITIONS, (f"{iv}/{sg}" for iv, sg in zip(k[::2], k[1::2]))))
        for uid, k in keys.items()
    }
    return {
        "validation_ids": data["ids"],
        "multiple_choice": data["mc"],
        "matching_official": data["mc"] - len(data["hf_mc_vs_official"]),
        "matching_bundled": data["mc"] - len(data["hf_mc_vs_internvl"]),
        "paired_probes_per_condition": {k: 4 * len(v) for k, v in groups.items()},
        "disagreements": counts,
        "credited_internvl_sglang": table,
    }


if __name__ == "__main__":
    print(json.dumps(verify_mmmu(), indent=2))
