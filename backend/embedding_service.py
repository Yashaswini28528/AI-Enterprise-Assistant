import os
import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR, "onnx", "model_quint8_avx2.onnx"
)

TOKENIZER_PATH = os.path.join(
    BASE_DIR, "onnx", "tokenizer"
)

tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_PATH)

session_options = ort.SessionOptions()
session_options.intra_op_num_threads = 1
session_options.inter_op_num_threads = 1

session = ort.InferenceSession(
    MODEL_PATH,
    sess_options=session_options,
    providers=["CPUExecutionProvider"]
)


def generate_embedding(text: str):
    inputs = tokenizer(
        text,
        return_tensors="np",
        truncation=True,
        max_length=256
    )

    outputs = session.run(
        None,
        {
            "input_ids": inputs["input_ids"].astype(np.int64),
            "attention_mask": inputs["attention_mask"].astype(np.int64),
            "token_type_ids": inputs["token_type_ids"].astype(np.int64)
        }
    )[0]

    mask = inputs["attention_mask"][:, :, None].astype(np.float32)

    embedding = (
        (outputs * mask).sum(axis=1)
        / np.maximum(mask.sum(axis=1), 1e-9)
    )

    embedding = embedding[0]

    embedding = embedding / max(
        np.linalg.norm(embedding), 1e-12
    )

    return embedding.tolist()