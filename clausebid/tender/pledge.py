"""So từng chữ các nội dung cam kết của thư bảo lãnh dự thầu với mẫu chính thức (Mẫu số 04A, 04B).

Vì sao phải so từng chữ: Báo Đấu thầu ngày 15/12/2025 nêu một gói 90,22 tỷ đồng ở Vĩnh Long bị loại chỉ vì thư ghi “từ chối ký
biên bản đối chiếu tài liệu”, mẫu là “từ chối hoặc không ký”. Dò theo ý chính không thấy được lỗi này.
"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import difflib
import re

from ..core.textvi import nfc
from .draft import wording
from .ingest import Document

# Cách viết khác nhau nhưng cùng nghĩa. Vế trái dài hơn đứng trước.
SAME = [(a.split(), b.split()) for a, b in (
    ("e hồ sơ dự thầu", "hsdt"), ("hồ sơ dự thầu", "hsdt"), ("e hsdt", "hsdt"), ("e hồ sơ mời thầu", "hsmt"), ("hồ sơ mời thầu", "hsmt"), ("e hsmt", "hsmt"),
    ("bên được bảo lãnh", "nhà thầu"), ("bên thụ hưởng", "chủ đầu tư"), ("bên nhận bảo lãnh", "chủ đầu tư"),
    ("thỏa thuận khung", ""), ("thương thảo hợp đồng nếu có", ""), ("nghị định số", "nghị định"), ("luật đấu thầu số 22 2023 qh15", "luật đấu thầu"), ("điều 34 của", "điều 34"), ("ký kết biên bản", "ký biên bản"))]
TONE = str.maketrans({"\u2019": "'"})
OLD = (("huỷ", "hủy"), ("uỷ", "ủy"), ("thoả", "thỏa"), ("hoá", "hóa"), ("toà", "tòa"))
SMALL = {"của", "số", "theo", "tại", "về", "các", "này", "đó", "và", "đã", "thì", "là", "được"}      # thiếu các chữ này không làm hẹp cam kết
SPLIT = re.compile(r"(?:(?<=\s)|^)(?:\d{1,2} ?[.)]|[a-hđ] ?[.)])\s+(?=[A-ZĐ])|(?:^|\n)\s*[-–+•]\s+(?=[A-ZĐ])|;")
START = re.compile(r"trong\s+(?:các|một\s+trong\s+các)\s+trường\s+hợp\s+(?:sau|dưới)(?:\s+đây)?\s*:?", re.I)
END = re.compile(r"\.\s+(?=[A-ZĐ])")


@dc.dataclass
class Gap:
    no: int                     # thứ tự cam kết trong mẫu
    kind: str                   # THIEU_CHU | KHAC_CHU | CHU_PHU (không đổi nghĩa, vẫn ghi ra)
    official: str               # đoạn của mẫu, phần thiếu nằm trong [ ]
    text: str                   # chữ thiếu hoặc chữ khác
    at: tuple[int, int]         # vị trí trong toàn văn thư


def tokens(s: str, base: int = 0) -> list[tuple[str, int, int]]:
    """Từng chữ đã chuẩn hóa kèm vị trí gốc; cụm cùng nghĩa được gộp về một dạng."""
    raw = []
    for m in re.finditer(r"\w+", s):
        w = nfc(m[0]).lower()
        for a, b in OLD:
            w = w.replace(a, b)
        raw.append((str(int(w)) if w.isdigit() else w, base + m.start(), base + m.end()))
    out, i = [], 0
    while i < len(raw):
        for a, b in SAME:
            if [x[0] for x in raw[i:i + len(a)]] == a:
                out += [(w, raw[i][1], raw[i + len(a) - 1][2]) for w in b]
                i += len(a)
                break
        else:
            out.append(raw[i])
            i += 1
    return out


def join(doc: Document) -> tuple[str, list[tuple[int, int]]]:
    """Toàn văn và vị trí bắt đầu của từng trang: một cam kết có thể nằm vắt qua hai trang."""
    text, at = "", []
    for p in doc.pages:
        at.append((len(text), p.no))
        text += p.text + "\n"
    return text, at


def span(doc: Document, at: list[tuple[int, int]], a: int, b: int):
    start, no = [x for x in at if x[0] <= a][-1]
    page = next(p for p in doc.pages if p.no == no)
    return doc.span(no, a - start, max(a - start + 1, min(b - start, len(page.text))), doc.name)


def segments(text: str) -> list[tuple[int, int]]:
    m = START.search(text)
    a, cuts = (m.end() if m else 0), []
    marks = [(x.start(), x.end()) for x in SPLIT.finditer(text, a)]
    for (_, s), e in zip([(a, a), *marks], [x[0] for x in marks] + [len(text)]):
        if (stop := END.search(text, s, e)):
            e = stop.start()
        if text[s:e].strip():
            cuts.append((s, e))
    return cuts


def compare(doc: Document, form: str, day: dt.date | None, talk: bool = False) -> tuple[list[str], dict[int, float], list[Gap], list[tuple[int, int]]]:
    """Trả về (cam kết của mẫu, độ khớp từng cam kết, các chỗ khác mẫu, vị trí trang)."""
    lines = [re.sub(r"_+\s*\[[^\]]*\]|_{2,}", " ", re.sub(r"^\d\.\s*", "", x)).strip(" ;.") for x in wording(form, day, talk) if re.match(r"\d\. ", x)]
    text, at = join(doc)
    segs = [(a, b, tokens(text[a:b], a)) for a, b in segments(text)]
    want = [tokens(x) for x in lines]
    pairs = sorted(((difflib.SequenceMatcher(None, [w for w, *_ in t], [w for w, *_ in s], autojunk=False), i, j)
                    for i, t in enumerate(want) for j, (_, _, s) in enumerate(segs) if s), key=lambda x: -sum(b.size for b in x[0].get_matching_blocks()) / max(1, len(want[x[1]])))
    score, used, gaps = {}, set(), []
    for sm, i, j in pairs:
        r = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(want[i]))
        if i in score or j in used or r < .55:
            continue
        score[i] = r
        used.add(j)
        gaps += _gaps(i, lines[i], want[i], segs[j][2], sm, "bất kỳ thành viên" in lines[i])
    return lines, score, sorted(gaps, key=lambda g: g.no), at


def _gaps(i: int, line: str, t: list, s: list, sm: difflib.SequenceMatcher, joint: bool) -> list[Gap]:
    out, words = [], [w for w, *_ in t]
    cut = next((k for k in range(len(words) - 1) if words[k:k + 2] == ["trừ", "trường"]), len(words))      # sau chữ “trừ trường hợp” là phần ngoại lệ
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            continue
        lost, got = words[a1:a2], [w for w, *_ in s[b1:b2]]
        if joint and op == "insert":          # chỗ điền tên liên danh, tên được so riêng ở names.py
            continue
        if joint and set(lost) - SMALL:       # chữ mất nằm ngay cạnh tên liên danh
            op = "delete"
        near = s[max(0, b1 - 4):b2 + 4] or s[:4]
        at = (near[0][1], near[-1][2])
        if op == "delete":
            p, q = t[a1][1], t[a2 - 1][2]
            lead, tail = max(0, line.rfind(" ", 0, max(0, p - 22))), line.find(" ", q + 24)
            out.append(Gap(i + 1, "CHU_PHU" if set(lost) <= SMALL else "THIEU_CHU" if a1 < cut else "KHAC_CHU", f"{line[lead:p].lstrip()}[{line[p:q]}]{line[q:tail if tail > 0 else None]}", line[p:q], at))
        elif op == "insert" and all(w.isdigit() for w in got):
            continue
        elif set(lost) | set(got) <= SMALL:
            out.append(Gap(i + 1, "CHU_PHU", line[t[a1][1]:t[a2 - 1][2]] if lost else "", " ".join(got), at))
        else:
            out.append(Gap(i + 1, "KHAC_CHU", line[t[a1][1]:t[a2 - 1][2]] if lost else "", " ".join(got), at))
    return out
