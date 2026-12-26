"""Complete the archived English BGE-M3 cache for the full-census linter run."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from build_errata_counts import DEFAULT_RESULTS
from build_reference_mapping import Snapshot, cache_text, vectors


REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
MODEL = "BAAI/bge-m3"


def complete_english(snapshot, cache_dir, model_dir=None, batch_size=8):
    cached = vectors(snapshot, "src_redux")
    questions = pq.read_table(snapshot.file("data/items/canonical.parquet"),
                              columns=["question", "choices"]).to_pylist()
    needed = set()
    for item in questions:
        needed.add(cache_text((item["question"], *item["choices"])))
        needed.update(item["choices"])
    missing = sorted(needed - cached.keys(), key=lambda s: (len(s), s))
    directory = cache_dir / REVISION
    directory.mkdir(parents=True, exist_ok=True)
    model = None
    start = time.perf_counter()
    print(f"English vectors: {len(needed)} unique texts; {len(missing)} outside the archive.", flush=True)
    for offset in range(0, len(missing), 512):
        texts = missing[offset:offset + 512]
        key = hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode()).hexdigest()
        path = directory / f"{key}.npy"
        if not path.exists():
            if model is None:
                import torch
                from sentence_transformers import SentenceTransformer
                device = "cuda" if torch.cuda.is_available() else "cpu"
                model = SentenceTransformer(str(model_dir or MODEL), device=device,
                                            revision=None if model_dir else REVISION)
                model.max_seq_length = 256
                print(f"Encoding on {device}; max length 256; batch size {batch_size}.", flush=True)
            matrix = model.encode(texts, normalize_embeddings=True, batch_size=batch_size,
                                  convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
            tmp = path.with_suffix(".partial")
            with tmp.open("wb") as f:
                np.save(f, matrix, allow_pickle=False)
            tmp.replace(path)
        matrix = np.load(path, allow_pickle=False)
        if (matrix.shape != (len(texts), 1024) or matrix.dtype != np.float32 or
                not np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=0.002)):
            raise ValueError(f"Invalid vectors in {path}")
        cached.update(zip(texts, matrix, strict=True))
        if offset % 2048 == 0 or offset + len(texts) == len(missing):
            print(f"{offset + len(texts)}/{len(missing)} available ({time.perf_counter()-start:.0f}s).", flush=True)
    return cached


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_RESULTS.parent)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    complete_english(Snapshot(args.artifact_dir), args.cache_dir, args.model_dir, args.batch_size)
