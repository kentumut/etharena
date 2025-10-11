# Source: https://huggingface.co/blog/embeddinggemma#onnx-runtime
from typing import cast

from huggingface_hub import hf_hub_download
import onnxruntime as ort
from transformers import AutoTokenizer
import numpy as np

model_id = "onnx-community/embeddinggemma-300m-ONNX"
model_path = hf_hub_download(model_id, subfolder="onnx", filename="model.onnx")
hf_hub_download(model_id, subfolder="onnx", filename="model.onnx_data")

session = ort.InferenceSession(model_path)
tokenizer = AutoTokenizer.from_pretrained(model_id)


def embed_strings(items: list[str]) -> list[list[float]]:
    inputs = tokenizer(items, padding=True, return_tensors="np")
    _, embeddings = session.run(None, inputs.data)
    return cast(np.ndarray, embeddings).tolist()  # I know, I know...
