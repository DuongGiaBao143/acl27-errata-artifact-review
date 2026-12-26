"""Pinned encoders for translated relabels. Only load weights on a nonliteral match."""
import hashlib
from pathlib import Path

import numpy as np

MODEL = "facebook/MEXMA"
REVISION = "c23e4c68ecc94a32c483fed8e947ccd0caaa3e58"
FILES = {
    "config.json": "0641e714116bcf6064a006ee3ff53c3e763b9a2f4ccc6a0e26383116e6be4e16",
    "model.safetensors": "e7012b7b66cef0088c558efc4382e11fc2a36f910e2f27777b905207f8696068",
    "sentencepiece.bpe.model": "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
    "special_tokens_map.json": "06e405a36dfe4b9604f484f6a1e619af1a7f7d09e34a8555eb0b77b66318067f",
    "tokenizer.json": "3a56def25aa40facc030ea8b0b87f3688e4b3c39eb8b45d5702b3a1300fe2a20",
    "tokenizer_config.json": "ccf223ba3d5b3cc7fa6c3bf451f3bb40557a5c92b0aa33f63d17802ff1a96fd9"
}


class _PinnedEncoder:
    def __init__(self, path=None):
        self.path = path
        self.model = None

    def load(self):
        import torch
        from transformers import AutoTokenizer

        if self.path:
            for name, expected in self.files.items():
                with (Path(self.path) / name).open("rb") as handle:
                    digest = hashlib.file_digest(handle, "sha256").hexdigest()
                if digest != expected:
                    raise ValueError(f"{self.model_id} checkpoint hash mismatch for {name}")
        else:
            from huggingface_hub import snapshot_download

            self.path = snapshot_download(self.model_id, revision=self.revision, allow_patterns=list(self.files))
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float32
        if self.device == "cuda":
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.path, local_files_only=True, use_fast=True)
        if self.pool == -1:
            self.tokenizer.padding_side = "left"
        self.model = self._model().from_pretrained(
            self.path, **self._kwargs(), torch_dtype=dtype,
            local_files_only=True, use_safetensors=True, attn_implementation="sdpa"
        ).eval().to(self.device)

    def encode(self, texts):
        import torch

        if self.model is None:
            self.load()
        arrays = []
        start, batch = 0, 16
        with torch.inference_mode():
            while start < len(texts):
                chunk = texts[start:start + batch]
                try:
                    inputs = self.tokenizer([self.prefix + t for t in chunk], padding=True, truncation=True,
                                            max_length=256, return_tensors="pt").to(self.device)
                    extra = {"use_cache": False} if self.pool == -1 else {}
                    hidden = self.model(**inputs, **extra).last_hidden_state
                    arrays.append(torch.nn.functional.normalize(hidden[:, self.pool].float(), dim=1).cpu().numpy())
                    del inputs, hidden
                except torch.cuda.OutOfMemoryError:
                    if batch == 1:
                        raise
                    batch //= 2
                    torch.cuda.empty_cache()
                    continue
                start += len(chunk)
        return np.concatenate(arrays)


class MexmaEncoder(_PinnedEncoder):
    model_id, revision, files = MODEL, REVISION, FILES
    prefix = ""
    pool = 0

    def _model(self):
        from transformers import XLMRobertaModel
        return XLMRobertaModel

    def _kwargs(self):
        return {"add_pooling_layer": False}


class HarrierEncoder(_PinnedEncoder):
    model_id = "microsoft/harrier-oss-v1-0.6b"
    revision = "f9b9dc8d367d443f2479d27aa5d8d2850c0774ee"
    files = {
        "config.json": "eb15983a1c7f53ecf3d3f1880e676a56967650b0c3c4ed2387c3851133f2d7ef",
        "model.safetensors": "6bb124227f33c3dbf7fbbd38119b2afa8be959e93666d3c9be7142b66708b66c",
        "tokenizer.json": "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a",
        "tokenizer_config.json": "443bfa629eb16387a12edbf92a76f6a6f10b2af3b53d87ba1550adfcf45f7fa0",
        "special_tokens_map.json": "76862e765266b85aa9459767e33cbaf13970f327a0e88d1c65846c2ddd3a1ecd",
        "added_tokens.json": "c0284b582e14987fbd3d5a2cb2bd139084371ed9acbae488829a1c900833c680",
        "merges.txt": "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5",
        "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910"
    }
    prefix = "Instruct: Retrieve parallel sentences\nQuery: "
    pool = -1

    def _model(self):
        from transformers import AutoModel
        return AutoModel

    def _kwargs(self):
        return {}
