"""Cửa duy nhất ra mô hình. Mọi lời gọi đều qua gateway của BTC và chỉ dùng mô hình trong danh sách.

[GIẢ ĐỊNH] Gateway theo chuẩn OpenAI `/chat/completions`. BTC chưa công bố đặc tả; nếu khác thì
chỉ phải sửa `Gateway._post`. Chỉ dùng thư viện chuẩn để harness chạy được trong container trống.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.request


class ModelNotAllowed(RuntimeError):
    pass


class LLMError(RuntimeError):
    pass


def prompt_hash(system: str, user: str) -> str:
    return hashlib.sha256(f"{system}\x00{user}".encode()).hexdigest()[:16]


def parse_json(text: str) -> dict | None:
    """Lấy object JSON đầu tiên, chịu được ```json và lời dẫn thừa quanh nó."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text or ""):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


class Gateway:
    def __init__(self, url: str, key: str, models: list[str], timeout: float = 60.0):
        if not models:
            raise LLMError("Chưa khai báo VNPT_MODELS")
        self.url, self.key, self.models, self.timeout = url.rstrip("/"), key, models, timeout
        self.clean = None           # hàm che dữ liệu cá nhân; ứng dụng web gắn vào, harness để trống

    @classmethod
    def from_env(cls) -> "Gateway | None":
        url, key = os.getenv("VNPT_GATEWAY_URL", ""), os.getenv("VNPT_API_KEY", "")
        models = [m.strip() for m in os.getenv("VNPT_MODELS", "").split(",") if m.strip()]
        return cls(url, key, models) if url and models else None

    def chat(self, messages: list[dict], model: str | None = None, timeout: float | None = None) -> str:
        model = model or self.models[0]
        if model not in self.models:
            raise ModelNotAllowed(model)
        if self.clean:
            messages = [m | {"content": self.clean(m["content"])} for m in messages]
        last: Exception | None = None
        for attempt in range(2):
            try:
                return self._post(messages, model, timeout or self.timeout)
            except (OSError, KeyError, IndexError, ValueError, TypeError) as e:
                last = e
                time.sleep(0.5 * (attempt + 1))
        raise LLMError(f"Gateway lỗi: {type(last).__name__}: {last}")

    def _post(self, messages: list[dict], model: str, timeout: float) -> str:
        req = urllib.request.Request(
            f"{self.url}/chat/completions", method="POST",
            data=json.dumps({"model": model, "messages": messages, "temperature": 0}).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)["choices"][0]["message"]["content"] or ""

    def ask_json(self, system: str, user: str, model: str | None = None) -> dict:
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        out = parse_json(self.chat(msgs, model))
        if out is None:     # nhắc lại đúng một lần
            msgs.append({"role": "user", "content": "Chỉ trả về đúng một object JSON, không thêm chữ nào."})
            out = parse_json(self.chat(msgs, model))
        if out is None:
            raise LLMError("Mô hình không trả JSON hợp lệ")
        return out
