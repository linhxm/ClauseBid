"""Kiểm bảng giá dự thầu theo Điều 31 NĐ 214/2025: phép nhân, phép cộng, ô bỏ trống, và so với bảng khối lượng mời thầu."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..core.textvi import fmt_money, fold
from .ingest import Document

DIEU31 = {"van_ban_id": "214/2025/NĐ-CP", "dieu": "31", "khoan": "1"}
PHAMVI = {"van_ban_id": "214/2025/NĐ-CP", "dieu": "31", "khoan": "2"}
COLS = {"ten": ("mô tả", "hạng mục", "nội dung", "công việc", "danh mục", "tên hàng", "tên dịch vụ"), "dvt": ("đơn vị", "đvt"), "sl": ("khối lượng", "số lượng"),
        "gia": ("đơn giá",), "tien": ("thành tiền",)}
_TOTAL = re.compile(r"^(?:tổng|cộng)\b|tổng cộng|tổng giá")
_VAT = re.compile(r"thuế|vat|gtgt|dự phòng")


@dataclass
class Row:
    ten: str
    dvt: str
    sl: float | None
    gia: float | None
    tien: float | None
    page: int
    a: int
    b: int
    no: int                     # thứ tự dòng trong trang tính


@dataclass
class Table:
    doc: Document
    rows: list[Row]
    totals: list[Row]
    extra: list[Row]            # thuế, dự phòng
    priced: bool


def num(s: str) -> float | None:
    s = re.sub(r"\s|đồng|vnđ|vnd", "", s.lower())
    if not re.fullmatch(r"-?[\d.,]+", s) or not re.search(r"\d", s):
        return None
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?", s):          # kiểu Anh: 1,200.5
        s = s.replace(",", "")
    elif "," in s or re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", s):
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def read(doc: Document) -> Table | None:
    """Tìm hàng tiêu đề rồi đọc các dòng bên dưới. Không thấy tiêu đề thì không đoán."""
    out = Table(doc, [], [], [], False)
    for pg in doc.pages:
        cols, at = None, 0
        for no, line in enumerate(pg.text.split("\n"), 1):
            start, at = at, at + len(line) + 1
            cells = [c.strip() for c in line.split(" | ")]
            low = [c.lower() for c in cells]
            got = {k: next((i for i, c in enumerate(low) if len(c) < 60 and any(w in c for w in ws)), None) for k, ws in COLS.items()}
            if got["ten"] is not None and got["sl"] is not None and sum(v is not None for v in got.values()) >= 3 and not any(num(c) and num(c) > 99 for c in cells):
                cols = got
                out.priced |= got["gia"] is not None or got["tien"] is not None
                continue
            if not cols:
                continue
            g = lambda k: cells[cols[k]] if cols[k] is not None and cols[k] < len(cells) else ""        # noqa: E731,B023
            words = next((c for c in cells if len(c) > 2 and num(c) is None), "")
            r = Row(g("ten") or words, g("dvt"), num(g("sl")), num(g("gia")), num(g("tien")), pg.no, start, start + len(line), no)
            if not r.ten:
                continue
            if r.sl is None and not r.dvt and (_TOTAL.search(r.ten.lower()) or _VAT.search(r.ten.lower())):
                if r.tien is None:                  # tổng thường nằm ở ô cuối cùng có số
                    r.tien = next((v for c in reversed(cells) if (v := num(c)) is not None), None)
                (out.totals if _TOTAL.search(r.ten.lower()) and r.tien is not None else out.extra).append(r)
            elif r.dvt or r.sl is not None:
                out.rows.append(r)
    return out if out.rows else None


def is_priced(doc: Document) -> bool:
    return any("đơn giá" in pg.text.lower() and "thành tiền" in pg.text.lower() for pg in doc.pages) and bool(t := read(doc)) and t.priced


def _q(v: float) -> str:
    return f"{v:,.3f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",").replace(" ", ".")


def check(k, table: Table, want: Table | None, kind: str, price: int | None, form: int | None) -> int:
    """Ghi các mục kiểm vào `k` (bộ kiểm của hồ sơ dự thầu). Trả giá sau sửa lỗi số học."""
    ev = lambda rs: [k.doc.span(r.page, r.a, r.b, k.doc.name) for r in rs[:6]]       # noqa: E731
    name = lambda r: f"“{r.ten[:50]}” (hàng {r.no} trong tệp)"          # noqa: E731
    wrong, tens, fixed = [], [], 0.0
    holes: list[tuple[Row, str]] = []
    blank = []
    for r in table.rows:
        q, u, t = r.sl, r.gia, r.tien
        if u is None and t is None:
            if q is not None:
                blank.append(r)
            continue
        if t is None:
            if q is not None:
                t = q * u
                holes.append((r, f"thiếu thành tiền, sẽ được tính là {fmt_money(round(t))}"))
        elif u is None:
            holes.append((r, f"thiếu đơn giá, sẽ được tính là {fmt_money(round(t / q))}" if q else "thiếu đơn giá và khối lượng"))
        elif q is None:
            holes.append((r, f"thiếu khối lượng, sẽ được tính là {_q(t / u)}" if u else "thiếu khối lượng"))
        elif abs(q * u - t) > max(1.0, 0.5 * q):
            ratio = t / (q * u) if q * u else 0
            if any(abs(ratio / x - 1) < 0.001 for x in (10, 100, 1000, .1, .01, .001)):
                tens.append(r)
            else:
                wrong.append((r, q * u))
                t = q * u
        fixed += t or 0
    total = round(fixed)
    n = len(table.rows)
    k.add("GIA-NHAN", "Khối lượng nhân đơn giá", not wrong,
          "; ".join(f"{name(r)} ghi {fmt_money(round(r.tien))}, tính lại là {fmt_money(round(v))}" for r, v in wrong[:5]) + (f"; và {len(wrong) - 5} dòng nữa" if len(wrong) > 5 else "")
          + ". Chủ đầu tư sẽ lấy đơn giá làm cơ sở, trừ hợp đồng trọn gói." if wrong else f"Đúng ở cả {n} dòng.", ev([r for r, _ in wrong] or table.rows[:1]), "Sửa lại thành tiền hoặc đơn giá rồi cộng lại.", DIEU31)
    if tens:
        k.add("GIA-THAPPHAN", "Lệch hàng thập phân", False, "; ".join(f"{name(r)} đơn giá và thành tiền lệch nhau đúng 10, 100 hoặc 1.000 lần" for r in tens[:5]) + ". Khi đó thành tiền là cơ sở sửa lỗi.", ev(tens), "Kiểm lại số chữ số của đơn giá.", DIEU31)
    if holes:
        k.add("GIA-TRONG", "Ô bỏ trống suy ra được", None, "; ".join(f"{name(r)} {t}" for r, t in holes[:5]) + ".", ev([r for r, _ in holes]), "Điền đủ để chủ đầu tư không phải suy ra.", DIEU31)
    if blank:
        note = "Gói xây lắp: phần này coi như đã phân bổ vào giá khác và không được thanh toán riêng." if kind == "xay_lap" else "Gói hàng hóa, phi tư vấn: phần này bị coi là chào thiếu và bị cộng thêm giá khi xếp hạng."
        k.add("GIA-BOTRONG", "Dòng không có giá", None if kind == "xay_lap" else False, f"{len(blank)} dòng không ghi đơn giá lẫn thành tiền: " + "; ".join(name(r) for r in blank[:5]) + ". " + note, ev(blank), "Điền giá, hoặc xác nhận đúng là đã phân bổ.", PHAMVI)
    if table.totals:
        vat = sum(r.tien or 0 for r in table.extra)
        raw = sum(r.tien or 0 for r in table.rows)
        last = table.totals[-1]
        ok = any(abs(last.tien - v) <= max(2, len(table.rows)) for v in (raw, raw + vat, total, total + vat))
        k.add("GIA-CONG", "Cộng các dòng ra tổng", ok, f"Tổng ghi {fmt_money(round(last.tien))}, cộng lại là {fmt_money(round(raw + (vat if vat and abs(last.tien - raw) > abs(last.tien - raw - vat) else 0)))}." , ev([last]), "Cộng lại từ giá trị của các hạng mục.", DIEU31)
        total += round(vat) if vat and abs(last.tien - raw - vat) < abs(last.tien - raw) else 0
    if want:
        mine: dict[str, list[Row]] = {}
        for r in table.rows:
            mine.setdefault(fold(r.ten), []).append(r)
        lost, diff, seen = [], [], set()
        for w in want.rows:
            got = mine.get(fold(w.ten))
            seen.add(fold(w.ten))
            if not got:
                lost.append(w)
            elif w.sl is not None and (r := got.pop(0) if len(got) > 1 else got[0]).sl is not None and abs(r.sl - w.sl) > 1e-6 * max(1, w.sl):
                diff.append((r, f"{name(r)} chào {_q(r.sl)}, mời thầu {_q(w.sl)} {w.dvt}"))
            elif w.dvt and r.dvt and fold(w.dvt) != fold(r.dvt):
                diff.append((r, f"{name(r)} đơn vị {r.dvt}, mời thầu {w.dvt}"))
        more = [r for r in table.rows if fold(r.ten) not in seen]
        bits = ([f"thiếu {len(lost)} hạng mục: " + "; ".join(f"“{r.ten[:50]}”" for r in lost[:4])] if lost else []) + [t for _, t in diff[:5]] + ([f"thừa {len(more)} hạng mục: " + "; ".join(name(r) for r in more[:4])] if more else [])
        k.add("GIA-PHAMVI", "Khớp bảng khối lượng mời thầu", not bits, (bits[0][0].upper() + bits[0][1:] + "".join("; " + x for x in bits[1:]) + ".") if bits else f"Đủ {len(want.rows)} hạng mục, đúng khối lượng và đơn vị.",
              ev([r for r, _ in diff] or more or table.rows[:1]), "Sửa cho đúng bảng khối lượng trong hồ sơ mời thầu, hoặc hỏi làm rõ nếu bảng mời thầu sai.", PHAMVI)
    first = ev(table.totals[-1:] or table.rows[:1])
    if form:
        k.add("GIA-DON", "Khớp giá trong đơn dự thầu", abs(form - total) <= max(2, n), f"Đơn dự thầu ghi {fmt_money(form)}, bảng giá sau khi tính lại là {fmt_money(total)}.", first, "Sửa để đơn và bảng giá cùng một số.", DIEU31)
    if price:
        k.add("GIA-GOI", "Không vượt giá gói thầu", True if total <= price else None, f"Bảng giá {fmt_money(total)}, giá gói thầu {fmt_money(price)}, " + (f"thấp hơn {100 * (1 - total / price):.2f}%.".replace(".", ",", 1) if total <= price else "đang cao hơn giá gói."), first,
              "Xem lại giá: gói dùng vốn nhà nước thường không chấp nhận giá trúng cao hơn giá gói.")
    return total
