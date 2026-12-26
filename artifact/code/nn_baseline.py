"""Shared nearest-neighbor lineage evaluation protocol, checkpointing, and manifest helpers."""
import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter
from uuid import uuid4

import numpy as np
import pandas as pd
from filelock import FileLock

import eval_lineage as ev
import lineage_sweep as sweep

GRID = (0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85)
TEST = (("global", "sw"), ("okapi", "zh"), ("global", "ar"), ("mmmlu", "JA-JP"))
INPUTS = (
    "items/canonical.parquet",
    "errata/redux2_all.parquet",
    "copies/CohereForAI__Global-MMLU.parquet",
    "copies/alexandrainst__m_mmlu.parquet",
    "copies/openai__MMMLU.parquet",
    "copies/TIGER-Lab__MMLU-Pro.parquet",
    "copies/li-lab__MMLU-ProX.parquet",
    "copies/Eurolingua__mmlux.parquet",
)
SWEEP_GRID = tuple(i / 100 for i in range(45, 91, 5))
REGIMES = ("random20", "random50", "random90", "subject20")
MAX_LENGTH = 256


@dataclass(frozen=True)
class BaselineSpec:
    """Configuration for a standalone nearest-neighbor encoder baseline."""

    method: str
    display_name: str
    model: str
    revision: str
    result_dir: str
    max_length: int = MAX_LENGTH
    extra_manifest: tuple[tuple[str, object], ...] = ()
    strict_checkpoints: bool = False


def atomic_text(path, text):
    """Atomically write UTF-8 text via a temporary file in the target directory."""
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def save_json(path, value):
    """Serialize JSON atomically without permitting NaN/Infinity."""
    atomic_text(path, json.dumps(value, ensure_ascii=False, allow_nan=False))


def digest(path):
    """Return the SHA-256 hex digest of a file."""
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
        return h.hexdigest()


class Checkpoints:
    """Remember each unit's digest as it completes, including during interrupted runs."""

    def __init__(self, folder, manifest_hash):
        self.folder = folder
        self.index = folder / "checkpoints.json"
        self.manifest_hash = manifest_hash
        self.hashes = {}
        if self.index.exists():
            record = json.loads(self.index.read_text(encoding="utf-8"))
            if record["manifest_sha256"] != manifest_hash:
                raise ValueError("Checkpoint index belongs to a different evaluation")
            self.hashes = record["files"]

    def reusable(self, path):
        if not path.exists() or path.name not in self.hashes:
            return False
        if digest(path) != self.hashes[path.name]:
            raise ValueError(f"{path.name} disagrees with the recorded checkpoint digest")
        return True

    def write(self, path, unit):
        # An interruption between installing the unit and indexing it causes recomputation.
        pending = path.with_suffix(".pending")
        try:
            save_json(pending, unit)
            checksum = digest(pending)
            if self.hashes.get(path.name, checksum) != checksum:
                raise ValueError(f"Regenerated {path.name} disagrees with its recorded digest")
            pending.replace(path)
            self.hashes[path.name] = checksum
            save_json(self.index, {"manifest_sha256": self.manifest_hash, "files": self.hashes})
        finally:
            pending.unlink(missing_ok=True)


def candidates(src, tgt, source_vectors, target_vectors, seed):
    """Delete 20% of targets using the eval_lineage RNG and find raw top-1 matches."""
    # Preserve the target row order and the exact deletion RNG of eval_lineage.run.
    keep = np.random.RandomState(seed).rand(len(tgt)) >= 0.2
    return masked_candidates(src, tgt, source_vectors, target_vectors, keep)


def masked_candidates(src, tgt, source_vectors, target_vectors, keep):
    """Find top-1 raw cosine neighbors among retained targets, preserving option order."""
    kept = tgt[keep].reset_index(drop=True)
    if kept.empty:
        pairs = pd.DataFrame({"sid": src.sid, "tid": None, "score": np.nan, "perm": None})
        return kept, set(tgt.gold.dropna()), pairs
    vectors = target_vectors[keep]
    best_indices, best_scores = [], []
    for start in range(0, len(src), 128):
        scores = source_vectors[start:start + 128] @ vectors.T
        idx = scores.argmax(axis=1)
        best_indices.extend(idx)
        best_scores.extend(scores[np.arange(len(idx)), idx])
    best = kept.iloc[best_indices]
    pairs = pd.DataFrame({
        "sid": src.sid.to_numpy(),
        "tid": best.tid.to_numpy(),
        "score": np.asarray(best_scores, dtype=np.float64),
    })
    pairs["perm"] = [list(range(min(len(a), len(b)))) for a, b in zip(src.choices, best.choices)]
    return kept, set(tgt.gold[~keep]), pairs


def metrics(src, kept, deleted, pairs, tau):
    """Score top-1 matches meeting threshold tau with eval_lineage.score."""
    return ev.score(src, kept, pairs.loc[pairs.score >= tau], deleted)


def target_rows(copy, config, canonical, src, limit):
    """Load and optionally smoke-slice aligned target rows for a main/ProX config."""
    tgt = ev.target(copy, config, canonical)
    return select_target(tgt, src, limit, f"{copy}/{config}")


def select_target(tgt, src, limit, label):
    """Verify aligned target coverage and optionally apply deterministic smoke slicing."""
    if tgt.empty or not tgt.gold.isin(src.sid).any():
        raise ValueError(f"No aligned target rows for {label}")
    if limit:
        relevant = tgt.gold.isin(src.sid)
        # Smoke only: keep matching rows plus distractors, in original order.
        indices = tgt.index[relevant].union(tgt.index[~relevant][:limit])
        tgt = tgt.loc[indices].reset_index(drop=True)
    return tgt


def finite_precision(score):
    """Encode undefined precision at zero predictions as JSON null rather than 0."""
    if not score["n_pred"]:
        score["P"] = None
    return score


def annotate(pairs, deleted, tau):
    """Convert matched pairs to JSON-serializable prediction records."""
    records = pairs.assign(accepted=pairs.score >= tau, gold_deleted=pairs.sid.isin(deleted))
    # A diagnostic deletion can remove every target. Keep each query with a JSON null score.
    if records.score.isna().any():
        records["score"] = records.score.astype(object).where(records.score.notna(), None)
    return records.to_dict("records")


def select_threshold(curve, grid=GRID):
    """Choose tau maximizing F1 (lowest tau on ties) and flag grid-endpoint selections."""
    taus = [r["tau"] for r in curve]
    if taus != list(grid):
        raise ValueError(f"Development curve thresholds {taus} do not match expected grid {list(grid)}")
    best = max(curve, key=lambda r: r["F1"])
    tau = best["tau"]
    if tau == grid[0]:
        endpoint = "lower"
    elif tau == grid[-1]:
        endpoint = "upper"
    else:
        endpoint = None
    return {
        "tau": tau,
        "best_f1": best["F1"],
        "at_grid_endpoint": endpoint is not None,
        "grid_endpoint": endpoint,
    }


def _warn_if_endpoint(tau, sel, label):
    if sel["at_grid_endpoint"]:
        print(
            f"WARNING: {label} best dev F1 ({sel['best_f1']:.4f}) is at the {sel['grid_endpoint']} "
            f"grid endpoint tau={tau}.",
            flush=True,
        )


def extra_evaluations(args, folder, device, limit, seeds, tau, src, source_vectors, encoder,
                      encoder_factory, manifest_hash=None, checkpoints=None, on_extra=None):
    """Run ProX transfer and Table 15 sweep/deletion checkpoints."""
    # Each sweep configuration is checkpointed after its ten operating points and four regimes.
    files = {}
    if manifest_hash is None:
        manifest_hash = digest(folder / "manifest.json")
    if checkpoints is None:
        checkpoints = Checkpoints(folder, manifest_hash)
    for copy, config in [("prox", "fr"), *sweep.SWEEP]:
        path = folder / f"extra-{copy}-{config}.json"
        if checkpoints.reusable(path):
            previous = json.loads(path.read_text(encoding="utf-8"))
            if previous.get("manifest_sha256") != manifest_hash:
                raise ValueError(f"{path.name} belongs to a different evaluation")
            if previous.get("tau") != tau:
                raise ValueError(f"{path.name} threshold {previous.get('tau')} disagrees with dev tau {tau}")
            del previous
            print(f"Resumed {path.name}", flush=True)
            files[path.name] = digest(path)
            if on_extra:
                on_extra(path.name)
            continue
        if encoder is None:
            encoder = encoder_factory(device, args.batch_size)
        print(f"Scoring {copy}/{config} for appendix tables", flush=True)
        if copy == "prox":
            pro = ev.load_pro_src().iloc[:limit].reset_index(drop=True)
            tgt = target_rows(copy, config, None, pro, limit)
            kept, deleted, pairs = candidates(pro, tgt, encoder.encode(pro), encoder.encode(tgt), 0)
            row = metrics(pro, kept, deleted, pairs, tau)
            unit = dict(copy=copy, config=config, seed=0, tau=tau, row=row,
                        predictions=annotate(pairs, deleted, tau))
        else:
            tgt = select_target(sweep.load_tgt(copy, config, args.artifact_dir), src, limit, copy)
            if source_vectors is None:
                source_vectors = encoder.encode(src)
            vectors = encoder.encode(tgt)
            kept, deleted, pairs = candidates(src, tgt, source_vectors, vectors, 0)
            curve = []
            for threshold in SWEEP_GRID:
                score = sweep.score(src, kept, pairs[pairs.score >= threshold], deleted)
                curve.append(dict(tau=threshold, **finite_precision(score)))
            unit = dict(copy=copy, config=config, seed=0, tau=tau, curve=curve,
                        predictions=annotate(pairs, deleted, tau), deletion=[])
            for regime in REGIMES:
                for seed in seeds:
                    mask = sweep.deletion_mask(tgt, regime, seed)
                    kept, deleted, pairs = masked_candidates(src, tgt, source_vectors, vectors, mask)
                    score = sweep.score(src, kept, pairs[pairs.score >= tau], deleted)
                    unit["deletion"].append(dict(regime=regime, seed=seed, **finite_precision(score),
                                                 predictions=annotate(pairs, deleted, tau)))
        unit["manifest_sha256"] = manifest_hash
        checkpoints.write(path, unit)
        files[path.name] = digest(path)
        if on_extra:
            on_extra(path.name)
    return files


def build_manifest(args, device, limit, seeds, spec, code_files):
    """Build deterministic JSON-normalized run manifest."""
    manifest = dict(
        method=spec.method,
        sweep=sweep.SWEEP,
        regimes=REGIMES,
        sweep_thresholds=SWEEP_GRID,
        model=spec.model,
        revision=spec.revision,
        max_length=spec.max_length,
        thresholds=GRID,
        test=TEST,
        seeds=seeds,
        limit=limit,
        batch_size=args.batch_size,
        device=device,
        packages={p: version(p) for p in ("torch", "transformers", "numpy", "pandas", "pyarrow", "scipy")},
        python=sys.version.split()[0],
        data_sha256={f: digest(args.artifact_dir / "data" / f) for f in INPUTS},
        code_sha256={p.name: digest(p) for p in map(Path, code_files)},
    )
    for key, val in spec.extra_manifest:
        manifest[key] = val
    return json.loads(json.dumps(manifest))


def evaluate(args, folder, device, limit, spec, encoder_factory, code_files, on_progress=None):
    """Run or resume dev calibration, Table 14 main/ProX runs, and Table 15 sweeps."""
    seeds = (0,) if args.sanity else (0, 1, 2)
    manifest = build_manifest(args, device, limit, seeds, spec, code_files)
    manifest_path = folder / "manifest.json"
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        run_id = previous.pop("run_id", None)
        if not run_id or previous != manifest:
            raise ValueError(f"Inputs, code or environment changed. Use a fresh --output-dir for {folder.name}.")
    else:
        save_json(manifest_path, dict(manifest, run_id=uuid4().hex))
    manifest_hash = digest(manifest_path)
    checkpoints = Checkpoints(folder, manifest_hash)
    summary_path = folder / "summary.json"
    completed = None
    if summary_path.exists():
        completed = json.loads(summary_path.read_text(encoding="utf-8"))
        recorded = {"dev.json": completed["dev_sha256"], **completed["main_sha256"], **completed["extra_sha256"]}
        if completed["manifest_sha256"] != manifest_hash or recorded != checkpoints.hashes:
            raise ValueError("Checkpoint index disagrees with the completed evaluation summary")
        csv = folder / "per_seed.csv"
        if csv.exists() and digest(csv) != completed["per_seed_sha256"]:
            raise ValueError("per_seed.csv disagrees with the completed evaluation summary")

    src, canonical = ev.load_src()
    if limit:
        src = src.sample(n=min(limit, len(src)), random_state=0).reset_index(drop=True)
    encoder = source_vectors = None
    rows = []
    main_files = {}
    dev_sel = None
    tau = None
    for copy, config in (("global", "de"), *TEST):
        dev = (copy, config) == ("global", "de")
        todo = (0,) if dev else seeds
        tgt = target_vectors = None
        for seed in todo:
            filename = "dev.json" if dev else f"{copy}-{config}-{seed}.json"
            path = folder / filename
            if checkpoints.reusable(path):
                unit = json.loads(path.read_text(encoding="utf-8"))
                if unit.get("manifest_sha256") != manifest_hash:
                    raise ValueError(f"{filename} belongs to a different evaluation")
                if dev:
                    sel = select_threshold(unit["curve"])
                    if unit.get("tau") != sel["tau"]:
                        raise ValueError(f"dev.json threshold {unit.get('tau')} disagrees with curve argmax {sel['tau']}")
                    dev_sel = sel
                else:
                    row = unit["row"]
                    if (row.get("method"), row.get("copy"), row.get("config"), row.get("seed"), row.get("tau")) != (
                        spec.method, copy, config, seed, tau
                    ):
                        raise ValueError(f"{filename} metadata disagrees with current evaluation")
                print(f"Resumed {path.name}", flush=True)
            else:
                print(f"Scoring {copy}/{config} seed {seed}", flush=True)
                if encoder is None:
                    encoder = encoder_factory(device, args.batch_size)
                    start = perf_counter()
                    source_vectors = encoder.encode(src)
                    print(f"Encoded {len(src)} English items in {perf_counter() - start:.2f}s", flush=True)
                if tgt is None:
                    tgt = target_rows(copy, config, canonical, src, limit)
                    start = perf_counter()
                    target_vectors = encoder.encode(tgt)
                    print(f"Encoded {len(tgt)} {config} items in {perf_counter() - start:.2f}s", flush=True)
                kept, deleted, pairs = candidates(src, tgt, source_vectors, target_vectors, seed)
                if dev:
                    curve = [dict(tau=t, **metrics(src, kept, deleted, pairs, t)) for t in GRID]
                    dev_sel = select_threshold(curve)
                    unit = {
                        "curve": curve,
                        **dev_sel,
                        "manifest_sha256": manifest_hash,
                    }
                else:
                    row = dict(
                        method=spec.method,
                        copy=copy,
                        config=config,
                        seed=seed,
                        tau=tau,
                        **metrics(src, kept, deleted, pairs, tau),
                    )
                    unit = {"row": row, "predictions": annotate(pairs, deleted, tau), "manifest_sha256": manifest_hash}
                checkpoints.write(path, unit)
            if dev:
                tau = unit["tau"]
                print(f"Frozen German dev threshold: {tau}", flush=True)
                _warn_if_endpoint(tau, dev_sel, spec.display_name)
            else:
                rows.append(unit["row"])
                main_files[filename] = digest(path)
            if on_progress:
                on_progress(filename)

    frame = pd.DataFrame(rows)
    per_seed_path = folder / "per_seed.csv"
    atomic_text(per_seed_path, frame.to_csv(index=False))
    n_pred = int(frame.n_pred.sum())
    extra_sha256 = extra_evaluations(
        args, folder, device, limit, seeds, tau, src, source_vectors, encoder, encoder_factory, manifest_hash, checkpoints, on_progress
    )
    summary = dict(
        method=spec.method,
        n_runs=len(rows),
        n_pred=n_pred,
        tau=tau,
        P_pooled=float((frame.P * frame.n_pred).sum() / n_pred) if n_pred else None,
        R=float(frame.R.mean()),
        F1=float(frame.F1.mean()),
        FL=float(frame.false_link_rate_on_deleted.mean()),
        ans=None if frame.ans_map_acc.dropna().empty else float(frame.ans_map_acc.mean()),
        dev_at_grid_endpoint=dev_sel["at_grid_endpoint"],
        dev_grid_endpoint=dev_sel["grid_endpoint"],
        manifest_sha256=manifest_hash,
        dev_sha256=digest(folder / "dev.json"),
        per_seed_sha256=digest(per_seed_path),
        main_sha256=main_files,
        extra_sha256=extra_sha256,
    )
    if completed is not None and completed != summary:
        raise ValueError("Reconstructed results disagree with the completed evaluation summary")
    save_json(summary_path, summary)
    print(folder / "summary.json", summary, flush=True)


def run_cli(description, spec, evaluate_fn):
    """Standard CLI entrypoint for standalone nearest-neighbor baselines."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--artifact-dir", type=Path, default=Path(ev.ROOT), help="Snapshot containing data/")
    parser.add_argument("--output-dir", type=Path, help="Parent of mode-specific result folders")
    parser.add_argument("--sanity", action="store_true", help="32 queries per source, all configurations, one seed")
    parser.add_argument("--limit", type=int, help="Use a small query/candidate subset for diagnostic runs")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--device", choices=("cpu", "cuda"))
    args = parser.parse_args()
    if args.batch_size < 1 or (args.limit is not None and args.limit < 1):
        parser.error("--limit and --batch-size must be positive")
    import torch

    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    args.artifact_dir = args.artifact_dir.resolve()
    ev.ROOT = str(args.artifact_dir)  # The original loaders resolve all paths relative to this root.
    limit = args.limit or (32 if args.sanity else None)
    mode = f"sanity-{limit}" if args.sanity else (f"subset-{limit}" if limit else "full")
    folder = (args.output_dir or args.artifact_dir / "results" / spec.result_dir) / mode
    folder.mkdir(parents=True, exist_ok=True)
    with FileLock(str(folder / ".run.lock"), timeout=0):
        evaluate_fn(args, folder, device, limit)
