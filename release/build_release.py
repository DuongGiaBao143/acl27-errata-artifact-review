#!/usr/bin/env python
"""Build the code-only release ZIP from release/manifest.json.

Only files listed explicitly in the manifest are packed; nothing is discovered by walking directories.
Every entry is checked against the manifest's deny lists (path parts, suffixes, content patterns) and the build
fails instead of skipping. The ZIP is deterministic (fixed timestamps, sorted entries).

  python release/build_release.py --check            # validate only
  python release/build_release.py --out dist/errata-lint-code.zip
"""
import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = Path(__file__).resolve().with_name("manifest.json")
EPOCH = (2026, 1, 1, 0, 0, 0)


def load_manifest(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def problems(manifest, repo=REPO):
    """Return a list of human-readable violations; empty means the manifest is safe to build."""
    out, seen = [], {"sha256sums.txt"}
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", manifest["name"]):
        out.append("Invalid archive root")
    deny_parts = {p.lower() for p in manifest["denied_path_parts"]}
    deny_suf = {s.lower() for s in manifest["denied_suffixes"]}
    allow_suf = set(manifest["allowed_suffixes"])
    patterns = [re.compile(p) for p in manifest["denied_content_regex"]]
    for entry in manifest["files"]:
        src, dst = entry["src"], entry["dst"]
        if any(not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path)
               or any(part in (".", "..") or part.endswith(".") for part in path.split("/"))
               for path in (src, dst)):
            out.append(f"{src}: globs, absolute paths and '..' are not allowed")
            continue
        if dst.casefold() in seen:
            out.append(f"{dst}: duplicate destination")
        seen.add(dst.casefold())
        for label, path in (("src", src), ("dst", dst)):
            bad = deny_parts & {x.lower() for x in Path(path).parts[:-1]}
            if bad:
                out.append(f"{label} {path}: denied path part {sorted(bad)}")
            suffix = Path(path).suffix.lower()
            if suffix in deny_suf or suffix not in allow_suf:
                out.append(f"{path}: suffix {suffix!r} not allowed")
        f = repo / src
        if any(part.is_symlink() or getattr(part, "is_junction", lambda: False)()
               for part in (f, *f.parents[:len(Path(src).parts)-1])):
            out.append(f"{src}: linked inputs are not allowed")
            continue
        if not f.is_file():
            out.append(f"{src}: missing")
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            out.append(f"{src}: expected UTF-8 text")
            continue
        for pat in patterns:
            if pat.search(text):
                out.append(f"{src}: content matches denied pattern {pat.pattern!r}")
    if not any(e["src"] == e["dst"] == "LICENSE" for e in manifest["files"]):
        out.append("LICENSE must be listed")
    return out


def build(manifest, out_zip, repo=REPO):
    bad = problems(manifest, repo)
    if bad:
        raise SystemExit("release manifest rejected:\n  " + "\n  ".join(bad))
    prefix = manifest["name"] + "/"
    sums = []
    out_zip = Path(out_zip)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for entry in sorted(manifest["files"], key=lambda e: e["dst"]):
            data = (repo / entry["src"]).read_bytes().replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(prefix + entry["dst"], EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {entry['dst']}")
        info = zipfile.ZipInfo(prefix + "SHA256SUMS.txt", EPOCH)
        info.external_attr = 0o644 << 16
        z.writestr(info, "\n".join(sums) + "\n")
    return out_zip


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=str(MANIFEST))
    ap.add_argument("--out", help="output ZIP path")
    ap.add_argument("--check", action="store_true", help="validate the manifest and exit")
    a = ap.parse_args(argv)
    manifest = load_manifest(a.manifest)
    if a.check or not a.out:
        bad = problems(manifest)
        print("\n".join(bad) if bad else f"manifest ok: {len(manifest['files'])} files")
        return 1 if bad else 0
    print(build(manifest, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
