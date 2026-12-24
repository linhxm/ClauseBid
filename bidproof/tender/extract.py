"""Trích thông tin gói thầu và yêu cầu thành bản ghi có cấu trúc, bằng mã tất định."""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import re

from ..core.ledger import Evidence
from ..core.textvi import DATE, MONEY, date_value, money_value, rx
from .flow import PATTERNS, Flow, lots, machines, staff
from .ingest import Clause, Document, clauses


@dc.dataclass
class Req:
    kind: str
    value: object
    text: str
    chapter: str
    label: str
    evidence: Evidence
    extra: dict = dc.field(default_factory=dict)


@dc.dataclass
class Package:
    doc: Document
    clauses: list[Clause]
    more: list[Document] = dc.field(default_factory=list)      # các tệp khác của cùng bộ HSMT
    notice: Document | None = None  # thông tin thông báo mời thầu do người dùng nhập, được ưu tiên hơn HSMT
    ten_goi: str = ""
    chu_dau_tu: str = ""
    loai: str = "khac"              # xay_lap | hang_hoa | phi_tu_van | tu_van | khac
    gia: int | None = None
    dia_diem: str = ""
    phat_hanh: dt.date | None = None
    dong_thau: dt.date | None = None
    thoi_gian: float | None = None  # thời gian thực hiện gói thầu, tính bằng tháng
    quoc_te: bool = False
    mau: str = ""                   # số hiệu mẫu hồ sơ mời thầu, ví dụ 3B
    tui: int = 0                    # một hay hai túi hồ sơ, 0 là chưa rõ
    gop: bool = False               # gói hỗn hợp EPC, EP, EC, PC
    suy_loai: bool = False          # lĩnh vực suy từ tiêu đề mẫu hoặc tên gói, không phải do HSMT ghi rõ
    phan: list[dict] = dc.field(default_factory=list)           # các phần (lô) của gói chia phần
    reqs: list[Req] = dc.field(default_factory=list)
    ev: dict[str, Evidence] = dc.field(default_factory=dict)

    @property
    def sources(self) -> list[Document]:
        return [d for d in (self.notice, self.doc, *self.more) if d]

    @property
    def files(self) -> list[Document]:
        return [self.doc, *self.more]

    @property
    def thuong_thao(self) -> bool | None:
        """Thư bảo lãnh có phải ghi thêm cam kết về thương thảo hợp đồng không. None là hồ sơ chưa đủ căn cứ để biết.

        Theo khoản 5 Điều 7 và Phụ lục I, II của TT 168/2026. Tệp mẫu gốc của TT 79/2025 cũng chia như vậy, trừ Mẫu 12B chỉ thêm từ 14/11/2026.
        """
        if self.mau in FORMS_PLAIN:
            return False
        if self.mau == "12B":
            return self.phat_hanh is None or self.phat_hanh >= dt.date(2026, 11, 14)
        if self.mau in FORMS_TALK or self.tui == 2 or self.gop:
            return True
        return False if self.tui == 1 and self.loai in ("xay_lap", "hang_hoa", "phi_tu_van") else None

    def find(self, kind: str) -> list[Req]:
        return [r for r in self.reqs if r.kind == kind]

    def one(self, kind: str) -> Req | None:
        return next(iter(self.find(kind)), None)


FORMS_PLAIN = {"3A", "4A", "5A", "11A", "12A"}
FORMS_TALK = {"3B", "4B", "5B", "7A", "7B", "8A", "8B", "9A", "9B", "10A", "10B", "11B", "12B"}

LABELS = {
    "bao_dam_gia_tri": "Giá trị bảo đảm dự thầu", "bao_dam_ngay": "Hiệu lực bảo đảm dự thầu (ngày)",
    "hsdt_ngay": "Hiệu lực hồ sơ dự thầu (ngày)", "doanh_thu": "Doanh thu bình quân năm tối thiểu",
    "nguon_luc": "Nguồn lực tài chính cho gói thầu", "hop_dong_tt": "Hợp đồng tương tự", "nhan_su": "Nhân sự chủ chốt", "thiet_bi": "Thiết bị chủ yếu",
    "chung_chi": "Chứng nhận hệ thống quản lý",
}

_M = r"(?P<num>\d[\d.,]*\d|\d) ?(?P<unit>tỷ|tỉ|triệu|nghìn|ngàn)? ?(?:\(\d{1,2}\) ?)?(?:đồng|vnđ|vnd)"
_GAP = r"[^.;\n]{0,90}?"
_LINE = r"[^\n]{2,200}"
# Ô trống và chú thích "Hệ thống tự động trích xuất" của mẫu webform không phải là giá trị.
_BLANK = re.compile(r"_{2,}|\.{4,}|…|\[")
_LABEL = re.compile(r"\s*(?:-|\+|\d+[.)]|cdnt|dự án|dự toán|đại diện|địa chỉ|hồ sơ|chức |ký |số lượng|số hiệu|phát hành|ban hành|tên |chủ đầu tư|bên mời|giá gói|loại |lĩnh vực|địa điểm|thời |nguồn vốn|"
                    r"hình thức|mục |chương |e-cdnt|e-bdl)", re.I)
_NUMERIC = {"gia", "thoi_gian", "phat_hanh", "dong_thau"}          # số đứng đầu là giá trị, không phải số mục
# "bảo đảm dự thầu nhỏ hơn 50 triệu" là điều kiện áp dụng, không phải mức mà gói này yêu cầu.
_COMPARE = re.compile(r"(?:nhỏ hơn|lớn hơn|dưới|trên|không quá|vượt quá|từ)\s+\d", re.I)


def _tail(t: str, a: int, b: int, below: bool) -> int:
    """Giá trị có thể dài vài dòng: nối tiếp khi dòng sau rõ là phần còn lại của tên, không phải nhãn mới."""
    if not t[a:b].strip():
        return b
    for ln in t[b:].split("\n")[1:6]:
        prev = t[a:b].rstrip().rsplit("\n", 1)[-1]
        go = below or len(prev) > 44 or ln.strip()[:1].islower() or prev.rstrip().endswith((",", "-", "–"))
        if not ln.strip() or _LABEL.match(ln) or prev.endswith((".", ";")) or not go or b - a > 260:
            break
        b = t.index(ln, b) + len(ln)
    return b


def _fields(p: Package) -> None:
    spots: dict = {}
    for c in p.clauses:
        spots.setdefault((c.src.path, c.page), []).append((c.start, c.role))

    def role(path: str, page: int, at: int) -> str:
        return next((r for start, r in reversed(spots.get((path, page), [])) if start <= at), "")

    def grab(key: str, pattern: str, multi: bool = True) -> str:
        found = []
        for i, doc in enumerate(p.sources):
            for pg in doc.pages:
                for m in rx(pattern).finditer(pg.text):
                    a, b = m.span("v")
                    r = role(doc.path, pg.no, a)
                    if r in {"bieu_mau", "hop_dong"}:       # chỗ trống để nhà thầu điền
                        continue
                    if multi:
                        b = _tail(pg.text, a, b, r == "bdl" or "\n" in pg.text[m.start():a])
                    v = pg.text[a:b]
                    if (h := re.search(r"\[\s*(?:ghi|hệ thống|theo|trích)", v, re.I)) and h.start() > 5:
                        b, v = a + h.start(), v[:h.start()]
                    if _BLANK.search(v) or (key not in _NUMERIC and _LABEL.match(v)) or v.strip().lower() == "gói thầu" or not v.strip():
                        continue
                    found.append((0 if doc is p.notice else 1, i, 0 if r == "bdl" else 1, len(found), doc, pg.no, a, b, v))
        if not found:
            return ""
        *_, doc, no, a, b, v = min(found, key=lambda x: x[:4])
        p.ev[key] = doc.span(no, a, b, key)
        return " ".join(v.split()).strip(" .;,")

    p.ten_goi = (grab("ten_goi", rf"tên gói thầu(?: số \d{{1,3}})? ?(?:\([^)]*\))? ?: ?(?P<v>{_LINE})")
                 or grab("ten_goi", rf"(?P<v>gói thầu số \d{{1,3}}[^:\n]{{0,12}}: ?{_LINE})"))
    org = r"(?:công ty|tổng công ty|cục|sở|ban|ủy ban|uỷ ban|bệnh viện|trường|trung tâm|viện|liên doanh|bộ|điện lực|chi cục|văn phòng)"
    p.chu_dau_tu = (grab("chu_dau_tu", rf"(?:tên )?chủ đầu tư ?(?:\([^)]*\))? ?: ?(?P<v>{_LINE})")
                    or grab("chu_dau_tu", rf"vốn góp trên 30% với ?: ?(?P<v>{org} (?:(?!, ?(?:\d|địa chỉ|số ))[^\[\];\n]){{3,120}})", False)
                    or grab("chu_dau_tu", rf"chủ đầu tư ?:? (?P<v>{org} [^;\n]{{5,120}}) ?;", False))
    p.dia_diem = grab("dia_diem", rf"địa điểm thực hiện ?: ?(?P<v>{_LINE})")
    d = r"(?P<v>(?:ngày )?\d{1,2} ?(?:/|-|tháng) ?\d{1,2} ?(?:/|-|năm) ?\d{4})"
    for key, pat in (("phat_hanh", r"(?:ngày )?phát hành (?:e-)?(?:hsmt|hsyc|hồ sơ mời thầu|hồ sơ yêu cầu)[^\n\d]{0,30}" + d),
                     ("phat_hanh", r"phát hành ngày ?(?:\([^)]*\))? ?:? ?" + d),
                     ("dong_thau", r"gia hạn đóng thầu ?:[^\n]{0,30}?" + d),
                     ("dong_thau", r"(?:thời điểm )?đóng thầu ?:[^\n]{0,30}?" + d)):
        if not getattr(p, key) and (v := grab(key, pat, False)) and (m := DATE.search(v)):
            setattr(p, key, date_value(m))
    if (v := grab("gia", r"giá gói thầu ?: ?(?P<v>\d[\d.,]* ?(?:tỷ|tỉ|triệu)? ?(?:đồng|vnđ))", False)) and (m := MONEY.search(v)):
        p.gia = money_value(m)
    if (v := grab("thoi_gian", r"thời gian thực hiện (?:gói thầu|hợp đồng) ?(?:là)? ?:? ?(?:≤|tối đa)? ?(?P<v>\d{1,4} (?:ngày|tháng|năm))", False)):
        n, unit = v.split()[0], v.split()[-1].lower()
        p.thoi_gian = round(int(n) * {"ngày": 12 / 365, "tháng": 1, "năm": 12}[unit], 2) or None
    field = grab("loai", rf"(?:lĩnh vực|loại gói thầu) ?: ?(?P<v>{_LINE})", False).lower()
    for code, words in (("phi_tu_van", ("phi tư vấn",)), ("tu_van", ("tư vấn",)),
                        ("xay_lap", ("xây lắp", "xây dựng")), ("hang_hoa", ("hàng hóa", "hàng hoá", "mua sắm"))):
        if any(w in field for w in words):
            p.loai = code
            break
    if p.loai == "khac":
        _guess_field(p)
    _method(p)
    p.quoc_te = bool(grab("quoc_te", r"(?P<v>đấu thầu (?:rộng rãi )?quốc tế)", False))


_COVER = re.compile(r"^[ \t]*mẫu số (?P<v>(?:3|4|5|7|8|9|10|11|12)[ab])\b", re.I | re.M)


def _method(p: Package) -> None:
    """Số hiệu mẫu hồ sơ ở trang bìa, số túi hồ sơ, gói hỗn hợp: ba điều quyết định bản mẫu bảo lãnh. Mẫu 04A trong Chương IV không phải số hiệu này."""
    for doc in p.sources:
        for pg in doc.pages[:2]:
            top = "\n".join([x for x in pg.text.split("\n") if x.strip()][:6])
            if not p.mau and (m := _COVER.search(top)) and (at := pg.text.find(m[0].strip())) >= 0:
                p.mau, p.ev["mau"] = m["v"].upper(), doc.span(pg.no, at, at + len(m[0].strip()), "Mẫu hồ sơ")
        for pg in doc.pages if not p.tui else ():
            if (m := rx(r"(?P<v>(?:một|hai) giai đoạn,? (?P<n>một|hai) túi hồ sơ)").search(pg.text)):
                p.tui, p.ev["tui"] = {"một": 1, "hai": 2}[m["n"].lower()], doc.span(pg.no, m.start("v"), m.end("v"), "Phương thức")
                break
    cover = " ".join([p.ten_goi, *(pg.text[:400] for pg in p.doc.pages[:1])])
    p.gop = bool(re.search(r"\bEPC\b|\((?:EP|EC|PC)\)", cover) or rx(r"thiết kế,? cung cấp hàng h(?:óa|oá)|thiết kế và xây lắp|cung cấp hàng h(?:óa|oá) và xây lắp").search(cover))


# Lĩnh vực: tiêu đề mẫu hồ sơ nói rõ nhất, sau đó mới tới động từ mở đầu tên gói.
_TITLE_FIELD = (("phi_tu_van", r"dịch vụ phi tư vấn"), ("tu_van", r"dịch vụ tư vấn"), ("xay_lap", r"(?:gói thầu|mời thầu|yêu cầu) xây lắp|xây lắp qua mạng"),
                ("hang_hoa", r"mua sắm hàng h(?:óa|oá)"))
_NAME_FIELD = (("phi_tu_van", r"(?:cung cấp (?:sản phẩm,? )?)?dịch vụ|thuê |thu thập|thu gom|vệ sinh|bảo vệ|vận chuyển|in ấn|bảo hiểm|tổ chức|xử lý (?:rác|chất thải|nước)|chỉnh lý|số hóa|chăm sóc|bảo dưỡng"), ("xay_lap", r"thi công|xây lắp|xây dựng|sửa chữa|cải tạo"),
               ("tu_van", r"tư vấn|giám sát|thẩm tra"), ("hang_hoa", r"mua sắm|mua |cung cấp|trang bị|bản quyền|thiết bị|chế tạo|nâng cấp hệ thống|đầu tư (?:thay thế|bổ sung)|sản phẩm"))


def _guess_field(p: Package) -> None:
    for pg in p.doc.pages[:3]:
        for code, pat in _TITLE_FIELD:
            if (m := rx(rf"(?:hồ sơ (?:mời thầu|yêu cầu)|mẫu số \d+[a-d]?).{{0,80}}?(?P<v>{pat})").search(pg.text)):
                p.loai, p.suy_loai = code, True
                p.ev["loai"] = p.doc.span(pg.no, m.start("v"), m.end("v"), "loai")
                return
    if p.ten_goi:
        low = re.sub(r"^gói thầu(?: số)?[^:]{0,25}:\s*", "", p.ten_goi.lower())
        hits = [(m.start(), i, code) for i, (code, pat) in enumerate(_NAME_FIELD) if (m := re.search(pat, low))]
        if hits:
            p.loai, p.suy_loai = min(hits)[2], True
            p.ev["loai"] = p.ev["ten_goi"]


_PATTERNS: list[tuple[str, str]] = [
    ("bao_dam_gia_tri", rf"(?:giá trị|số tiền)(?: của)? (?:bảo đảm|bảo lãnh) dự thầu{_GAP}{_M}"),
    ("bao_dam_ngay", rf"(?:thời gian có hiệu lực|thời hạn hiệu lực|hiệu lực) của (?:bảo đảm|bảo lãnh) dự thầu{_GAP}(?P<n>\d{{2,3}}) ngày"),
    ("bao_dam_ngay", rf"(?:bảo đảm|bảo lãnh) dự thầu (?:phải )?có (?:hiệu lực|thời hạn hiệu lực){_GAP}(?P<n>\d{{2,3}}) ngày"),
    ("hsdt_ngay", rf"(?:thời gian có hiệu lực|thời hạn hiệu lực|hiệu lực) của (?:e-)?(?:hsdt|hồ sơ dự thầu){_GAP}(?P<n>\d{{2,3}}) ngày"),
    ("hsdt_ngay", rf"(?:e-)?(?:hsdt|hồ sơ dự thầu) (?:phải )?có hiệu lực{_GAP}(?P<n>\d{{2,3}}) ngày"),
    ("doanh_thu", rf"doanh thu bình quân[^.;]{{0,230}}?{_M}"),
    ("hop_dong_tt", rf"(?:tối thiểu|ít nhất) (?P<n>\d{{1,2}}) (?:\([^)]*\) )?hợp đồng(?: tương tự)?[^.;]{{0,160}}?{_M}"),
    ("hop_dong_tt", rf"(?P<n>\d{{1,2}}) hợp đồng (?:cung cấp|xây lắp|thi công|tương tự)[^.;]{{0,160}}?có giá trị[^.;\d]{{0,30}}{_M}"),
    ("hop_dong_tt", rf"(?P<n>)quy mô \(giá trị\) tối thiểu ?: ?{_M}"),
    ("nhan_su", r"(?:tối thiểu|ít nhất) (?P<n>\d{1,2}) (?:\([^)]*\) )?(?P<vai>chỉ huy trưởng|cán bộ [^,.;:\n]{3,80}|giám sát [^,.;:\n]{2,80}|kỹ sư [^,.;:\n]{2,80}|kỹ thuật viên)(?!\w)"),
    ("thiet_bi", r"(?:tối thiểu|ít nhất) (?P<n>\d{1,2}) (?:\([^)]*\) )?(?P<vai>(?:máy|ô tô|xe|cần cẩu|trạm)[^,.;:\n]{2,80}(?!\w))"),
    ("chung_chi", r"(?P<vai>ISO ?\d{4,5}(?: ?: ?\d{4})?)"),
]


def _requirements(p: Package, fl: Flow, add) -> None:
    """Yêu cầu nằm trong bảng, đọc trên dòng chữ đã nối trang."""
    for kind, pat in PATTERNS:
        for m in fl.find(pat):
            g = m.groupdict()
            extra: dict = {}
            if kind in {"bao_dam_ngay", "hsdt_ngay"}:
                value: object = int(g["n"])
            else:
                value = money_value(m)
                if kind == "bao_dam_gia_tri" and _COMPARE.search(m[0]):
                    continue
                if kind == "hop_dong_tt":
                    extra = {"so_luong": int(g["n"])}
                    tc = g.get("tc") or (t[1] if (t := rx(r"tính chất tương tự ?: ?([^;:]{4,220}?)(?:;| - |$)").search(m[0])) else "")
                    if tc:
                        extra["tinh_chat"] = " ".join(tc.split())[:220]
            add(kind, value, m[0], *fl.cite(m.start(), m.end(), LABELS[kind]), extra)
    for name, n, years, a, b in staff(fl):
        add("nhan_su", name.lower(), fl.text[a:b], *fl.cite(a, b, LABELS["nhan_su"]), {"so_luong": n} | ({"so_nam": years} if years else {}))
    for name, n, a, b in machines(fl):
        add("thiet_bi", name.lower(), fl.text[a:b], *fl.cite(a, b, LABELS["thiet_bi"]), {"so_luong": n})
    for x in lots(fl):
        a, b = x.pop("a"), x.pop("b")
        c, ev = fl.cite(a, b, "Phần (lô)")
        if x["ten"].startswith("Tổng"):             # dự trọn gói thì áp mức của dòng tổng
            add("doanh_thu", x["doanh_thu"], fl.text[a:b], c, ev, {"theo_phan": True})
            add("hop_dong_tt", x["hop_dong"], fl.text[a:b], c, ev, {"so_luong": 1, "theo_phan": True})
        p.phan.append(x | {"evidence": ev.__dict__, "tong": x["ten"].startswith("Tổng")})


def parse(doc: Document, notice: Document | None = None, more: list[Document] = ()) -> Package:
    p = Package(doc, [c for d in (doc, *more) for c in clauses(d)], list(more), notice)
    _fields(p)
    seen: set[tuple] = set()

    def add(kind: str, value: object, text: str, c: Clause, ev: Evidence, extra: dict) -> None:
        more_ = {"so_luong", "tinh_chat"} if kind == "hop_dong_tt" else set()
        key = (kind, value) if kind == "chung_chi" else (kind, value, c.chapter)
        same = next((r for r in p.reqs if (r.kind, r.value, r.chapter) == (kind, value, c.chapter)), None)
        if value is None or key in seen:
            if same and more_:
                same.extra = extra | same.extra
            return
        seen.add(key)
        p.reqs.append(Req(kind, value, " ".join(text.split()), c.chapter, c.label, ev, extra))

    use = (clauses(notice) if notice else []) + [c for c in p.clauses if c.role not in {"bieu_mau", "muc_luc", "hop_dong"} and not c.note]
    for c in use:
        for kind, pat in _PATTERNS:
            for m in rx(pat).finditer(c.text):
                if kind == "bao_dam_gia_tri" and _COMPARE.search(m[0]):
                    continue
                g = m.groupdict()
                extra: dict = {}
                if kind in {"bao_dam_gia_tri", "doanh_thu"}:
                    value: object = money_value(m)
                elif kind == "hop_dong_tt":
                    value = money_value(m)
                    extra = {"so_luong": int(g["n"] or 1)}
                elif kind in {"nhan_su", "thiet_bi"}:
                    value = " ".join(g["vai"].split()).lower()
                    extra = {"so_luong": int(g["n"])}
                elif kind == "chung_chi":
                    value = "".join(g["vai"].upper().split())
                else:
                    value = int(g["n"])
                add(kind, value, m[0], c, c.src.span(c.page, c.start + m.start(), c.start + m.end(), LABELS[kind]), extra)
    if use:
        _requirements(p, Flow(use), add)
    return p
