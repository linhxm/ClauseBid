"""Tìm đoạn văn bản theo BM25 trên âm tiết và cặp âm tiết tiếng Việt. Chạy ngoại tuyến, cùng câu hỏi luôn ra cùng kết quả."""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict

from .textvi import nfc

_STOP = set("và của là các có cho được trong với theo tại này đó những một thì hoặc khi về từ đến bị để do ở như nào gì bao nhiêu mấy không "
            "lâu mấy phải hay ai sao thế vậy ra vào trên dưới tôi em mình hỏi cần xin nếu công ty mất lúc thế".split())


def bare(s: str) -> str:
    """Bỏ dấu, để người gõ không dấu vẫn tìm được."""
    return unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()


_SHORT = {"hsdt": "hồ sơ dự thầu", "hsmt": "hồ sơ mời thầu", "hsyc": "hồ sơ yêu cầu", "hsđx": "hồ sơ đề xuất", "bdl": "bảng dữ liệu", "cdnt": "chỉ dẫn nhà thầu", "đkhđ": "điều kiện hợp đồng"}
_SHORT_RE = re.compile(r"\b(?:e-)?(" + "|".join(_SHORT) + r")\b")


def tokens(text: str) -> list[str]:
    """Chữ viết tắt quen thuộc được viết đủ ra, để hỏi kiểu nào cũng gặp."""
    w = re.findall(r"\w+", _SHORT_RE.sub(lambda m: _SHORT[m[1]], nfc(text).lower()))
    return [x for x in w if x not in _STOP] + [f"{a} {b}" for a, b in zip(w, w[1:])]


class Index:
    def __init__(self, texts: list[str], titles: list[str] | None = None):
        self.docs = [Counter(tokens(t) + tokens(h) * 2) for t, h in zip(texts, titles or [""] * len(texts))]
        self.size = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.size) / max(1, len(self.docs)) or 1
        self.post: dict[str, list[int]] = defaultdict(list)
        for i, d in enumerate(self.docs):
            for w in d:
                self.post[w].append(i)
        self.plain: dict[str, set[str]] | None = None

    def idf(self, w: str) -> float:
        n = len(self.post.get(w, ()))
        return math.log(1 + (len(self.docs) - n + 0.5) / (n + 0.5)) if n else 0.0

    def idf_max(self) -> float:
        return math.log(1 + (len(self.docs) + 0.5) / 0.5)

    def terms(self, query: str) -> dict[str, float]:
        q = tokens(query)
        out = {w: 1.0 for w in q if w in self.post}
        if nfc(query).isascii():                        # gõ không dấu: đổi sang mọi cách bỏ dấu có trong tài liệu
            if self.plain is None:
                self.plain = defaultdict(set)
                for w in self.post:
                    self.plain[bare(w)].add(w)
            for w in q:
                same = self.plain.get(w, ())
                out |= {x: 1.0 / len(same) ** 0.5 for x in same}
        return {w: g * (1.6 if " " in w else 1.0) for w, g in out.items()}

    def search(self, query: str, k: int = 8) -> list[tuple[int, float]]:
        score: dict[int, float] = defaultdict(float)
        for w, gain in self.terms(query).items():
            idf = self.idf(w)
            for i in self.post[w]:
                f = self.docs[i][w]
                score[i] += gain * idf * f * 2.2 / (f + 1.2 * (0.35 + 0.65 * self.size[i] / self.avg))
        return sorted(((i, round(s, 3)) for i, s in score.items()), key=lambda x: (-x[1], x[0]))[:k]
