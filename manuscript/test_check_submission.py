"""Regression tests for the review PDF and body page limit.

  uv run --no-project --with "pypdf>=5" --with pytest python -m pytest -q manuscript/test_check_submission.py
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_submission as cs  # noqa: E402

needs_latexmk = pytest.mark.skipif(not shutil.which("latexmk"), reason="latexmk not installed")

TEX = ("\\pdfinfoomitdate=1\n\\pdftrailerid{}\n\\documentclass{article}\n"
       "\\begin{document}\n\\input{sections/body}\n\\end{document}\n")


def manuscript(root, body):
    (root / "sections").mkdir(parents=True, exist_ok=True)
    (root / "main.tex").write_text(TEX, encoding="utf8")
    (root / "sections/body.tex").write_text(body, encoding="utf8")
    return root


def test_no_forced_break_before_limitations():
    source = (cs.HERE / "main.tex").read_text(encoding="utf8")
    assert re.search(r"\\input\{sections/09_conclusion\}\s*\\input\{sections/10_limitations\}", source)


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="pdftotext not installed")
def test_two_column_review_pdf():
    text = subprocess.check_output(["pdftotext", "-l", "9", "-enc", "UTF-8",
                                    str(cs.HERE / "main.pdf"), "-"]).decode()
    assert cs.limitations_page(text) <= 9


@pytest.mark.parametrize("prefix", ["", "630\n\n", "630 ", "630\r\n631\r\n"])
def test_natural_break_after_page_eight(prefix):
    assert cs.limitations_page("body\f" * 8 + prefix + "Limitations\n") == 9


def test_right_column_heading_after_body_text():
    page = "Left column.\n\nDiscussion and Conclusion\nLast body line.\n629\nLimitations 630\n"
    assert cs.limitations_page("body\f" * 7 + page) == 8


@pytest.mark.parametrize("spill", ["629\nOne more line.\n", "Left column.\n630\n", "body\f"])
def test_reject_overflow(spill):
    with pytest.raises(ValueError, match="spills past page 8"):
        cs.limitations_page("body\f" * 8 + spill + "Limitations\n")


def test_prose_is_not_a_heading():
    with pytest.raises(ValueError, match="Missing Limitations"):
        cs.limitations_page("See Limitations below.\nLimitations of our analysis include sampling.")


@needs_latexmk
def test_rebuild_matches_current_pdf_and_rejects_stale_one(tmp_path):
    source = manuscript(tmp_path / "src", "Old text.")
    old, _ = cs.fresh_build(source, tmp_path)
    assert cs.fresh_build(source, tmp_path)[0] == old  # deterministic
    manuscript(source, "New text.")
    (source / "main.pdf").write_bytes(old)  # stale PDF with a fresh mtime
    new, logs = cs.fresh_build(source, tmp_path)
    assert new != old
    assert "Output written on main.pdf" in logs["log"]
    assert (source / "main.pdf").read_bytes() == old  # the checkout is untouched
    assert [p.name for p in tmp_path.iterdir()] == ["src"]


@needs_latexmk
def test_failed_rebuild_is_reported(tmp_path):
    source = manuscript(tmp_path / "src", "\\undefinedcommand")
    with pytest.raises(SystemExit, match="Fresh rebuild failed"):
        cs.fresh_build(source, tmp_path)


@needs_latexmk
@pytest.mark.parametrize("inside", [".", "sections"])
def test_build_dir_inside_source_is_refused(tmp_path, inside):
    source = manuscript(tmp_path / "src", "Text.")
    before = sorted(source.rglob("*"))
    with pytest.raises(SystemExit, match="must be outside"):
        cs.fresh_build(source, source / inside)
    assert sorted(source.rglob("*")) == before
