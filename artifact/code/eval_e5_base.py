"""Evaluate E5-base-NN with the paper's Embed-NN protocol. Run: python artifact/code/eval_e5_base.py"""
import numpy as np

import nn_baseline as nn
from nn_baseline import (
    GRID,
    INPUTS,
    MAX_LENGTH,
    REGIMES,
    SWEEP_GRID,
    TEST,
    annotate,
    atomic_text,
    candidates,
    digest,
    ev,
    finite_precision,
    masked_candidates,
    metrics,
    save_json,
    select_target,
    select_threshold,
    sweep,
    target_rows,
)

MODEL = "intfloat/multilingual-e5-base"
REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
PREFIX = "query: "
POOLING = "mean"
NORMALIZE = True
METHOD = "e5-base-nn"
DISPLAY_NAME = "E5-base-NN"

SPEC = nn.BaselineSpec(
    method=METHOD,
    display_name=DISPLAY_NAME,
    model=MODEL,
    revision=REVISION,
    result_dir="e5-base-nn",
    max_length=MAX_LENGTH,
    extra_manifest=(
        ("prefix", PREFIX),
        ("pooling", POOLING),
        ("normalize", NORMALIZE),
    ),
    strict_checkpoints=True,
)


def format_item_text(question, choices):
    """Format an MCQ item with the symmetric multilingual-e5 query prefix."""
    return PREFIX + ev.LN.item_text(question, choices)


def average_pool(last_hidden_states, attention_mask):
    """Attention-mask-aware mean pooling as specified on the multilingual-e5-base model card."""
    mask = attention_mask.bool()
    counts = mask.sum(dim=1, keepdim=True)
    if (counts == 0).any():
        raise ValueError("Empty attention mask in E5-base mean pooling")
    last_hidden = last_hidden_states.float().masked_fill(~mask.unsqueeze(-1), 0.0)
    return last_hidden.sum(dim=1) / counts.float()


class E5BaseEncoder:
    """Pinned intfloat/multilingual-e5-base encoder using symmetric query prefix, mean pooling, and L2 norm."""

    def __init__(self, device, batch_size, max_length=MAX_LENGTH):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.device = device
        self.batch_size = batch_size
        self.max_length = max_length
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        self.model = AutoModel.from_pretrained(MODEL, revision=REVISION).to(device).eval()
        self.torch = torch

    def encode(self, rows):
        """Encode rows into unit-norm float32 embeddings."""
        texts = [format_item_text(r.question, r.choices) for r in rows.itertuples()]
        if not texts:
            raise ValueError("Cannot encode empty DataFrame")
        vectors = []
        with self.torch.inference_mode():
            for start in range(0, len(texts), self.batch_size):
                batch = self.tokenizer(
                    texts[start:start + self.batch_size],
                    padding=True,
                    truncation=True,
                    max_length=self.max_length,
                    return_tensors="pt",
                )
                if hasattr(batch, "to"):
                    batch = batch.to(self.device)
                else:
                    batch = {k: v.to(self.device) if hasattr(v, "to") else v for k, v in batch.items()}
                outputs = self.model(**batch)
                pooled = average_pool(outputs.last_hidden_state, batch["attention_mask"])
                if not self.torch.isfinite(pooled).all() or not (pooled.norm(dim=1) > 0).all():
                    raise ValueError("Non-finite or zero-norm E5-base embeddings")
                normed = self.torch.nn.functional.normalize(pooled, p=2, dim=1)
                vectors.append(normed.cpu().numpy().astype(np.float32, copy=False))
        result = np.concatenate(vectors)
        if not np.isfinite(result).all():
            raise ValueError("Non-finite E5-base embeddings")
        return result


def extra_evaluations(args, folder, device, limit, seeds, tau, src, source_vectors, encoder):
    """Run ProX transfer and Table 15 sweep/deletion evaluations for E5-base-NN."""
    return nn.extra_evaluations(
        args, folder, device, limit, seeds, tau, src, source_vectors, encoder, E5BaseEncoder
    )


def evaluate(args, folder, device, limit):
    """Run or resume the full/sanity E5-base-NN evaluation protocol."""
    code_files = (__file__, nn.__file__, ev.__file__, ev.LN.__file__, sweep.__file__)
    return nn.evaluate(args, folder, device, limit, SPEC, E5BaseEncoder, code_files)


def main():
    nn.run_cli(__doc__, SPEC, evaluate)


if __name__ == "__main__":
    main()
