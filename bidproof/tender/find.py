"""Tìm gói đáng dự trong danh sách gói đang mời thầu.

Ba căn cứ, mỗi căn cứ nặng như nhau: việc giống hợp đồng đã làm (so nghĩa bằng Embedding, kèm so từ), địa phương đã làm,
và quy mô vừa sức. Trọng số không chỉnh theo dữ liệu; cách xếp này được kiểm ngược trên gói thật bằng `backtest()`.
Thiếu dữ liệu nào thì ghi là chưa rõ, không đoán. Gói đã đóng thầu bị bỏ ra khỏi danh sách.
"""
from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ..core import embed
from ..core.search import Index
from ..core.textvi import fold, nfc
from . import market

SEED = Path(__file__).resolve().parents[2] / "data/notices/notices.csv"
HEAD = {
    "ma_goi": ("ma goi", "ma tbmt", "so tbmt", "ma goi thau", "ma thong bao"), "ten_goi": ("ten goi", "ten goi thau", "goi thau"), "du_an": ("du an", "ten du an", "du toan", "ten du toan"),
    "chu_dau_tu": ("chu dau tu", "ben moi thau"), "dia_phuong": ("dia phuong", "tinh", "dia diem", "dia diem thuc hien"), "linh_vuc": ("linh vuc",),
    "gia_goi": ("gia goi", "gia goi thau", "gia du toan"), "ngay_dang": ("ngay dang", "ngay dang tai", "thoi diem dang tai"),
    "dong_thau": ("dong thau", "ngay dong thau", "thoi diem dong thau", "han nop", "ngay mo thau"), "nguon": ("nguon", "lien ket", "link"),
}
LABELS = {"hang_hoa": "Hàng hóa", "xay_lap": "Xây lắp", "phi_tu_van": "Phi tư vấn", "tu_van": "Tư vấn"}
OLD = 30                    # gói không rõ ngày đóng mà đăng quá số ngày này thì coi như đã qua
SOON = 5                    # còn ít hơn số ngày này thì nhắc là gấp


@dataclass
class Notice:
    id: str
    name: str
    project: str = ""
    buyer: str = ""
    place: str = ""
    kind: str = ""
    price: int | None = None
    posted: str = ""
    close: str = ""
    source: str = ""
    mine: bool = False

    @property
    def text(self) -> str:
        """Phần nói gói này làm việc gì. Tên gói thật hay chỉ ghi “Xây lắp”, nên luôn ghép tên dự án."""
        a, b = _core(self.name), _core(self.project)
        return a if fold(b) in fold(a) else b if fold(a) in fold(b) else f"{a}. {b}"


def _core(s: str) -> str:
    return re.sub(r"^(?:gói(?: thầu)?)?\s*(?:số\s*)?[\dA-Z.\-/]*\d[\dA-Z.\-/]*(?:\s*\(\w+\))?\s*[:.]?\s+(?=\S)", "", nfc(s or "").strip()).strip(" .")


def kind_of(text: str) -> str:
    """Đoán lĩnh vực từ tên gói. Không đủ dấu hiệu thì để trống."""
    s = market.plain(nfc(text))
    if re.search(r"thuoc (?:generic|biet duoc|duoc lieu|co truyen)|sinh pham|vac ?xin", s):
        return "hang_hoa"
    if re.search(r"tu van|giam sat|khao sat|tham tra|tham dinh|kiem toan|lap (?:ho so|quy hoach|de an)", s):
        return "tu_van"
    if re.search(r"xay lap|thi cong|xay dung(?! nong thon moi)|sua chua|cai tao|nang cap (?:duong|cau|kenh|truong)|kenh va cong trinh", s):
        return "xay_lap"
    if re.search(r"dich vu|cong ich|ve sinh|thu gom|rac thai|thue |bao tri|bao ve|bao hiem|so hoa|van chuyen", s):
        return "phi_tu_van"
    if re.search(r"mua|cung cap|trang bi|thiet bi|vat tu|xe o to|hang hoa|he thong|may ", s):
        return "hang_hoa"
    return ""


def read(path: str | Path, mine: bool = True) -> tuple[list[Notice], list[str]]:
    """Đọc bảng gói đang mời thầu, mỗi dòng một gói. Chỉ bắt buộc có tên gói."""
    rows, cols, at = market.grid(Path(path)), {}, 0
    for i, r in enumerate(rows[:15]):
        names = {" ".join(market.plain(str(c or "")).replace("_", " ").split()): j for j, c in enumerate(r)}
        got = {k: names[a] for k, al in HEAD.items() for a in al[::-1] if a in names}
        if len(got) > len(cols):
            cols, at = got, i + 1
    if "ten_goi" not in cols:
        raise ValueError("bảng thiếu cột tên gói thầu")
    out, bad = {}, []
    for i, r in enumerate(rows[at:], at + 1):
        g = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else None         # noqa: E731,B023
        if not any(str(c or "").strip() for c in r):
            continue
        n = _make({k: g(k) for k in HEAD}, mine)
        if not n.name:
            bad.append(f"Dòng {i}: thiếu tên gói thầu")
            continue
        out.setdefault(n.id, n)
    return list(out.values()), bad


def _make(d: dict, mine: bool) -> Notice:
    s = lambda k: nfc(" ".join(str(d.get(k) or "").split()))             # noqa: E731
    kind, link = market.plain(s("linh_vuc")).replace("_", " "), s("nguon")
    kind = kind.replace(" ", "_") if kind.replace(" ", "_") in market.FIELDS.values() else market.FIELDS.get(kind, "")
    return Notice(s("ma_goi") or f"{market.plain(s('ten_goi'))}|{market.plain(s('chu_dau_tu'))}", s("ten_goi"), s("du_an"), s("chu_dau_tu"),
                  market.place_of(s("dia_phuong"), s("chu_dau_tu"), s("du_an"), s("ten_goi")) or s("dia_phuong"), kind or kind_of(f"{s('ten_goi')}. {s('du_an')}"),
                  market.money(d.get("gia_goi")), market.day(d.get("ngay_dang")), market.day(d.get("dong_thau")), link if link.startswith("https://") else "", mine)


LABEL = {"ma_goi": r"(?:Số|Mã)\s*(?:E-)?TBMT|Mã gói thầu", "ten_goi": "Tên gói thầu", "du_an": r"(?:Tên\s+)?(?:dự án|dự toán)(?:\s+mua sắm)?", "chu_dau_tu": "Chủ đầu tư|Bên mời thầu",
         "dia_phuong": "Địa điểm(?: thực hiện(?: gói thầu)?)?", "linh_vuc": "Lĩnh vực", "gia_goi": "Giá gói thầu|Dự toán gói thầu", "ngay_dang": r"(?:Ngày|Thời điểm) đăng tải",
         "dong_thau": r"(?:Thời điểm|Ngày|Thời hạn) đóng thầu|Hạn chót tiếp nhận HSDT|(?:Thời điểm|Ngày) mở thầu"}
_LINE = re.compile(r"(?im)(?:^|(?<=[.;\n]))[ \t]*(?:\d{1,2}[.)]\s*|[-+*]\s*)?(?:" + "|".join(f"(?P<{k}>{v})" for k, v in LABEL.items()) + r")[ \t]*(?::|\t|\n)[ \t]*(?P<v>[^\n]+)")


def paste(text: str) -> list[Notice]:
    """Chữ chép từ trang thông báo mời thầu: mỗi lần gặp “Tên gói thầu” là bắt đầu một gói."""
    got, cur = [], {}
    for m in _LINE.finditer(nfc(text)):
        k = next(k for k in LABEL if m[k])
        if (k == "ten_goi" and "ten_goi" in cur) or (k == "ma_goi" and "ten_goi" in cur):
            got.append(cur)
            cur = {}
        cur.setdefault(k, m["v"].strip())
    return [_make(d, True) for d in [*got, cur] if d.get("ten_goi")]


@lru_cache(maxsize=1)
def seed() -> tuple[Notice, ...]:
    return tuple(read(SEED, mine=False)[0]) if SEED.is_file() else ()


# ---------- xếp hạng ----------
@dataclass
class Past:
    """Việc đã làm: tên, giá trị, địa phương."""
    name: str
    value: int | None
    place: str = ""


def _z(v: list[float | None]) -> list[float]:
    """Đưa về cùng thang để cộng được. Chưa rõ thì lấy đúng mức trung bình, không thưởng không phạt."""
    k = [x for x in v if x is not None]
    if not k:
        return [0.0] * len(v)
    mu = sum(k) / len(k)
    sd = (sum((x - mu) ** 2 for x in k) / len(k)) ** .5 or 1
    return [0.0 if x is None else (x - mu) / sd for x in v]


def score(texts: list[str], places: list[str], prices: list[int | None], past: list[Past]) -> dict[str, list]:
    """Điểm từng căn cứ của mọi gói trong danh sách, so với những việc đã làm."""
    n, near, best = len(texts), None, [0] * len(texts)
    if n and past and embed.ready():
        v = embed.vectors(texts + [p.name for p in past])
        sims = [[embed.near(a, b) for b in v[n:]] for a in v[:n]]
        near, best = [max(s) for s in sims], [max(range(len(s)), key=s.__getitem__) for s in sims]
    hits = dict(Index(texts).search(" ".join(p.name for p in past), n)) if n and past else {}
    words = [hits.get(i, 0.0) for i in range(n)]
    if near is None and past:
        one = [dict(Index(texts).search(p.name, n)) for p in past]
        best = [max(range(len(past)), key=lambda j, i=i: one[j].get(i, 0)) for i in range(n)]
    home, vals = {p.place for p in past if p.place}, sorted(math.log(p.value) for p in past if p.value)
    mid = vals[len(vals) // 2] if vals else None
    where = [float(p in home) if p and home else None for p in places]
    size = [-abs(math.log(p) - mid) if p and mid is not None else None for p in prices]
    zw = _z(words)
    work = [(a + b) / 2 for a, b in zip(_z(near), zw)] if near else zw
    return {"nghia": near or [], "tu": words, "gan": best, "viec": work, "noi": where, "co": size,
            "tong": [a + b + c for a, b, c in zip(work, _z(where), _z(size))]}


def company(prof: dict) -> list[Past]:
    extra = [x for x in prof.get("dia_ban", []) if x]
    out = [Past(h["ten"], h.get("gia_tri"), h.get("dia_phuong") or market.place_of(h["ten"])) for h in prof.get("hop_dong", []) if h.get("ten")]
    return out + [Past("", None, x) for x in extra]


def rank(rows: list[Notice], prof: dict, awards: list[market.Award], today: dt.date) -> dict:
    """Danh sách gói còn mở, gói hợp nhất lên đầu, mỗi gói kèm lý do và điều chưa rõ."""
    live, gone = [], 0
    for x in rows:
        left = (dt.date.fromisoformat(x.close) - today).days if x.close else None
        old = left is None and x.posted and (today - dt.date.fromisoformat(x.posted)).days > OLD
        if (left is not None and left < 0) or old:
            gone += 1
        else:
            live.append((x, left))
    all_, done = company(prof), [h for h in prof.get("hop_dong", []) if h.get("hoan_thanh")]
    past, kinds = [p for p in all_ if p.name], {h.get("loai") for h in prof.get("hop_dong", [])}
    s = score([x.text for x, _ in live], [x.place for x, _ in live], [x.price for x, _ in live], past) if past else None
    home = {p.place for p in all_ if p.place}
    bar: dict[str, float] = {}          # nửa trên trong các gói cùng lĩnh vực thì coi là việc gần với việc đã làm
    for i, (x, _) in enumerate(live if s else []):
        bar.setdefault(x.kind, sorted((s["viec"][j] for j, (y, _) in enumerate(live) if y.kind == x.kind), reverse=True)[(sum(y.kind == x.kind for y, _ in live) - 1) // 2])
    out = []
    for i, (x, left) in enumerate(live):
        same = x.kind in kinds if x.kind and kinds else None
        big = max((h["gia_tri"] for h in done if h.get("gia_tri") and x.kind and h.get("loai") == x.kind), default=None)          # chưa rõ lĩnh vực thì không so quy mô
        why, met, ask, hard = [], 0, [], False
        if s and same is not False and s["viec"][i] >= (bar[x.kind] if x.kind else max(bar.values())):
            met += 1
            why.append({"ok": True, "chu": f"Giống việc “{past[s['gan'][i]].name}”"})
        elif same is False:
            why.append({"ok": False, "chu": "Khác lĩnh vực công ty đã làm"})
        if x.place and home:
            met += x.place in home
            why.append({"ok": x.place in home, "chu": f"{'Đã làm ở' if x.place in home else 'Chưa làm ở'} {x.place}"})
        elif not home:
            ask.append("địa bàn của công ty")
        if x.price and big:
            r = big / x.price
            met += r >= .5
            hard = r < .25
            why.append({"ok": r >= .5, "chu": f"Hợp đồng lớn nhất đã xong bằng {r:.0%} giá gói" if r < 1 else "Đã làm xong hợp đồng lớn hơn gói này"})
        elif not x.price:
            ask.append("giá gói")
        if not x.kind:
            ask.append("lĩnh vực")
        if left is None:
            ask.append("ngày đóng thầu")
        near = [a for a in awards if x.buyer and a.n and market.key(a.buyer) == market.key(x.buyer)]
        local = near or [a for a in awards if x.place and a.n and a.place == x.place and (not x.kind or a.kind == x.kind)]
        out.append({
            "id": x.id, "ten": x.name, "du_an": x.project, "chu_dau_tu": x.buyer, "noi": x.place, "linh_vuc": x.kind, "gia": x.price, "dang": x.posted, "dong": x.close, "con": left,
            "gap": left is not None and left < SOON, "nguon": x.source, "nguoi_dung_nhap": x.mine, "ly_do": why, "chua_ro": ask,
            "muc": "KHAC_LINH_VUC" if same is False else "NEN_XEM" if met >= 2 and not hard else "DANG_XEM" if met and not hard else "IT_KHOP",
            "diem": round(s["tong"][i], 3) if s else 0.0,
            "canh_tranh": {"so_goi": len(local), "mot": sum(a.n == 1 for a in local), "pham_vi": x.buyer if near else x.place} if local else None,
        })
    order = {"NEN_XEM": 0, "DANG_XEM": 1, "IT_KHOP": 2, "KHAC_LINH_VUC": 3}
    out.sort(key=lambda r: (order[r["muc"]], -r["diem"], r["dong"] or "9", r["id"]))
    return {"goi": out, "da_qua": gone, "nguon_ai": embed.ready(), "thieu_ho_so": not past, "dia_ban": sorted(home)}


# ---------- kiểm ngược ----------
def backtest(rows: list[market.Award], pool: int = 60, k: int = 10) -> dict:
    """Mỗi lần một nhà thầu quay lại dự thầu: chỉ cho biết các gói họ dự trước đó, xếp hạng 60 gói công bố gần thời điểm ấy,
    rồi xem gói họ thật sự dự nằm thứ mấy. So với chọn bừa (tính theo xác suất), chỉ so từ, chỉ so nghĩa, và chỉ xét địa phương với quy mô."""
    rows = sorted((a for a in rows if a.day), key=lambda a: a.day)
    who = [{market.key(f) for b in a.bids for f in b.firms} for a in rows]
    pos: dict[str, list[int]] = {}
    for i, a in enumerate(rows):
        for f in sorted(who[i]):
            old = [j for j in range(i) if rows[j].day < a.day and f in who[j]]
            if not old:
                continue
            near = sorted((j for j in range(len(rows)) if j != i and f not in who[j]), key=lambda j: (abs(j - i), j))[:pool - 1]
            c = sorted([*near, i], key=lambda j: rows[j].id)
            s = score([_core(rows[j].name) for j in c], [rows[j].place for j in c], [rows[j].price for j in c],
                      [Past(_core(rows[j].name), rows[j].price, rows[j].place) for j in old])
            ways = {"so_tu": s["tu"], "dia_phuong_quy_mo": [x + y for x, y in zip(_z(s["noi"]), _z(s["co"]))], "ket_hop": s["tong"]}
            if s["nghia"]:
                ways["so_nghia"] = s["nghia"]
            at = c.index(i)
            for name, v in ways.items():
                pos.setdefault(name, []).append(sorted(range(len(c)), key=lambda t: (-v[t], t)).index(at) + 1)
    n = len(pos.get("ket_hop", ()))
    return {"so_lan": n, "danh_sach": pool, "k": k, "chon_bua": round(n * k / pool), "nguon_ai": embed.ready(),
            "cach": {w: {"trong_k": sum(x <= k for x in p), "trong_5": sum(x <= 5 for x in p), "mrr": round(sum(1 / x for x in p) / n, 2), "giua": sorted(p)[n // 2]} for w, p in pos.items()}}
