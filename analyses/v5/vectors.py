"""Prepare vectors independently of the legacy Python environment."""
import argparse
import hashlib
import numpy as np
import json
from cases import WORK, get_data, scenarios, sha
from encoder import embed, REVISION


def questions(data):
    return sorted({item["question"] for _, cases in scenarios(data)
                   for row, src, dst, _, _ in cases for item in (row, src, dst)})


def identity(qs):
    return hashlib.sha256(json.dumps([REVISION, qs]).encode()).hexdigest()


def load_cache(split, data):
    names = questions(data)
    with np.load(WORK/(split+".npz"), allow_pickle=False) as archive:
        values = archive["vectors"]
        if str(archive["stamp"]) != identity(names) or values.shape != (len(names), 384):
            raise ValueError("Rebuild embedding cache")
        return dict(zip(names, values, strict=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=["dev", "validation", "test"], nargs="+")
    WORK.mkdir(parents=True, exist_ok=True)
    for split in p.parse_args().split:
        names = questions(get_data(split))
        print(split, len(names), flush=True)
        embeddings = embed(names)
        target = WORK/(split+".npz")
        np.savez(target, stamp=identity(names), vectors=np.stack([embeddings[t] for t in names]))
        print(split, sha(target), flush=True)
