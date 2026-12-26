"""Kiểm hồ sơ dự thầu trước khi nộp. Toàn bộ là tất định.

Lý do ưu tiên thư bảo lãnh: đây là lỗi bị loại ngay ở bước hợp lệ. Danh sách điều kiện lấy từ điểm d
khoản 3 Điều 26 NĐ 214/2025: giá trị, thời hạn, đơn vị thụ hưởng, chữ ký, ngày ký, điều kiện bất lợi.
"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import html
import re
import zipfile

from ..core.gate import Gate
from ..core.ledger import Claim, Evidence
from ..core.textvi import (DATE, MONEY, date_value, fmt_date, fmt_money, fold, money_value, nfc,
                           number_to_words, rx, words_to_number)
from .extract import Package
from .ingest import Document
from . import boq, names, pledge
from .laws import CITE, guarantee_form, norm_id

CAN_CU = {"van_ban_id": "214/2025/NĐ-CP", "dieu": "26", "khoan": "3"}
MAU_04 = {"van_ban_id": "79/2025/TT-BTC", "mau": "04A", "trich": "Trường hợp bảo lãnh dự thầu thiếu một hoặc một số nội dung cam kết nêu trên thì bị coi là điều kiện gây bất lợi cho Chủ đầu tư"}
# Các nội dung cam kết của Mẫu số 04A và 04B: (tên ngắn, dấu hiệu nhận ra khi ngân hàng viết bằng lời khác, chỉ áp dụng cho liên danh)
PLEDGES = (("Rút hồ sơ dự thầu sau khi đóng thầu", r"rút (?:e- ?)?(?:hsdt|hồ sơ dự thầu)", False),
           ("Vi phạm pháp luật về đấu thầu dẫn đến hủy thầu", r"(?:phải )?hủy thầu|huỷ thầu", False),
           ("Không nộp bảo đảm thực hiện hợp đồng", r"không (?:thực hiện (?:biện pháp )?|nộp )(?:biện pháp )?bảo đảm thực hiện hợp đồng", False),
           ("Không đối chiếu tài liệu", r"đối chiếu tài liệu", False),
           ("Không thương thảo hợp đồng", r"thương thảo hợp đồng", False),
           ("Không hoàn thiện hợp đồng", r"hoàn thiện(?: hợp đồng)?", False),
           ("Không ký kết hợp đồng", r"(?:không|từ chối)[^.;]{0,40}ký kết hợp đồng|không[^.;]{0,30}ký hợp đồng", False),
           ("Vi phạm của bất kỳ thành viên liên danh", r"bất kỳ thành viên(?: nào)?[^.;]{0,30}liên danh|thành viên (?:nào )?trong liên danh[^.;]{0,40}vi phạm", True))


# Tên hiện ra khi mục đó có lỗi: phải đọc thành lỗi, không đọc thành yêu cầu
WRONG = {"BL-SOCHU": "Số tiền bằng số và bằng chữ không khớp", "DON-SOCHU": "Số tiền bằng số và bằng chữ không khớp", "BL-GIATRI": "Giá trị bảo lãnh thấp hơn yêu cầu", "BL-HIEULUC": "Thời gian hiệu lực ngắn hơn yêu cầu",
         "BL-THUHUONG": "Sai tên đơn vị thụ hưởng", "BL-TENGOI": "Sai tên gói thầu", "BL-NHATHAU": "Sai tên nhà thầu", "BL-NGAYKY": "Ký trước khi phát hành hồ sơ mời thầu", "BL-DIEUKIEN": "Có câu có thể là điều kiện bất lợi",
         "BL-CAMKET": "Nội dung cam kết thiếu so với mẫu", "BL-VODIEUKIEN": "Thiếu cam kết thanh toán vô điều kiện, không hủy ngang", "BL-MAU": "Dùng mẫu bảo lãnh đã bị sửa đổi", "BL-LIENDANH": "Bảo lãnh không bao trùm cả liên danh",
         "DON-HIEULUC": "Hiệu lực hồ sơ dự thầu ngắn hơn yêu cầu", "DON-NGAYKY": "Đơn ký trước khi phát hành hồ sơ mời thầu", "LD-TYLE": "Tổng tỷ lệ công việc khác 100%", "LD-CONGVIEC": "Chưa nêu công việc của từng thành viên",
         "GIA-CONG": "Tổng cộng khác tổng các dòng", "GIA-DON": "Tổng giá khác đơn dự thầu", "GIA-GOI": "Vượt giá gói thầu", "GIA-NHAN": "Khối lượng nhân đơn giá không ra thành tiền", "GIA-PHAMVI": "Lệch bảng khối lượng mời thầu"}


@dc.dataclass
class Item:
    id: str
    ten: str
    status: str             # DAT | LOI | CAN_XEM
    detail: str
    fix: str = ""
    claim: Claim | None = None

    def as_dict(self) -> dict:
        return {"id": self.id, "ten": WRONG.get(self.id, self.ten) if self.status == "LOI" or self.id == "BL-DIEUKIEN" and self.status == "CAN_XEM" else self.ten, "status": self.status, "detail": self.detail, "fix": self.fix,
                "claim": self.claim.as_dict() if self.claim else None}


def kind_of(doc: Document) -> str:
    if boq.is_priced(doc):
        return "bang_gia"
    head = fold(doc.pages[0].text[:700]) if doc.pages else ""
    for k, w in (("lien_danh", "thỏa thuận liên danh"), ("lien_danh", "thoả thuận liên danh"),
                 ("bao_lanh", "bảo lãnh dự thầu"), ("bao_lanh", "bảo hiểm bảo lãnh"), ("don", "đơn dự thầu")):
        if w in head:
            return k
    return "khac"


class _Checker:
    def __init__(self, p: Package, doc: Document, gate: Gate):
        self.p, self.doc, self.gate, self.items = p, doc, gate, []

    def find(self, pattern: str, group: str = "v"):
        for pg in self.doc.pages:
            if (m := rx(pattern).search(pg.text)):
                return m, self.doc.span(pg.no, m.start(group), m.end(group), self.doc.name)
        return None, None

    def add(self, id_: str, ten: str, ok: bool | None, detail: str, ev: list[Evidence | None], fix: str = "", can_cu: dict = CAN_CU):
        ev = [e for e in ev if e]
        status = "CAN_XEM" if ok is None else "DAT" if ok else "LOI"
        claim = None
        if ev:
            claim = self.gate.judge(Claim(f"{id_}#{self.doc.name}", detail, ev, kind="deterministic"))
            claim.checks["can_cu"] = can_cu
            if claim.verdict == "REJECTED":
                status, detail = "CAN_XEM", f"Neo bằng chứng không kiểm lại được: {claim.reason}"
        elif ok is not None:
            status = "CAN_XEM"
        self.items.append(Item(id_, ten, status, detail, "" if status == "DAT" else fix, claim))


def spelled(doc: Document) -> list[tuple]:
    """Mọi chỗ ghi tiền bằng số kèm bằng chữ: (số, giá trị đọc từ chữ, câu chữ, neo)."""
    out = []
    for pg in doc.pages:
        for m in rx(MONEY.pattern + r" ?[(,;]? ?(?:số tiền )?bằng chữ ?:? ?(?P<w>[^().;\n]+(?:\n[^().;\n]+)?)").finditer(pg.text):
            w = m["w"].rsplit("đồng", 1)[0] if "đồng" in m["w"].lower() else m["w"]
            out.append((money_value(m), words_to_number(w), " ".join(m["w"].split()), doc.span(pg.no, m.start(), m.end(), doc.name)))
    return out


def _spell_check(k: _Checker, id_: str, pairs: list[tuple], how: str) -> None:
    ten = "Số tiền bằng số khớp bằng chữ"
    groups: dict[tuple, list[Evidence]] = {}
    for num, wrd, raw, ev in pairs:
        groups.setdefault((num, wrd, raw.lower()), []).append(ev)
    for (num, wrd, raw), ev in groups.items():
        if num is None:
            k.add(id_, ten, False, f"Số tiền bằng số viết sai dạng nên không đọc được, phần chữ là “{raw}”.", ev, "Ghi lại số tiền, đủ ba chữ số giữa hai dấu chấm.")
        elif wrd is None:
            k.add(id_, ten, None, f"Không đọc được phần chữ: “{raw}”.", ev, "Đối chiếu lại với bản gốc.")
        elif wrd != num:
            k.add(id_, ten, False, f"Bằng số là {fmt_money(num)} nhưng bằng chữ “{raw}” đọc ra {fmt_money(wrd)}, lặp ở {len(ev)} chỗ.", ev,
                  f"{how}: “{number_to_words(num).capitalize()} đồng”.")
    if all(w == n is not None for n, w, *_ in pairs):
        k.add(id_, ten, True, f"Khớp ở cả {len(pairs)} chỗ: {fmt_money(pairs[0][0])}.", [pairs[0][3]])


def _pledges(k: _Checker, joint: bool) -> None:
    """So từng chữ các nội dung cam kết với mẫu. Thiếu một nội dung là thư bảo lãnh không hợp lệ (ghi chú của Mẫu số 04A, 04B)."""
    if not any(p.text.strip() for p in k.doc.pages) or any(x.unread for x in k.doc.pages):
        return
    form = "04B" if joint else "04A"
    law = guarantee_form(k.p.phat_hanh)[0] if k.p.phat_hanh else MAU_04["van_ban_id"]
    mau = MAU_04 | {"mau": form, "van_ban_id": law}
    talk = k.p.thuong_thao
    lines, score, gaps, at = pledge.compare(k.doc, form, k.p.phat_hanh, bool(talk))
    says = k.find(r"(?P<v>(?:từ chối|không)[^.;]{0,40}thương thảo hợp đồng)")[0] is not None
    if talk is None and says:           # hồ sơ chưa rõ loại nhưng thư đã ghi thêm cam kết này, nên so với bản đầy đủ
        lines, score, gaps, at = pledge.compare(k.doc, form, k.p.phat_hanh, True)
    small, gaps = [g for g in gaps if g.kind == "CHU_PHU"], [g for g in gaps if g.kind != "CHU_PHU"]
    lost, loose = [], []
    heads = [x for x in PLEDGES if (not x[2] or joint) and ("thương thảo" not in x[0] or len(lines) == 7 + joint)]
    for i, (ten, pat, _) in enumerate(heads):
        if i not in score:
            (loose if k.find(rf"(?P<v>{pat})")[0] else lost).append((i + 1, ten))
    short, other = [g for g in gaps if g.kind == "THIEU_CHU"], [g for g in gaps if g.kind != "THIEU_CHU"]
    say = [f"Thiếu {len(lost)} trên {len(lines)} nội dung cam kết: {'; '.join(t for _, t in lost)}."] if lost else []
    say += [f"Cam kết {g.no} thiếu chữ “{g.text}”. Mẫu ghi “…{g.official}…”." for g in short]
    if other:
        say.append("Chữ khác mẫu: " + "; ".join(f"cam kết {g.no}, " + (f"mẫu là “{g.official}”, thư ghi “{g.text}”" if g.official and g.text != g.official and "[" not in g.official
                                                                       else f"không có “{g.text}”" if g.official else f"thư ghi thêm “{g.text}”") for g in other[:4]) + ".")
    if loose:
        say.append("Diễn đạt khác hẳn mẫu, cần người đọc: " + "; ".join(t for _, t in loose) + ".")
    ok = False if lost or short else None if other or loose else True
    if talk is None and not says:
        ok = ok and None
        say.append("Hồ sơ mời thầu chưa cho biết một túi hay hai túi hồ sơ. Nếu là hai túi, hoặc là gói hỗn hợp, thì thư phải có thêm cam kết về thương thảo hợp đồng.")
    if small:
        say.append("Khác chữ phụ, không đổi nghĩa: " + "; ".join(f"cam kết {g.no}, " + (f"thiếu “{g.text}”" if "[" in g.official else f"“{g.official}” thành “{g.text}”" if g.official else f"thêm “{g.text}”") for g in small[:6]) + ".")
    which = ", bản có cam kết về thương thảo hợp đồng" if len(lines) == 7 + joint else ""
    ev = [pledge.span(k.doc, at, *g.at) for g in (short or other or small)[:4]] or [k.find(r"(?P<v>(?:trong các trường hợp sau(?: đây)?|cam kết[^.;]{0,80}(?:thanh toán|bảo lãnh))[^.;\n]{0,80})")[1]
                                                                     or k.doc.span(1, 0, min(80, len(k.doc.pages[0].text)), k.doc.name)]
    k.add("BL-CAMKET", "Nội dung cam kết đúng từng chữ theo mẫu", ok, ("" if say and ok is not True else f"Đủ {len(lines)} nội dung cam kết, khớp Mẫu số {form} của Thông tư {law}{which}. ") + " ".join(say),
          ev, f"Yêu cầu ngân hàng phát hành lại theo đúng nguyên văn Mẫu số {form} của Thông tư {law}{which}.", mau)


def members(doc: Document) -> list[str]:
    """Tên các thành viên ghi trong thỏa thuận liên danh."""
    out = []
    for pg in doc.pages:
        for m in rx(r"thành viên(?: (?:thứ )?(?:\d{1,2}|đứng đầu|nhất|hai|ba)| liên danh)?[^\n:]{0,20}: ?(?P<v>(?:tổng )?(?:công ty|liên hiệp|hợp tác xã|viện|trung tâm)[^,;\n(]{4,90})").finditer(pg.text):
            if fold(m["v"]) not in map(fold, out):
                out.append(m["v"].strip())
    return out


def _joint(k: _Checker, jv: list[Document], letters: list[Document]) -> bool:
    """Nhà thầu liên danh phải dùng Mẫu số 04B và bảo lãnh phải bao trùm cả liên danh."""
    m, ev = k.find(r"bên được bảo lãnh(?: là)? ?:? ?(?P<v>[^\n]{4,260})")
    who = m["v"] if m else ""
    says = "liên danh" in who.lower()
    if not jv:
        return says
    names = [n for d in jv for n in members(d)]
    allt = fold(" ".join(p.text for d in letters for p in d.pages))
    miss = [n for n in names if fold(n) not in allt]
    if not names or not who:
        k.add("BL-LIENDANH", "Bảo lãnh bao trùm cả liên danh", None, "Chưa đọc được tên thành viên liên danh hoặc bên được bảo lãnh.", [])
    else:
        ok = True if says and not miss else None if says or not miss else False
        k.add("BL-LIENDANH", "Bảo lãnh bao trùm cả liên danh", ok,
              "Thư ghi bên được bảo lãnh là liên danh, có đủ tên thành viên." if ok else
              f"Hồ sơ là liên danh nhưng thư ghi bên được bảo lãnh “{who.strip()}”" + (f", không nhắc {', '.join(miss)}." if miss else "."),
              [ev], "Dùng Mẫu số 04B, ghi tên cả liên danh, hoặc mỗi thành viên nộp bảo lãnh riêng với tổng giá trị không thấp hơn yêu cầu.", MAU_04 | {"mau": "04B"})
    return True


def _named(k: _Checker, id_: str, ten: str, src: str, right: list[str], base: Evidence | None, text: str, at: list, others: list[str], lead: tuple) -> None:
    """Tên phải đúng nguyên văn ở mọi chỗ. Một chỗ thiếu chữ hoặc sai dấu là lỗi, viết tắt thì để người xem."""
    right = [x if id_ == "BL-TENGOI" else re.sub(r"\s*\([^)]*\)\s*$", "", x) for x in right if x]          # phần trong ngoặc cuối tên là ghi chú địa phương, không thuộc tên
    m, ev = lead
    if not right:
        return k.add(id_, ten, None, f"Chưa có tên chuẩn ở {src} để so.", [])
    bad, short, seen, none = [], [], [], []
    for name in right:
        got = names.mentions(text, name, [*others, *(x for x in right if x != name)], "gói thầu" if id_ == "BL-TENGOI" else "")
        seen += [x for x in got if x[0]]
        bad += [(name, *x) for x in got if x[0] is False]
        short += [(name, *x) for x in got if x[0] is None]
        if not got:
            none.append(name)
    spans = lambda rows: [pledge.span(k.doc, at, a, b) for *_, a, b in rows[:3]]          # noqa: E731
    fix = f"Sửa thành đúng nguyên văn “{'” và “'.join(right)}”."
    if bad:
        say = [f"Thư ghi “{' '.join(text[a:b].split())}”, {why}. Tên đúng theo {src} là “{name}”." for name, _, why, a, b in bad[:3]]
        return k.add(id_, ten, False, " ".join(say) + (f" Có {len(seen)} chỗ khác ghi đúng, nhưng thư phải thống nhất." if seen else ""), [*spans(bad), base], fix)
    if none and not (seen or short):
        return k.add(id_, ten, False if m else None, f"Thư ghi “{' '.join(m['v'].split())}”, tên đúng theo {src} là “{none[0]}”." if m else f"Không tìm thấy “{none[0]}” trong thư.", [ev, base], fix)
    if short:
        name, _, _, a, b = short[0]
        return k.add(id_, ten, None, f"Thư viết tắt “{' '.join(text[a:b].split())}”, tên đầy đủ là “{name}”. Nên ghi đúng nguyên văn.", [*spans(short), base], fix)
    if none:
        return k.add(id_, ten, None, f"Không tìm thấy “{'”, “'.join(none)}” trong thư.", [ev, *spans(seen)], fix)
    k.add(id_, ten, True, f"Khớp từng chữ với tên ở {src}" + (f", kiểm ở {len(seen)} chỗ." if len(seen) > 1 else "."), [*spans(seen), base], fix)


def check_guarantee(p: Package, doc: Document, gate: Gate, others: list[Document] = (), company: str = "") -> list[Item]:
    k = _Checker(p, doc, gate)
    full = "\n".join(x.text for x in doc.pages)

    # số tiền: mọi lần xuất hiện, số và chữ phải khớp nhau
    req = p.one("bao_dam_gia_tri")
    pairs = spelled(doc)
    if not pairs:
        m, ev = k.find(r"(?:số tiền|tổng số tiền|giá trị)[^\n]{0,60}?(?P<v>\d[\d.,]* ?(?:tỷ|triệu)? ?(?:đồng|vnđ|vnd))")
        k.add("BL-SOCHU", "Số tiền bằng số khớp bằng chữ", None if not m else False,
              "Không tìm thấy phần số tiền ghi bằng chữ.", [ev], "Yêu cầu ngân hàng ghi rõ số tiền cả bằng số và bằng chữ.")
        amounts = [v] if m and (v := money_value(MONEY.search(m["v"]))) is not None else []
        amount_ev = ev
    else:
        amounts, amount_ev = [a for a, *_ in pairs if a is not None], pairs[0][3]
        _spell_check(k, "BL-SOCHU", pairs, "Yêu cầu ngân hàng phát hành lại, phần chữ đúng là")
    if req and amounts:
        low = min(amounts)
        k.add("BL-GIATRI", "Giá trị bảo lãnh đủ mức yêu cầu", low >= req.value,
              f"Thư bảo lãnh {fmt_money(low)}, HSMT yêu cầu {fmt_money(req.value)}.", [amount_ev, req.evidence],
              f"Phát hành lại với giá trị tối thiểu {fmt_money(req.value)}.")
    else:
        k.add("BL-GIATRI", "Giá trị bảo lãnh đủ mức yêu cầu", None, "Thiếu số liệu ở HSMT hoặc ở thư bảo lãnh.", [])

    # hiệu lực: số ngày và mốc bắt đầu
    needs = p.find("bao_dam_ngay")
    m, ev = k.find(r"(?P<v>hiệu lực[^.;]{0,60}?(?P<n>\d{2,3}) (?:\([^)]*\) )?ngày[^.;]{0,120})")
    if m and needs:
        need = max(needs, key=lambda r: r.value)        # HSMT mâu thuẫn thì theo mức an toàn hơn
        n = int(m["n"])
        tail = m["v"][m.end("n") - m.start("v"):]
        start = date_value(d) if (d := DATE.search(tail)) else None
        detail = f"Thư bảo lãnh có hiệu lực {n} ngày, HSMT yêu cầu {need.value} ngày."
        ok: bool | None = n >= need.value
        if ok and start and p.dong_thau:
            end, must = start + dt.timedelta(days=n), p.dong_thau + dt.timedelta(days=need.value)
            ok = end >= must
            detail += f" Tính từ {fmt_date(start)} thì hết hạn {fmt_date(end)}, cần đến {fmt_date(must)}."
        elif ok and not start and not rx(r"đóng thầu").search(tail):
            ok, detail = None, detail + " Chưa rõ mốc bắt đầu tính hiệu lực."
        k.add("BL-HIEULUC", "Thời gian hiệu lực đủ yêu cầu", ok, detail, [ev, need.evidence],
              f"Phát hành lại với hiệu lực tối thiểu {need.value} ngày kể từ ngày có thời điểm đóng thầu"
              + (f" (đến hết {fmt_date(p.dong_thau + dt.timedelta(days=need.value))})." if p.dong_thau else "."))
    else:
        k.add("BL-HIEULUC", "Thời gian hiệu lực đủ yêu cầu", None, "Không tìm thấy số ngày hiệu lực ở HSMT hoặc thư bảo lãnh.", [])

    # tên riêng: so từng chữ ở mọi chỗ nhắc tới
    joined, where = pledge.join(doc)
    team = [n for d in others if kind_of(d) == "lien_danh" for n in members(d)]
    _named(k, "BL-THUHUONG", "Đúng tên đơn vị thụ hưởng", "chủ đầu tư", [p.chu_dau_tu], p.ev.get("chu_dau_tu"), joined, where, [company, *team],
           k.find(r"(?:bên thụ hưởng|đơn vị thụ hưởng|bên nhận bảo lãnh)(?: ?\([^)\n]{0,40}\))? ?: ?(?P<v>[^\n]{3,200})"))
    _named(k, "BL-TENGOI", "Đúng tên gói thầu", "hồ sơ mời thầu", [p.ten_goi], p.ev.get("ten_goi"), joined, where, [p.chu_dau_tu, company, *team],
           k.find(r"gói thầu ?:? ?[“\"]?(?P<v>[^”\"\n]{5,220})"))
    who = k.find(r"bên được bảo lãnh(?: ?\([^)\n]{0,40}\))?(?: là)? ?:? ?(?P<v>[^\n]{4,260})")
    if company or team:
        _named(k, "BL-NHATHAU", "Đúng tên nhà thầu", "hồ sơ năng lực" if not team else "thỏa thuận liên danh", team or [company], None, joined, where, [p.chu_dau_tu], who)

    # ngày ký
    m, ev = k.find(r"(?P<v>(?:ngày phát hành(?: bảo lãnh)?|ngày ký) ?: ?(?:ngày )?\d{1,2} ?(?:/|-|tháng) ?\d{1,2} ?(?:/|-|năm) ?\d{4})")
    signed = date_value(DATE.search(m["v"])) if m else None
    if signed and p.phat_hanh:
        k.add("BL-NGAYKY", "Ký sau khi phát hành HSMT", signed >= p.phat_hanh,
              f"Thư ký ngày {fmt_date(signed)}, HSMT phát hành {fmt_date(p.phat_hanh)}.", [ev, p.ev.get("phat_hanh")],
              "Phát hành lại thư bảo lãnh sau ngày phát hành HSMT.")
    else:
        k.add("BL-NGAYKY", "Ký sau khi phát hành HSMT", None, "Không xác định được ngày ký thư hoặc ngày phát hành HSMT.", [])

    # điều kiện bất lợi: chỉ gợi ý người xem, vì câu chữ đa dạng
    m, ev = k.find(r"(?P<v>[^.;\n]*(?:chỉ (?:thanh toán|chi trả) (?:khi|nếu|sau khi)|với điều kiện|sau khi (?:có|nhận được) (?:sự )?(?:đồng ý|chấp thuận|xác nhận) của (?:bên được bảo lãnh|nhà thầu))[^.;\n]*)")
    k.add("BL-DIEUKIEN", "Không kèm điều kiện bất lợi", None if m else True,
          f"Có câu cần người đọc xét: “{m['v'].strip()}”." if m else "Không thấy mẫu câu điều kiện thường gặp.",
          [ev] if m else [doc.span(1, 0, min(80, len(doc.pages[0].text)), doc.name)],
          "Yêu cầu ngân hàng bỏ điều kiện, cam kết thanh toán không hủy ngang.")

    joint = _joint(k, [d for d in others if kind_of(d) == "lien_danh"], [d for d in others if kind_of(d) == "bao_lanh"] or [doc])
    _pledges(k, joint)
    said = [k.find(rf"(?P<v>{w}[^.;\n]*)") for w in ("vô điều kiện", "không (?:thể )?h(?:ủy|uỷ) ngang")]
    lack = [w for w, (m, _) in zip(("vô điều kiện", "không hủy ngang"), said) if not m]
    clean = bool(full.strip()) and not any(x.unread for x in doc.pages)
    first = doc.span(1, 0, min(80, len(doc.pages[0].text)), doc.name) if full.strip() else None
    k.add("BL-VODIEUKIEN", "Cam kết thanh toán vô điều kiện, không hủy ngang", None if not clean else not lack,
          "Có cam kết thanh toán vô điều kiện, không hủy ngang." if not lack else f"Không thấy chữ “{'” và “'.join(lack)}” trong thư. Mẫu bắt buộc có câu này; đã có gói bị loại vì thiếu đúng dòng này.",
          [next((e for m, e in said if m), first)], "Yêu cầu ngân hàng ghi đủ câu cuối của mẫu: “Chúng tôi cam kết thanh toán vô điều kiện, không hủy ngang cho Chủ đầu tư bất cứ khoản tiền nào trong giới hạn số tiền bảo lãnh nêu trên khi có yêu cầu bồi thường của Chủ đầu tư.”", MAU_04)

    # phiên bản mẫu
    if p.phat_hanh:
        new, since, old = guarantee_form(p.phat_hanh)
        for pg in doc.pages:
            ids = {norm_id(x): x for x in CITE.finditer(pg.text)}
            if new not in ids and (x := next((ids[i] for i in old if i in ids), None)):
                k.add("BL-MAU", "Dùng mẫu bảo lãnh còn áp dụng", False,
                      f"Thư dẫn mẫu theo {norm_id(x)}; HSMT phát hành từ {fmt_date(since)} phải theo mẫu đã sửa bởi {new}.",
                      [doc.span(pg.no, x.start(), x.end(), doc.name)], f"Phát hành lại theo mẫu của {new}.")

    has_sign = rx(r"(?:ký tên|đã ký|chữ ký|đại diện hợp pháp của (?:ngân hàng|bên bảo lãnh))").search(full)
    k.add("BL-CHUKY", "Có chữ ký hợp lệ", None,
          "Có khối chữ ký; máy không xác minh được thẩm quyền người ký." if has_sign else "Không thấy khối chữ ký.", [],
          "Người soát kiểm tên, chức vụ, thẩm quyền ký và dấu.")
    return k.items


def check_form(p: Package, doc: Document, gate: Gate, others: list[Document] = ()) -> list[Item]:
    k = _Checker(p, doc, gate)
    if (pairs := spelled(doc)):
        _spell_check(k, "DON-SOCHU", pairs, "Sửa phần chữ thành")
    m, ev = k.find(r"(?P<v>hiệu lực[^.;]{0,80}?(?P<n>\d{2,3}) (?:\([^)]*\) )?ngày)")
    needs = p.find("hsdt_ngay")
    if m and needs:
        need = max(needs, key=lambda r: r.value)
        k.add("DON-HIEULUC", "Hiệu lực hồ sơ dự thầu đủ yêu cầu", int(m["n"]) >= need.value,
              f"Đơn ghi {m['n']} ngày, HSMT yêu cầu {need.value} ngày.", [ev, need.evidence],
              f"Sửa hiệu lực thành tối thiểu {need.value} ngày.")
    else:
        k.add("DON-HIEULUC", "Hiệu lực hồ sơ dự thầu đủ yêu cầu", None, "Không tìm thấy số ngày hiệu lực.", [])
    m, ev = k.find(r"(?P<v>ngày(?: ký)? ?:? ?\d{1,2} ?(?:/|-|tháng) ?\d{1,2} ?(?:/|-|năm) ?\d{4})")
    d = date_value(DATE.search(m["v"])) if m else None
    k.add("DON-NGAYKY", "Ký sau khi phát hành HSMT", (d > p.phat_hanh) if d and p.phat_hanh else None,
          f"Đơn ký {fmt_date(d)}, HSMT phát hành {fmt_date(p.phat_hanh)}.", [ev, p.ev.get("phat_hanh")],
          "Ký lại đơn sau thời điểm phát hành HSMT.")
    return k.items


def check_jv(p: Package, doc: Document, gate: Gate, others: list[Document] = ()) -> list[Item]:
    k = _Checker(p, doc, gate)
    hits = [(pg, m) for pg in doc.pages for m in rx(r"thành viên[^\n%]{2,160}?(?P<v>\d{1,3}(?:,\d+)?) ?%").finditer(pg.text)]
    if len(hits) >= 2:
        total = round(sum(float(m["v"].replace(",", ".")) for _, m in hits), 2)
        k.add("LD-TYLE", "Tổng tỷ lệ công việc bằng 100%", total == 100, f"{len(hits)} thành viên, tổng {total:g}%.",
              [doc.span(pg.no, m.start(), m.end(), doc.name) for pg, m in hits], "Chia lại tỷ lệ cho đủ 100%.")
    else:
        k.add("LD-TYLE", "Tổng tỷ lệ công việc bằng 100%", None, "Không đọc được tỷ lệ của từng thành viên.", [])
    empty = [(pg, m) for pg in doc.pages for m in rx(r"(?P<v>thành viên[^\n]*(?:nội dung công việc|phần việc) ?: ?(?:\.{2,}|…|chưa rõ)?)[ \t]*(?=\n|$)").finditer(pg.text)]
    if empty:
        pg, m = empty[0]
        k.add("LD-CONGVIEC", "Nêu rõ công việc từng thành viên", False, "Có thành viên chưa ghi nội dung công việc.",
              [doc.span(pg.no, m.start("v"), m.end("v"), doc.name)], "Ghi hạng mục cụ thể theo bảng giá dự thầu.")
    else:
        k.add("LD-CONGVIEC", "Nêu rõ công việc từng thành viên", None, "Người soát đối chiếu công việc với bảng giá dự thầu.", [])
    return k.items


_ORG = re.compile(nfc(r"\b(?:Tổng\s+)?(?:Công\s+ty|CÔNG\s+TY|công\s+ty)\b"))
_FORM = {"tnhh", "cổ", "phần", "cp", "mtv", "một", "hai", "thành", "viên", "trách", "nhiệm", "hữu", "hạn", "hợp", "danh"}
_TAIL = set("dựng mại tư vấn vụ đường liệu bị kế nghiệp tế phẩm trình thuật nghệ số khí lợi sản lực tải hạ tầng".split())         # âm tiết sau của Xây dựng, Thương mại…


def orgs(text: str):
    """Tên công ty trong đoạn chữ: (tên, đầu, cuối). Tên kết thúc ở chữ thường đầu tiên không thuộc loại hình doanh nghiệp."""
    for m in _ORG.finditer(text):
        end, own = m.end(), 0
        for w in re.finditer(r"[ \t]*\n?[ \t]*([\w&.-]+)(,?)", text[m.end():m.end() + 160]):
            t = w[1]
            if w.start() != end - m.end() or not (t[0].isupper() or t[0].isdigit() or t.lower() in _FORM or t in _TAIL or t in ("và", "-", "&")):
                break
            end = m.end() + w.end(1)
            own += t.lower() not in _FORM and t not in ("và", "-", "&")
            if w[2] or t.endswith("."):
                break
        if own:
            yield " ".join(text[m.start():end].split()).rstrip(" .-"), m.start(), end
_HOLE = re.compile(nfc(r"\[\s*(?:ghi|điền|nêu|tên)[^\]\n]{0,80}\]|_{4,}|\bX{3,}\b|\?{3,}"), re.I)
CHUNG = {"van_ban_id": "22/2023/QH15", "dieu": "16", "trich": "Thông thầu"}


def meta(path: str) -> dict[str, str]:
    """Thuộc tính tệp mà người khác mở ra cũng thấy: người soạn, người sửa cuối, đơn vị."""
    ext = path.lower().rsplit(".", 1)[-1]
    try:
        if ext == "pdf":
            import pymupdf
            with pymupdf.open(stream=open(path, "rb").read(), filetype="pdf") as d:
                got = {"người soạn": d.metadata.get("author"), "tiêu đề": d.metadata.get("title")}
        elif ext in ("docx", "xlsx", "xlsm"):
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                raw = "".join(z.read(n).decode("utf-8", "replace") for n in ("docProps/core.xml", "docProps/app.xml") if n in names and z.getinfo(n).file_size < 200_000)
            tag = lambda t: html.unescape(m[1]) if (m := re.search(rf"<(?:\w+:)?{t}(?: [^>]*)?>([^<]*)<", raw)) else ""      # noqa: E731
            got = {"người soạn": tag("creator"), "người sửa cuối": tag("lastModifiedBy"), "đơn vị": tag("Company"), "tiêu đề": tag("title")}
        else:
            got = {}
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile):
        got = {}
    return {k: v.strip() for k, v in got.items() if v and v.strip()}


def traces(p: Package, doc: Document, gate: Gate, known: list[str], authors: dict[str, str]) -> list[Item]:
    """Tự soi trước khi bên khác soi: dấu vết làm hồ sơ trông như chép từ hồ sơ khác. Chỉ nêu để người xem, không kết luận."""
    k = _Checker(p, doc, gate)
    ours = [fold(x) for x in known if x]
    strange: dict[str, Evidence] = {}
    for pg in doc.pages:
        for raw, a, b in orgs(pg.text):
            name = fold(raw)
            if len(name.split()) < 4 or any(name in o or o in name for o in ours) or any(name in fold(x) or fold(x) in name for x in strange):
                continue
            strange[raw] = doc.span(pg.no, a, b, doc.name)
    if strange:
        k.add("SOI-DONVI", "Có tên đơn vị khác trong hồ sơ", None, f"Hồ sơ nhắc tới {', '.join(list(strange)[:4])}, không phải nhà thầu, chủ đầu tư hay đơn vị có trong hồ sơ mời thầu.", list(strange.values())[:4],
              "Nếu là đối tác thì giữ. Nếu sót lại từ hồ sơ cũ thì sửa, vì trùng nội dung với hồ sơ của đơn vị khác là dấu hiệu bị xét thông thầu.", CHUNG)
    holes = [doc.span(pg.no, m.start(), m.end(), doc.name) for pg in doc.pages for m in _HOLE.finditer(pg.text)]
    if holes:
        k.add("SOI-CHOTRONG", "Còn chỗ chưa điền", None, f"Còn {len(holes)} chỗ trống hoặc lời hướng dẫn của mẫu chưa được thay.", holes[:4], "Điền hoặc xóa trước khi nộp.", {"trich": "Mẫu hồ sơ phải được điền đầy đủ thông tin"})
    got = meta(doc.path)
    named = [f"{t}: {v}" for t, v in got.items() if t != "tiêu đề" and rx(r"công ty|cty|corp|jsc|co\.,? ?ltd").search(v) and not any(fold(v) in o or o in fold(v) for o in ours)]
    if named:
        k.items.append(Item("SOI-THUOCTINH", "Thuộc tính tệp ghi tên đơn vị khác", "CAN_XEM", f"Ai mở thuộc tính tệp cũng thấy {'; '.join(named)}.", "Xóa thuộc tính tệp (Word: Tệp, Thông tin, Kiểm tra tài liệu) nếu đó không phải đơn vị của bạn."))
    if (a := got.get("người soạn")):
        authors[doc.name] = a
    return k.items


def check_prices(p: Package, doc: Document, gate: Gate, others: list[Document] = ()) -> list[Item]:
    """Bảng giá dự thầu: tính lại, so với bảng khối lượng mời thầu trong các tệp kèm, với đơn dự thầu và giá gói."""
    k = _Checker(p, doc, gate)
    want = next((t for d in p.more if d.path != doc.path and (t := boq.read(d))), None)
    form = None
    for d in others:
        if kind_of(d) == "don":
            for pg in d.pages:
                if (m := rx(r"giá dự thầu[^.;\n]{0,60}?" + MONEY.pattern).search(pg.text)):
                    form = form or money_value(m)
    boq.check(k, boq.read(doc), want, p.loai, p.gia, form)
    if not want:
        k.add("GIA-PHAMVI", "Khớp bảng khối lượng mời thầu", None, "Gói chưa có tệp bảng khối lượng mời thầu nên chưa so được đủ hạng mục.", [], "Thêm tệp Excel khối lượng của chủ đầu tư ở thẻ Tổng quan.")
    return k.items


def check_bid(p: Package, docs: list[Document], gate: Gate, company: str = "") -> dict:
    fn = {"bao_lanh": check_guarantee, "don": check_form, "lien_danh": check_jv}
    res, kinds, authors = [], [], {}
    known = [company, p.chu_dau_tu, *(n for d in docs if kind_of(d) == "lien_danh" for n in members(d))]
    known += [x[0] for d in p.sources for pg in d.pages for x in orgs(pg.text)]
    known += [m["v"] for d in docs for pg in d.pages for m in rx(r"(?:bên bảo lãnh|bên được bảo lãnh|bên thụ hưởng|kính gửi|tên nhà thầu)[^:\n]{0,40}: ?(?P<v>[^\n]{4,160})").finditer(pg.text)]
    for d in docs:
        k = kind_of(d)
        kinds.append(k)
        items = check_guarantee(p, d, gate, docs, company) if k == "bao_lanh" else fn[k](p, d, gate, docs) if k in fn else check_prices(p, d, gate, docs) if k == "bang_gia" else []
        items += (seen := traces(p, d, gate, known, authors))
        if k not in fn and k != "bang_gia" and not seen:
            items.append(Item("KHAC", "Nhận dạng tài liệu", "CAN_XEM", "Chỉ soi được dấu vết sao chép và chỗ chưa điền, không thấy điểm nào. Nội dung chuyên môn cần người đọc."))
        if (blank := [x.no for x in d.pages if x.unread]):
            items.insert(0, Item("DOC", "Đọc được mọi trang", "CAN_XEM", f"Trang {', '.join(map(str, blank))} là ảnh chưa đọc được chữ nên CHƯA được kiểm.",
                                 "Nhập chữ của trang ở thẻ Trang ảnh, hoặc dùng bản có chữ."))
        if (by := sorted({x.by for x in d.pages if x.by})):
            items.insert(0, Item("NHAP", "Chữ đọc từ ảnh", "CAN_XEM", f"Chữ của tài liệu này lấy từ ảnh, người đọc: {', '.join(by)}. Mọi kết quả bên dưới chỉ đúng khi chữ được chép đúng.",
                                 "Đối chiếu lại từng con số với bản gốc."))
        res.append({"tep": d.name, "path": d.path, "loai": k, "muc": [i.as_dict() for i in items]})
    missing = []
    if p.find("bao_dam_gia_tri") and "bao_lanh" not in kinds:
        missing.append("Chưa có thư bảo lãnh dự thầu hoặc giấy chứng nhận bảo hiểm bảo lãnh")
    if "bao_lanh" in kinds and "lien_danh" not in kinds and any(rx(r"bên được bảo lãnh[^\n]{0,40}liên danh").search(pg.text) for d in docs for pg in d.pages):
        missing.append("Thư bảo lãnh ghi nhà thầu liên danh nhưng chưa có thỏa thuận liên danh")
    if "don" not in kinds:
        missing.append("Chưa có đơn dự thầu (nếu lập trên Hệ thống thì bỏ qua)")
    n = {s: sum(i["status"] == s for r in res for i in r["muc"]) for s in ("DAT", "LOI", "CAN_XEM")}
    return {"tai_lieu": res, "thieu": missing, "dem": n,
            "ket_luan": "CHUA_NEN_NOP" if n["LOI"] or any("bảo lãnh" in m for m in missing) else "CAN_NGUOI_XEM"}
