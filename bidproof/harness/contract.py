"""Hợp đồng nghiệm thu: điều kiện kiểm được, tách từ ĐỀ GỐC bằng một lần gọi riêng."""
from __future__ import annotations

import csv
import json
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from ..core.gate import Gate
from ..core.ledger import Claim, Evidence, sha_file
from ..core.llm import Gateway, LLMError
from .tools import Tools, clip

SYS = """Bạn đọc đề bài và liệt kê điều kiện nghiệm thu. Bạn KHÔNG giải bài và không thấy lời giải.
Chỉ lấy điều đề nói rõ; giữ nguyên phủ định, ngoại lệ, tên tệp, tên cột, định dạng.
Trả JSON {"dieu_kien":[...]}. Mỗi điều kiện có "mo_ta" và một "loai":
- file_exists: path
- json_keys: path, keys (danh sách khóa ở cấp ngoài cùng)
- csv_columns: path, columns (đúng thứ tự)
- row_count: path, n (số dòng dữ liệu, không tính tiêu đề)
- contains / not_contains: path, text
- command: cmd (lệnh chỉ đọc, thoát mã 0 nếu đạt; chỉ dùng khi đề nêu lệnh kiểm)
- http_contains: url, text (khi kết quả nằm trên ứng dụng web)
- semantic: path (điều kiện về nội dung không kiểm được bằng các loại trên)"""

NEED = {"file_exists": ("path",), "json_keys": ("path", "keys"), "csv_columns": ("path", "columns"),
        "row_count": ("path", "n"), "contains": ("path", "text"), "not_contains": ("path", "text"),
        "command": ("cmd",), "http_contains": ("url", "text"), "semantic": ("path",)}


def extract(llm: Gateway, task: str, output_dir: str) -> list[dict]:
    try:
        raw = llm.ask_json(SYS, f"THƯ MỤC KẾT QUẢ MẶC ĐỊNH: {output_dir}\n\nĐỀ BÀI:\n{task}").get("dieu_kien")
    except LLMError:
        raw = None
    good = [c for c in (raw if isinstance(raw, list) else [])
            if isinstance(c, dict) and all(k in c for k in NEED.get(c.get("loai"), ("?",)))]
    for i, c in enumerate(good, 1):
        c["id"] = f"C-{i:02d}"
    return good


def check(c: dict, tools: Tools, gate: Gate) -> str:
    """Chuỗi rỗng nếu đạt. Mọi thứ đọc lại từ đĩa, không dựa vào lời agent."""
    kind = c["loai"]
    try:
        if kind == "command":
            ok, out = tools.call("bash", {"cmd": c["cmd"], "timeout": 30})
            return "" if ok else f"lệnh kiểm không đạt: {clip(out, 400)}"
        if kind == "http_contains":
            host = urlparse(c["url"]).hostname or ""
            if not tools.policy.host_ok(host):
                return f"máy chủ ngoài phạm vi: {host}"
            with urllib.request.urlopen(c["url"], timeout=10) as r:
                body = r.read(2_000_000).decode("utf-8", "replace")
            return "" if c["text"] in body else f"trang không chứa “{c['text']}”"

        p = tools.resolve(c["path"])
        if not p.is_file():
            return f"chưa có tệp {c['path']}"
        # Tầng 1 dùng chung với Track 1: mới tạo, không rỗng, đúng thư mục
        in_out = gate.output_dir and p.is_relative_to(gate.output_dir)
        ev = Evidence("file", str(p), sha_file(p), role="output" if in_out else "input")
        if (why := gate.check_evidence(ev)):
            return f"{c['path']}: {why}"
        if kind == "file_exists":
            return ""
        text = p.read_text(encoding="utf-8-sig")
        if kind == "json_keys":
            obj = json.loads(text)
            obj = obj[0] if isinstance(obj, list) and obj else obj
            miss = [k for k in c["keys"] if not isinstance(obj, dict) or k not in obj]
            return f"thiếu khóa {miss}" if miss else ""
        if kind in {"csv_columns", "row_count"}:
            rows = [r for r in csv.reader(text.splitlines()) if r]
            if kind == "csv_columns":
                return "" if rows and rows[0] == list(c["columns"]) else f"cột là {rows[0] if rows else []}, cần {c['columns']}"
            return "" if len(rows) - 1 == int(c["n"]) else f"có {len(rows) - 1} dòng dữ liệu, cần {c['n']}"
        if kind == "contains":
            return "" if c["text"] in text else f"không thấy “{c['text']}”"
        if kind == "not_contains":
            return "" if c["text"] not in text else f"vẫn còn “{c['text']}”"
        claim = Claim(c["id"], c["mo_ta"], [Evidence("file", str(p), ev.file_sha256, clip(text), role=ev.role)])
        gate.judge(claim)
        why = claim.reason or (claim.checks.get("entailment_meta") or {}).get("ly_do", "")
        return "" if claim.verdict == "REVIEW" else f"nội dung chưa chứng minh được điều kiện: {why}"
    except UnicodeDecodeError:
        return f"{c.get('path')} không phải UTF-8"
    except json.JSONDecodeError as e:
        return f"JSON hỏng: {e}"
    except (OSError, ValueError, TypeError, urllib.error.URLError) as e:
        return f"không kiểm được: {type(e).__name__}: {e}"


def fallback(output_dir: Path, gate: Gate) -> str:
    """Khi không tách được hợp đồng: ít nhất phải có tệp mới, không rỗng trong thư mục kết quả."""
    fresh = [f for f in output_dir.rglob("*") if f.is_file() and f.stat().st_size and not gate.is_stale(f)] \
        if output_dir.is_dir() else []
    return "" if fresh else f"chưa có tệp kết quả mới nào trong {output_dir}"
