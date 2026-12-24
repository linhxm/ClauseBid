"""Bảng hiệu lực có phiên bản: 'tại ngày D, văn bản này ở trạng thái nào?'"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import difflib
import json
import re
import threading
from functools import lru_cache
from pathlib import Path

import yaml

from ..core.search import Index
from ..core.textvi import DATE, date_value, nfc, rx

ROOT = Path(__file__).resolve().parents[2]


@dc.dataclass(frozen=True)
class Law:
    id: str
    ten: str
    tu: dt.date | None
    den: dt.date | None             # ngày cuối còn hiệu lực
    thay_boi: str | None
    sua_boi: tuple[dict, ...]
    nguon: str
    kiem: dt.date | None            # ngày đối chiếu nguồn; None = chưa kiểm
    ghi_chu: str = ""
    tep: str = ""                   # toàn văn đã nạp, để đối chiếu trích dẫn của luật kiểm
    them_boi: str = ""              # trống = có sẵn trong bộ gốc

    def file(self) -> Path | None:
        """Toàn văn: đường dẫn tương đối tính từ thư mục dự án, để chép dự án đi đâu cũng chạy."""
        f = ROOT / self.tep if self.tep else None
        return f if f and f.is_file() else None

    def status(self, day: dt.date) -> str:
        if self.tu is None:
            return "UNKNOWN"
        if day < self.tu:
            return "ENACTED_NOT_EFFECTIVE"
        if self.den and day > self.den:
            return "REPLACED"
        if any((s.get("tu") or self.tu) <= day for s in self.sua_boi):        # chưa rõ ngày sửa thì vẫn báo là đã sửa
            return "AMENDED"
        return "IN_FORCE"


CITE = re.compile(
    r"(?P<so>\d{1,3})\s*/\s*(?P<nam>20\d{2})\s*/\s*(?P<duoi>QH\d{2}|NĐ\s*-\s*CP|TT\s*-\s*[A-ZĐ]{2,8})", re.U)


def norm_id(m: re.Match) -> str:
    return f"{int(m['so'])}/{m['nam']}/{re.sub(r'\\s', '', m['duoi'])}"


class LawTable:
    def __init__(self, laws: list[Law]):
        self.laws = {x.id: x for x in laws}

    @classmethod
    def load(cls, path: str | Path = ROOT / "data" / "legal_documents.yaml", extra: list[dict] = ()) -> "LawTable":
        """`extra` là văn bản người dùng thêm. Bộ gốc không bị ghi đè, nên bỏ một văn bản đã thêm là trở về như cũ."""
        rows = {r["id"]: dict(r) for r in yaml.safe_load(Path(path).read_text(encoding="utf-8"))["van_ban"]}
        for r in extra:
            rows[r["id"]] = rows.get(r["id"], {}) | {k: r.get(k) for k in ("id", "ten", "tu", "den", "nguon", "kiem", "ghi_chu", "tep", "them_boi")}
        for r in extra:
            for s in r.get("sua", []):
                if (old := rows.get(s["id"])) and r["id"] not in [x["id"] for x in old.get("sua_boi") or ()]:
                    old["sua_boi"] = [*(old.get("sua_boi") or ()), {"id": r["id"], "tu": r.get("tu"), "dieu": s["dieu"]}]
            for k in r.get("thay_the", []):     # chưa đối chiếu nguồn thì chưa được phép làm một văn bản hết hiệu lực
                if (old := rows.get(k)) and r.get("kiem") and r.get("tu"):
                    old |= {"thay_boi": r["id"], "den": min(filter(None, (old.get("den"), r["tu"] - dt.timedelta(days=1))))}
        return cls([Law(r["id"], r["ten"], r.get("tu"), r.get("den"), r.get("thay_boi"),
                        tuple(r.get("sua_boi") or ()), r.get("nguon") or "", r.get("kiem"), r.get("ghi_chu") or "",
                        r.get("tep") or "", r.get("them_boi") or "") for r in rows.values()])

    def get(self, id_: str) -> Law | None:
        return self.laws.get(id_)

    def framework_at(self, day: dt.date) -> str:
        """Luật Đấu thầu áp dụng cho HSMT phát hành ngày `day` (Điều 59.1.b Luật 60/2026: gói đã
        phát hành trước ngày hiệu lực thì tiếp tục theo Luật 22/2023)."""
        return "60/2026/QH16" if day >= dt.date(2027, 3, 1) else "22/2023/QH15"


@lru_cache(maxsize=1)
def _forms() -> list[tuple[dt.date, str]]:
    x = LawTable.load().get("79/2025/TT-BTC")
    return sorted([(x.tu, x.id), *((s["tu"], s["id"]) for s in x.sua_boi if "04A" in s.get("mau", ()))])


def guarantee_form(day: dt.date) -> tuple[str, dt.date, set[str]]:
    """Mẫu bảo lãnh dự thầu áp dụng cho HSMT phát hành ngày `day`: (thông tư, ngày bắt đầu, các thông tư đã cũ)."""
    past = [x for x in _forms() if x[0] <= day] or _forms()[:1]
    return past[-1][1], past[-1][0], {i for _, i in past[:-1]}


# ---------- tìm trong toàn văn ----------
_KHOAN = re.compile(r"^\s*(\d{1,2})\s*\.\s", re.M)


def passages(id_: str, text: str) -> list[dict]:
    """Cắt toàn văn thành từng khoản, đơn vị nhỏ nhất vẫn đọc hiểu được và dẫn chiếu được."""
    text, out = nfc(text), []
    hs = list(_DIEU.finditer(text))
    for h, e in zip(hs, [x.start() for x in hs[1:]] + [len(text)]):
        art = text[h.start():e].strip()
        title, _, rest = art.partition("\n")
        ks = list(_KHOAN.finditer(rest))
        cuts = ([("", 0)] if not ks or rest[:ks[0].start()].strip() else []) + [(k[1], k.start()) for k in ks]
        for (no, a), b in zip(cuts, [x[1] for x in cuts[1:]] + [len(rest)]):
            if (body := rest[a:b].strip()) or not ks:
                out.append({"van_ban_id": id_, "dieu": h[1], "khoan": no, "tieu_de": title, "text": body or title})
    return out


class LawIndex:
    """Dựng khi có người hỏi lần đầu, dựng lại khi toàn văn đổi."""

    def __init__(self):
        self.key, self.rows, self.index, self.lock = None, [], None, threading.Lock()

    def search(self, table: "LawTable", read, query: str, day: dt.date | None = None, k: int = 8) -> list[dict]:
        """`day`: chỉ tìm trong văn bản còn hiệu lực ngày đó."""
        files = tuple((x.id, x.tep, f.stat().st_mtime_ns) for x in table.laws.values() if (f := x.file()))
        with self.lock:
            if files != self.key:
                self.rows = [r for id_, *_ in files for r in passages(id_, read(id_))]
                self.index = Index([r["text"] for r in self.rows], [r["tieu_de"] for r in self.rows])
                self.key = files
        live = {id_ for id_, *_ in files if day is None or table.get(id_).status(day) in {"IN_FORCE", "AMENDED"}}
        hits = [(i, s) for i, s in self.index.search(query, k * 6) if self.rows[i]["van_ban_id"] in live][:k]
        return [self.rows[i] | {"diem": s, "ten": table.get(self.rows[i]["van_ban_id"]).ten} for i, s in hits]


# ---------- so khác biệt ----------
_DIEU = re.compile(r"^\s*Điều\s+(\d+[a-z]?)\s*\.", re.M)


def split_articles(text: str) -> dict[str, str]:
    text = nfc(text)
    hs = list(_DIEU.finditer(text))
    return {h[1]: " ".join(text[h.start():e].split())
            for h, e in zip(hs, [x.start() for x in hs[1:]] + [len(text)])}


def diff_articles(old: str, new: str) -> dict:
    a, b = split_articles(old), split_articles(new)
    return {"them": [k for k in b if k not in a], "bo": [k for k in a if k not in b],
            "sua": [{"dieu": k, "giong": round(difflib.SequenceMatcher(None, a[k], b[k]).ratio(), 3)}
                    for k in a if k in b and a[k] != b[k]]}


_HEADLINE = re.compile(r"^\s*Điều\s+\d+\.\s*((?:Bãi\s*bỏ|Sửa|Bổ|Thay).{0,260}?)(?=\n\s*[“\"1-9]|\n\n)", re.M | re.S)
_CHUONG = re.compile(r"^\s*(?:Chương|CHƯƠNG)\s+[IVX]+\b", re.M)


def amended_articles(text: str, own: str = "") -> dict[str, list[str]]:
    """Từ một văn bản sửa đổi, lấy {văn bản gốc: [số điều bị sửa]}.

    Một nghị định có thể sửa nhiều nghị định, mỗi cái một chương, nên phải gắn số điều với văn bản
    đích của đúng chương đó. Điều kiểu 'thay thế cụm từ' không nêu số điều ở tên nên không bắt được.
    """
    text = nfc(text)
    cuts = [m.start() for m in _CHUONG.finditer(text)] or [0]
    out: dict[str, list[str]] = {}
    for a, b in zip(cuts, cuts[1:] + [len(text)]):
        part = text[a:b]
        target = next((m for m in CITE.finditer(part[:1500]) if norm_id(m) != own), None)     # bỏ số hiệu của chính văn bản này
        if not target:
            continue
        got = out.setdefault(norm_id(target), [])
        for m in _HEADLINE.finditer(part):
            got += [d for d in re.findall(r"Điều\s*(\d+[a-z]?)", m[1]) if d not in got]
    return {k: v for k, v in out.items() if v}


# ---------- nhận dạng một văn bản mới ----------
_SO = re.compile(r"\bSố\s*:?\s*" + CITE.pattern, re.I | re.U)
_LOAI = re.compile(r"^[ \t]*(LUẬT|NGHỊ ĐỊNH|THÔNG TƯ|QUYẾT ĐỊNH)[ \t]*$", re.M)


def read_law(text: str) -> dict:
    """Đề xuất thông tin của văn bản từ toàn văn. Chỉ để điền sẵn: người dùng xem lại rồi mới lưu."""
    text = nfc(text)
    head = _SO.search(text[:3000])
    id_ = norm_id(head) if head else ""
    ten = ""
    if (m := _LOAI.search(text[:6000])):
        lines = []
        for ln in text[m.end():m.end() + 900].splitlines():
            if re.match(r"\s*(?:Căn cứ|Theo đề nghị|Quốc hội ban hành|_+|-+$)", ln, re.I) or (lines and not ln.strip()):
                break
            if ln.strip():
                lines.append(ln.strip())
        what = " ".join(lines)
        ten = f"{m[1].capitalize()} {what[:1].lower()}{what[1:]}".strip()[:300]
    tu = None
    for m in rx(r"có hiệu lực (?:thi hành )?(?:kể )?từ " + DATE.pattern.replace(r"\s*", " ?").replace(r"\s+", " ")).finditer(text):
        tu = date_value(m) or tu            # điều khoản thi hành nằm cuối văn bản nên lấy lần nhắc sau cùng
    gone = []
    for m in rx(r"[^.;]{0,400}hết hiệu lực").finditer(text):
        gone += [k for c in CITE.finditer(m[0]) if (k := norm_id(c)) != id_ and k not in gone]
    return {"id": id_, "ten": ten, "tu": tu, "so_dieu": len(split_articles(text)), "sua": amended_articles(text, id_), "thay_the": gone}


class LawStore:
    """Văn bản người dùng thêm, lưu ở thư mục dữ liệu, tách khỏi bộ gốc trong mã nguồn."""

    def __init__(self, path: Path):
        self.path = path
        rows = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        for r in rows:
            for k in ("tu", "den", "kiem"):
                r[k] = dt.date.fromisoformat(r[k]) if r.get(k) else None
        self.rows: list[dict] = rows

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.rows, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        tmp.replace(self.path)

    def put(self, row: dict) -> None:
        self.rows = [r for r in self.rows if r["id"] != row["id"]] + [row]
        self.save()

    def drop(self, id_: str) -> dict | None:
        old = next((r for r in self.rows if r["id"] == id_), None)
        self.rows = [r for r in self.rows if r is not old]
        self.save()
        return old
