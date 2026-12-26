"""Offline checks for census_terms.py on invented data."""
import csv
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import census_terms as ct  # noqa: E402


@pytest.mark.parametrize("card,ids", [
    ("---\nlicense: MIT\n---\nbody", ["mit"]),
    ("---\nlicense:\n- cc-by-4.0\n- mit\ntags:\n- x\n---\n", ["cc-by-4.0", "mit"]),
    ("---\nlicense: [apache-2.0]\n---\n", ["apache-2.0"]),
    ("---\ntags:\n- mit\n---\nlicense: mit", []),
    ("license: mit", []),
])
def test_front_matter(card, ids):
    assert ct.front_matter(card)[0] == ids


def test_missing_terms_are_never_inferred():
    assert ct.declared("org/child", "---\nsource_datasets:\n- cais/mmlu\n---\n", [])[0] == "none located"
    assert ct.declared("org/child", None, ["source_datasets:cais/mmlu"])[0] == "none located"
    assert ct.declared("org/child", None, None)[0] == "unavailable"
    assert ct.scope("none located") == ct.NO_SCOPE == ct.scope("unavailable")


def test_basis_and_conflicts():
    assert ct.declared("o/d", None, ["license:mit"])[:2] == ("mit", "Hub tag")
    terms, basis, note = ct.declared("o/d", "---\nlicense: mit\n---\n", ["license:apache-2.0"])
    assert (terms, basis) == ("mit", "card metadata") and "apache-2.0" in note
    assert ct.scope("cc-by-nc-4.0")[0] == "non-commercial only"
    assert ct.scope("made-up")[1] == "not established"


def test_card_body_splits_and_limits_the_metadata_value():
    card = "---\nlicense: mit\n---\n"
    for repo in ("madrylab/gsm8k-platinum", "madrylab/platinum-bench", "EC-DGT-AI/EU-MMLU"):
        terms, basis, _ = ct.declared(repo, card, ["license:mit"])
        assert terms != "mit" and "cc-by" in terms and basis == "card body"
        assert "attribution" in ct.scope(terms)[1]
    lite = ct.declared("li-lab/MMLU-ProX-Lite", "body only", [])[0]
    assert lite.startswith("unclear") and ct.scope(lite) == ct.NO_SCOPE


def test_external_evidence_is_pin_specific():
    pin = ct.EXTERNAL["modelscope/evalscope"][0]
    terms, url = ct.external("modelscope/evalscope", pin)
    assert terms == "apache-2.0" and url.endswith(pin + "/LICENSE")
    assert ct.external("modelscope/evalscope", "0" * 40) is None
    assert ct.external("stanford-crfm/helm", pin) is None


def test_external_evidence_covers_only_the_named_rows():
    with open(HERE / "census_entries.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["basis"] == ct.EXTERNAL_BASIS]
    assert sorted(r["class"] for r in rows) == ["harness file"] + ["harness task"] * 10 + ["reference release"]
    for r in rows:
        if r["class"] != "harness task":
            assert "TruthfulQA" in r["source"] and ct.TRUTHFULQA_CAVEAT in r["note"]
    assert all("evalscope" in r["source"] for r in rows if r["class"] == "harness task")


def test_file_locations_do_not_grant_terms():
    with open(HERE / "census_entries.csv", encoding="utf-8", newline="") as f:
        files = [r for r in csv.DictReader(f) if r["class"] == "harness file"]
    assert all(r["source"].startswith("http") for r in files)
    assert all(r["declared_terms"] == "unavailable" for r in files if "TruthfulQA" not in r["source"])


def test_masked_rows_carry_no_identifier():
    item = dict(entry="T001", family="f", edge="mirror", name="someone/set (en)", repo="someone/set", masked=True,
                label="personal copy 1", source="https://huggingface.co/datasets/someone/set", version="a" * 40,
                declared_terms="mit", basis="card metadata", use_scope="u", redistribution_scope="r",
                note="https://huggingface.co/datasets/someone/set/LICENSE")
    item["class"] = "copy"
    text = ct.to_csv([ct.public_row(item)], ct.FIELDS)
    assert "personal copy 1 (en)" in text and ct.leaks([item], text) == []
    assert ct.leaks([item], "see someone/set at " + "a" * 40) == ["a" * 40, "someone", "someone/set"]


def test_private_output_stays_outside_repository():
    with pytest.raises(SystemExit) as stop:
        ct.main(["--archive", "unused", "--private-out", str(HERE / "private.csv")])
    assert stop.value.code == 2


def test_checked_in_table_is_consistent():
    with open(HERE / "census_entries.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({r["entry"] for r in rows}) == len(rows) > 0
    assert f"{len(rows)} of {len(rows)} rows" in (HERE / "census.md").read_text(encoding="utf-8")
    for r in rows:
        if "personal copy" in r["name"] or "masked copy" in r["name"]:
            assert r["source"] == "Hugging Face dataset (identity withheld)"
            assert r["version"] in ("recorded privately", "not recorded")
