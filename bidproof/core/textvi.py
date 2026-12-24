"""Đọc số tiền, số bằng chữ, ngày tháng và ngày làm việc trong văn bản tiếng Việt."""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from functools import lru_cache

FLAGS = re.I | re.S | re.U


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


@lru_cache(maxsize=1024)
def rx(pattern: str) -> re.Pattern:
    """Trong mẫu, ' ' khớp một hay nhiều khoảng trắng và ' ?' khớp không hoặc nhiều, vì PDF ngắt dòng giữa câu."""
    return re.compile(nfc(pattern).replace(" ?", r"\s*").replace(" ", r"\s+"), FLAGS)


def fold(s: str) -> str:
    """Chuẩn hóa để so tên: bỏ dấu câu, gộp khoảng trắng, chữ thường. Giữ dấu tiếng Việt."""
    return " ".join(re.findall(r"\w+", nfc(s).lower()))


# ---------- số bằng chữ ----------
_DIGIT = {"không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5,
          "lăm": 5, "nhăm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9}
_SCALE = {"tỷ": 10**9, "tỉ": 10**9, "triệu": 10**6, "nghìn": 10**3, "ngàn": 10**3}
_SKIP = {"đồng", "chẵn", "việt", "nam", "vnd", "vnđ", "linh", "lẻ", "và"}


def words_to_number(text: str) -> int | None:
    """'hai tỷ, năm trăm triệu đồng chẵn' -> 2500000000. Trả None nếu có từ lạ.

    Đọc đúng nghĩa đen, không đoán ý: 'hai tỷ, năm triệu' là 2.005.000.000.
    """
    toks = re.findall(r"\w+", nfc(text).lower())
    # "Việt Nam" chứa "nam" không dấu nên không đụng "năm"
    total = 0       # các lớp đã chốt
    group = 0       # nhóm ba chữ số đang đọc
    digit: int | None = None
    seen = False
    last_scale = None
    for t in toks:
        if t in _SKIP:
            continue
        if t in _DIGIT:
            if digit is not None:       # "hai năm" không phải cách đọc hợp lệ
                return None
            digit = _DIGIT[t]
            seen = True
        elif t == "mười":
            group += 10
            digit = None
            seen = True
        elif t == "mươi":
            group += (digit or 0) * 10
            digit = None
        elif t == "trăm":
            group += (digit or 0) * 100
            digit = None
        elif t == "rưỡi":
            if last_scale is None:
                return None
            total += last_scale // 2
        elif t in _SCALE:
            scale = _SCALE[t]
            group += digit or 0
            digit = None
            if scale == 10**9 and total and not group:
                total *= scale          # "nghìn tỷ"
            elif scale == 10**9 and total:
                total = (total + group) * scale
            else:
                total += group * scale
            group = 0
            last_scale = scale
        else:
            return None
    if not seen:
        return None
    return total + group + (digit or 0)


_ONES = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _three(n: int, full: bool) -> str:
    h, t, o = n // 100, n // 10 % 10, n % 10
    out = []
    if h or full:
        out.append(f"{_ONES[h]} trăm")
    if t == 0:
        if o:
            if out:
                out.append("linh")
            out.append(_ONES[o])
    elif t == 1:
        out.append("mười")
        if o:
            out.append("lăm" if o == 5 else _ONES[o])
    else:
        out.append(f"{_ONES[t]} mươi")
        if o:
            out.append({1: "mốt", 5: "lăm"}.get(o, _ONES[o]))
    return " ".join(out)


def number_to_words(n: int) -> str:
    if n == 0:
        return "không"
    if n >= 10**9:
        head, rest = divmod(n, 10**9)
        s = number_to_words(head) + " tỷ"
        return s + (" " + _below_billion(rest, True) if rest else "")
    return _below_billion(n, False)


def _below_billion(n: int, full: bool) -> str:
    parts = []
    for scale, name in ((10**6, "triệu"), (10**3, "nghìn"), (1, "")):
        g, n = divmod(n, scale)
        if g:
            parts.append((_three(g, bool(parts) or full) + " " + name).strip())
    return " ".join(parts)


# ---------- số tiền ----------
MONEY = rx(r"(?P<num>\d[\d.,]*\d|\d) ?(?P<unit>tỷ|tỉ|triệu|nghìn|ngàn)?(?: ?(?:đồng|vnđ|vnd|đ\b))")


def _num(s: str) -> float:
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s) and s.count(",") + s.count(".") > 1:
        return float(s.replace(",", ""))
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)


def money_value(m: re.Match) -> int | None:
    try:
        v = _num(m["num"])
    except ValueError:
        return None
    unit = (m["unit"] or "").lower()
    return round(v * _SCALE.get(unit, 1))


def fmt_money(v: int | None) -> str:
    return "không đọc được" if v is None else f"{v:,}".replace(",", ".") + " đồng"


# ---------- ngày ----------
DATE = rx(r"(?:ngày )?(?P<d>\d{1,2}) ?(?:/|-|tháng) ?(?P<m>\d{1,2}) ?(?:/|-|năm) ?(?P<y>\d{4})")


def date_value(m: re.Match) -> dt.date | None:
    try:
        return dt.date(int(m["y"]), int(m["m"]), int(m["d"]))
    except ValueError:
        return None


def fmt_date(d: dt.date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "chưa rõ"


# ---------- ngày làm việc ----------
def is_workday(d: dt.date, holidays: set[dt.date]) -> bool:
    return d.weekday() < 5 and d not in holidays


def workdays_before(deadline: dt.date, n: int, holidays: set[dt.date]) -> dt.date:
    """Ngày muộn nhất còn cách `deadline` ít nhất n ngày làm việc (không tính ngày deadline)."""
    d = deadline
    while n > 0:
        d -= dt.timedelta(days=1)
        if is_workday(d, holidays):
            n -= 1
    return d
