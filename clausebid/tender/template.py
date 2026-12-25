"""Tách chữ mẫu: phần nào của HSMT là chữ của mẫu ban hành, phần nào do chủ đầu tư viết riêng cho gói này.

HSMT theo mẫu có 60% đến 95% số chữ giống hệt nhau ở mọi gói. Điều quyết định thắng thua nằm ở phần còn lại, nên người đọc
cần thấy đúng phần đó trước. So bằng cụm 6 âm tiết liền nhau, hoàn toàn tất định, không dùng mô hình.
"""
from __future__ import annotations

import gzip
import re
from collections import Counter
from functools import lru_cache

from ..core.textvi import nfc
from .extract import Package
from .laws import ROOT

K = 6
_WORD = re.compile(r"[^\W_]+")
_E = re.compile(r"\be\s?-\s?(?=hs|cdnt|bdl|tbmt|đk)")
_END = re.compile(r"(?<=[.;:])\s+(?=[-+•A-ZĐÀ-Ỹ(])|\n\s*(?=[-+•*]\s|[a-zđ]\)\s|\d{1,2}[.)]\s|(?:E-)?(?:CDNT|ĐKC) )")
ROLES = {"bdl": "Bảng dữ liệu", "tcdg": "Tiêu chuẩn đánh giá", "ky_thuat": "Yêu cầu về kỹ thuật, phạm vi", "hop_dong": "Điều kiện hợp đồng", "cdnt": "Chỉ dẫn nhà thầu", "": "Phần khác"}
MUST = re.compile(nfc(r"\bphải (?!thỏa mãn)|\bkhông được\b|\bbắt buộc\b|\bcam kết\b|\bkhông chấp nhận\b|(?:tối thiểu|ít nhất|tối đa|không quá|trong vòng)(?: là)?\s*:?\s*\d|[≥≤]\s*\d|[<>]=\s*\d"), re.I)
OUT = re.compile(nfc(r"bị loại|không được xem xét|không được đánh giá|không hợp lệ|đánh giá là không đạt|coi là không đáp ứng|không đạt"), re.I)


def spots(text: str) -> list[tuple[str, int, int]]:
    """Từng âm tiết và vị trí của nó. "E-HSMT" và "HSMT" được coi là một, vì mẫu qua mạng và không qua mạng chỉ khác chữ E."""
    low = nfc(text).lower()
    skip = {m.start() for m in _E.finditer(low)}
    return [(m[0], m.start(), m.end()) for m in _WORD.finditer(low) if m.start() not in skip]


def words(text: str) -> list[str]:
    return [w for w, *_ in spots(text)]


@lru_cache(maxsize=1)
def library() -> tuple[list[str], dict[tuple, int]]:
    """Mọi đoạn của mẫu và bảng tra cụm 6 âm tiết."""
    lines = gzip.decompress((ROOT / "data/templates/forms.txt.gz").read_bytes()).decode().split("\n")
    table: dict[tuple, int] = {}
    for i, ln in enumerate(lines):
        w = words(ln)
        for j in range(max(1, len(w) - K + 1)):
            table.setdefault(tuple(w[j:j + K]), i)
    return lines, table


def covered(ws: list[str]) -> tuple[list[bool], Counter]:
    """Âm tiết nào nằm trong một cụm có ở mẫu, và các đoạn mẫu trùng nhiều nhất."""
    _, table = library()
    hit, near = [False] * len(ws), Counter()
    if len(ws) < K:
        if tuple(ws) in table:
            hit = [True] * len(ws)
        return hit, near
    for i in range(len(ws) - K + 1):
        if (at := table.get(tuple(ws[i:i + K]))) is not None:
            hit[i:i + K] = [True] * K
            near[at] += 1
    return hit, near


def _solid(r: dict) -> bool:
    """Bỏ mảnh vụn: tên mục đứng một mình, ô số lẻ của bảng, công thức bị vỡ dòng."""
    alpha = [w for w in words(r["text"]) if len(w) > 1 and not w.isdigit()]
    return len(alpha) >= (3 if r["vai"] in ("bdl", "tcdg") or re.search(r"\d{2}", r["text"]) else 5)


def split(p: Package) -> dict:
    """Phần riêng của gói: từng đoạn, chỗ khác mẫu, và số liệu để biết đọc bớt được bao nhiêu."""
    total = same = 0
    rows, all_pages = [], 0
    broken = {(d.path, x.no) for d in p.files for x in d.pages if x.broken}
    for d in p.files:
        all_pages += len(d.pages)
    for c in p.clauses:
        if c.role == "muc_luc" or (c.src.path, c.page) in broken:
            continue
        sp = spots(c.text)
        hit, near = covered([w for w, *_ in sp])
        total += len(sp)
        same += sum(hit)
        if c.note or c.role == "bieu_mau" or all(hit):
            continue
        page_no = str(c.page)
        cuts = [0, *(m.end() for m in _END.finditer(c.text)), len(c.text)]
        j = 0
        for a, b in zip(cuts, cuts[1:]):
            part = []
            while j < len(sp) and sp[j][1] < b:
                part.append(j)
                j += 1
            new = [i for i in part if not hit[i] and sp[i][0] != page_no]
            text = c.text[a:b].strip()
            if not new or len(text) < 6:
                continue
            fixed = c.role in ("cdnt", "")          # chương dùng nguyên mẫu: chỉ nêu khi khác nhiều, vì mẫu có nhiều đời
            digits = any(sp[i][0].isdigit() and len(sp[i][0]) > 1 for i in new)
            if len(new) < (6 if fixed else 1 if digits else 3) or (fixed and len(new) < 0.35 * len(part)):
                continue
            a += len(c.text[a:b]) - len(c.text[a:b].lstrip())
            marks: list[list[int]] = []
            for i in new:
                if marks and sp[i][1] - marks[-1][1] <= 12:
                    marks[-1][1] = sp[i][2]
                else:
                    marks.append([sp[i][1], sp[i][2]])
            ev = c.span(p.doc, a, a + len(text)).__dict__
            rows.append({"vai": c.role, "chuong": c.chapter, "muc": c.label, "trang": c.page, "text": text, "to": [[x - a, min(y - a, len(text))] for x, y in marks if y > a],
                         "loai": "sua" if len(new) < 0.5 * len(part) else "rieng", "phai": bool(MUST.search(text)), "loai_bo": bool(OUT.search(text)), "so_chu": len(part), "evidence": ev})
    twice = Counter(re.sub(r"\d+", "", " ".join(r["text"].split())) for r in rows)         # đầu trang, chân trang lặp lại
    rows = [r for r in rows if twice[re.sub(r"\d+", "", " ".join(r["text"].split()))] < 3 and _solid(r)]
    pages = {(r["evidence"]["path"], r["trang"]) for r in rows}
    return {"tong_chu": total, "chu_mau": same, "trang": all_pages, "trang_rieng": len(pages), "chu_rieng": sum(r["so_chu"] for r in rows), "doan": rows}
