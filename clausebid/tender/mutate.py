"""Tự thử bộ kiểm trên chính thư bảo lãnh của người dùng.

Cách làm lấy từ kiểm thử đột biến trong phần mềm: cài từng lỗi vào một bản sao của thư, chạy lại bộ kiểm, đếm xem bắt được bao nhiêu.
Nhờ vậy câu “không thấy lỗi” đi kèm một con số đo trên đúng câu chữ, đúng cách trình bày của thư này. Bản sao nằm trong thư mục tạm và bị xóa ngay.
"""
from __future__ import annotations

import re
import tempfile
import unicodedata
from pathlib import Path

from ..core.textvi import MONEY, nfc, rx
from . import bid, ingest, pledge
from .extract import Package

KEY = {"hoặc", "không", "phải", "chối"}         # thiếu một chữ này là phạm vi cam kết đổi
MOST = 160                                       # số bản sao tối đa một lượt
HARMLESS = {
    "viết đủ chữ hồ sơ dự thầu": lambda t: t.replace("E-HSDT", "hồ sơ dự thầu").replace("E-HSMT", "hồ sơ mời thầu"),
    "đánh số 1) thay vì 1.": lambda t: re.sub(r"(?m)^(\d)\. ", r"\1) ", t),
    "đặt dấu kiểu huỷ, thoả": lambda t: t.replace("hủy", "huỷ").replace("thỏa", "thoả"),
    "thêm khoảng trắng": lambda t: t.replace(" ", "  "),
    "viết hoa chữ Nhà thầu": lambda t: t.replace("Nhà thầu", "NHÀ THẦU"),
}


def bare(w: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).replace("đ", "d").replace("Đ", "D")


def faults(text: str, names: dict[str, list[str]]) -> list[tuple[str, str, str]]:
    """Các bản sao có đúng một lỗi: (nhóm lỗi, lỗi gì, toàn văn mới)."""
    out: list[tuple[str, str, str]] = []

    def put(kind: str, what: str, a: int, b: int, new: str) -> None:
        if text[a:b] != new:
            out.append((kind, what, text[:a] + new + text[b:]))

    for no, (a, b) in enumerate(pledge.segments(text), 1):
        seg = text[a:b]
        if len(seg.split()) < 8 or "vô điều kiện" in seg:
            continue
        put("Bỏ cả một cam kết", f"cam kết {no}", a, b, "")
        for m in re.finditer(r"\w+\s*", seg):
            if nfc(m[0]).strip().lower() in KEY:
                near = " ".join(seg[max(0, m.start() - 14):m.end() + 14].split())
                put("Bỏ một chữ trong cam kết", f"chữ “{m[0].strip()}” ở cam kết {no}, đoạn “…{near}…”", a + m.start(), a + m.end(), "")
    for m in MONEY.finditer(text):
        d = m["num"]
        put("Đổi số tiền", f"“{d}” bớt một chữ số", m.start("num"), m.end("num"), d[:-1])
        put("Đổi số tiền", f"“{d}” đổi chữ số đầu", m.start("num"), m.end("num"), str(int(d[0]) % 9 + 1) + d[1:])
    for m in rx(r"bằng chữ ?: ?(?P<w>[^)\n]{6,120})").finditer(text):
        w = m["w"].split(" ")
        for j in range(min(len(w) - 1, 6)):
            put("Đổi số tiền", f"bỏ chữ “{w[j]}” trong phần bằng chữ", m.start("w"), m.end("w"), " ".join(w[:j] + w[j + 1:]))
    if (m := rx(r"hiệu lực[^.;]{0,60}?(?P<n>\d{2,3}) (?:\([^)]*\) )?ngày").search(text)):
        for cut in (1, 30):
            put("Bớt ngày hiệu lực", f"{m['n']} ngày còn {int(m['n']) - cut} ngày", m.start("n"), m.end("n"), str(int(m["n"]) - cut))
    for m in rx(r"(?:vô điều kiện|không hủy ngang)").finditer(text):
        put("Bỏ cam kết vô điều kiện", f"bỏ “{m[0]}”", m.start(), m.end(), "")
    for what, group in names.items():
        for name in group:
            for at in [m.start() for m in re.finditer(re.escape(name), text)][:3]:
                w = name.split(" ")
                for j in range(1, len(w)):
                    if not re.search(r"\w", w[j]):          # bỏ dấu gạch nối thì tên vẫn đúng
                        continue
                    put(f"Sai tên {what}", f"thiếu chữ “{w[j]}”", at, at + len(name), " ".join(w[:j] + w[j + 1:]))
                    put(f"Sai tên {what}", f"“{w[j]}” mất dấu", at, at + len(name), " ".join([*w[:j], bare(w[j]), *w[j + 1:]]))
    return out


def run(p: Package, doc: ingest.Document, gate, others: list[ingest.Document] = (), company: str = "") -> dict | None:
    """Đếm số lỗi cài vào mà bộ kiểm nêu ra. None khi thư còn trang chưa đọc được."""
    if any(x.unread for x in doc.pages) or not any(x.text.strip() for x in doc.pages):
        return None
    text = pledge.join(doc)[0]
    team = [n for d in others if bid.kind_of(d) == "lien_danh" for n in bid.members(d)]
    names = {"chủ đầu tư": [p.chu_dau_tu] if p.chu_dau_tu else [], "gói thầu": [p.ten_goi] if p.ten_goi else [], "nhà thầu": team or ([company] if company else [])}
    with tempfile.TemporaryDirectory() as d:
        n = 0

        def look(t: str) -> dict[str, tuple[str, str]]:
            nonlocal n
            n += 1
            f = Path(d) / f"{n}.txt"             # mỗi bản một tệp, để phần đọc lại bằng chứng không lấy nhầm bản trước
            f.write_text(t, encoding="utf-8")
            got: dict[str, tuple[str, str]] = {}
            for i in bid.check_guarantee(p, ingest.load(f), gate, others, company):
                if i.id not in got or got[i.id][0] == "DAT":
                    got[i.id] = (i.status, i.detail)
            f.unlink()
            return got

        base = look(text)
        worse = lambda got: [k for k, v in got.items() if v != base.get(k) and v[0] != "DAT"]        # noqa: E731
        every = faults(text, names)
        step = max(1, -(-len(every) // MOST))
        rows, miss = {}, []
        for kind, what, new in every[::step]:
            got = look(new)
            bad = worse(got)
            r = rows.setdefault(kind, {"nhom": kind, "cai": 0, "loi": 0, "xem": 0})
            r["cai"] += 1
            r["loi" if any(got[k][0] == "LOI" for k in bad) else "xem"] += bool(bad)
            if not bad:
                miss.append(f"{kind}: {what}")
        calm = {k: new for k, f in HARMLESS.items() if (new := f(text)) != text}
        false = [k for k, new in calm.items() if any(v[0] == "LOI" and base.get(i, ("",))[0] != "LOI" for i, v in look(new).items())]
    cai = sum(r["cai"] for r in rows.values())
    return {"tep": doc.name, "cai": cai, "bat": cai - len(miss), "loi": sum(r["loi"] for r in rows.values()), "nhom": list(rows.values()), "sot": miss, "vo_hai": len(calm), "bao_nham": false}
