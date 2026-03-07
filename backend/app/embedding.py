# Source: https://huggingface.co/blog/embeddinggemma#onnx-runtime
from __future__ import annotations

from threading import Lock
from typing import cast

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer

from .config import embedding_config

model_id = embedding_config.embedding_model_id

_session: ort.InferenceSession | None = None
_tokenizer: AutoTokenizer | None = None
_load_lock = Lock()


def _ensure_model_loaded() -> tuple[ort.InferenceSession, AutoTokenizer]:
    global _session, _tokenizer

    if _session is not None and _tokenizer is not None:
        return _session, _tokenizer

    with _load_lock:
        if _session is not None and _tokenizer is not None:
            return _session, _tokenizer

        model_path = hf_hub_download(model_id, subfolder="onnx", filename="model.onnx")
        hf_hub_download(model_id, subfolder="onnx", filename="model.onnx_data")

        _session = ort.InferenceSession(model_path)
        _tokenizer = AutoTokenizer.from_pretrained(model_id)

    return _session, _tokenizer


def embed_strings(items: list[str]) -> list[list[float]]:
    session, tokenizer = _ensure_model_loaded()
    inputs = tokenizer(items, padding=True, return_tensors="np")
    _, embeddings = session.run(None, inputs.data)
    return cast(np.ndarray, embeddings).tolist()
