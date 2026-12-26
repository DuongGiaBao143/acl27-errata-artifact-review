"""Private scratch paths for fetching and replaying archived responses."""
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("ERRATA_EXTERNAL_CACHE", str(Path(tempfile.gettempdir()) / "errata-external-key-replays")))
OUTPUT = Path(os.environ.get("ERRATA_EXTERNAL_OUTPUT", str(CACHE / "output")))
(OUTPUT / "cmimc").mkdir(parents=True, exist_ok=True)
