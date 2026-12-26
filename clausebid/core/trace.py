"""Nhật ký JSONL chỉ ghi thêm. Mỗi dòng mang hash của dòng trước để phát hiện sửa lén."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import threading
from contextvars import ContextVar
from pathlib import Path

ACTOR: ContextVar[str] = ContextVar("actor", default="")       # người đang thao tác, do máy chủ đặt theo phiên đăng nhập

_WRITE = threading.Lock()


class Trace:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.rows: list[dict] = []
        self._prev, self._n = "0" * 64, 0
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def _catch_up(self) -> None:
        """Nối tiếp dòng cuối đang có trong tệp. Trợ lý và từng công cụ cùng ghi một tệp, nên phải đọc lại ngay trước khi ghi."""
        if self.path and self.path.is_file() and (size := self.path.stat().st_size):
            with self.path.open("rb") as f:
                back = 4096
                while True:
                    f.seek(max(0, size - back))
                    tail = f.read().rstrip(b"\r\n").splitlines()
                    if len(tail) > 1 or back >= size:
                        break
                    back *= 4
            self._prev, self._n = hashlib.sha256(tail[-1]).hexdigest(), json.loads(tail[-1])["i"] + 1

    def log(self, event: str, **data) -> dict:
        with _WRITE:
            self._catch_up()
            return self._log(event, data)

    def _log(self, event: str, data: dict) -> dict:
        row = {"i": self._n, "at": dt.datetime.now().isoformat(timespec="milliseconds"),
               "event": event, **data, **({"nguoi": who} if (who := ACTOR.get()) else {}), "prev": self._prev}
        line = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
        self._prev = hashlib.sha256(line.encode()).hexdigest()
        self._n += 1
        self.rows.append(row)
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        return row


def verify_chain(path: str | Path) -> bool:
    prev = "0" * 64
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if json.loads(line)["prev"] != prev:
            return False
        prev = hashlib.sha256(line.encode()).hexdigest()
    return True
