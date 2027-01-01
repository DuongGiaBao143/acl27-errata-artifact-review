"""Run the same checks as the standalone reproducibility package."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[2] / "release/reproduce/review_checks.py"),
                   run_name="__main__")
