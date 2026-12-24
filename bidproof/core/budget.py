"""Ngân sách thời gian theo số đo thật, không theo ước đoán của agent."""
from __future__ import annotations

import time


class Budget:
    def __init__(self, total_s: float = 570.0, reserve_s: float = 45.0, clock=time.monotonic):
        self.total, self.reserve, self._clock = total_s, reserve_s, clock
        self.start = clock()
        self._samples: dict[str, list[float]] = {}

    def elapsed(self) -> float:
        return self._clock() - self.start

    def remaining(self) -> float:
        return max(0.0, self.total - self.elapsed())

    def record(self, kind: str, seconds: float) -> None:
        self._samples.setdefault(kind, []).append(seconds)

    def p95(self, kind: str, default: float = 20.0) -> float:
        s = sorted(self._samples.get(kind, []))
        return s[min(len(s) - 1, int(0.95 * len(s)))] if s else default

    def can_spend(self, kind: str, default: float = 20.0) -> bool:
        """Còn đủ cho một lần `kind` mà vẫn giữ phần dự phòng để kiểm và ghi."""
        return self.remaining() > self.p95(kind, default) + self.reserve
