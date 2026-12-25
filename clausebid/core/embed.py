"""Đo độ gần nghĩa giữa các câu tiếng Việt, theo thứ tự: VNPT Embedding, mô hình mã nguồn mở chạy tại máy, không có gì.

Mô hình tại máy là multilingual-e5-small (giấy phép MIT), bản nén 8 bit khoảng 118 MB, chạy bằng CPU. Tải một lần bằng `tools/get_model.py`.
Chưa tải mô hình hoặc chưa cài onnxruntime thì `ready()` trả về rỗng và nơi gọi tự lùi về so khớp từ.
"""
from __future__ import annotations

import os
import threading
from functools import lru_cache
from pathlib import Path

from . import vnpt
from .textvi import nfc

HOME = Path(os.getenv("CLAUSEBID_MODEL_DIR") or Path(__file__).resolve().parents[2] / "var/models/multilingual-e5-small")
FILES = ("model_quantized.onnx", "tokenizer.json")
_lock = threading.Lock()


@lru_cache(maxsize=1)
def _local():
    if not all((HOME / f).is_file() for f in FILES):
        return None
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError:
        return None
    o = ort.SessionOptions()
    o.intra_op_num_threads = min(4, os.cpu_count() or 1)
    o.log_severity_level = 3
    s = ort.InferenceSession(str(HOME / FILES[0]), o, providers=["CPUExecutionProvider"])
    t = Tokenizer.from_file(str(HOME / FILES[1]))
    t.enable_truncation(256)
    t.enable_padding(pad_id=1, pad_token="<pad>")
    return np, s, t, {i.name for i in s.get_inputs()}


def ready() -> str:
    """Tên nguồn đang dùng được, hoặc chuỗi rỗng."""
    if vnpt.ready("EMBED"):
        return "VNPT Embedding"
    return "multilingual-e5-small" if _local() else ""


_memo: dict[tuple[str, str], list[float]] = {}


def vectors(texts: list[str]) -> list[list[float]]:
    """Mỗi câu một véc tơ độ dài 1. Câu đã tính rồi thì lấy lại, không tính hai lần."""
    texts = [" ".join(nfc(t).split())[:2000] for t in texts]
    src = ready()
    with _lock:
        todo = sorted({t for t in texts if (src, t) not in _memo}, key=lambda t: (len(t), t))
        if len(_memo) > 50_000:
            _memo.clear()
            todo = sorted(set(texts), key=lambda t: (len(t), t))
        for i in range(0, len(todo), 16):
            part = todo[i:i + 16]
            for t, v in zip(part, vnpt.embed(part) if src == "VNPT Embedding" else _run(part)):
                n = sum(x * x for x in v) ** .5 or 1
                _memo[src, t] = [x / n for x in v]
        return [_memo[src, t] for t in texts]


def _run(part: list[str]) -> list[list[float]]:
    np, s, t, names = _local()
    enc = t.encode_batch(["query: " + x for x in part])
    ids = np.array([e.ids for e in enc], dtype=np.int64)
    mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
    feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
    h = s.run(None, {k: v for k, v in feed.items() if k in names})[0]
    m = mask[..., None]
    return ((h * m).sum(1) / m.sum(1)).tolist()


def near(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
