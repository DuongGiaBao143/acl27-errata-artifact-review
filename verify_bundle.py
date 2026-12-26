"""Verify SHA-256 checksums for the files in this review package."""
from hashlib import sha256
from pathlib import Path


def verify(root):
    manifest = root / "SHA256SUMS.txt"
    names = set()
    for row in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = row.split("  ", 1)
        relative = Path(name)
        path = (root / relative).resolve()
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or not path.is_relative_to(root)
            or name in names
            or path == manifest
        ):
            raise SystemExit(f"Invalid manifest path: {name}")
        if not path.is_file():
            raise SystemExit(f"Missing: {name}")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Checksum mismatch: {name}")
        names.add(name)
    return len(names)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(f"Review package: {verify(root)} checksums matched")
    print(f"Submission snapshot: {verify(root / 'submission-snapshot')} checksums matched")
