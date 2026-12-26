"""Regression checks for matching and aggregation against the archived Embed-NN code."""
import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import nn_pdf
import eval_mexma as mexma
import eval_lineage as original
import update_mexma_pdf as pdf


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_neighbours_and_metrics_match_original(seed, monkeypatch):
    rng = np.random.RandomState(47)
    n = 26
    ids = [f"id{i}" for i in range(n)]
    options = [["a", "b", "c", "d"]] * n
    src = pd.DataFrame(dict(sid=ids, question=["en" + i for i in ids], choices=options,
                            subject="x", answer=0))
    tgt = pd.DataFrame(dict(tid=ids, gold=ids, question=["xx" + i for i in ids], choices=options,
                            subject="x", answer_idx=0))
    source = rng.normal(size=(n, 8)).astype("float32")
    target = source + 0.4 * rng.normal(size=source.shape).astype("float32")
    source /= np.linalg.norm(source, axis=1, keepdims=True)
    target /= np.linalg.norm(target, axis=1, keepdims=True)
    embeddings = {}
    for frame, vectors in [(src, source), (tgt, target)]:
        for r, vector in zip(frame.itertuples(), vectors):
            embeddings[original.LN.item_text(r.question, r.choices)] = vector
    monkeypatch.setattr(original.LN, "embed", lambda texts, *args: np.stack([embeddings[t] for t in texts]))
    kept, deleted, pairs = mexma.candidates(src, tgt, source, target, seed)
    mask = np.random.RandomState(seed).rand(n) >= 0.2
    assert list(kept.tid) == list(tgt.tid[mask])
    assert deleted == set(tgt.gold[~mask])
    for tau in (*mexma.GRID, 1.1):
        expected = original.LN.link(src, kept, dict(original.METHODS["embed-nn"], tau=tau))
        got = pairs[pairs.score >= tau]
        assert dict(zip(got.sid, got.tid)) == dict(zip(expected.sid, expected.tid))
        assert mexma.metrics(src, kept, deleted, pairs, tau) == original.score(src, kept, expected, deleted)


def test_all_targets_deleted():
    src = pd.DataFrame({"sid": ["a"], "answer": [0]})
    tgt = pd.DataFrame({"gold": ["a"], "tid": ["a"], "answer_idx": [0]})
    vec = np.ones((1, 2))
    kept, deleted, pairs = mexma.masked_candidates(src, tgt, vec, vec, np.array([False]))
    assert mexma.metrics(src, kept, deleted, pairs, 0.5)["n_pred"] == 0
    assert mexma.annotate(pairs, deleted, 0.5) == [
        dict(sid="a", tid=None, perm=None, score=None, accepted=False, gold_deleted=True)]


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    root = tmp_path / "artifact"
    for name in mexma.INPUTS:
        path = root / "data" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
    src = pd.DataFrame({"sid": list(range(32)), "answer": 0, "choices": [["a", "b"]] * 32})
    src["subject"] = [f"s{i % 8}" for i in src.sid]
    tgt = src.rename(columns={"sid": "tid", "answer": "answer_idx"}).assign(gold=src.sid)
    vectors = np.eye(32, dtype="float32")
    # Two source queries have the same nearest neighbour (many-to-one).
    vectors[3] = vectors[4]

    class FixtureEncoder:
        def __init__(self, *_):
            pass

        def encode(self, frame):
            return vectors[frame.sid] if "sid" in frame else np.eye(32, dtype="float32")[frame.tid]

    monkeypatch.setattr(mexma, "MexmaEncoder", FixtureEncoder)
    monkeypatch.setattr(original, "load_src", lambda: (src, src))
    monkeypatch.setattr(original, "target", lambda *args: tgt)
    monkeypatch.setattr(original, "load_pro_src", lambda: src)
    monkeypatch.setattr(mexma.sweep, "load_tgt", lambda *args: tgt)
    output = tmp_path / "results"
    output.mkdir()
    args = SimpleNamespace(artifact_dir=root, sanity=False, batch_size=8)
    mexma.evaluate(args, output, "cpu", None)
    return args, output, tgt


def test_resume_and_aggregate_on_small_fixture(fixture_run):
    args, output, tgt = fixture_run
    summary = json.loads((output / "summary.json").read_text())
    table = pd.read_csv(output / "per_seed.csv")
    assert summary["n_runs"] == len(table) == 12
    assert summary["P_pooled"] == pytest.approx(np.average(table.P, weights=table.n_pred))
    assert summary["F1"] == pytest.approx(table.F1.mean())
    assert table[["copy", "config", "seed"]].drop_duplicates().shape[0] == 12
    assert (table.tau == json.loads((output / "dev.json").read_text())["tau"]).all()
    missing = output / "global-ar-1.json"
    unit_bytes = missing.read_bytes()
    missing.unlink()
    mexma.evaluate(args, output, "cpu", None)
    assert missing.read_bytes() == unit_bytes
    assert json.loads((output / "summary.json").read_text()) == summary

    assert len(pdf.manuscript_rows(output)) == 9
    for copy, config in mexma.sweep.SWEEP:
        extra = json.loads((output / f"extra-{copy}-{config}.json").read_text())
        assert len(extra["deletion"]) == 12
        assert [r["tau"] for r in extra["curve"]] == list(mexma.SWEEP_GRID)
        for row in extra["deletion"]:
            rng = np.random.RandomState(100 + row["seed"])
            if row["regime"] == "subject20":
                dropped = rng.choice(sorted(tgt.subject.unique()), 2, replace=False)
                mask = ~tgt.subject.isin(dropped)
            else:
                mask = rng.rand(len(tgt)) >= int(row["regime"][6:]) / 100
            assert [p["gold_deleted"] for p in row["predictions"]] == list(~mask)
            assert row["n_gold"] == sum(mask)
    path = output / "extra-Eurolingua__mmlux-de.json"
    unit = json.loads(path.read_text())
    for point in unit["curve"]:
        point["false_link"] = 1.0
    mexma.save_json(path, unit)
    with pytest.raises(ValueError, match="checkpoints disagree"):
        pdf.manuscript_rows(output)
    assert "-- & --" in pdf.additional_rows(output, summary["tau"])[Path("sections/mexma_de.tex")]
    unit["deletion"].pop()
    mexma.save_json(path, unit)
    with pytest.raises(ValueError, match="Incomplete deletion grid"):
        pdf.additional_rows(output, summary["tau"])
    manifest = json.loads((output / "manifest.json").read_text())
    mexma.save_json(output / "manifest.json", dict(manifest, limit=32))
    with pytest.raises(ValueError, match="full MEXMA evaluation"):
        pdf.manuscript_rows(output)


@pytest.mark.skipif(not shutil.which("latexmk") or not shutil.which("pdftotext"),
                    reason="Requires the manuscript TeX toolchain and pdftotext")
def test_pdf_has_nine_baseline_rows(fixture_run, tmp_path, monkeypatch):
    _, output, _ = fixture_run
    manuscript = tmp_path / "paper"
    shutil.copytree(pdf.ROOT / "manuscript", manuscript)
    pdf.update(output, manuscript)
    rendered = subprocess.check_output(["pdftotext", "-layout", str(manuscript / "main.pdf"), "-"])
    # A methods sentence also names MEXMA-NN. Count only rows with a numeric cell.
    assert len(re.findall(rb"MEXMA-NN\s+[\d-]", rendered)) == 9

    assert b"E5-base-NN" not in rendered and b"E5-LI-NN" not in rendered
    assert b"full(e5)" in rendered

    old_pdf = (manuscript / "main.pdf").read_bytes()
    (manuscript / pdf.ROW).write_text("% previous row\\n")
    prox = manuscript / "sections/mexma_prox.tex"
    prox.unlink()
    replace = Path.replace

    def fail_pdf_replace(path, target):
        if target == manuscript / "main.pdf":
            raise PermissionError("PDF locked by viewer")
        return replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_pdf_replace)
    with pytest.raises(PermissionError, match="locked"):
        pdf.update(output, manuscript)
    assert (manuscript / pdf.ROW).read_text() == "% previous row\\n"
    assert not prox.exists()
    assert (manuscript / "main.pdf").read_bytes() == old_pdf


def test_next_publish_restores_rows_after_process_interruption(tmp_path, monkeypatch):
    ms, stage = tmp_path / "paper", tmp_path / "build" / "paper"
    paths = [pdf.ROW, nn_pdf.provenance_path("mexma"), Path("main.pdf")]
    for folder in (ms, stage):
        (folder / "sections").mkdir(parents=True)
    (ms / paths[0]).write_bytes(b"old row")
    (ms / paths[-1]).write_bytes(b"old PDF")
    for path in paths:
        (stage / path).write_bytes(b"new")
    replace = Path.replace

    def interrupt_pdf(path, target):
        if target == ms / "main.pdf":
            raise SystemExit
        return replace(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", interrupt_pdf)
        with pytest.raises(SystemExit):
            nn_pdf.install_publication(ms, stage, paths)
    assert (ms / paths[0]).read_bytes() == b"new"
    # Recovery runs under the lock, even when the next publication fails its own validation.
    with pytest.raises(FileNotFoundError):
        pdf.update(tmp_path / "absent-results", ms)
    assert (ms / paths[0]).read_bytes() == b"old row"
    assert not (ms / paths[1]).exists()
    assert (ms / paths[-1]).read_bytes() == b"old PDF"
    assert not (ms / nn_pdf.JOURNAL).exists()


def test_concurrent_publish_waits_for_complete_rows(fixture_run, tmp_path, monkeypatch):
    _, results, _ = fixture_run
    ms = tmp_path / "paper"
    (ms / "sections").mkdir(parents=True)
    first_row_installed, second_waiting = Event(), Event()
    replace, file_lock = Path.replace, nn_pdf.FileLock

    def pause_after_first_row(src, target):
        result = replace(src, target)
        if target == ms / pdf.ROW:
            first_row_installed.set()
            assert second_waiting.wait(10)
        return result

    def lock(path):
        if first_row_installed.is_set():
            second_waiting.set()
        return file_lock(path)

    def fake_latex(command, cwd, check):
        inputs = [p.relative_to(cwd).as_posix() for p in sorted((cwd / "sections").glob("*.tex"))]
        (cwd / "main.fls").write_text("\n".join("INPUT " + p for p in inputs))
        (cwd / "main.pdf").write_text(str(len(inputs)))

    monkeypatch.setattr(Path, "replace", pause_after_first_row)
    monkeypatch.setattr(nn_pdf, "FileLock", lock)
    monkeypatch.setattr(nn_pdf.shutil, "which", lambda _: "latexmk")
    monkeypatch.setattr(nn_pdf.subprocess, "run", fake_latex)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(pdf.update, results, ms)
        assert first_row_installed.wait(10)
        second = pool.submit(pdf.update, results, ms)
        first.result(timeout=15)
        second.result(timeout=15)
    assert (ms / "main.pdf").read_text() == "9"


def test_pdf_validation_rejects_smoke_incomplete_wrong_checkpoint_and_mixed(fixture_run, tmp_path):
    _, results, _ = fixture_run

    def clone_results(name):
        dest = tmp_path / name
        shutil.copytree(results, dest)
        return dest

    # Reject smoke run (limit != None).
    d = clone_results("smoke")
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    mexma.save_json(d / "manifest.json", dict(m, limit=32))
    with pytest.raises(ValueError, match="full MEXMA evaluation"):
        pdf.manuscript_rows(d)

    # Reject wrong revision / wrong model / wrong max_length.
    for field, bad_val in [
        ("revision", "0" * 40),
        ("model", "intfloat/multilingual-e5-large"),
        ("max_length", 512),
    ]:
        d = clone_results(f"bad_{field}")
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        mexma.save_json(d / "manifest.json", dict(m, **{field: bad_val}))
        with pytest.raises(ValueError, match="full MEXMA evaluation"):
            pdf.manuscript_rows(d)

    # Reject incomplete main grid (missing seed in per_seed.csv).
    d = clone_results("incomplete_main")
    df = pd.read_csv(d / "per_seed.csv").iloc[:-1]
    df.to_csv(d / "per_seed.csv", index=False)
    with pytest.raises(ValueError, match="12 distinct MEXMA runs"):
        pdf.manuscript_rows(d)

    # Reject mixed-run dev.json (manifest_sha256 mismatch even with updated summary dev_sha256).
    d = clone_results("mixed_dev")
    dev = json.loads((d / "dev.json").read_text(encoding="utf-8"))
    dev["manifest_sha256"] = "f" * 64
    mexma.save_json(d / "dev.json", dev)
    with pytest.raises(ValueError, match="dev.json"):
        pdf.manuscript_rows(d)

    # Reject mixed-run main checkpoint (tampered global-ar-1.json).
    d = clone_results("mixed_main")
    unit = json.loads((d / "global-ar-1.json").read_text(encoding="utf-8"))
    unit["manifest_sha256"] = "a" * 64
    mexma.save_json(d / "global-ar-1.json", unit)
    with pytest.raises(ValueError, match="Main run checkpoints disagree"):
        pdf.manuscript_rows(d)

    # Reject tampered extra checkpoint and verify '-- & --' when no tau meets <=5% FL.
    d = clone_results("tampered_extra")
    path = d / "extra-Eurolingua__mmlux-de.json"
    unit = json.loads(path.read_text(encoding="utf-8"))
    for point in unit["curve"]:
        point["false_link"] = 1.0
    mexma.save_json(path, unit)
    with pytest.raises(ValueError, match="checkpoints disagree"):
        pdf.manuscript_rows(d)
    tau = json.loads((d / "dev.json").read_text(encoding="utf-8"))["tau"]
    assert "-- & --" in pdf.additional_rows(d, tau)[Path("sections/mexma_de.tex")]
    unit["deletion"].pop()
    mexma.save_json(path, unit)
    with pytest.raises(ValueError, match="Incomplete deletion grid"):
        pdf.additional_rows(d, tau)
