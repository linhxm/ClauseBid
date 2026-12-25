"""Kết quả đấu thầu đã công bố: thống kê, đối thủ có thể gặp, và mức giảm giá thường thấy.

Mọi con số đều là phép đếm trên các gói đã có kết quả, kèm liên kết tới nguồn. Không suy đoán ý định của ai,
không gắn nhãn vi phạm cho ai. Ít dữ liệu thì nói là ít.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from statistics import median

from ..core.textvi import fold, nfc

SEED = Path(__file__).resolve().parents[2] / "data/awards/awards.csv"
PLACES = ("Hà Nội|Huế|Lai Châu|Điện Biên|Sơn La|Lạng Sơn|Quảng Ninh|Thanh Hóa|Nghệ An|Hà Tĩnh|Cao Bằng|Tuyên Quang|Lào Cai|Thái Nguyên|Phú Thọ|Bắc Ninh|Hưng Yên|Hải Phòng|Ninh Bình|"
          "Quảng Trị|Đà Nẵng|Quảng Ngãi|Gia Lai|Khánh Hòa|Lâm Đồng|Đắk Lắk|Hồ Chí Minh|Đồng Nai|Tây Ninh|Cần Thơ|Vĩnh Long|Đồng Tháp|Cà Mau|An Giang").split("|")
FIELDS = {"xay lap": "xay_lap", "xay dung": "xay_lap", "hang hoa": "hang_hoa", "phi tu van": "phi_tu_van", "dich vu phi tu van": "phi_tu_van", "tu van": "tu_van", "dich vu tu van": "tu_van"}
# Tên cột chấp nhận khi nhập bảng của người dùng, đã bỏ dấu
HEAD = {
    "ma_goi": ("ma goi", "ma tbmt", "so tbmt", "ma goi thau"), "ten_goi": ("ten goi", "ten goi thau", "goi thau"), "chu_dau_tu": ("chu dau tu", "ben moi thau"),
    "dia_phuong": ("dia phuong", "tinh", "dia diem"), "linh_vuc": ("linh vuc",), "gia_goi": ("gia goi", "gia goi thau", "du toan", "gia du toan"),
    "ngay": ("ngay", "ngay mo thau", "ngay dong thau", "ngay phe duyet", "ngay dang"), "so_nha_thau": ("so nha thau", "so nha thau tham du"),
    "nha_thau": ("nha thau", "ten nha thau", "nha thau trung thau"), "gia_du_thau": ("gia du thau", "gia trung thau", "gia sau giam gia", "gia chao"),
    "ket_qua": ("ket qua", "trang thai"), "ly_do": ("ly do", "ly do truot", "ly do khong trung"), "nguon": ("nguon", "lien ket", "link"),
}
NEED = ("ten_goi", "gia_goi", "nha_thau", "gia_du_thau")
STEPS = (0.3, 0.5, 1, 2, 3, 5, 10)
BINS = ((0, .25), (.25, .5), (.5, 1), (1, 2), (2, 5), (5, 100))
ENOUGH = 15                     # dưới số gói này thì không đưa ra khoảng giá


def plain(s: str) -> str:
    """Bỏ dấu tiếng Việt và chữ hoa, giữ dấu câu. Dùng để so tên cột và nhãn."""
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower().replace("đ", "d")) if not unicodedata.combining(c)).strip()


@dataclass
class Bid:
    firms: list[str]
    price: int
    won: bool
    why: str = ""


@dataclass
class Award:
    id: str
    name: str
    buyer: str
    place: str
    kind: str
    price: int
    day: str
    n: int | None
    source: str
    mine: bool = False          # do người dùng nhập
    bids: list[Bid] = field(default_factory=list)

    @property
    def winner(self) -> Bid | None:
        return next((b for b in self.bids if b.won), None)

    @property
    def cut(self) -> float | None:
        return off(self.winner.price, self.price) if self.winner else None


def off(bid: int, price: int) -> float:
    return round(100 * (1 - bid / price), 2)


@lru_cache(maxsize=20_000)
def key(name: str) -> str:
    """Khóa so tên doanh nghiệp: bỏ loại hình, dấu và ký tự nối, để “CTCP A” và “Công ty cổ phần A” là một."""
    s = re.sub(r"\b(?:công ty|cổ phần|trách nhiệm hữu hạn|một thành viên|thành viên|ctcp|cp|tnhh|mtv|dntn|doanh nghiệp tư nhân|và|tm|xd)\b", " ", fold(name))
    return " ".join(s.split())


def money(v) -> int | None:
    if isinstance(v, (int, float)):
        return round(v) if v > 0 else None
    s = plain(str(v or "")).strip()
    if not (m := re.search(r"\d[\d.,]*", s)):
        return None
    d, unit = m[0].strip(".,"), 10**9 if re.search(r"\bty\b", s) else 10**6 if "trieu" in s else 1
    if unit > 1:
        return round(float(d.replace(".", "").replace(",", ".")) * unit)
    parts = re.split(r"[.,]", d)
    if len(parts) > 1 and len(parts[-1]) != 3:      # phần lẻ thập phân của đồng
        parts.pop()
    return int("".join(parts)) or None


def day(v) -> str:
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y-%m-%d")
    s = str(v or "").strip()
    if (m := re.search(r"(\d{4})-(\d\d)-(\d\d)", s)):
        return m[0]
    if (m := re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)):
        return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    return ""


def grid(path: Path) -> list[list]:
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        try:
            return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
        finally:
            wb.close()
    text = nfc(path.read_text(encoding="utf-8-sig"))
    first = text.split("\n", 1)[0]
    return list(csv.reader(text.splitlines(), delimiter=max(",;\t", key=first.count)))


def read(path: str | Path, mine: bool = True) -> tuple[list[Award], list[str]]:
    """Đọc bảng kết quả: mỗi dòng một nhà thầu của một gói. Trả các gói và những dòng không dùng được."""
    rows, cols, at = grid(Path(path)), {}, 0
    for i, r in enumerate(rows[:15]):               # bảng xuất từ nơi khác hay có vài dòng tiêu đề ở trên
        names = {" ".join(plain(str(c or "")).replace("_", " ").split()): j for j, c in enumerate(r)}
        got = {k: names[a] for k, al in HEAD.items() for a in al[::-1] if a in names}
        if len(got) > len(cols):
            cols, at = got, i + 1
    if (miss := [k for k in NEED if k not in cols]):
        label = {"ten_goi": "tên gói thầu", "gia_goi": "giá gói thầu", "nha_thau": "nhà thầu", "gia_du_thau": "giá dự thầu"}
        raise ValueError("bảng thiếu cột " + ", ".join(label[k] for k in miss))
    out, bad = {}, []
    for i, r in enumerate(rows[at:], at + 1):
        g = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else None         # noqa: E731,B023
        if not any(str(c or "").strip() for c in r):
            continue
        price, bid, who = money(g("gia_goi")), money(g("gia_du_thau")), str(g("nha_thau") or "").strip()
        if not price or not bid or not who or not 0.2 <= bid / price <= 2:
            bad.append(f"Dòng {i}: " + ("thiếu tên nhà thầu" if not who else "giá gói hoặc giá dự thầu không hợp lệ"))
            continue
        res = plain(str(g("ket_qua") or "trung"))
        id_ = str(g("ma_goi") or "").strip() or f"{plain(str(g('ten_goi')))}|{price}"
        kind = str(g("linh_vuc") or "").strip()
        n = re.search(r"\d+", str(g("so_nha_thau") or ""))
        a = out.setdefault(id_, Award(id_, str(g("ten_goi") or "").strip(), str(g("chu_dau_tu") or "").strip(), str(g("dia_phuong") or "").strip(),
                                      kind if kind in FIELDS.values() else FIELDS.get(plain(kind), ""), price, day(g("ngay")), int(n[0]) if n else None, str(g("nguon") or "").strip(), mine))
        a.bids.append(Bid([x.strip() for x in re.split(r"\s*;\s*|\s*\n\s*", re.sub(r"^Liên danh\s+", "", who)) if x.strip()], bid,
                          "trung" in res and not re.search(r"khong|truot", res), str(g("ly_do") or "").strip()))
    for a in out.values():
        a.n = max(a.n or 0, len(a.bids) if len(a.bids) > 1 else 0) or None
        a.place = a.place or place_of(a.buyer, a.name)
    return list(out.values()), bad


@lru_cache(maxsize=1)
def seed() -> tuple[Award, ...]:
    return tuple(read(SEED, mine=False)[0]) if SEED.is_file() else ()


def place_of(*texts: str) -> str:
    for t in texts:
        t = re.sub(r"TP\.? ?HCM", "Hồ Chí Minh", t or "")
        t = re.sub(r"[Đđ]ường (?:mòn )?Hồ Chí Minh", "", t)
        if (hit := [(t.find(x), x) for x in PLACES if x in t]):
            return min(hit)[1]
    return ""


def quant(v: list[float], q: float) -> float:
    v = sorted(v)
    i = q * (len(v) - 1)
    a = int(i)
    return round(v[a] + (v[min(a + 1, len(v) - 1)] - v[a]) * (i - a), 2)


# ---- thống kê chung ----
def firms(rows: list[Award]) -> list[dict]:
    """Mỗi doanh nghiệp một dòng, tính cả khi đứng trong liên danh."""
    d: dict[str, dict] = {}
    for a in rows:
        for b in a.bids:
            for f in b.firms:
                x = d.setdefault(key(f), {"khoa": key(f), "ten": f, "du": 0, "trung": 0, "gia_tri": 0, "giam": [], "ben_mua": set(), "noi": set(), "goi": []})
                x["du"] += 1
                x["trung"] += b.won
                x["gia_tri"] += b.price if b.won else 0
                x["giam"].append(off(b.price, a.price))
                x["ben_mua"].add(a.buyer)
                x["noi"].add(a.place)
                x["goi"].append(a.id)
    return [x | {"giam": round(median(x["giam"]), 2), "ben_mua": len(x["ben_mua"] - {""}), "noi": sorted(x["noi"] - {""})} for x in sorted(d.values(), key=lambda x: (-x["trung"], -x["du"], -x["gia_tri"]))]


def stats(rows: list[Award]) -> dict:
    won = [a for a in rows if a.winner]
    if not won:
        return {"so_goi": 0}
    known, cuts = [a for a in won if a.n], [a.cut for a in won]
    buyers: dict[str, list[Award]] = defaultdict(list)
    for a in won:
        if a.buyer:
            buyers[a.buyer].append(a)
    alone, many = [a.cut for a in known if a.n == 1], [a.cut for a in known if a.n > 1]
    return {
        "so_goi": len(won), "gia_tri": sum(a.price for a in won), "tu": min(a.day for a in won if a.day) if any(a.day for a in won) else "", "den": max(a.day for a in won),
        "nguoi_dung_nhap": sum(a.mine for a in won), "mot_nha_thau": sum(a.n == 1 for a in known), "biet_so_nha_thau": len(known), "giam_giua": quant(cuts, .5),
        "giam_mot": quant(alone, .5) if alone else None, "giam_nhieu": quant(many, .5) if many else None, "so_nhieu": len(many),
        "phan_bo": [{"tu": a, "den": b, "mot": sum(a <= c < b for c in alone), "nhieu": sum(a <= c < b for c in many)} for a, b in BINS],
        "ben_mua": [{"ten": k, "so_goi": len(v), "gia_tri": sum(a.price for a in v), "mot": sum(a.n == 1 for a in v), "giam": quant([a.cut for a in v], .5)}
                    for k, v in sorted(buyers.items(), key=lambda x: (-len(x[1]), -sum(a.price for a in x[1])))[:15]],
    }


def view(a: Award) -> dict:
    return {"id": a.id, "ten_goi": a.name, "chu_dau_tu": a.buyer, "noi": a.place, "linh_vuc": a.kind, "gia_goi": a.price, "ngay": a.day, "so_nha_thau": a.n, "nguon": a.source,
            "nguoi_dung_nhap": a.mine, "giam": a.cut, "du": [{"nha_thau": b.firms, "gia": b.price, "giam": off(b.price, a.price), "trung": b.won, "ly_do": b.why} for b in a.bids]}


# ---- dự báo cho một gói ----
def similar(rows: list[Award], kind: str, price: int | None) -> tuple[list[Award], str]:
    """Gói cùng lĩnh vực, giá trong khoảng một phần ba đến ba lần. Không đủ thì nới dần và nói rõ đã nới."""
    won = [a for a in rows if a.winner]
    same = [a for a in won if kind and a.kind == kind]
    near = [a for a in same if price and price / 3 <= a.price <= price * 3]
    if len(near) >= ENOUGH:
        return near, "cùng lĩnh vực, giá gói từ một phần ba đến ba lần gói này"
    if len(same) >= ENOUGH:
        return same, "cùng lĩnh vực, mọi mức giá"
    return [], ""


def rivals(rows: list[Award], kind: str, price: int | None, buyer: str, place: str, me: str = "", k: int = 8) -> list[dict]:
    """Nhà thầu có thể gặp: từng dự thầu với bên mua này, ở địa phương này, hoặc gói cùng cỡ. Mỗi lý do đếm được."""
    d: dict[str, dict] = {}
    for a in rows:
        b_same, p_same = bool(buyer) and key(a.buyer) == key(buyer), bool(place) and a.place == place
        size = bool(price) and price / 3 <= a.price <= price * 3 and (not kind or a.kind == kind)
        w = 6 * b_same + 2 * p_same + 0.5 * size
        if not w:
            continue
        for b in a.bids:
            for f in b.firms:
                if key(f) == me:
                    continue
                x = d.setdefault(key(f), {"ten": f, "diem": 0.0, "ben_mua": 0, "noi": 0, "co": 0, "trung": 0, "giam": [], "goi": []})
                x["diem"] += w
                x["ben_mua"] += b_same
                x["noi"] += p_same
                x["co"] += size
                x["trung"] += b.won
                x["giam"].append(off(b.price, a.price))
                x["goi"].append(a)
    top = sorted(d.values(), key=lambda x: (-x["diem"], -x["trung"], x["ten"]))[:k]
    return [x | {"giam": quant(x["giam"], .5), "so_goi": len(x["goi"]), "goi": [view(a) for a in sorted(x["goi"], key=lambda a: a.day, reverse=True)[:4]]} for x in top]


def forecast(rows: list[Award], goi: dict, me: str = "") -> dict:
    kind, price, buyer = goi.get("loai") or "", goi.get("gia"), goi.get("chu_dau_tu") or ""
    place = place_of(goi.get("dia_diem") or "", buyer, goi.get("ten_goi") or "")
    place = place or next((a.place for a in rows if buyer and a.place and key(a.buyer) == key(buyer)), "")
    base, how = similar(rows, kind, price)
    known = [a for a in base if a.n]
    many = [a.cut for a in known if a.n > 1]
    band = lambda v: {"so": len(v), "thap": quant(v, .25), "giua": quant(v, .5), "cao": quant(v, .75)} if len(v) >= ENOUGH else None        # noqa: E731
    cuts = [a.cut for a in base]
    return {
        "noi": place, "so_goi": len(base), "cach_chon": how, "thieu": [n for n, v in (("lĩnh vực", kind), ("giá gói thầu", price), ("chủ đầu tư", buyer)) if not v],
        "mot_nha_thau": sum(a.n == 1 for a in known), "biet_so_nha_thau": len(known), "chung": band(cuts), "canh_tranh": band(many),
        "bac": [{"giam": s, "gia": round(price * (1 - s / 100)) if price else None, "chung": sum(c < s for c in cuts), "canh_tranh": sum(c < s for c in many)} for s in STEPS] if len(cuts) >= ENOUGH else [],
        "so_canh_tranh": len(many), "doi_thu": rivals(rows, kind, price, buyer, place, me),
        "ben_mua": [view(a) for a in sorted((a for a in rows if buyer and key(a.buyer) == key(buyer)), key=lambda a: a.day, reverse=True)[:8]],
    }


def quote(rows: list[Award], goi: dict, cost: int, margin: float) -> dict:
    """Phương án giá chào: ở mỗi mức giảm còn lãi bao nhiêu, và đứng ở đâu so với các giá đã trúng.

    Tỷ lệ lãi tính trên giá chào. Giá sàn là giá thấp nhất còn đạt tỷ lệ lãi người dùng đặt. Chỉ là phép tính và phép đếm,
    không phải xác suất trúng thầu.
    """
    price = goi.get("gia")
    if not price:
        raise ValueError("gói này chưa có giá gói thầu, hãy bổ sung ở thẻ Tổng quan")
    if cost <= 0 or not 0 <= margin < 100:
        raise ValueError("giá vốn phải lớn hơn 0 và tỷ lệ lãi phải từ 0 đến dưới 100%")
    base, _ = similar(rows, goi.get("loai") or "", price)
    many = [a.cut for a in base if a.n and a.n > 1]
    floor = math.ceil(round(cost / (1 - margin / 100), 4))

    def at(bid: int, cut: float) -> dict:
        return {"giam": cut, "gia": bid, "lai": bid - cost, "ty_le": round(100 * (bid - cost) / bid, 2), "canh_tranh": sum(c < cut for c in many),
                "muc": "DAT" if bid >= floor else "DUOI_SAN" if bid >= cost else "LO"}
    return {"gia_goi": price, "gia_von": cost, "lai_toi_thieu": margin, "so_canh_tranh": len(many), "vuot_gia_goi": floor > price,
            "san": at(floor, off(floor, price)), "bac": [at(round(price * (1 - s / 100)), s) for s in STEPS]}


def backtest(rows: list[Award], warm: int = 100, k: int = 8) -> dict:
    """Kiểm ngược theo thời gian: với mỗi gói, chỉ dùng các gói công bố trước ngày đó để đoán."""
    rows = sorted((a for a in rows if a.winner and a.day), key=lambda a: a.day)
    hit = freq = n = seen = inside = bands = 0
    err, naive = [], []
    for i, a in enumerate(rows):
        past = [x for x in rows[:i] if x.day < a.day]
        if len(past) < warm:
            continue
        n += 1
        win = {key(f) for f in a.winner.firms}
        seen += bool(win & {key(f) for x in past for b in x.bids for f in b.firms})
        hit += bool(win & {key(x["ten"]) for x in rivals(past, a.kind, a.price, a.buyer, a.place, k=k)})
        freq += bool(win & {x["khoa"] for x in firms(past)[:k]})
        base, _ = similar(past, a.kind, a.price)
        if len(base) >= ENOUGH:
            c = [x.cut for x in base]
            bands += 1
            inside += quant(c, .1) <= a.cut <= quant(c, .9)
            err.append(abs(a.cut - quant(c, .5)))
            naive.append(abs(a.cut - sum(c) / len(c)))
    return {"so_goi": n, "tung_gap": seen, "trung_doi_thu": hit, "chi_dem_tan_suat": freq, "k": k, "khoang": bands, "trong_khoang_80": inside,
            "sai_giua": round(median(err), 2) if err else None, "sai_trung_binh_cong": round(median(naive), 2) if naive else None}
