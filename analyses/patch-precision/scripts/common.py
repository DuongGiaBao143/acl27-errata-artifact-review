"""Shared helpers: run the shipped linters in process on a hash-checked snapshot and diff their patched output."""

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CODE = PROJECT_ROOT / "artifact" / "code"
RESULTS = Path(__file__).resolve().parents[1] / "results"
ROW = "_original_row"
sys.path.insert(0, str(CODE))


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Snapshot:
    """Snapshot `artifact/` directory whose files are checked against the sibling SHA256SUMS.txt before use."""

    def __init__(self, artifact):
        self.artifact = Path(artifact).resolve()
        sums = self.artifact.parent / "SHA256SUMS.txt"
        self.hashes = dict(reversed(line.split(None, 1)) for line in sums.read_text(encoding="utf-8").splitlines())
        self.hashes = {k.strip(): v for k, v in self.hashes.items()}
        self.used = {}

    def file(self, name):
        path = self.artifact / name
        digest = sha256(path)
        if self.hashes.get(f"artifact/{name}") != digest:
            raise ValueError(f"Snapshot checksum mismatch for {name}")
        self.used[name] = digest
        return path


def lint(module, argv):
    """Run a linter's main() with the snapshot as ROOT and return (exit code, stdout)."""
    out = io.StringIO()
    with patch.object(sys, "argv", [module.__file__, *map(str, argv)]), contextlib.redirect_stdout(out):
        try:
            module.main()
            code = 0
        except SystemExit as e:
            code = e.code
    if code not in (0, 1):
        raise RuntimeError(f"{module.__name__} failed: {out.getvalue()}")
    return code, out.getvalue()


def json_rows(frame):
    """Rows as the JSON the CLIs write, so before/after compare under one serialization."""
    return [json.loads(line) for line in frame.to_json(orient="records", lines=True, force_ascii=False,
                                                       default_handler=str).split("\n") if line]


def diff(before, patched_path):
    """Map each original row index to its changed fields ({} if unchanged, None if dropped)."""
    old = {r[ROW]: r for r in json_rows(before)}
    seen, changes = set(), {}
    with open(patched_path, encoding="utf-8") as f:
        for line in f:
            new = json.loads(line)
            i = new[ROW]
            if i in seen or i not in old:
                raise ValueError(f"Duplicated or unknown row {i} in patched output")
            seen.add(i)
            fields = {k: (old[i].get(k), new.get(k)) for k in set(old[i]) | set(new) if old[i].get(k) != new.get(k)}
            if fields:
                changes[i] = fields
    changes.update({i: None for i in old if i not in seen})
    return changes


def write_csv(path, rows, columns=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False, lineterminator="\n")
