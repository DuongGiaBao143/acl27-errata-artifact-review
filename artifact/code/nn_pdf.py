"""Validate standalone NN results and publish LaTeX rows and PDF with crash recovery."""
import hashlib
import json
import math
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from filelock import FileLock

from eval_mexma import SPEC as MEXMA_SPEC
from nn_baseline import (
    BaselineSpec,
    Checkpoints,
    GRID,
    INPUTS,
    REGIMES,
    SWEEP_GRID,
    TEST,
    digest,
    select_threshold,
    sweep,
)

ROOT = Path(__file__).resolve().parents[2]
ROW_SUFFIXES = (
    "row",
    "prox",
    "sw",
    "de",
    "zh",
    "random20",
    "random50",
    "random90",
    "subject20",
)


@dataclass(frozen=True)
class BaselinePdfConfig:
    """Validation and TeX emission profile for a standalone NN baseline."""

    short_name: str
    spec: BaselineSpec
    tex_prefix: str

    @property
    def default_results_rel(self):
        return Path("artifact/results") / self.spec.result_dir / "full"


MEXMA_PDF_CONFIG = BaselinePdfConfig("MEXMA", MEXMA_SPEC, "mexma")


def row_paths(tex_prefix):
    """Return the nine manuscript-relative generated TeX row paths for a baseline."""
    return tuple(Path(f"sections/{tex_prefix}_{suffix}.tex") for suffix in ROW_SUFFIXES)


def percentage(value):
    """Format a [0, 1] fraction as a one-decimal percentage, or '--' if None."""
    if value is None:
        return "--"
    if isinstance(value, bool) or not (0 <= value <= 1):
        raise ValueError(f"Invalid fraction {value}")
    return f"{100 * value:.1f}"


def result_row(display_name, values, indent=False):
    """Render one LaTeX table row for a standalone NN baseline."""
    label = rf"\quad {display_name}" if indent else display_name
    return " & ".join([label, *values]) + r" \\" + "\n"


def table_row(results, config):
    """Validate main Table 14 results and render the baseline's summary row."""
    manifest = json.loads((results / "manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
    strict = config.spec.strict_checkpoints or "run_id" in manifest
    grid = {(copy, cfg, seed) for copy, cfg in TEST for seed in range(3)}
    manifest_test = manifest.get("test", [])
    bad_manifest = (
        manifest.get("limit") is not None
        or manifest.get("model") != config.spec.model
        or manifest.get("revision") != config.spec.revision
        or len(manifest_test) != len(TEST)
        or {tuple(t) for t in manifest_test} != set(TEST)
        or manifest.get("seeds") != [0, 1, 2]
        or any(manifest.get(k) != v for k, v in config.spec.extra_manifest)
    )
    if strict or "max_length" in manifest:
        bad_manifest = bad_manifest or manifest.get("max_length") != config.spec.max_length
    if strict or "thresholds" in manifest:
        bad_manifest = bad_manifest or manifest.get("thresholds") != list(GRID)
    if strict or "method" in manifest:
        bad_manifest = bad_manifest or manifest.get("method") != config.spec.method
    if bad_manifest:
        raise ValueError(f"Expected a full {config.short_name} evaluation on all four test configurations.")

    runs = pd.read_csv(results / "per_seed.csv")
    if (
        len(runs) != len(grid)
        or set(zip(runs["copy"], runs.config, runs.seed)) != grid
        or summary.get("method") != config.spec.method
        or not runs.method.eq(config.spec.method).all()
        or summary.get("n_runs") != len(grid)
        or not runs.tau.eq(summary.get("tau")).all()
    ):
        raise ValueError(f"Expected 12 distinct {config.short_name} runs at the frozen dev threshold.")
    n = int(runs.n_pred.sum())
    metrics = {
        "P_pooled": (runs.P * runs.n_pred).sum() / n if n else None,
        "R": runs.R.mean(),
        "F1": runs.F1.mean(),
        "FL": runs.false_link_rate_on_deleted.mean(),
        "ans": runs.ans_map_acc.mean() if runs.ans_map_acc.notna().any() else None,
    }
    if n != summary.get("n_pred"):
        raise ValueError("Prediction count disagrees with per_seed.csv")
    cells = [config.spec.display_name]
    for key, expected in metrics.items():
        value = summary.get(key)
        if value is None or expected is None:
            if value is not expected:
                raise ValueError(f"Missing or inconsistent metric: {key}")
        elif isinstance(value, bool) or not (0 <= value <= 1 and math.isclose(value, expected, abs_tol=1e-12)):
            raise ValueError(f"Metric disagrees with per_seed.csv: {key}")
        hidden = key in ("P_pooled", "ans") and n < 30
        cells.append("--" if hidden or value is None else f"{100 * value:.1f}")
    return " & ".join(cells) + r" \\" + "\n"


def _validate_extra_record(row, keys):
    for key in keys:
        val = row.get(key)
        if isinstance(val, bool) or val is None or not (0 <= val <= 1):
            raise ValueError(f"Invalid metric {key}={val}")


def additional_rows(results, tau, config):
    """Validate Table 14 ProX and Table 15 sweep/deletion checkpoints and render 8 TeX rows."""
    rows = {}
    deletions = []
    manifest_hash = digest(results / "manifest.json")
    for copy, cfg in [("prox", "fr"), *sweep.SWEEP]:
        unit = json.loads((results / f"extra-{copy}-{cfg}.json").read_text(encoding="utf-8"))
        if unit.get("manifest_sha256") != manifest_hash:
            raise ValueError(f"{copy}/{cfg} belongs to a different evaluation")
        if (unit.get("copy"), unit.get("config"), unit.get("seed"), unit.get("tau")) != (copy, cfg, 0, tau):
            raise ValueError(f"Incorrect configuration or threshold for {copy}/{cfg}")
        if copy == "prox":
            data = unit["row"]
            rows["prox"] = result_row(
                config.spec.display_name,
                [percentage(data[k]) for k in ("P", "R", "F1", "false_link_rate_on_deleted", "ans_map_acc")],
            )
            continue
        curve = pd.DataFrame(unit["curve"])
        if list(curve.tau) != list(SWEEP_GRID):
            raise ValueError(f"Incomplete threshold sweep for {copy}/{cfg}")
        for point in unit["curve"]:
            _validate_extra_record(point, ("R", "F1", "false_link"))
            if point["P"] is not None:
                _validate_extra_record(point, ("P",))
        at_df = curve.loc[curve.tau == tau]
        if at_df.empty:
            raise ValueError(f"Frozen dev threshold {tau} missing from sweep curve for {copy}/{cfg}")
        at = at_df.iloc[0]
        eligible = curve[curve.false_link <= 0.05].sort_values(["R", "P"], ascending=False, kind="mergesort")
        t5, recall = "--", "--"
        if not eligible.empty:
            t5 = f"{eligible.iloc[0].tau:.2f}"
            recall = percentage(eligible.iloc[0].R)
        rows[cfg] = result_row(
            config.spec.display_name,
            [percentage(at.F1), percentage(curve.F1.max()), t5, recall],
            indent=True,
        )
        block = unit["deletion"]
        if sorted((r["regime"], r["seed"]) for r in block) != sorted(
            (regime, seed) for regime in REGIMES for seed in range(3)
        ):
            raise ValueError(f"Incomplete deletion grid for {copy}/{cfg}")
        for r in block:
            _validate_extra_record(r, ("R", "F1", "false_link"))
            if int(r["n_pred"]) < 0 or int(r["n_tp"]) < 0:
                raise ValueError(f"Negative prediction counts in deletion grid for {copy}/{cfg}")
        deletions.extend({k: r[k] for k in ("regime", "n_pred", "n_tp", "R", "F1", "false_link")} for r in block)
    for regime, group in pd.DataFrame(deletions).groupby("regime"):
        precision = group.n_tp.sum() / max(1, group.n_pred.sum())
        rows[regime] = result_row(
            config.spec.display_name,
            [percentage(v) for v in (precision, group.R.mean(), group.F1.mean(), group.false_link.mean())],
            indent=True,
        )
    return {Path(f"sections/{config.tex_prefix}_{key}.tex"): row for key, row in rows.items()}


def _validate_main_checkpoints(results, config, manifest_hash, tau, strict):
    runs = pd.read_csv(results / "per_seed.csv").set_index(["copy", "config", "seed"])
    for copy, cfg in TEST:
        for seed in range(3):
            unit_path = results / f"{copy}-{cfg}-{seed}.json"
            if not unit_path.exists():
                raise FileNotFoundError(f"Missing main run checkpoint {unit_path.name}")
            unit = json.loads(unit_path.read_text(encoding="utf-8"))
            if (strict or "manifest_sha256" in unit) and unit.get("manifest_sha256") != manifest_hash:
                raise ValueError(f"{unit_path.name} belongs to a different evaluation")
            row = unit.get("row", {})
            if (row.get("method"), row.get("copy"), row.get("config"), row.get("seed"), row.get("tau")) != (
                config.spec.method, copy, cfg, seed, tau
            ):
                raise ValueError(f"{unit_path.name} disagrees with evaluation parameters")
            csv_row = runs.loc[(copy, cfg, seed)]
            for col in ("P", "R", "F1", "false_link_rate_on_deleted", "n_pred", "n_gold", "n_neg"):
                if not math.isclose(float(row[col]), float(csv_row[col]), abs_tol=1e-12):
                    raise ValueError(f"{unit_path.name} disagrees with per_seed.csv ({col})")
            unit_ans = row.get("ans_map_acc")
            csv_ans = None if pd.isna(csv_row["ans_map_acc"]) else float(csv_row["ans_map_acc"])
            if (unit_ans is None) != (csv_ans is None) or (
                unit_ans is not None and not math.isclose(float(unit_ans), csv_ans, abs_tol=1e-12)
            ):
                raise ValueError(f"{unit_path.name} disagrees with per_seed.csv (ans_map_acc)")


def manuscript_rows(results, config):
    """Validate a complete full evaluation directory and return all 9 generated TeX rows."""
    results = Path(results)
    rows = {Path(f"sections/{config.tex_prefix}_row.tex"): table_row(results, config)}
    manifest = json.loads((results / "manifest.json").read_text(encoding="utf-8"))
    dev = json.loads((results / "dev.json").read_text(encoding="utf-8"))
    summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
    strict = config.spec.strict_checkpoints or "run_id" in manifest
    if (
        manifest.get("sweep") != [list(c) for c in sweep.SWEEP]
        or manifest.get("regimes") != list(REGIMES)
        or manifest.get("sweep_thresholds") != list(SWEEP_GRID)
        or set(manifest.get("data_sha256", {})) != set(INPUTS)
        or any(not isinstance(h, str) or not re.fullmatch("[0-9a-f]{64}", h)
               for h in manifest["data_sha256"].values())
        or [r["tau"] for r in dev["curve"]] != list(GRID)
        or max(dev["curve"], key=lambda r: r["F1"])["tau"] != dev.get("tau")
        or dev.get("tau") != summary.get("tau")
    ):
        raise ValueError("Run manifest or frozen development threshold disagrees with the protocol")
    sel = select_threshold(dev["curve"])
    if strict or "at_grid_endpoint" in dev or "grid_endpoint" in dev:
        if dev.get("at_grid_endpoint") != sel["at_grid_endpoint"] or dev.get("grid_endpoint") != sel["grid_endpoint"]:
            raise ValueError("Development endpoint metadata disagrees with dev curve")
    if strict or "dev_at_grid_endpoint" in summary or "dev_grid_endpoint" in summary:
        if (
            summary.get("dev_at_grid_endpoint") != sel["at_grid_endpoint"]
            or summary.get("dev_grid_endpoint") != sel["grid_endpoint"]
        ):
            raise ValueError("Summary endpoint metadata disagrees with dev curve")

    expected_files = [f"extra-{copy}-{cfg}.json" for copy, cfg in [("prox", "fr"), *sweep.SWEEP]]
    if summary.get("extra_sha256") != {name: digest(results / name) for name in expected_files}:
        raise ValueError("ProX or sweep checkpoints disagree with the completed evaluation summary")

    manifest_hash = digest(results / "manifest.json")
    if (strict or "manifest_sha256" in dev) and dev.get("manifest_sha256") != manifest_hash:
        raise ValueError("dev.json belongs to a different evaluation")
    if (strict or "manifest_sha256" in summary) and summary.get("manifest_sha256") != manifest_hash:
        raise ValueError("summary.json belongs to a different evaluation")
    if (strict or "dev_sha256" in summary) and summary.get("dev_sha256") != digest(results / "dev.json"):
        raise ValueError("dev.json disagrees with summary.json")
    if (strict or "per_seed_sha256" in summary) and summary.get("per_seed_sha256") != digest(
        results / "per_seed.csv"
    ):
        raise ValueError("per_seed.csv disagrees with summary.json")
    expected_main = [f"{copy}-{cfg}-{seed}.json" for copy, cfg in TEST for seed in range(3)]
    if strict or "main_sha256" in summary:
        if summary.get("main_sha256") != {name: digest(results / name) for name in expected_main}:
            raise ValueError("Main run checkpoints disagree with the completed evaluation summary")
    if "run_id" in manifest:
        recorded = {"dev.json": summary["dev_sha256"], **summary["main_sha256"], **summary["extra_sha256"]}
        if Checkpoints(results, manifest_hash).hashes != recorded:
            raise ValueError("Checkpoint index disagrees with the completed evaluation summary")

    _validate_main_checkpoints(results, config, manifest_hash, dev["tau"], strict)
    rows.update(additional_rows(results, dev["tau"], config))
    return rows


def provenance_path(prefix):
    return Path(f"sections/{prefix}_provenance.json")


def row_hashes(rows):
    # Git may convert line endings when a teammate checks out the manuscript.
    return {path.name: hashlib.sha256(text.encode("utf-8")).hexdigest() for path, text in rows.items()}


JOURNAL = ".nn-pdf-recovery"


def restore_publication(manuscript, scratch):
    """Rollback an interrupted installation. Keep backups intact until every restore succeeds."""
    journal = manuscript / JOURNAL
    if not journal.exists():
        return
    paths = json.loads((journal / "files.json").read_text(encoding="utf-8"))
    allowed = {Path("main.pdf")}
    # An interrupted publication from an older checkout may contain E5 rows.
    for prefix in ("mexma", "e5_base"):
        allowed.update(row_paths(prefix))
        allowed.add(provenance_path(prefix))
    for name in paths:
        path = Path(name)
        if path not in allowed:
            raise ValueError(f"Unexpected publication recovery path {name}")
        backup, target = journal / path, manuscript / path
        if not backup.exists():
            target.unlink(missing_ok=True)
        elif not target.exists() or digest(backup) != digest(target):
            pending = scratch / "restore-file"
            shutil.copyfile(backup, pending)
            pending.replace(target)
    journal.rename(scratch / "rolled-back")


def install_publication(manuscript, stage, paths):
    scratch = stage.parent
    backup = scratch / "originals"
    backup.mkdir()
    for path in paths:
        if (manuscript / path).exists():
            (backup / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(manuscript / path, backup / path)
    (backup / "files.json").write_text(json.dumps([p.as_posix() for p in paths]), encoding="utf-8")
    journal = manuscript / JOURNAL
    backup.rename(journal)
    try:
        for path in paths:
            (stage / path).replace(manuscript / path)
        journal.rename(scratch / "committed")
    except OSError:
        with TemporaryDirectory(dir=manuscript.parent) as recovery:
            restore_publication(manuscript, Path(recovery))
        raise


def update_manuscript(results, manuscript):
    """Validate a MEXMA run and install its rows, provenance and rebuilt PDF together."""
    with FileLock(str(manuscript / ".nn-pdf.lock")), TemporaryDirectory(dir=manuscript.parent) as temp:
        restore_publication(manuscript, Path(temp))
        rows = manuscript_rows(results, MEXMA_PDF_CONFIG)
        manifest = json.loads((results / "manifest.json").read_text(encoding="utf-8"))
        meta = provenance_path(MEXMA_PDF_CONFIG.tex_prefix)
        provenance = {"data_sha256": manifest["data_sha256"], "rows_sha256": row_hashes(rows)}

        if not shutil.which("latexmk"):
            raise RuntimeError("Install latexmk, pdflatex and BibTeX to build the PDF.")
        stage = Path(temp) / "manuscript"
        shutil.copytree(
            manuscript,
            stage,
            ignore=shutil.ignore_patterns(
                "main.pdf",
                ".nn-pdf.lock",
                ".mexma-pdf.lock",
                "*.aux",
                "*.log",
                "*.out",
                "*.fls",
                "*.fdb_latexmk",
                "*.bbl",
                "*.blg",
            ),
        )
        for path, row in rows.items():
            (stage / path).write_text(row, encoding="utf-8")
        (stage / meta).write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=stage,
            check=True,
        )
        inputs = (stage / "main.fls").read_text(errors="replace").replace(chr(92), "/").splitlines()
        for path in rows:
            if not any(line.startswith("INPUT ") and line.endswith(path.as_posix()) for line in inputs):
                raise RuntimeError(f"LaTeX did not read {path}")
        install_publication(manuscript, stage, [*rows, meta, Path("main.pdf")])
    print(manuscript / "main.pdf", flush=True)
