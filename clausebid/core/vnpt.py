"""Các API của VNPT AI theo tài liệu công bố: mô hình ngôn ngữ, embedding, SmartReader, SmartVoice, SmartBot.

Mỗi dịch vụ có thể có bộ khóa riêng (VNPT_LLM_TOKEN, VNPT_LLM_TOKEN_ID, VNPT_LLM_TOKEN_KEY, tương tự cho EMBED, READER,
VOICE, BOT); thiếu thì dùng bộ khóa chung VNPT_TOKEN, VNPT_TOKEN_ID, VNPT_TOKEN_KEY. Chưa có khóa thì dịch vụ coi như
chưa nối: phần còn lại của ClauseBid vẫn chạy ngoại tuyến và nói rõ điều đó.
Chưa gọi thật lần nào vì chưa được cấp khóa. Phần trả về của SmartReader được đọc theo kiểu chịu được khác biệt.
"""
from __future__ import annotations

import math
import os
import time
import uuid
from functools import lru_cache
from urllib.parse import urlsplit

import httpx

from .llm import Gateway, LLMError
from .privacy import mask
from .shield import clean
from .textvi import nfc

NAMES = {"LLM": "Mô hình ngôn ngữ", "EMBED": "Embedding", "READER": "SmartReader", "VOICE": "SmartVoice", "BOT": "SmartBot"}
USES = {"LLM": "Trả lời câu hỏi về hồ sơ, đề cử điều khoản cho luật kiểm", "EMBED": "Tìm gói giống việc đã làm, xếp lại đoạn văn theo nghĩa khi hỏi hồ sơ",
        "READER": "Đọc trang ảnh, trang quét", "VOICE": "Đọc tóm tắt thành tiếng, hỏi bằng giọng nói", "BOT": "Trả lời thay khi chưa có mô hình ngôn ngữ"}


class VnptError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def client() -> httpx.Client:
    """Dùng lại kết nối. Mỗi lần mở mới mất vài trăm mili giây, mà một lượt soát gọi hàng chục lần."""
    return httpx.Client(limits=httpx.Limits(max_connections=16))


def base() -> str:
    return os.getenv("VNPT_BASE", "https://api.idg.vnpt.vn").rstrip("/")


def _key(service: str, part: str) -> str:
    return os.getenv(f"VNPT_{service}_{part}") or os.getenv(f"VNPT_{part}", "")


def ready(service: str) -> bool:
    ok = all(_key(service, x) for x in ("TOKEN", "TOKEN_ID", "TOKEN_KEY"))
    return ok and (service != "BOT" or bool(os.getenv("VNPT_BOT_ID")))


def services() -> list[dict]:
    return [{"id": k, "ten": v, "dung_cho": USES[k], "da_noi": ready(k)} for k, v in NAMES.items()]


def headers(service: str) -> dict:
    return {"Authorization": f"Bearer {_key(service, 'TOKEN').removeprefix('Bearer ').strip()}",
            "Token-id": _key(service, "TOKEN_ID"), "Token-key": _key(service, "TOKEN_KEY")}


def _call(service: str, path: str, timeout: float = 45, extra: dict | None = None, **kw) -> dict:
    """POST, thử lại một lần khi mạng lỗi hoặc máy chủ quá tải. Lỗi trả về luôn là câu đọc được, không lộ khóa."""
    if not ready(service):
        raise VnptError(f"Chưa có khóa của {NAMES[service]}")
    url, why = path if path.startswith("http") else base() + path, ""
    for attempt in range(2):
        try:
            r = client().post(url, headers=headers(service) | (extra or {}), timeout=timeout, **kw)
            if r.status_code in {401, 403}:
                raise VnptError(f"{NAMES[service]} từ chối khóa ({r.status_code})")
            if r.status_code < 400:
                out = r.json()
                if not isinstance(out, dict) or out.get("error"):
                    raise VnptError(f"{NAMES[service]} báo lỗi: {str(out.get('error') if isinstance(out, dict) else out)[:160]}")
                return out
            why = f"mã {r.status_code}"
            if r.status_code not in {408, 429, 500, 502, 503, 504}:
                break
        except (httpx.HTTPError, ValueError) as e:
            why = type(e).__name__
        time.sleep(0.6 * (attempt + 1))
    raise VnptError(f"{NAMES[service]} không trả lời được ({why})")


# ---------- mô hình ngôn ngữ ----------
class VnptLLM(Gateway):
    """Hai mô hình của cuộc thi. Mỗi mô hình một địa chỉ, tên trong địa chỉ dùng gạch nối còn tên trong thân dùng gạch dưới."""

    def __init__(self, models: list[str] | None = None, timeout: float = 60.0):
        super().__init__(base() + "/data-service/v1", "", models or ["vnptai_hackathon_large", "vnptai_hackathon_small"], timeout)

    def _post(self, messages: list[dict], model: str, timeout: float) -> str:
        try:
            out = _call("LLM", f"/data-service/v1/chat/completions/{model.replace('_', '-')}", timeout,
                        json={"model": model, "messages": messages, "temperature": 0, "max_completion_tokens": 2048})
        except VnptError as e:
            raise LLMError(str(e)) from None
        return out["choices"][0]["message"]["content"] or ""


def llm() -> Gateway | None:
    """Khóa VNPT AI trước, sau đó tới gateway kiểu OpenAI. Dữ liệu cá nhân được che trước khi gửi."""
    g = VnptLLM() if ready("LLM") else Gateway.from_env()
    if g:
        g.clean = lambda t: clean(mask(t))
    return g


# ---------- embedding ----------
def embed(texts: list[str]) -> list[list[float]]:
    out = _call("EMBED", "/data-service/vnptai-hackathon-embedding", 40,
                json={"model": "vnptai_hackathon_embedding", "input": [clean(mask(t))[:6000] for t in texts], "encoding_format": "float"})
    try:
        rows = [x["embedding"] for x in sorted(out["data"], key=lambda x: x.get("index", 0))]
    except (KeyError, TypeError) as e:
        raise VnptError(f"Embedding trả về sai cấu trúc ({type(e).__name__})") from None
    if len(rows) != len(texts):
        raise VnptError("Embedding trả về thiếu dòng")
    return rows


def cosine(a: list[float], b: list[float]) -> float:
    n = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / n if n else 0.0


# ---------- SmartReader ----------
def read_image(data: bytes, name: str = "trang.png") -> str:
    """Một trang ảnh thành chữ. Hai bước: tải tệp lấy mã, rồi nhận dạng kèm bảng."""
    mime = "application/pdf" if name.endswith(".pdf") else "image/png" if name.endswith(".png") else "image/jpeg"
    up = _call("READER", "/file-service/v1/addFile", 60, files={"file": (name, data, mime)}, data={"title": "trang", "description": "trang"})
    mark = (up.get("object") or {}).get("hash")
    if not mark:
        raise VnptError("SmartReader không trả mã tệp")
    out = _call("READER", "/rpa-service/aidigdoc/v1/ocr/scan-table", 90, {"mac-address": "CLAUSEBID"},
                json={"file_hash": mark, "file_type": "pdf" if name.endswith(".pdf") else "image", "token": uuid.uuid4().hex,
                      "client_session": f"CLAUSEBID_{uuid.uuid4().hex[:12]}", "details": True})
    return "\n".join(_lines(out.get("object"))).strip()


def _lines(x) -> list[str]:
    """Gom chữ theo đúng thứ tự trả về: bảng thành từng dòng có vạch ngăn ô, đoạn văn giữ nguyên."""
    if isinstance(x, str):
        return [nfc(x)] if x.strip() else []
    if isinstance(x, list):
        if x and all(isinstance(r, list) for r in x):
            return [" | ".join(" ".join(_lines(c)) for c in r) for r in x]
        return [y for r in x for y in _lines(r)]
    if isinstance(x, dict):
        if isinstance(x.get("rows"), list):
            return [" | ".join(" ".join(_lines(c)) for c in (r.get("cells", []) if isinstance(r, dict) else r)) for r in x["rows"]]
        if isinstance(x.get("text"), str):
            return _lines(x["text"])
        return [y for k in ("title", "pages", "phrases", "paragraphs", "lines", "tables", "table", "content", "data", "cells") if k in x for y in _lines(x[k])]
    return []


# ---------- SmartVoice ----------
def speak(text: str) -> str:
    """Chữ thành tiếng, trả địa chỉ tệp âm thanh. Mỗi lượt tối đa 2.000 ký tự."""
    body = {"text": mask(text)[:2000], "model": "news", "region": "vi_fw_female_north", "audio_format": "mp3", "speed": 1}
    out = _call("VOICE", "/tts-service/v2/standard", 60, json=body)
    for _ in range(12):
        o = out.get("object") or {}
        if o.get("code") == "error":
            break
        links = [o.get("r_audio_full")] + [x.get("audio_link") for x in o.get("playlist") or []]
        if (link := next((x for x in links if x), None)) and o.get("code", "success") == "success":
            return link
        if not o.get("text_id"):
            break
        time.sleep(0.8)
        out = _call("VOICE", "/tts-service/v1/check-status", 20, json={"text_id": o["text_id"]})
    raise VnptError("SmartVoice không tạo được âm thanh")


def audio(text: str) -> bytes:
    """Tải tệp âm thanh vừa tạo. Chỉ nhận địa chỉ https của VNPT."""
    link = speak(text)
    host = urlsplit(link).hostname or ""
    if urlsplit(link).scheme != "https" or not host.endswith((".vnpt.vn", ".vnptai.io", ".vnpt-ai.vn")):
        raise VnptError("SmartVoice trả địa chỉ âm thanh lạ")
    try:
        r = client().get(link, timeout=40)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise VnptError(f"Không tải được âm thanh ({type(e).__name__})") from None
    return r.content


def listen(audio: bytes) -> str:
    """Tiếng nói (wav 16 kHz) thành chữ."""
    out = _call("VOICE", "/stt-service/v3/standard", 60, files={"audioFile": ("hoi.wav", audio, "audio/wav")}, data={"clientSession": uuid.uuid4().hex})
    o = out.get("object") or {}
    text = o.get("transcript") or o.get("text") or ""
    if isinstance(text, list):
        text = " ".join(str(x.get("text", x) if isinstance(x, dict) else x) for x in text)
    if not text.strip():
        raise VnptError("SmartVoice không nghe rõ, hãy nói lại")
    return nfc(text.strip())


# ---------- SmartBot ----------
def bot(system: str, user: str) -> str:
    out = _call("BOT", os.getenv("VNPT_BOT_URL", "https://assistant-stream.vnpt.vn/v1/conversation"), 60, json={
        "bot_id": os.getenv("VNPT_BOT_ID"), "sender_id": "clausebid", "text": mask(user)[:12000], "input_channel": "livechat", "session_id": uuid.uuid4().hex,
        "metadata": {"button_variables": []}, "settings": {"system_prompt": system, "advance_prompt": ""}})
    cards = (((out.get("object") or {}).get("sb") or {}).get("card_data")) or []
    text = "\n".join(str(c["text"]) for c in cards if isinstance(c, dict) and c.get("text"))
    if not text:
        raise VnptError("SmartBot không trả nội dung")
    return text
