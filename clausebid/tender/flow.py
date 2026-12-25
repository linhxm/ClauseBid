"""Đọc yêu cầu trong bảng của HSMT thật: nối trang, bỏ ô thừa, nhưng mọi trích dẫn vẫn neo về nguyên bản.

Bảng tiêu chuẩn trong HSMT theo mẫu thường bị ngắt giữa trang và xen chữ của cột bên ("Phải thỏa mãn yêu cầu này",
"Mẫu số 08"), chú thích "(7)" chen vào số. Dòng chữ đã làm sạch chỉ để TÌM, bằng chứng luôn cắt từ trang gốc.
"""
from __future__ import annotations

import re
from array import array

from ..core.ledger import Evidence
from ..core.textvi import MONEY, money_value, nfc, rx
from .ingest import Clause, Document

_NOISE = re.compile(nfc(
    r"phải\s+thỏa\s+mãn(?:\s+yêu(?:\s+cầu(?:\s+này)?)?)?|phải\s+thỏa(?=\s*\n)|mãn\s+yêu(?:\s+cầu)?(?:\s+này)?(?=\s*\n)|(?<=\n)\s*(?:yêu\s+)?cầu\s+này(?=\s*\n)"
    r"|(?<=\n)\s*không\s+áp\s+dụng(?=\s*\n)|(?<=\n)\s*mẫu\s+số(?:\s+\d{1,2}[A-D]?)?(?=\s*(?:\n|$))"
    r"|\(\s*tương\s+đương\s+với\s+phần\s+công\s+việc\s+đảm\s+nhận\s*\)"
    r"|(?<!\d)\(\d{1,2}\)|(?<=\d)\s?\(\d{1,2}\)|(?<=vnđ)\s?\d{1,2}\)"
    r"|\[\s*(?:ghi|hệ thống|theo|trường hợp|trích|căn cứ|điền|nêu|liệt kê|chủ đầu tư)[^\]]{0,700}\]"), re.I)
STOP = r"(?:(?!ví dụ|ghi chú|doanh thu bình quân).)"
M = MONEY.pattern


class Flow:
    """Dòng chữ liên tục của các điều khoản cùng vai, kèm vị trí gốc của từng ký tự."""

    def __init__(self, clauses: list[Clause]):
        self.clauses, out, self.at = clauses, [], array("q")
        for i, c in enumerate(clauses):
            mask = bytearray(len(c.text) + 1)
            for m in _NOISE.finditer(c.text):
                mask[m.start():m.end()] = b"\x01" * (m.end() - m.start())
            for j, ch in enumerate(c.text + "\n"):
                space = ch.isspace() or mask[j] == 1
                if space and (not out or out[-1] == " "):
                    continue
                out.append(" " if space else ch)
                self.at.append(i << 24 | j)
        self.text = "".join(out)

    def where(self, pos: int) -> tuple[Clause, int]:
        v = self.at[pos]
        c = self.clauses[v >> 24]
        return c, c.start + (v & 0xFFFFFF)

    def cite(self, a: int, b: int, label: str) -> tuple[Clause, Evidence]:
        """Neo cho đoạn [a, b). Đoạn vắt qua hai trang thì lấy phần nằm cùng trang với ký tự cuối, nơi có con số."""
        last, end = self.where(b - 1)
        first, start = self.where(a)
        if (first.src, first.page) != (last.src, last.page):
            while a < b and (self.where(a)[0].src, self.where(a)[0].page) != (last.src, last.page):
                a += 1
            start = self.where(a)[1]
        doc: Document = last.src
        text = doc.pages[last.page - 1].text
        while end + 1 < len(text) and text[end].isalnum() and text[end + 1].isalnum():
            end += 1
        return last, doc.span(last.page, start, end + 1, label)

    def find(self, pattern: str):
        return rx(pattern).finditer(self.text)


# ---------- mẫu tìm trên dòng chữ đã nối ----------
_MIN = r"(?:tối thiểu|ít nhất|không thấp hơn|không nhỏ hơn|≥|>=)(?: là)? ?:? ?"
_N = r"(?P<n>\d{1,2})(?: \([^)]{1,20}\))?"
PATTERNS: list[tuple[str, str]] = [
    ("doanh_thu", rf"doanh thu bình quân{STOP}{{0,420}}?{_MIN}{M}"),
    ("nguon_luc", rf"nguồn lực tài chính{STOP}{{0,520}}?(?:giá trị (?:tối thiểu )?(?:là)?|tối thiểu(?: là)?|gói thầu(?: là)?) ?:? ?{M}"),
    ("bao_dam_gia_tri", rf"giá trị bảo đảm dự thầu ?:(?:(?!\.\s).){{0,90}}?{M}"),
    ("bao_dam_gia_tri", r"tổng giá trị bảo đảm dự thầu[^\d.;]{0,60} (?P<num>\d{1,3}(?:\.\d{3})+)(?P<unit>)(?!\d)"),
    ("bao_dam_ngay", r"thời gian có hiệu lực của bảo đảm dự thầu ?:? ?(?:là)? ?:? ?(?:≥|tối thiểu)? ?(?P<n>\d{2,3}) ?ngày"),
    ("hsdt_ngay", r"(?:thời hạn|thời gian)(?: có)? hiệu lực của (?:e-)?(?:hsdt|hsđx|hồ sơ dự thầu) ?(?:là)? ?:? ?(?:≥|tối thiểu)? ?(?P<n>\d{2,3}) ?ngày"),
    ("hop_dong_tt", rf"(?:tối thiểu|ít nhất) {_N} hợp đồng tương tự{STOP}{{0,900}}?(?:quy mô|giá trị)[^:≥]{{0,40}}(?:tối thiểu)? ?[:≥] ?{M}"),
    ("hop_dong_tt", rf"{_N} công trình có ?:? ?(?P<tc>loại kết cấu{STOP}{{3,260}}?),? ?(?:và )?có giá trị (?:là|tối thiểu)? ?:? ?{M}"),
    ("hop_dong_tt", rf"(?<!\d){_N} hợp đồng (?P<tc>cung cấp|thi công|xây lắp|dịch vụ){STOP}{{0,160}}?có giá trị ?(?:tối thiểu|là|≥|:)* ?{M}"),
]
_YEAR = r"(?:tối thiểu|ít nhất|≥|từ)? ?(?P<nam>\d{1,2}) năm"
_CUT = re.compile(r"\s+(?:-|–|chất lượng|công suất|trọng lượng|tải trọng|dung tích|≥|>=|có |còn |\()", re.I)


def _rows(text: str, a: int, b: int) -> list[tuple[int, int, int]]:
    """Các dòng của bảng, theo số thứ tự tăng liên tiếp 1, 2, 3… Trả (số, đầu, cuối) trong đoạn [a, b)."""
    out, want, at = [], 1, a
    while True:
        m = re.compile(rf"(?<![\w.,≥]) ?{want}\.? (?=[A-ZĐÔÁẢ][^\W\d]*[ ,])").search(text, at, b)
        if not m:
            break
        out.append([want, m.end(), b])
        if len(out) > 1:
            out[-2][2] = m.start()
        want, at = want + 1, m.end()
    return [tuple(x) for x in out]


def staff(fl: Flow):
    """Bảng nhân sự chủ chốt: (vị trí, số lượng, số năm, đầu, cuối)."""
    for h in fl.find(r"vị trí công việc số lượng kinh nghiệm trong các công việc tương tự.{0,60}?chuyên môn"):
        stop = re.compile(r"Ghi chú|Mục \d+\.|Bảng (?:số )?\d|[Tt]iêu chuẩn đánh giá về kỹ thuật|b\) Thiết bị").search(fl.text, h.end())
        for _, a, b in _rows(fl.text, h.end(), min(stop.start() if stop else len(fl.text), h.end() + 9000)):
            m = re.compile(r"(?P<vt>[^\d≥]{4,110}?) (?P<n>\d{1,2})(?: người)? (?=\D)").match(fl.text, a, b)
            if not m or not re.match(r"[A-ZĐ]", m["vt"]):
                continue
            if not 0 < int(m["n"]) <= 60 or len(m["vt"].split()) < 2:
                continue
            y = rx(_YEAR).search(fl.text[m.end():min(b, m.end() + 220)])
            yield m["vt"].strip(" .,-"), int(m["n"]), int(y["nam"]) if y else None, a, m.end() + (y.end() if y else 0)


def machines(fl: Flow):
    """Bảng thiết bị chủ yếu: (tên, số lượng, đầu, cuối). Số lượng là số đứng cuối dòng của bảng."""
    for h in fl.find(r"loại thiết bị và đặc điểm thiết bị số lượng tối thiểu cần có"):
        stop = re.compile(r"Ghi chú|Mục \d|Nhà thầu phải|\d\.\d\.? ").search(fl.text, h.end())
        rows = _rows(fl.text, h.end(), min(stop.start() if stop else len(fl.text), h.end() + 9000))
        for _, a, b in rows:
            body = fl.text[a:b].rstrip()
            q = re.search(r"(?<![\w.,≥]) ?(\d{1,2})(?: (?:chiếc|cái|bộ|máy|xe))?$", body)
            cut = _CUT.search(body)
            name = body[:cut.start() if cut else min(len(body), 80)].strip(" .,-:")
            if q and 3 < len(name) < 90 and "yêu cầu" not in name.lower():
                yield name, int(q[1]), a, a + max(len(name), 1)


def lots(fl: Flow) -> list[dict]:
    """Bảng năng lực của gói chia phần: ước tính, doanh thu, quy mô hợp đồng tương tự của từng phần."""
    out = []
    for h in fl.find(r"doanh thu bình quân[^:]{0,60}tính chất hợp đồng tương tự quy mô hợp đồng tương tự"):
        num = r"(\d{1,3}(?:\.\d{3})+)"
        for m in re.compile(rf"(?P<ten>(?:Phần|Lô) \d{{1,2}}[^\n]{{0,90}}?|Tổng giá trị[^\d]{{0,60}}?) {num} {num} (?:[^\d]{{0,40}}\d?[^\d]{{0,20}}(?:số )?\d{{0,2}} )?{num}").finditer(fl.text, h.end(), min(len(fl.text), h.end() + 6000)):
            v = [int(x.replace(".", "")) for x in m.groups()[1:4]]
            out.append({"ten": m["ten"].strip(), "uoc_tinh": v[0], "doanh_thu": v[1], "hop_dong": v[2], "a": m.start(), "b": m.end()})
    return out


__all__ = ["Flow", "PATTERNS", "lots", "machines", "money_value", "staff"]
