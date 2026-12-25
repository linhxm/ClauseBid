"""Soạn sẵn thư bảo lãnh và giấy ủy quyền từ mẫu chính thức. Đây là các tệp nhà thầu tự làm rồi scan đính kèm;
đơn dự thầu và thỏa thuận liên danh thì lập ngay trên Hệ thống.

Nguyên văn mẫu không đổi một chữ. Chỗ nào có dữ liệu trong hồ sơ thì điền, chỗ nào không có thì tô vàng để người điền.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import re
from functools import lru_cache
from pathlib import Path

from ..core.textvi import fmt_money, number_to_words
from .extract import Package

FILE = Path(__file__).resolve().parents[2] / "data/templates/drafts.json"
KINDS = {"04A": "Thư bảo lãnh, nhà thầu độc lập", "04B": "Thư bảo lãnh, nhà thầu liên danh", "UQ": "Giấy ủy quyền"}
_BLANK = re.compile(r"_+\s*\[(?P<h>[^\]]+)\]|_{2,}")


TT168 = dt.date(2026, 11, 14)


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


def wording(kind: str, day: dt.date | None, talk: bool = False) -> list[str]:
    """Các dòng của mẫu áp dụng cho HSMT phát hành ngày `day`. Chưa biết ngày thì dùng mẫu mới nhất. `talk`: bản có cam kết thương thảo hợp đồng."""
    d = _data()
    key = f"{kind}-168" if f"{kind}-168" in d and (day is None or day >= TT168) else kind
    return d[f"{key}-TT" if talk and f"{key}-TT" in d else key]["dong"]


def values(p: Package, company: str, partners: list[str]) -> dict[str, str]:
    money, days = p.one("bao_dam_gia_tri"), p.one("bao_dam_ngay")
    v = {"nha_thau": " + ".join([company, *partners]) if partners else company, "goi": p.ten_goi, "chu_dau_tu": p.chu_dau_tu,
         "tien": f"{fmt_money(money.value)} (bằng chữ: {number_to_words(money.value)} đồng)" if money and isinstance(money.value, int) else "",
         "ngay": str(int(days.value)) if days else ""}
    if p.dong_thau:
        v |= {"d": f"{p.dong_thau:%d}", "m": f"{p.dong_thau:%m}", "y": f"{p.dong_thau:%Y}"}
    return v


def _pick(hint: str, v: dict[str, str], jv: bool) -> str:
    h = hint.lower()
    for word, key in (("chủ đầu tư", "chu_dau_tu"), ("tên nhà thầu", "nha_thau"), ("nhà thầu liên danh", "nha_thau"), ("tên gói thầu", "goi"), ("giá trị bằng số", "tien")):
        if word in h and not h.startswith(("ghi tên, số", "ghi địa chỉ", "ghi tên người")):
            s = v.get(key, "")
            return f"Nhà thầu liên danh {s}" if jv and key == "nha_thau" and s and "đầy đủ" not in h else s
    return ""


def fill(kind: str, v: dict[str, str], day: dt.date | None = None, talk: bool = False) -> list[list[tuple[str, str]]]:
    """Mỗi dòng là các đoạn (chữ, loại): "" là nguyên văn mẫu, "co" là đã điền, "thieu" là chờ người điền."""
    out = []
    for line in wording(kind, day, talk):
        if kind != "UQ" and re.match(r"Bảo lãnh (?:dự thầu )?này có hiệu lực", line):
            line = line.split(" có hiệu lực")[0] + " có hiệu lực trong ___[số ngày] ngày, kể từ ngày ___[ngày] tháng ___[tháng] năm ___[năm]."
        runs, at = [], 0
        for m in _BLANK.finditer(line):
            h = m["h"] or ""
            got = {"số ngày": v.get("ngay"), "ngày": v.get("d"), "tháng": v.get("m"), "năm": v.get("y")}.get(h) if h in {"số ngày", "ngày", "tháng", "năm"} else _pick(h, v, kind == "04B")
            runs += [(re.sub(r"\(\d\)", "", line[at:m.start()]), ""), (got, "co") if got else (f"[{h or 'điền'}]", "thieu")]
            at = m.end()
        runs.append((re.sub(r"\(\d\)", "", line[at:]), ""))
        fixed = []
        for t, k in runs:                           # dính chữ ở mẫu gốc: “là____”
            if fixed and k and fixed[-1][0] and not fixed[-1][0].endswith((" ", "(", "“")):
                fixed[-1] = (fixed[-1][0] + " ", fixed[-1][1])
            if fixed and not k and fixed[-1][1] and t and t[0].isalnum():
                t = " " + t
            if t:
                fixed.append((t, k))
        out.append(fixed)
    return out


def docx_file(kind: str, p: Package, company: str, partners: list[str]) -> tuple[bytes, list[str]]:
    """Tệp Word và danh sách chỗ còn phải điền."""
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
    from docx.shared import Cm, Pt
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(3), Cm(2), Cm(2), Cm(2)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(13)
    st.paragraph_format.space_after, st.paragraph_format.line_spacing = Pt(6), 1.15
    holes = []
    for runs in fill(kind, values(p, company, partners), p.phat_hanh, bool(p.thuong_thao)):
        q, text = d.add_paragraph(), "".join(t for t, _ in runs)
        title = text.isupper() or text.startswith("(áp dụng")
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER if title else WD_ALIGN_PARAGRAPH.RIGHT if text.startswith(("Đại diện hợp pháp", "[ghi tên, chức danh, ký")) else WD_ALIGN_PARAGRAPH.JUSTIFY
        for t, k in runs:
            r = q.add_run(t)
            r.bold = text.isupper()
            if k == "thieu":
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
                holes.append(t.strip("[]"))
    if kind != "UQ" and p.thuong_thao is None:
        holes.append("chưa rõ phương thức một túi hay hai túi hồ sơ để chọn đúng bản mẫu, hãy điền ở Thông tin gói thầu")
    d.core_properties.author, d.core_properties.title = company, KINDS[kind]
    out = io.BytesIO()
    d.save(out)
    return out.getvalue(), list(dict.fromkeys(holes))
