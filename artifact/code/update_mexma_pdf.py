"""Build the manuscript with the completed MEXMA benchmark rows."""
import argparse
from pathlib import Path

import nn_pdf

ROOT = nn_pdf.ROOT
CONFIG = nn_pdf.MEXMA_PDF_CONFIG
ROW = Path("sections/mexma_row.tex")


def percentage(value):
    return nn_pdf.percentage(value)


def result_row(values, indent=False):
    return nn_pdf.result_row(CONFIG.spec.display_name, values, indent=indent)


def table_row(results):
    return nn_pdf.table_row(Path(results), CONFIG)


def additional_rows(results, tau):
    return nn_pdf.additional_rows(Path(results), tau, CONFIG)


def manuscript_rows(results):
    return nn_pdf.manuscript_rows(Path(results), CONFIG)


def update(results, manuscript):
    nn_pdf.update_manuscript(Path(results), Path(manuscript))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results",
        type=Path,
        default=ROOT / CONFIG.default_results_rel,
        help="Completed MEXMA-NN full/ results directory",
    )
    args = parser.parse_args()
    update(args.results, ROOT / "manuscript")
