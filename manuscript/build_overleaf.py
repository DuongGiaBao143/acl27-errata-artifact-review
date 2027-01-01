"""Package the inputs to the last latexmk build and test an isolated rebuild."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent


def inputs():
    files = {"main.tex", "refs.bib", "acl.sty", "acl_natbib.bst"}
    for line in (HERE / "main.fls").read_text(encoding="utf-8").splitlines():
        if not line.startswith("INPUT "):
            continue
        path = (HERE / line[6:]).resolve()
        if not path.is_relative_to(HERE):
            continue
        name = path.relative_to(HERE).as_posix()
        if re.fullmatch(r"sections/[\w-]+\.tex|figures/[\w-]+\.pdf", name):
            files.add(name)
    if not any(name.startswith("sections/") for name in files):
        raise SystemExit("Run latexmk -pdf main.tex in manuscript first.")
    return sorted(files)


def build(out):
    if out.suffix.lower() != ".zip":
        raise SystemExit("Choose a .zip destination.")
    with TemporaryDirectory() as temp:
        work = Path(temp) / "sources"
        archive = Path(temp) / "sources.zip"
        with ZipFile(archive, "w") as z:
            for name in inputs():
                raw = (HERE / name).read_bytes()
                if not name.endswith(".pdf"):
                    raw = raw.replace(b"\r\n", b"\n")
                z.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(archive) as z:
            z.extractall(work)
            count = len(z.namelist())
        process = subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=work, capture_output=True,
        )
        if process.returncode:
            raise SystemExit((process.stdout + process.stderr).decode(errors="replace")[-2000:])
        pdf = (work / "main.pdf").read_bytes()
        if pdf != (HERE / "main.pdf").read_bytes():
            raise SystemExit("Extracted sources produced a different PDF. Rebuild the original first.")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(archive.read_bytes())
        print(f"{count} source files. Identical rebuilt PDF, SHA-256 {sha256(pdf).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
