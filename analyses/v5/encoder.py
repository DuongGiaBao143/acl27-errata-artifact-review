"""Pinned offline Granite CLS embeddings. No remote model code or network."""
from pathlib import Path
import hashlib
import numpy as np

REVISION = "835ad14087e140460703cf0fae09f97d469d65c2"
MODEL = "ibm-granite/granite-embedding-97m-multilingual-r2"
PINS = {
    "config.json": "de948b0bdc6f356afad7a84b276d8dd7e7fe10fb9add1bb5e610621c28e41ebc",
    "model.safetensors": "f3ea88b230492811046145513710e76b4cc8c2ad49e8708da0e7247e548903be",
    "special_tokens_map.json": "013787ee251ff611722479197c00853b62113ad303cb0a36524231783c676c69",
    "tokenizer.json": "4f2842d568e2724370aec203652a42ac783c7937f8347a1a2cc7506d71f1582f",
    "tokenizer_config.json": "6ed69389e30a8ecabfce2f9ebcdf0c908b34056f24d994340f2f216521c057d5",
}


def embed(texts, path=None):
    import torch
    from transformers import AutoModel, AutoTokenizer
    folder = path or Path.home()/".cache/huggingface/hub"/("models--"+MODEL.replace("/", "--"))/"snapshots"/REVISION
    for name, expected in PINS.items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest() != expected:
            raise ValueError("Unexpected encoder file " + name)
    torch.set_num_threads(4)
    torch.use_deterministic_algorithms(True)
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    model = AutoModel.from_pretrained(folder, local_files_only=True, trust_remote_code=False,
                                      dtype=torch.float32, attn_implementation="eager", use_safetensors=True).eval()
    ordered = sorted(set(texts), key=lambda q: (len(q), q))
    out = {}
    with torch.inference_mode():
        for i in range(0, len(ordered), 24):
            part = ordered[i:i+24]
            tokens = tokenizer(part, truncation=True, max_length=192, padding=True, return_tensors="pt")
            hidden = model(**tokens).last_hidden_state[:, 0]
            vectors = torch.nn.functional.normalize(hidden, dim=1).numpy()
            if not np.isfinite(vectors).all():
                raise ValueError("Non-finite embedding")
            out.update(zip(part, vectors, strict=True))
    return out


def matrix(vectors, queries, rows):
    q = np.stack([vectors[t] for t in queries])
    r = np.stack([vectors[t] for t in rows])
    return (q @ r.T).clip(-1, 1)
