"""Sổ bằng chứng: mỗi kết luận phải trỏ tới một neo mà cổng tự đọc lại được."""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import hashlib
from pathlib import Path


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


@dc.dataclass
class Evidence:
    """role='input': tài liệu có sẵn, không đòi tạo sau khi nhiệm vụ bắt đầu.
    role='output': sản phẩm agent phải làm ra, nên bắt buộc mới hơn thời điểm bắt đầu."""
    type: str                       # span | file | field
    path: str
    file_sha256: str
    value: str = ""
    value_sha256: str = ""
    role: str = "input"
    page: int | None = None
    char: tuple[int, int] | None = None
    label: str = ""
    captured_at: str = dc.field(default_factory=now)

    def __post_init__(self):
        if not self.value_sha256:
            self.value_sha256 = sha_text(self.value)


@dc.dataclass
class Claim:
    claim_id: str
    condition: str
    evidence: list[Evidence]
    kind: str = "semantic"          # deterministic | semantic
    high_impact: bool = False
    checks: dict = dc.field(default_factory=dict)
    verdict: str = "UNCERTAIN"
    reason: str = ""

    def as_dict(self) -> dict:
        return dc.asdict(self)
