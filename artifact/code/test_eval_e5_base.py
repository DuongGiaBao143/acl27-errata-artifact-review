"""Regression tests for the archived standalone E5-base evaluation."""
import json
import re
import shutil
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import torch

import eval_e5_base as e5
import eval_lineage as original


def test_pinned_checkpoint_and_prefix_format():
    assert e5.MODEL == "intfloat/multilingual-e5-base"
    assert re.fullmatch(r"[0-9a-f]{40}", e5.REVISION)
    assert e5.PREFIX == "query: "
    assert e5.POOLING == "mean"
    assert e5.NORMALIZE is True
    assert e5.MAX_LENGTH == 256
    en = e5.format_item_text("What is 2+2?", ["3", "4", "5", "6"])
    zh = e5.format_item_text("2+2等于多少？", ["3", "4", "5", "6"])
    assert en == "query: " + original.LN.item_text("What is 2+2?", ["3", "4", "5", "6"])
    assert zh == "query: " + original.LN.item_text("2+2等于多少？", ["3", "4", "5", "6"])


def test_average_pool_masks_padding_and_rejects_empty():
    hidden = torch.tensor(
        [
            [[1.0, 3.0], [5.0, 7.0], [1e6, -1e6], [float("nan"), 999.0]],
            [[2.0, 4.0], [4.0, 8.0], [6.0, 12.0], [1e5, -1e5]],
        ],
        dtype=torch.float32,
    )
    mask = torch.tensor(
        [
            [1, 1, 0, 0],
            [1, 1, 1, 0],
        ],
        dtype=torch.long,
    )
    pooled = e5.average_pool(hidden, mask)
    expected = torch.tensor([[3.0, 5.0], [4.0, 8.0]], dtype=torch.float32)
    assert torch.allclose(pooled, expected, atol=1e-6)

    with pytest.raises(ValueError, match="Empty attention mask"):
        e5.average_pool(hidden[:1], torch.zeros((1, 4), dtype=torch.long))


def test_encoder_pins_revision_applies_prefix_pooling_and_l2_norm(monkeypatch):
    import transformers

    seen = {"tok_init": None, "model_init": None, "texts": [], "tok_kwargs": None, "eval_called": False}

    class FakeBatch(dict):
        def to(self, device):
            return self

    class FakeTokenizer:
        @classmethod
        def from_pretrained(cls, model, *, revision):
            seen["tok_init"] = (model, revision)
            return cls()

        def __call__(self, texts, **kwargs):
            seen["texts"].extend(texts)
            seen["tok_kwargs"] = kwargs
            # Variable valid token lengths: 2 tokens for row 0, 3 tokens for row 1 (or shorter batches).
            n = len(texts)
            mask = torch.zeros((n, 4), dtype=torch.long)
            for i in range(n):
                mask[i, : 2 + (i % 2)] = 1
            return FakeBatch(input_ids=torch.ones((n, 4), dtype=torch.long), attention_mask=mask)

    class FakeModel:
        def __init__(self, bad_mode=None):
            self.bad_mode = bad_mode

        @classmethod
        def from_pretrained(cls, model, *, revision):
            seen["model_init"] = (model, revision)
            return cls()

        def to(self, device):
            return self

        def eval(self):
            seen["eval_called"] = True
            return self

        def __call__(self, **batch):
            n = batch["input_ids"].shape[0]
            hidden = torch.zeros((n, 4, 3), dtype=torch.float32)
            for i in range(n):
                if i % 2 == 0:
                    hidden[i, 0] = torch.tensor([3.0, 0.0, 0.0])
                    hidden[i, 1] = torch.tensor([3.0, 8.0, 0.0])
                    hidden[i, 2] = torch.tensor([9999.0, 9999.0, 9999.0])
                    hidden[i, 3] = torch.tensor([-9999.0, 0.0, 0.0])
                else:
                    hidden[i, 0] = torch.tensor([0.0, 3.0, 0.0])
                    hidden[i, 1] = torch.tensor([0.0, 3.0, 3.0])
                    hidden[i, 2] = torch.tensor([0.0, 3.0, 9.0])
                    hidden[i, 3] = torch.tensor([5000.0, 5000.0, 5000.0])
            if self.bad_mode == "nan":
                hidden[0, 0, 0] = float("nan")
            elif self.bad_mode == "zero":
                hidden[0] = 0.0
            return SimpleNamespace(last_hidden_state=hidden)

    monkeypatch.setattr(transformers, "AutoTokenizer", FakeTokenizer)
    monkeypatch.setattr(transformers, "AutoModel", FakeModel)

    encoder = e5.E5BaseEncoder("cpu", batch_size=2)
    assert seen["tok_init"] == (e5.MODEL, e5.REVISION)
    assert seen["model_init"] == (e5.MODEL, e5.REVISION)
    assert seen["eval_called"] is True

    df = pd.DataFrame({
        "question": ["English Q", "Deutsche Frage"],
        "choices": [["A", "B"], ["C", "D"]],
    })
    vecs = encoder.encode(df)
    assert seen["texts"] == [
        "query: English Q\nA | B",
        "query: Deutsche Frage\nC | D",
    ]
    assert seen["tok_kwargs"] == {
        "padding": True,
        "truncation": True,
        "max_length": 256,
        "return_tensors": "pt",
    }
    assert vecs.dtype == np.float32
    assert vecs.shape == (2, 3)
    # Row 0 mean = [3, 4, 0] -> normalized [0.6, 0.8, 0.0]
    # Row 1 mean = [0, 3, 4] -> normalized [0.0, 0.6, 0.8]
    expected = np.array([[0.6, 0.8, 0.0], [0.0, 0.6, 0.8]], dtype=np.float32)
    assert np.allclose(vecs, expected, atol=1e-6)
    assert np.allclose(np.linalg.norm(vecs, axis=1), np.ones(2), atol=1e-6)

    encoder.model.bad_mode = "nan"
    with pytest.raises(ValueError, match="Non-finite"):
        encoder.encode(df)
    encoder.model.bad_mode = "zero"
    with pytest.raises(ValueError, match="zero-norm"):
        encoder.encode(df)


def test_select_threshold_tie_breaking_and_endpoint_flags():
    def make_curve(f1s):
        return [{"tau": t, "F1": f} for t, f in zip(e5.GRID, f1s)]

    # Interior winner
    sel_mid = e5.select_threshold(make_curve([0.5, 0.6, 0.7, 0.8, 0.85, 0.92, 0.88, 0.75]))
    assert sel_mid == {"tau": 0.75, "best_f1": 0.92, "at_grid_endpoint": False, "grid_endpoint": None}

    # Tie-breaking: lowest tau wins (matching MEXMA max(curve, key=F1))
    sel_tie = e5.select_threshold(make_curve([0.5, 0.6, 0.9, 0.9, 0.9, 0.8, 0.7, 0.6]))
    assert sel_tie == {"tau": 0.60, "best_f1": 0.9, "at_grid_endpoint": False, "grid_endpoint": None}

    # Lower endpoint flag
    sel_low = e5.select_threshold(make_curve([0.91, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60]))
    assert sel_low == {"tau": 0.50, "best_f1": 0.91, "at_grid_endpoint": True, "grid_endpoint": "lower"}

    # Upper endpoint flag
    sel_high = e5.select_threshold(make_curve([0.40, 0.50, 0.60, 0.70, 0.80, 0.85, 0.90, 0.95]))
    assert sel_high == {"tau": 0.85, "best_f1": 0.95, "at_grid_endpoint": True, "grid_endpoint": "upper"}

    # Tie starting at lower endpoint keeps lower endpoint
    sel_tie_low = e5.select_threshold(make_curve([0.9, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3]))
    assert sel_tie_low["tau"] == 0.50 and sel_tie_low["at_grid_endpoint"] is True and sel_tie_low["grid_endpoint"] == "lower"


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_e5_matching_rule_matches_embed_nn_protocol(seed, monkeypatch):
    rng = np.random.RandomState(73)
    n = 26
    ids = [f"id{i}" for i in range(n)]
    options = [["a", "b", "c", "d"]] * n
    src = pd.DataFrame(dict(sid=ids, question=["en" + i for i in ids], choices=options, subject="x", answer=0))
    tgt = pd.DataFrame(dict(tid=ids, gold=ids, question=["xx" + i for i in ids], choices=options, subject="x", answer_idx=0))
    source = rng.normal(size=(n, 8)).astype("float32")
    target = source + 0.35 * rng.normal(size=source.shape).astype("float32")
    source /= np.linalg.norm(source, axis=1, keepdims=True)
    target /= np.linalg.norm(target, axis=1, keepdims=True)
    # Force many-to-one tie on two source queries.
    source[2] = source[3]
    embeddings = {}
    for frame, vectors in [(src, source), (tgt, target)]:
        for r, vector in zip(frame.itertuples(), vectors):
            embeddings[original.LN.item_text(r.question, r.choices)] = vector
    monkeypatch.setattr(original.LN, "embed", lambda texts, *args: np.stack([embeddings[t] for t in texts]))
    kept, deleted, pairs = e5.candidates(src, tgt, source, target, seed)
    assert all(p == [0, 1, 2, 3] for p in pairs.perm)
    for tau in (*e5.GRID, 1.1):
        expected = original.LN.link(src, kept, dict(original.METHODS["embed-nn"], tau=tau))
        got = pairs[pairs.score >= tau]
        assert dict(zip(got.sid, got.tid)) == dict(zip(expected.sid, expected.tid))
        assert e5.metrics(src, kept, deleted, pairs, tau) == original.score(src, kept, expected, deleted)


def _setup_fixture_data(tmp_path, monkeypatch):
    root = tmp_path / "artifact"
    for name in e5.INPUTS:
        path = root / "data" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
    src = pd.DataFrame({"sid": list(range(32)), "answer": 0, "choices": [["a", "b"]] * 32})
    src["subject"] = [f"s{i % 8}" for i in src.sid]
    tgt = src.rename(columns={"sid": "tid", "answer": "answer_idx"}).assign(gold=src.sid)
    # Slightly different target vectors for mmlux de vs Global-MMLU de to verify separate evaluation.
    mmlux_tgt = tgt.copy()
    mmlux_tgt["question"] = [f"mmlux_{i}" for i in range(32)]
    tgt["question"] = [f"main_{i}" for i in range(32)]
    src["question"] = [f"src_{i}" for i in range(32)]

    vectors = np.eye(32, dtype="float32")
    vectors[3] = vectors[4]  # many-to-one match

    class FixtureEncoder:
        def __init__(self, *_):
            pass

        def encode(self, frame):
            if "sid" in frame:
                return vectors[frame.sid]
            mat = np.eye(32, dtype="float32")[frame.tid]
            if "question" in frame and frame.question.iloc[0].startswith("mmlux_"):
                # Slightly lower cosine scores on mmlux de so curve differs from dev.
                mat = 0.82 * mat + 0.18 * np.roll(mat, 1, axis=1)
                mat /= np.linalg.norm(mat, axis=1, keepdims=True)
            return mat

    monkeypatch.setattr(e5, "E5BaseEncoder", FixtureEncoder)
    monkeypatch.setattr(original, "load_src", lambda: (src, src))
    monkeypatch.setattr(original, "target", lambda *args: tgt)
    monkeypatch.setattr(original, "load_pro_src", lambda: src)
    monkeypatch.setattr(
        e5.sweep,
        "load_tgt",
        lambda copy, cfg, *_args: mmlux_tgt if (copy, cfg) == ("Eurolingua__mmlux", "de") else tgt,
    )
    return root, tgt


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    root, tgt = _setup_fixture_data(tmp_path, monkeypatch)
    e5_out = tmp_path / "e5_results"
    e5_out.mkdir()
    args = SimpleNamespace(artifact_dir=root, sanity=False, batch_size=8)
    e5.evaluate(args, e5_out, "cpu", None)
    return args, e5_out, tgt


def test_e5_manifest_resume_and_protocol_invariants(fixture_run):
    args, e5_out, tgt = fixture_run
    manifest = json.loads((e5_out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["model"] == e5.MODEL
    assert manifest["revision"] == e5.REVISION
    assert manifest["prefix"] == "query: "
    assert manifest["pooling"] == "mean"
    assert manifest["normalize"] is True
    assert manifest["max_length"] == 256
    assert manifest["method"] == "e5-base-nn"

    dev = json.loads((e5_out / "dev.json").read_text(encoding="utf-8"))
    assert [r["tau"] for r in dev["curve"]] == list(e5.GRID)
    assert dev["at_grid_endpoint"] == (dev["tau"] in (e5.GRID[0], e5.GRID[-1]))
    assert dev["manifest_sha256"] == e5.digest(e5_out / "manifest.json")

    summary = json.loads((e5_out / "summary.json").read_text(encoding="utf-8"))
    table = pd.read_csv(e5_out / "per_seed.csv")
    assert summary["method"] == "e5-base-nn"
    assert summary["n_runs"] == len(table) == 12
    assert table.method.eq("e5-base-nn").all()
    assert summary["dev_at_grid_endpoint"] == dev["at_grid_endpoint"]
    assert summary["dev_grid_endpoint"] == dev["grid_endpoint"]
    assert len(summary["main_sha256"]) == 12
    assert len(summary["extra_sha256"]) == 4

    # mmlux de is stored and scored independently from Global-MMLU de (dev.json).
    mmlux = json.loads((e5_out / "extra-Eurolingua__mmlux-de.json").read_text(encoding="utf-8"))
    assert [r["tau"] for r in mmlux["curve"]] == list(e5.SWEEP_GRID)
    assert len(mmlux["deletion"]) == 12
    assert mmlux["curve"] != dev["curve"]

    # Resume test: delete one main checkpoint and one extra checkpoint, verify identical regeneration.
    missing_main = e5_out / "global-ar-1.json"
    missing_extra = e5_out / "extra-prox-fr.json"
    main_bytes = missing_main.read_bytes()
    extra_bytes = missing_extra.read_bytes()
    missing_main.unlink()
    missing_extra.unlink()
    e5.evaluate(args, e5_out, "cpu", None)
    assert missing_main.read_bytes() == main_bytes
    assert missing_extra.read_bytes() == extra_bytes
    assert json.loads((e5_out / "summary.json").read_text(encoding="utf-8")) == summary


def test_resume_rejects_changed_units_before_and_after_completion(fixture_run):
    args, folder, _ = fixture_run
    summary_path = folder / "summary.json"
    sealed = summary_path.read_bytes()
    unit_path = folder / "extra-prox-fr.json"
    unit = json.loads(unit_path.read_text(encoding="utf-8"))
    unit["row"]["F1"] = 0.1234
    e5.save_json(unit_path, unit)
    with pytest.raises(ValueError, match=unit_path.name):
        e5.evaluate(args, folder, "cpu", None)
    assert summary_path.read_bytes() == sealed

    # An interrupted run has no final summary yet, but every reused unit is still verified.
    summary_path.unlink()
    with pytest.raises(ValueError, match=unit_path.name):
        e5.evaluate(args, folder, "cpu", None)
    assert not summary_path.exists()


def test_same_configuration_runs_have_distinct_checkpoint_identity(fixture_run, tmp_path):
    args, first, _ = fixture_run
    second = tmp_path / "second-e5"
    second.mkdir()
    e5.evaluate(args, second, "cpu", None)
    filename = "global-ar-0.json"
    shutil.copyfile(first / filename, second / filename)
    with pytest.raises(ValueError, match=filename):
        e5.evaluate(args, second, "cpu", None)
