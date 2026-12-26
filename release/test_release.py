import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_release as br  # noqa: E402

M = br.load_manifest()


def test_shipped_manifest_is_clean():
    assert br.problems(M) == []


def test_manifest_is_explicit_and_code_only():
    assert all(not any(c in e["src"] + e["dst"] for c in "*?[]") for e in M["files"])
    assert {Path(e["src"]).suffix for e in M["files"]} <= {".py", ".md", ".txt", ".json", ".jsonl", ".csv", ""}
    for e in M["files"]:
        if e["dst"].endswith(".csv"):
            assert e["dst"].startswith("study/")
        if e["dst"].endswith(".json"):
            assert e["dst"].startswith(("study/", "reproduce/"))
    assert not any(e["dst"].endswith(".pdf") or e["dst"].startswith(("data/", "results/", "paper")) for e in M["files"])


def test_build_contents_are_exactly_the_manifest(tmp_path):
    z = br.build(M, tmp_path / "r.zip")
    with zipfile.ZipFile(z) as f:
        names = set(f.namelist())
    expected = {M["name"] + "/" + e["dst"] for e in M["files"]} | {M["name"] + "/SHA256SUMS.txt"}
    assert names == expected
    assert br.build(M, tmp_path / "r2.zip").read_bytes() == z.read_bytes()  # deterministic


@pytest.mark.parametrize("src,text,fragment", [
    ("data/items/x.py", "x = 1\n", "denied path part"),
    ("notes.parquet", "x", "not allowed"),
    ("a/*.py", "x = 1\n", "globs"),
    ("tool.py", "p = 'C:\\\\Users\\\\someone\\\\file'\n", "denied pattern"),
    ("tool.py", "k = 'hf_" + "a" * 30 + "'\n", "denied pattern"),
])
def test_rejects_unsafe_entries(tmp_path, src, text, fragment):
    target = tmp_path / src
    if "*" not in src:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    lic = tmp_path / "LICENSE"
    lic.write_text("MIT\n", encoding="utf-8")
    m = dict(M, files=[{"src": "LICENSE", "dst": "LICENSE"}, {"src": src, "dst": "out/" + Path(src).name}])
    assert any(fragment in p for p in br.problems(m, tmp_path))


def test_license_required(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    m = dict(M, files=[{"src": "a.py", "dst": "a.py"}])
    assert any("LICENSE" in p for p in br.problems(m, tmp_path))


def test_unlisted_files_never_shipped(tmp_path):
    (tmp_path / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (tmp_path / "extra.py").write_text("x = 1\n", encoding="utf-8")
    m = dict(M, files=[{"src": "LICENSE", "dst": "LICENSE"}])
    with zipfile.ZipFile(br.build(m, tmp_path / "o.zip", tmp_path)) as f:
        assert not any("extra" in n for n in f.namelist())

@pytest.mark.parametrize("dst", [
    "/abs.py", "C:/staging/leak.py", "a/../leak.py", "review/notes.md",
    "out.log", "main.fls", "main.fdb_latexmk", "sha256sums.txt", "license",
])
def test_rejects_invalid_destination(dst):
    files = [*M["files"], {"src": "release/README.md", "dst": dst}]
    assert br.problems(dict(M, files=files))


def test_rejects_directory_escape_in_prefix():
    assert br.problems(dict(M, name="../bad"))
