"""Nhật ký JSONL chỉ ghi thêm. Mỗi dòng mang hash của dòng trước để phát hiện sửa lén."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from contextvars import ContextVar
from pathlib import Path

ACTOR: ContextVar[str] = ContextVar("actor", default="")       # người đang thao tác, do máy chủ đặt theo phiên đăng nhập


class Trace:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.rows: list[dict] = []
        self._prev, self._n = "0" * 64, 0
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.is_file():         # chạy lại thì nối tiếp chuỗi cũ, nếu không chuỗi hash sẽ đứt giữa chừng
                lines = self.path.read_text(encoding="utf-8").splitlines()
                self._n = len(lines)
                if lines:
                    self._prev = hashlib.sha256(lines[-1].encode()).hexdigest()

    def log(self, event: str, **data) -> dict:
        row = {"i": self._n + len(self.rows), "at": dt.datetime.now().isoformat(timespec="milliseconds"),
               "event": event, **data, **({"nguoi": who} if (who := ACTOR.get()) else {}), "prev": self._prev}
        line = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
        self._prev = hashlib.sha256(line.encode()).hexdigest()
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
