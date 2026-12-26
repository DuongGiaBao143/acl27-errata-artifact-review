"""Evaluate Microsoft Harrier OSS v1 0.6B using the same item-linking protocol as MEXMA."""
import json
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

import nn_baseline as nn

MODEL = "microsoft/harrier-oss-v1-0.6b"
REVISION = "f9b9dc8d367d443f2479d27aa5d8d2850c0774ee"
BITEXT_PROMPT = "Instruct: Retrieve parallel sentences\nQuery: "
SPEC = nn.BaselineSpec(
    method="harrier-oss-v1-06b-nn", display_name="Harrier-0.6B-NN",
    model=MODEL, revision=REVISION, result_dir="harrier-oss-v1-06b-nn",
    extra_manifest=(("pooling", "last_nonpadding_token"), ("normalize", True), ("prefix", BITEXT_PROMPT), ("prompt_sides", "both"),
                    ("cuda_dtype", "bfloat16"), ("attention", "sdpa")),
    strict_checkpoints=True,
)


class HarrierEncoder:
    def __init__(self, device, batch_size):
        self.device = device
        self.batch_size = batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        self.tokenizer.padding_side = "left"
        self.model = AutoModel.from_pretrained(
            MODEL, revision=REVISION, attn_implementation="sdpa",
            dtype=torch.bfloat16 if device == "cuda" else torch.float32,
        ).to(device).eval()

    @torch.inference_mode()
    def encode(self, rows):
        texts = [BITEXT_PROMPT + nn.ev.LN.item_text(r.question, r.choices) for r in rows.itertuples()]
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        vectors = np.empty((len(texts), self.model.config.hidden_size), dtype=np.float32)
        for start in range(0, len(order), self.batch_size):
            indices = order[start:start + self.batch_size]
            inputs = self.tokenizer([texts[i] for i in indices], padding=True, truncation=True,
                                    max_length=SPEC.max_length, return_tensors="pt").to(self.device)
            last = self.model(**inputs, use_cache=False).last_hidden_state[:, -1].float()
            vectors[indices] = torch.nn.functional.normalize(last, dim=1).cpu().numpy()
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5):
            raise ValueError("Invalid Harrier embeddings")
        return vectors


def report(**event):
    print("::orx:: " + json.dumps(event), flush=True)


def evaluate(args, folder, device, limit):
    total = 1 + len(nn.TEST) * (1 if args.sanity else 3) + 1 + len(nn.sweep.SWEEP)
    done = 0
    def completed(filename):
        nonlocal done
        done += 1
        report(step=done, of=total, unit="checkpoints")
        print(f"Completed {filename}", flush=True)

    report(phase="evaluate", step=0, of=total, unit="checkpoints")
    print(f"{MODEL}@{REVISION} device={device} batch={args.batch_size} limit={limit}", flush=True)
    files = (__file__, nn.__file__, nn.ev.__file__, nn.ev.LN.__file__, nn.sweep.__file__)
    nn.evaluate(args, folder, device, limit, SPEC, HarrierEncoder, files, on_progress=completed)
    assert done == total
    report(phase="summary", step=0, of=1, unit="reports")
    summary = json.loads((folder / "summary.json").read_text())
    if not args.sanity and limit is None:
        from nn_pdf import BaselinePdfConfig, manuscript_rows
        rows = manuscript_rows(folder, BaselinePdfConfig("Harrier", SPEC, "harrier"))
        for path, row in rows.items():
            print(f"{path.stem} {row.strip()}", flush=True)
        reference = Path(__file__).resolve().parents[2] / "manuscript/sections/mexma_provenance.json"
        manifest = json.loads((folder / "manifest.json").read_text())
        if manifest["data_sha256"] != json.loads(reference.read_text())["data_sha256"]:
            raise ValueError("Data differ from published MEXMA snapshot")
    report(step=1, of=1, m={"F1": 100 * summary["F1"], "false_link": 100 * summary["FL"]})


if __name__ == "__main__":
    nn.run_cli(__doc__, SPEC, evaluate)
