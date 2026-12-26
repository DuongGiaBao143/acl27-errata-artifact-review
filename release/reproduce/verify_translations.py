"""Recompute the blinded translation checks from normalized model decisions."""
import csv
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path

import verify_writes

STUDY = Path(__file__).resolve().parents[1] / "study"
SHA256 = "230be606d5a0df9d8ed080c696e2bb98cb2363b8984377f1a6ae1b03b4b75e51"


def accepted(bits):
    """The first bit tests question identity and the second option meaning."""
    if bits not in ("00", "01", "10", "11"):
        raise ValueError("Expected two binary decisions")
    return bits == "11"


def panel(hydrogen, haiku, neon):
    h, k = accepted(hydrogen), accepted(haiku)
    tie = accepted(neon) if neon != "" else None
    if h == k:
        return h  # Extra Neon controls cannot change an agreement.
    if tie is None:
        raise ValueError("Missing deciding vote")
    return tie


def summarize(checks, writes):
    proposals = {(r["suite"], r["language"], r["uid"]): r
                 for r in writes if r["proposed"] is not None}
    seen = set()
    batches = defaultdict(set)
    totals = Counter()
    flags = defaultdict(Counter)
    overlap = Counter()
    flagged_sources = set()
    matches = 0
    unanimous = []
    for r in checks:
        key = r["suite"], r["language"], r["uid"]
        kind = r["kind"]
        if key not in proposals or (kind, key) in seen:
            raise ValueError("Unlinked or repeated pair")
        seen.add((kind, key))
        packet = batches[int(r["batch"])]
        if int(r["position"]) != len(packet) or r["uid"] in packet or len(packet) >= 30:
            raise ValueError("Invalid packet or repeated source")
        packet.add(r["uid"])
        source = proposals[key]
        row, opt = source["proposed"]
        i, j = int(r["row"]), int(r["option"])
        changes = {"real": (False, False), "option": (False, True), "neardup": (True, False)}
        if i < 0 or j not in range(4) or (i != row, j != opt) != changes.get(kind):
            raise ValueError("Invalid row or option for pair type")
        if kind == "real":
            group = "written" if source["written"] is not None else "withheld"
        else:
            group = kind
            if source["proposed_outcome"] != "correct":
                raise ValueError("Control must originate from a reference match")
        totals[group] += 1
        passed = {p: panel(r[p+"_hydrogen"], r[p+"_haiku"], r[p+"_neon"])
                  for p in ("cli", "api")}
        passed["gpt"] = accepted(r["api_gpt"])
        for name, ok in passed.items():
            flags[name][group] += int(not ok)
        if group == "written":
            count = len(passed) - sum(passed.values())
            overlap[count] += 1
            if count:
                flagged_sources.add(r["uid"])
                matches += source["proposed_outcome"] == "correct"
            if count == len(passed):
                unanimous.append(key)

    if totals["written"] + totals["withheld"] != len(proposals):
        raise ValueError("Missing real proposal")
    if totals != dict(written=2354, withheld=1390, option=150, neardup=150) or set(batches) != set(range(135)):
        raise ValueError("Unexpected sample or control counts")
    table = {}
    for name, counts in flags.items():
        table[name] = {
            "written_flags": counts["written"],
            "written_pct": round(100 * counts["written"] / totals["written"], 2),
            "withheld_flags": counts["withheld"],
            "withheld_pct": round(100 * counts["withheld"] / totals["withheld"], 2),
            "missed_option": totals["option"] - counts["option"],
            "missed_row": totals["neardup"] - counts["neardup"],
        }
    return dict(pairs=totals, table=table, written_by_number_of_flags=overlap,
                written_flagged=totals["written"] - overlap[0],
                flagged_source_items=len(flagged_sources), flagged_reference_matches=matches,
                flagged_by_all=sorted(unanimous))


def verify(study=STUDY):
    verify_writes.verify(study)
    decisions = (study / "translation_checks.csv").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(decisions).hexdigest() != SHA256:
        raise ValueError("Translation decisions changed")
    writes = json.loads((study / "third_party_writes.json").read_text(encoding="utf-8"))
    return summarize(csv.DictReader(io.StringIO(decisions.decode("utf-8"))), writes)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
