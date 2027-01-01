"""Check a fresh review build. The manuscript submission consists of main.pdf only.

The checker rebuilds the sources from clean in a temporary directory and requires main.pdf to be
byte-identical to that build (main.tex omits PDF dates and IDs). Run it with the TeX installation
that built main.pdf. Set --build-dir (or TEMP/TMPDIR) to choose where the rebuild happens."""
import argparse
import csv
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote

from pypdf import PdfReader


HERE = Path(__file__).resolve().parent


def masked_repos(archive):
    """Mirror the individual-owner rule in artifact/code/display_names.py."""
    owners = json.loads((archive / "data/xfam/owner_types.json").read_text(encoding="utf8"))
    with (archive / "results/xfam_table_copies.csv").open(encoding="utf8", newline="") as f:
        return {r["repo"] for r in csv.DictReader(f)
                if "/" in r["repo"] and owners.get(r["repo"].split("/")[0]) == "user"
                and r["downloads_30d"] and float(r["downloads_30d"]) < 1000}


def compact(text):
    return re.sub(r"[\s\u00ad]", "", unquote(text)).casefold()


def fresh_build(source, parent=None):
    """Build source/main.tex from clean in a temporary copy; return the PDF bytes and build records."""
    with tempfile.TemporaryDirectory(prefix="pdfcheck-", dir=parent) as tmp:
        if Path(tmp).resolve().is_relative_to(Path(source).resolve()):
            raise SystemExit("The temporary build directory (--build-dir or TEMP) must be outside " + str(source))
        work = Path(tmp) / "manuscript"
        outputs = ("aux", "bbl", "blg", "fdb_latexmk", "fls", "log", "out", "pdf", "synctex.gz", "toc")
        shutil.copytree(source, work, ignore=shutil.ignore_patterns(*("main." + e for e in outputs)))
        run = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                             cwd=work, capture_output=True)
        if run.returncode:
            tail = (run.stdout + run.stderr).decode(errors="replace")[-2000:]
            raise SystemExit("Fresh rebuild failed:\n" + tail)
        # A build without citations writes no .bbl/.blg; the reference check in check() still fails on that.
        records = {e: work / ("main." + e) for e in ("log", "blg", "aux", "bbl")}
        logs = {e: f.read_text(encoding="utf8", errors="replace") if f.exists() else "" for e, f in records.items()}
        return (work / "main.pdf").read_bytes(), logs


def limitations_page(text):
    """Locate the standalone heading in column reading order, preserving physical page breaks."""
    for number, page in enumerate(text.split("\f"), 1):
        heading = re.search(r"^[ \t]*(?:\d+[ \t]+)?Limitations(?:[ \t]+\d+)?[ \t\r]*$", page, re.M)
        if not heading:
            continue
        if number > 9 or (number == 9 and re.search(r"[^\s\d]", page[:heading.start()])):
            raise ValueError("Body text spills past page 8")
        return number
    raise ValueError("Missing Limitations heading")


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True, help="Private artifact/ directory")
    parser.add_argument("--omit", action="append", default=[], help="Additional private name or ID")
    parser.add_argument("--build-dir", type=Path, help="Existing directory for the temporary rebuild")
    args = parser.parse_args()
    pdf = HERE / "main.pdf"
    reader = PdfReader(pdf)
    raw = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"]).decode()
    pages = [page for page in raw.split("\f") if page.strip()]
    errors = []

    def require(ok, reason):
        if not ok:
            errors.append(reason)

    built, logs = fresh_build(HERE, args.build_dir)
    log, blg, aux, bbl = (logs[e] for e in ("log", "blg", "aux", "bbl"))
    require(pdf.read_bytes() == built, "main.pdf differs from a fresh build of the current sources")
    require(len(pages) == len(reader.pages), "Blank or unreadable page")
    require(f"Output written on main.pdf ({len(pages)} pages" in log, "Build log mismatch")
    for path in (HERE / "main.tex", HERE / "refs.bib", *HERE.glob("sections/*.tex"),
                 *HERE.glob("figures/**/*.pdf")):
        require(path.stat().st_mtime <= pdf.stat().st_mtime, "Rebuild after editing " + path.name)
    require(not re.search(r"Overfull|undefined (references|citations)|multiply defined|Rerun to get|^!",
                          log, re.I | re.M), "Check LaTeX log")
    require(not re.search(r"^Warning--|error message", blg, re.M), "Check BibTeX log")
    cites = {k.strip() for group in re.findall(r"\\citation\{([^}]+)\}", aux) for k in group.split(",")}
    refs = re.findall(r"\\bibcite\{([^}]+)\}", aux)
    require(cites and cites == set(refs) and len(refs) == len(cites) == bbl.count(r"\bibitem"),
            "Missing, duplicate or unused references")
    require("??" not in raw, "Unresolved cross-reference")
    require(not re.search(r"\b(?:TBD|TODO|FIXME)\b", raw), "Unfinished placeholder")
    require(not re.search(r"\b(?:AVID|Crossmark|t1|t2)\b", raw), "Review legacy citation or label")
    # -layout can merge a right-column heading with unrelated prose in the left column.
    body = subprocess.check_output(["pdftotext", "-l", "9", "-enc", "UTF-8", str(pdf), "-"]).decode()
    require("Discussion and Conclusion" in "\n".join(body.split("\f")[:8]),
            "Missing Discussion and Conclusion in the first eight pages")
    start = None
    try:
        start = limitations_page(body)
        require(start == 9, "Limitations must start on page 9")
    except ValueError as exc:
        errors.append(str(exc))

    links = set()
    for page in reader.pages:
        for annotation in page.get("/Annots", []):
            action = annotation.get_object().get("/A")
            if action:
                require(action.get_object().get("/S") not in ("/Launch", "/GoToR"),
                        "Unexpected local or external file link in PDF")
                links.add(str(action.get_object().get("/URI", "")))
    require("Anonymous ACL submission" in pages[0] and not (reader.metadata or {}).get("/Author"),
            "Check anonymous author block and metadata")
    require(not reader.attachments, "Unexpected embedded files")
    surface = "\n".join([raw, str(reader.metadata), *links])
    require(not re.search(r"file:/|[\\/]Users[\\/]|/home/|chatgpt\.com/|claude\.ai/|mailto:|"
                          r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", unquote(surface), re.I),
            "Check local paths, contacts or chat links")
    ids = masked_repos(args.archive)
    require(ids, "No masked repositories found in supplied archive")
    flat = compact(surface)
    require(not any(compact(s) in flat for s in [*ids, *args.omit] if s.strip()),
            "Private identifier found in PDF")
    print(f"{len(pages)} pages, Limitations {start}, {len(cites)} citation keys, "
          f"{len(links - {''})} URIs, {len(ids)} masked repositories checked")
    if errors:
        raise SystemExit("\n".join(errors))
    print("PDF checks passed. Review figures and any identities not supplied separately.")


if __name__ == "__main__":
    check()
