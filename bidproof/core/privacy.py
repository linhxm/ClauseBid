"""Che dữ liệu cá nhân trước khi chữ rời máy này. Áp dụng cho mọi lời gọi mô hình ngôn ngữ, Embedding, SmartBot, SmartVoice.

Che: số định danh, điện thoại, thư điện tử, số tài khoản, tên người đứng sau danh xưng hoặc nhãn họ tên.
Không che: tiền, ngày, mã gói thầu, tên doanh nghiệp, vì đó là nội dung cần kiểm. Không che được chữ nằm trong ảnh gửi SmartReader.
"""
from __future__ import annotations

import re

_UP = "A-ZÀ-ÖØ-ÝĂĐĨŨƠƯẠ-Ỹ"
_WORD = rf"[{_UP}][a-zà-öø-ýăđĩũơưạ-ỹ]*"
_NAME = rf"{_WORD}(?:[ \t]+{_WORD}){{1,4}}"
RULES = [
    ("[thư điện tử]", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("[số định danh]", re.compile(r"(?i)((?:cccd|cmnd|căn cước(?: công dân)?|chứng minh nhân dân|số định danh(?: cá nhân)?|hộ chiếu)(?:\s*/\s*\w+)*\s*(?:số)?\s*[:.]?\s*)([A-Z]?\d[\d .]{6,16}\d)")),
    ("[số tài khoản]", re.compile(r"(?i)((?:số tài khoản|tài khoản số|số tk|stk)\s*[:.]?\s*)(\d[\d .\-]{4,22}\d)")),
    ("[điện thoại]", re.compile(r"(?i)((?:điện thoại|đt|di động|hotline|zalo|tel|phone)\s*(?:số)?\s*[:.]?\s*)(\+?\(?\d[\d .()\-]{6,16}\d)")),
    ("[điện thoại]", re.compile(r"(?<![\d.,/\-])(?:\+84|0)[ .\-]?[35789]\d(?:[ .\-]?\d){7}(?![\d/]|[.,]\d)")),
    ("[số định danh]", re.compile(r"(?<![\d.,/\-])0\d{11}(?![\d/]|[.,]\d)")),
    ("[họ tên]", re.compile(rf"((?:\b(?:[Hh]ọ và tên|[Hh]ọ tên|[Nn]gười liên hệ|[Nn]gười đại diện|[Đđ]ại diện)\s*:\s*)(?:(?:Ông|Bà|ông|bà)\s*:?\s+)?|\b(?:Ông|Bà|ông|bà|Mr\.?|Ms\.?|Mrs\.?)\s*:?\s+)({_NAME})")),
]


def mask(text: str) -> str:
    return scan(text)[0]


def scan(text: str) -> tuple[str, dict[str, int]]:
    """Chữ đã che và số chỗ đã che theo từng loại."""
    count: dict[str, int] = {}
    for label, rx in RULES:
        def put(m, label=label):
            count[label] = count.get(label, 0) + 1
            return (m[1] if m.re.groups else "") + label
        text = rx.sub(put, text)
    return text, count
