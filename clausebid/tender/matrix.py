"""Bảng đáp ứng: mọi điều HSMT bắt nhà thầu phải có hoặc phải nộp, mỗi dòng mở lại được trang gốc và có ô để đánh dấu đã xong.

Ba nhóm: giấy tờ phải nộp (Mục 10 CDNT và Mục 10.8 BDL), năng lực (đã so với hồ sơ công ty), và yêu cầu riêng của gói này
(câu có chữ "phải", "tối thiểu"… nằm ngoài chữ mẫu).
"""
from __future__ import annotations

import hashlib
import io
import re

from ..core.textvi import fold, rx
from .extract import Package
from .template import OUT

GROUPS = {"giay_to": "Giấy tờ phải nộp", "nang_luc": "Năng lực và kinh nghiệm", "yeu_cau": "Yêu cầu riêng của gói này"}
_PARTS = rx(r"thành phần của (?:e- ?)?hs(?:dt|đx)")
_MORE = rx(r"nhà thầu phải nộp cùng với (?:e- ?)?hs(?:dt|đx) các tài liệu sau đây ?:?")
_STOP = re.compile(r"(?:E\s?-\s?)?CDNT\s+\d{1,2}\.\d")
_BULLET = re.compile(r"(?:^|\n)\s*(?:[-+•*]|[a-zđ]\))\s+|(?<=[:;.])\s+-\s+")
_SKIP = rx(r"^(?:các nội dung khác|chi tiết cdnt|nội dung khác (?:theo )?quy định|mục \d)|bao gồm$|trang \d+$")       # câu dẫn, đầu trang, phần còn lại của câu viện dẫn
_HANG = rx(r" (?:theo|theo quy định tại|quy định tại|theo yêu cầu tại|tại)$")          # số mục nằm ở điều khoản sau nên câu bị cụt


def _id(*parts: object) -> str:
    return hashlib.sha1("|".join(fold(str(x)) for x in parts).encode()).hexdigest()[:10]


def papers(p: Package) -> list[dict]:
    """Giấy tờ phải nộp, theo đúng chữ của HSMT."""
    out, seen = [], set()

    def add(c, a: int, b: int) -> None:
        raw = c.text[a:b]
        raw = raw[:cut] if (cut := raw.find("[")) > 8 else raw
        a, b = a + len(raw) - len(raw.lstrip()), a + len(raw.rstrip())
        text = re.sub(r"^\d+(?:\.\d+)*\.\s+|^\d+\.\d+\s+", "", " ".join(c.text[a:b].split()))
        text = _HANG.sub("", text.strip(" ;.:,")).strip(" ;.:,")
        if len(text) < 8 or _SKIP.search(text) or text[0] == "[" or (k := fold(text)[:60]) in seen:
            return
        seen.add(k)
        out.append({"id": _id("giay_to", text[:80]), "nhom": "giay_to", "yeu_cau": text[0].upper() + text[1:], "dieu_kien": bool(re.search(r"nếu có|đối với nhà thầu liên danh|nếu là nhà thầu liên danh", text)),
                    "evidence": c.span(p.doc, a, b).__dict__})

    cs = p.clauses
    for i, c in enumerate(cs):                      # Mục 10 Chỉ dẫn nhà thầu: 10.1, 10.2…
        if c.role != "cdnt" or not _PARTS.search(c.text[:200]):
            continue
        n = c.label.rstrip(".")
        if n.isdigit():
            got = [x for x in cs[i + 1:i + 30] if x.src is c.src and re.fullmatch(rf"{n}\.\d+\.?", x.label)]
        else:                                       # hồ sơ bị mất số mục: lấy các dòng 1, 2, 3 ngay sau đó
            got = []
            for x in cs[i + 1:i + 9]:
                if x.label.rstrip(".") != str(len(got) + 1):
                    break
                got.append(x)
        for x in got:
            head = _BULLET.search(x.text)
            if head and len(x.text) > 220:          # một mục gồm nhiều gạch đầu dòng thì mỗi gạch là một giấy tờ
                _bullets(x, 0, len(x.text), add)
            else:
                add(x, 0, len(x.text))
        if got:
            break
    if not out:                                     # tiêu đề mục bị mất chữ do phông lỗi: nhận ra danh sách nhờ dòng đầu là đơn dự thầu
        for i, c in enumerate(cs):
            if c.role == "cdnt" and re.match(r"1\.\s+Đơn dự thầu", c.text):
                for n, x in enumerate(cs[i:i + 8], 1):
                    if x.label != f"{n}.":
                        break
                    add(x, 0, len(x.text))
                break
    on = False
    for c in cs:                                    # bảng dữ liệu, Mục 10.8: danh sách riêng của gói, có thể vắt sang trang sau
        if c.role != "bdl":
            on = False
            continue
        a, m = 0, _MORE.search(c.text)
        if m:
            on, a = True, m.end()
        if on:
            stop = _STOP.search(c.text, a)
            _bullets(c, a, stop.start() if stop else len(c.text), add)
            on = not stop
    return out


def _bullets(c, a: int, b: int, add) -> None:
    cuts = [m.end() for m in _BULLET.finditer(c.text, a, b)]
    starts = [m.start() for m in _BULLET.finditer(c.text, a, b)]
    if not cuts:
        return add(c, a, min(b, a + 600))
    if starts[0] - a > 25:
        if c.text[a:starts[0]].rstrip().endswith(":"):          # các gạch sau chỉ giải thích cho giấy tờ này
            return add(c, a, min(b, a + 600))
        add(c, a, starts[0])
    for x, y in zip(cuts, starts[1:] + [b]):
        add(c, x, min(y, x + 600))


def build(p: Package, fit: dict | None, own: dict, bid: dict | None = None) -> list[dict]:
    rows = papers(p)
    ready = {k: any(d["loai"] == k and not any(i["status"] == "LOI" for i in d["muc"]) for d in (bid or {}).get("tai_lieu", [])) for k in ("bao_lanh", "don", "lien_danh")}
    for r in rows:
        low = r["yeu_cau"].lower()
        kind = "lien_danh" if "liên danh" in low[:25] else "bao_lanh" if "bảo đảm dự thầu" in low[:25] else "don" if low.startswith("đơn dự thầu") else ""
        r |= {"trang_thai": "DAT" if ready.get(kind) else "CHUA_RO", "ghi": "Đã kiểm ở thẻ Hồ sơ dự thầu" if ready.get(kind) else ""}
    for x in (fit or {}).get("dong", []):
        rows.append({"id": _id("nang_luc", x["loai"], x["can"]), "nhom": "nang_luc", "yeu_cau": f"{x['ten']}: {x['can']}", "trang_thai": x["status"], "ghi": f"Công ty có: {x['co']}" + (f". {x['cach']}" if x["cach"] else ""),
                     "dieu_kien": False, "evidence": x["evidence"]})
    seen = {fold(r["yeu_cau"])[:60] for r in rows}
    cited = [(r["evidence"]["path"], r["evidence"]["page"], *r["evidence"]["char"]) for r in rows] + [(q.evidence.path, q.evidence.page, *q.evidence.char) for q in p.reqs]
    for d in own["doan"]:
        if not d["phai"] or d["vai"] not in ("bdl", "tcdg", "ky_thuat") or d["so_chu"] < 8:
            continue
        text, e = " ".join(re.sub(r"^\s*(?:[-+•*]|[a-zđ]\)|\d+[.)])\s*", "", d["text"]).split()), d["evidence"]
        if (k := fold(text)[:60]) in seen or text.endswith(":") or text.startswith("Phải thỏa mãn") or any(pa == e["path"] and pg == e["page"] and a < e["char"][1] and e["char"][0] < b for pa, pg, a, b in cited):
            continue
        seen.add(k)
        rows.append({"id": _id("yeu_cau", text[:80]), "nhom": "yeu_cau", "yeu_cau": text[:500], "trang_thai": "CHUA_RO", "ghi": "", "dieu_kien": False, "evidence": e})
    for r in rows:
        r["bi_loai"] = bool(OUT.search(r["yeu_cau"]))
    return rows


def xlsx(r: dict, rows: list[dict], marks: dict) -> bytes:
    """Bảng đáp ứng để chia việc trong nhóm. Cột đầu là số thứ tự, cột cuối để trống cho người phụ trách ghi."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    w = openpyxl.Workbook()
    s = w.active
    s.title = "Bang dap ung"
    s.append([f"Bảng đáp ứng: {r['goi']['ten_goi'] or r['tep']}"])
    s.append([f"Lập từ {r['tep']}, SHA-256 {r['sha256'][:16]}. Mỗi dòng ghi trang gốc để đối chiếu. Bảng chỉ gồm yêu cầu công cụ đọc được."])
    s.append(["STT", "Nhóm", "Yêu cầu của hồ sơ mời thầu", "Tệp", "Trang", "Đối chiếu của công cụ", "Trạng thái", "Ghi chú", "Người phụ trách"])
    label = {"DAT": "Đạt", "THIEU": "Thiếu", "CHUA_RO": "Chưa làm"}
    for i, x in enumerate(rows, 1):
        m = marks.get(x["id"], {})
        s.append([i, GROUPS[x["nhom"]], x["yeu_cau"], re.split(r"[\\/]", x["evidence"]["path"])[-1], x["evidence"]["page"], x["ghi"], "Xong" if m.get("xong") else label[x["trang_thai"]], m.get("ghi_chu", ""), ""])
    line = Border(bottom=Side("thin", color="C9CAC5"))
    for row in s.iter_rows(min_row=3, max_row=s.max_row):
        for c in row:
            c.alignment, c.border = Alignment(wrap_text=True, vertical="top"), line
            if isinstance(c.value, str) and c.value[:1] in "=+-@":      # chữ của hồ sơ không được chạy như công thức
                c.data_type = "s"
                c.quotePrefix = True
    for c in s[3]:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="F1F1EF")
    s["A1"].font = Font(bold=True, size=14)
    for k, v in zip("ABCDEFGHI", (6, 22, 70, 22, 8, 40, 12, 30, 20)):
        s.column_dimensions[k].width = v
    dv = DataValidation(type="list", formula1='"Chưa làm,Đang làm,Xong,Đạt,Thiếu,Không áp dụng"', allow_blank=True)
    s.add_data_validation(dv)
    dv.add(f"G4:G{max(4, s.max_row)}")
    s.freeze_panes, s.auto_filter.ref = "D4", f"A3:I{max(4, s.max_row)}"
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight, s.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, 0, True
    buf = io.BytesIO()
    w.save(buf)
    return buf.getvalue()
