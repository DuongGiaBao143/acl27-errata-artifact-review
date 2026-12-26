"""Evaluate MEXMA with the paper's Embed-NN protocol. Run: python artifact/code/eval_mexma.py"""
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

MODEL = "facebook/MEXMA"
REVISION = "c23e4c68ecc94a32c483fed8e947ccd0caaa3e58"
SPEC = nn.BaselineSpec(
    method="mexma-nn",
    display_name="MEXMA-NN",
    model=MODEL,
    revision=REVISION,
    result_dir="mexma-nn",
    max_length=MAX_LENGTH,
    extra_manifest=(),
    strict_checkpoints=False,
)


class MexmaEncoder:
    def __init__(self, device, batch_size):
        import torch
        from transformers import AutoTokenizer, XLMRobertaModel

        self.device = device
        self.batch_size = batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        self.model = XLMRobertaModel.from_pretrained(
            MODEL, revision=REVISION, add_pooling_layer=False,
        ).to(device).eval()
        self.torch = torch

    def encode(self, rows):
        texts = [ev.LN.item_text(r.question, r.choices) for r in rows.itertuples()]
        vectors = []
        with self.torch.inference_mode():
            for start in range(0, len(texts), self.batch_size):
                batch = self.tokenizer(
                    texts[start:start + self.batch_size],
                    padding=True,
                    truncation=True,
                    max_length=MAX_LENGTH,
                    return_tensors="pt",
                )
                cls = self.model(**batch.to(self.device)).last_hidden_state[:, 0, :]
                vectors.append(self.torch.nn.functional.normalize(cls.float(), dim=1).cpu().numpy())
        result = np.concatenate(vectors)
        if not np.isfinite(result).all():
            raise ValueError("Non-finite MEXMA embeddings")
        return result


def extra_evaluations(args, folder, device, limit, seeds, tau, src, source_vectors, encoder):
    return nn.extra_evaluations(
        args, folder, device, limit, seeds, tau, src, source_vectors, encoder, MexmaEncoder
    )


def evaluate(args, folder, device, limit):
    code_files = (__file__, nn.__file__, ev.__file__, ev.LN.__file__, sweep.__file__)
    return nn.evaluate(args, folder, device, limit, SPEC, MexmaEncoder, code_files)


def main():
    nn.run_cli(__doc__, SPEC, evaluate)


if __name__ == "__main__":
    main()
