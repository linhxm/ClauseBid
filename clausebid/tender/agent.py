"""Trợ lý: nhận một mục tiêu, tự chọn việc, tự làm, tự kiểm lại, rồi chỉ đưa cho người những việc phải do người quyết.

Vòng lặp: lập kế hoạch, gọi công cụ, kiểm kết quả, sửa kế hoạch nếu kiểm không đạt, dừng khi hết việc hoặc hết ngân sách.

Bốn giới hạn viết thẳng trong mã, không nhờ mô hình tự giữ:
1. Chỉ gọi công cụ trong TOOLS. Không công cụ nào nộp thầu, gửi thư, duyệt phát hiện hay ký thay người dùng.
2. Phần lập kế hoạch chỉ thấy tên công cụ và các con số trạng thái, không thấy chữ của tài liệu, nên chỉ dẫn ẩn trong hồ sơ không lái được trợ lý.
3. Mô hình ngôn ngữ chỉ được đổi thứ tự và nêu lý do. Việc bắt buộc mà mô hình bỏ sót vẫn được chạy.
4. Mỗi kết quả phải qua bước kiểm bằng mã trước khi tới người dùng.
"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import hashlib
import json
import tempfile
import time
from pathlib import Path
from typing import Callable

from ..core import shield
from ..core.ledger import Evidence
from ..core.llm import LLMError
from ..core.textvi import MONEY, fmt_money, money_value, rx, words_to_number
from ..core.trace import Trace
from . import bid, draft, extract, ingest, plan, report

MOST, SECONDS = 24, 90          # số bước và số giây tối đa của một lượt
SYS = ("Bạn lập kế hoạch cho trợ lý làm hồ sơ thầu. Chỉ chọn trong danh sách công cụ, mỗi công cụ tối đa một lần, xếp theo thứ tự nên làm. "
       'Trả JSON: {"ke_hoach":[{"cong_cu":"...","vi_sao":"một câu ngắn"}]}')
BLOCK, SOON, LOOK = 0, 1, 2     # chặn việc nộp; có hạn; nên xem


@dc.dataclass
class State:
    svc: object
    rid: str
    profile: dict
    write: bool
    goal: str
    r: dict
    todo: list[dict] = dc.field(default_factory=list)
    made: list[dict] = dc.field(default_factory=list)
    said: dict | None = None
    again: set[str] = dc.field(default_factory=set)

    @property
    def p(self) -> extract.Package:
        return self.svc.desk(self.rid).p

    def task(self, muc: int, ten: str, vi_sao: str, tab: str = "", han: str = "", **more) -> None:
        self.todo.append({"muc": muc, "ten": ten, "vi_sao": vi_sao, "tab": tab, "han": han} | more)

    def file(self, ten: str, url: str, ghi: str = "") -> None:
        self.made.append({"ten": ten, "url": f"/api/reports/{self.rid}/{url}", "ghi": ghi})


@dc.dataclass(frozen=True)
class Tool:
    ten: str
    mo_ta: str
    run: Callable[[State], str]
    check: Callable[[State], tuple[bool, str]] | None = None
    skip: Callable[[State], str] = lambda s: ""         # lý do chưa cần chạy; trống là chạy


# ---------- công cụ ----------
def _reread(s: State) -> str:
    s.r = s.svc.review(s.r["path"], s.profile, s.rid)
    return f"Đã đọc lại {s.r['trang']} trang và soát lại theo bộ luật hiện tại."


def _shield(s: State) -> str:
    docs = [d for d in s.p.files] + [ingest.load(x["path"]) for x in (s.r["hsdt"] or {}).get("tai_lieu", []) if Path(x["path"]).is_file()]
    hits = [(d, p.no, a, b, " ".join(p.text[a:b].split())) for d in docs for p in d.pages for a, b in shield.scan(p.text)]
    if hits:
        d, no, a, b, text = hits[0]
        s.task(BLOCK, f"Xem {len(hits)} câu nhắm vào AI trong tài liệu", f"{d.name}, trang {no}: “{text[:180]}”. Câu này đã bị cắt trước khi gửi mô hình và không đổi được kết quả kiểm.",
               evidence=d.span(no, a, b, d.name).__dict__)
    n = sum(len(d.pages) for d in docs)
    return f"Quét {n} trang, thấy {len(hits)} câu nhắm vào AI." if hits else f"Quét {n} trang, không thấy câu nào nhắm vào AI."


def _facts(s: State) -> str:
    r = s.r
    if r["chua_doc"]:
        s.task(BLOCK, f"Đọc {r['chua_doc']} trang ảnh", "Các trang này chưa được kiểm, nên mọi kết luận còn thiếu phần đó.", "images")
    if r["thieu"]:
        s.task(BLOCK if "thời điểm đóng thầu" in r["thieu"] else SOON, f"Điền {', '.join(r['thieu'])}", "Hồ sơ không ghi. Lấy từ thông báo mời thầu, thiếu thì không tính được hạn và luật áp dụng.", "")
    return "Thiếu " + ", ".join(r["thieu"]) + "." if r["thieu"] else "Đủ tên gói, chủ đầu tư, ngày phát hành và ngày đóng thầu."


def _fit(s: State) -> str:
    n, rows = s.r["nang_luc"], s.svc.matrix(s.rid)
    s.file("Bảng đáp ứng", "matrix.xlsx", f"{len(rows)} dòng, kèm số trang")
    if not n or not n["tong"]:
        return f"Lập bảng đáp ứng {len(rows)} dòng. Hồ sơ không nêu yêu cầu năng lực so được."
    gaps = [x for x in n["dong"] if x["status"] == "THIEU"]
    if n["quyet_dinh"] == "KHONG_NEN":
        s.task(BLOCK, "Quyết định có dự gói này không", n["ly_do"], "capability")
    for x in gaps[:3]:
        s.task(SOON, f"Bổ sung {x['ten'].lower()}: cần {x['can']}", f"Hiện {x['co']}. {x['cach']}", "capability", han=_milestone(s, "Chốt liên danh"))
    if len(gaps) > 3:
        s.task(SOON, f"Xem {len(gaps) - 3} yêu cầu khác chưa đạt", "Danh sách đầy đủ ở bảng đáp ứng.", "capability")
    return f"Đạt {n['dat']} trên {n['tong']} yêu cầu năng lực. Bảng đáp ứng có {len(rows)} dòng."


def _ally(s: State) -> str:
    got = s.svc.allies(s.rid, s.profile.get("ten", ""))
    if not got or not got["don_vi"]:
        return "Chưa có đơn vị nào trong dữ liệu từng trúng gói cùng lĩnh vực đủ cỡ."
    who = [x["ten"] for x in got["don_vi"]]
    for x in s.todo:                        # việc bổ sung năng lực đã có: thêm cách làm cụ thể, không tạo việc trùng
        if x["ten"].startswith(("Bổ sung hợp đồng", "Bổ sung doanh thu")):
            x["vi_sao"] += f" Đã tìm được {len(who)} đơn vị để hỏi: {', '.join(who[:3])}" + (f" và {len(who) - 3} đơn vị nữa." if len(who) > 3 else ".")
            x["tab"] = "panel"
    return f"Tìm trong {got['so_goi']} gói cùng lĩnh vực từ {fmt_money(got['muc'])} trở lên, nêu {len(who)} đơn vị để hỏi liên danh."


def _selftest(s: State) -> str:
    t = s.svc.selftest(s.rid, s.profile.get("ten", ""), s.write)
    if not t:
        return "Thư còn trang chưa đọc được nên chưa thử được."
    if t["sot"] or t["bao_nham"]:
        s.task(LOOK, f"Đọc kỹ thư bảo lãnh ở {len(t['sot'])} loại chỗ bộ kiểm chưa nhận ra" if t["sot"] else "Đọc lại thư bảo lãnh, bộ kiểm có thể báo nhầm", "; ".join((t["sot"] or t["bao_nham"])[:3]) + ".", "panel", _milestone(s, "Kiểm hồ sơ"))
    return f"Cài {t['cai']} lỗi vào bản sao của thư này, bộ kiểm nêu ra {t['bat']}. {t['vo_hai']} cách viết vô hại, báo nhầm {len(t['bao_nham'])}."


def _grade(s: State) -> str:
    return s.svc.panel(s.rid, s.profile.get("ten", ""))["tom_tat"]


def _ask(s: State) -> str:
    ph, late = s.r["phat_hien"], (s.r["han"].get("han_lam_ro") or "9999") < dt.date.today().isoformat()
    han = s.r["han"].get("han_lam_ro") or ""
    wait, ok = [c for c in ph if not c.get("duyet")], [c for c in ph if c.get("duyet") == "chấp nhận"]
    if not ph:
        return "Không phát hiện điểm nào cần hỏi trong phạm vi bộ luật."
    sure = [c["claim_id"] for c in wait if c["verdict"] == "CONFIRMED"]
    if wait and not late:
        s.task(SOON, f"Chọn câu gửi chủ đầu tư trong {len(wait)} câu đã soạn", "Mỗi câu kèm đoạn trích, số trang và căn cứ. " + "; ".join(dict.fromkeys(c["checks"]["ten"] for c in wait)) + ".",
               "review", han, nhan=sure, chu=f"Đồng ý {len(sure)} câu đã xác định" if sure else "")
    if ok:
        s.file("Đề nghị làm rõ", "clarification.docx", f"{len(ok)} câu đã chọn")
        if not late:
            s.task(SOON, "Gửi đề nghị làm rõ trên Hệ thống", f"Văn bản đã soạn xong, gồm {len(ok)} câu. Việc gửi do người có tài khoản thực hiện.", "clarification", han, tai=f"/api/reports/{s.rid}/clarification.docx")
    return f"Soạn {len(ph)} câu hỏi." + (" Đã qua hạn gửi đề nghị làm rõ." if late else "")


def _bid(s: State) -> str:
    h = s.r["hsdt"]
    bad = [(d, i) for d in h["tai_lieu"] for i in d["muc"] if i["status"] == "LOI" and d["loai"] != "bao_lanh"]
    for loai in dict.fromkeys(d["loai"] for d, _ in bad):
        x = [i for d, i in bad if d["loai"] == loai]
        s.task(BLOCK, f"Sửa {len(x)} lỗi trong {report.PAPER.get(loai, 'tài liệu khác').lower()}", "; ".join(i["ten"] for i in x[:3]) + ".", "bid", _milestone(s, "Kiểm hồ sơ"))
    for t in h["thieu"]:
        s.task(SOON, t, "Thiếu tài liệu này thì hồ sơ chưa đủ để nộp.", "bid", _milestone(s, "Kiểm hồ sơ"))
    see = [i for d in h["tai_lieu"] for i in d["muc"] if i["status"] == "CAN_XEM"]
    if see:
        s.task(LOOK, f"Đọc và xác nhận {len(see)} mục máy không kết luận", "; ".join(dict.fromkeys(i["ten"] for i in see)) + ".", "bid", _milestone(s, "Kiểm hồ sơ"))
    return f"Kiểm {len(h['tai_lieu'])} tệp: {h['dem']['LOI']} lỗi, {h['dem']['CAN_XEM']} mục cần người xem."


def _bank(s: State) -> str:
    n, late = len(report.bank_faults(s.r)), _milestone(s, "Gửi ngân hàng")
    url = f"/api/reports/{s.rid}/bank.docx"
    if n:
        s.file("Đề nghị ngân hàng phát hành lại", "bank.docx", f"{n} điểm cần sửa")
        s.task(BLOCK, "Gửi ngân hàng đề nghị phát hành lại thư bảo lãnh", f"{'; '.join(i['ten'] for i in report.bank_faults(s.r)[:3])}. Lỗi này không được bổ sung sau khi đóng thầu. Văn bản đã ghi chỗ sai và câu chữ đúng.", "bid", late, tai=url)
        return f"Soạn văn bản nêu {n} điểm ngân hàng phải sửa."
    s.file("Đề nghị ngân hàng phát hành bảo lãnh", "bank.docx", "ghi đủ số tiền, thời hạn, bên thụ hưởng")
    s.task(SOON, "Gửi ngân hàng đề nghị phát hành thư bảo lãnh", "Văn bản và thư mẫu đúng thông tư đang áp dụng đã điền sẵn từ hồ sơ mời thầu, để ngân hàng không dùng mẫu cũ.", "bid", late, tai=url)
    return "Soạn văn bản đề nghị phát hành, kèm thư mẫu đã điền."


def _papers(s: State) -> str:
    rows = s.svc.papers(s.rid, s.profile.get("ten", ""), [])
    for x in rows:
        s.file(x["ten"], f"draft/{x['loai']}.docx", f"còn {len(x['con_dien'])} chỗ người điền" if x["con_dien"] else "đã điền đủ")
    return f"Điền sẵn {len(rows)} giấy tờ theo mẫu, còn {sum(len(x['con_dien']) for x in rows)} chỗ cần người điền."


def _dates(s: State) -> str:
    rows, today = plan.steps(s.r), dt.date.today().isoformat()
    left = [x for x in rows if x["ngay"] >= today]
    if not rows:
        return "Chưa có ngày đóng thầu nên chưa lập được lịch."
    s.file("Lịch các mốc", "plan.ics", "đưa vào Google Calendar, Outlook")
    return f"Mốc gần nhất: {left[0]['ten'].lower()}, {_vn(left[0]['ngay'])}." if left else "Gói đã đóng thầu."


def _answer(s: State) -> str:
    s.said = s.svc.ask(s.rid, s.goal)
    return "Hồ sơ không có nội dung này." if s.said["khong_co"] else "Đã trả lời, kèm số trang."


# ---------- kiểm kết quả của từng công cụ ----------
def _quotes(s: State) -> tuple[bool, str]:
    """Mở lại từng tệp, đọc lại đúng vị trí, so mã băm. Tệp đổi sau khi soát thì phải đọc lại."""
    g, ev = s.svc.gate(), [e for c in s.r["phat_hien"] for e in c["evidence"]] + [e for d in (s.r["hsdt"] or {}).get("tai_lieu", []) for i in d["muc"] for e in (i["claim"] or {}).get("evidence", [])]
    bad = sum(bool(g.check_evidence(_ev(e))) for e in ev)
    if bad and s.write and "doc_lai" not in s.again:
        s.again.add("doc_lai")
    elif bad:
        s.task(BLOCK, "Soát lại gói này", f"{bad} trích dẫn không còn khớp với tệp gốc.", "")
    return not bad, f"{bad} trên {len(ev)} trích dẫn không khớp tệp gốc." if bad else f"{len(ev)} trích dẫn khớp tệp gốc."


def _backed(s: State) -> tuple[bool, str]:
    """Mỗi điểm trừ của phần chấm thử phải mở được trang gốc."""
    pts = [p for v in s.svc.panel(s.rid)["vong"] for p in v["diem"] if p["muc"] != "CAN_XEM"]
    bare = sum(not p["evidence"] for p in pts)
    return not bare, f"{bare} trên {len(pts)} điểm trừ chưa có đoạn trích." if bare else f"{len(pts)} điểm trừ đều có đoạn trích và số trang."


def _own_draft(s: State) -> tuple[bool, str]:
    """Thư bảo lãnh do trợ lý điền phải qua chính bộ kiểm dùng cho thư của ngân hàng."""
    data, _ = draft.docx_file("04A", s.p, s.profile.get("ten", ""), [])
    with tempfile.TemporaryDirectory(dir=s.svc.var) as d:
        f = Path(d) / "tu-kiem.docx"
        f.write_bytes(data)
        items = bid.check_guarantee(s.p, ingest.load(f), s.svc.gate())
    bad = [i.ten for i in items if i.status == "LOI"]
    if bad:
        s.made = [x for x in s.made if "draft/04A" not in x["url"]]
        s.task(LOOK, "Tự soạn thư bảo lãnh cho gói này", f"Bản trợ lý điền chưa qua bộ kiểm: {'; '.join(bad)}.", "bid")
    n = sum(i.status == "DAT" for i in items)
    return not bad, f"Thư tự điền còn lỗi: {'; '.join(bad)}." if bad else f"Thư tự điền qua bộ kiểm bảo lãnh: {n} mục không phát hiện lỗi, 0 lỗi."


def _own_letter(s: State) -> tuple[bool, str]:
    """Số tiền trong văn bản gửi ngân hàng phải đúng bằng số trong hồ sơ mời thầu, bằng số và bằng chữ."""
    text, req = "\n".join(report.bank_lines(s.r, s.p, s.profile.get("ten", ""))), s.p.one("bao_dam_gia_tri")
    if not req:
        return True, "Hồ sơ không ghi giá trị bảo lãnh, để người điền."
    m = rx(r"số tiền: ?" + MONEY.pattern + r" ?\(bằng chữ: ?(?P<w>[^)]+)\)").search(text)
    ok = bool(m) and money_value(m) == req.value == words_to_number(m["w"])
    return ok, "Số tiền trong văn bản khớp hồ sơ mời thầu, cả bằng số và bằng chữ." if ok else "Số tiền trong văn bản không khớp hồ sơ mời thầu."


TOOLS: dict[str, Tool] = {
    "doc_lai": Tool("Đọc lại hồ sơ", "đọc lại tệp và soát lại, dùng khi tệp hoặc luật đã đổi", _reread, skip=lambda s: "" if s.write and (s.r["can_chay_lai"] or "doc_lai" in s.again) else "Kết quả đang còn mới"),
    "an_toan": Tool("Tìm chỉ dẫn ẩn", "tìm câu trong tài liệu cố điều khiển AI", _shield),
    "thong_tin": Tool("Kiểm thông tin gói", "xem còn thiếu ngày, tên, trang ảnh nào chưa đọc", _facts, _quotes),
    "nang_luc": Tool("So năng lực công ty", "so yêu cầu với năng lực, lập bảng đáp ứng", _fit),
    "doi_tac": Tool("Tìm đơn vị liên danh", "tìm đơn vị từng trúng gói đủ cỡ để bù phần năng lực còn thiếu", _ally,
                    skip=lambda s: "" if any(x["status"] == "THIEU" and x["loai"] in ("hop_dong_tt", "doanh_thu") for x in (s.r["nang_luc"] or {}).get("dong", [])) else "Không thiếu hợp đồng tương tự hay doanh thu"),
    "cau_hoi": Tool("Soạn câu hỏi làm rõ", "soạn câu hỏi gửi chủ đầu tư từ các phát hiện", _ask),
    "kiem_hsdt": Tool("Kiểm hồ sơ dự thầu", "kiểm thư bảo lãnh, đơn, bảng giá, thỏa thuận liên danh", _bid, _quotes, lambda s: "" if s.r["hsdt"] else "Chưa có tệp hồ sơ dự thầu"),
    "tu_thu": Tool("Tự thử bộ kiểm trên thư này", "cài lỗi vào bản sao thư bảo lãnh rồi đếm số lỗi bắt được", _selftest, skip=lambda s: "" if _has(s, "bao_lanh") else "Chưa có thư bảo lãnh"),
    "ngan_hang": Tool("Soạn văn bản gửi ngân hàng", "soạn đề nghị phát hành hoặc sửa thư bảo lãnh", _bank, _own_letter,
                      lambda s: "" if (report.bank_faults(s.r) or (s.p.find("bao_dam_gia_tri") and not _has(s, "bao_lanh"))) else "Không phát hiện lỗi ở thư bảo lãnh, hoặc gói không ghi giá trị bảo lãnh"),
    "giay_to": Tool("Điền giấy tờ theo mẫu", "điền sẵn thư bảo lãnh và giấy ủy quyền", _papers, _own_draft),
    "cham_thu": Tool("Chấm thử như tổ chuyên gia", "chấm theo bốn vòng của luật, xem hồ sơ dừng ở đâu và lỗi nào không cứu được sau đóng thầu", _grade, _backed),
    "lich": Tool("Lập lịch", "tính các mốc từ ngày đóng thầu", _dates),
}
ORDER = list(TOOLS)
# Yêu cầu bằng lời của người dùng ứng với công cụ nào, khi không có mô hình ngôn ngữ
WORDS = ((r"chấm thử|tổ chuyên gia|bị loại|dừng ở vòng", ("kiem_hsdt", "nang_luc", "cham_thu")), (r"đối tác|tìm (?:đơn vị|thành viên)", ("nang_luc", "doi_tac")), (r"tự thử|thử bộ kiểm", ("kiem_hsdt", "tu_thu")),
         (r"ngân hàng|bảo lãnh|bảo đảm dự thầu", ("kiem_hsdt", "ngan_hang", "giay_to")), (r"câu hỏi|làm rõ|chủ đầu tư", ("cau_hoi",)), (r"lịch|mốc|thời hạn", ("lich",)),
         (r"năng lực|nhân sự|thiết bị|đáp ứng", ("nang_luc",)), (r"ủy quyền|giấy tờ|mẫu", ("giay_to",)), (r"đơn dự thầu|bảng giá|liên danh|hồ sơ dự thầu|trước khi nộp", ("kiem_hsdt",)))
_DO = rx(r"^(?:hãy |giúp (?:tôi |mình )?|nhờ (?:bạn )?)?(?:soạn|kiểm|lập|chuẩn bị|điền|viết|làm|tạo|soát|rà|xem lại|lên)\b")


def _ev(e: dict) -> Evidence:
    return Evidence(**(e | {"char": tuple(e["char"]) if e.get("char") else None}))


def _has(s: State, loai: str) -> bool:
    return any(d["loai"] == loai for d in (s.r["hsdt"] or {}).get("tai_lieu", []))


def _vn(day: str) -> str:
    return "/".join(reversed(day[:10].split("-")))


def _milestone(s: State, start: str) -> str:
    day, now, close = next((x["ngay"] for x in plan.steps(s.r) if x["ten"].startswith(start)), ""), dt.date.today().isoformat(), str(s.r["goi"]["dong_thau"] or "")
    return now if day and day < now <= close else day           # mốc chuẩn bị đã qua nhưng gói còn mở: làm ngay hôm nay


def wanted(goal: str) -> list[str]:
    """Công cụ cần cho mục tiêu. Mục tiêu trống là chuẩn bị trọn gói; câu hỏi thì trả lời từ hồ sơ."""
    g = " ".join(goal.lower().split())
    if not g or rx(r"trọn gói|tất cả|toàn bộ|mọi việc|cả gói|chuẩn bị gói").search(g):
        return ORDER
    if not _DO.search(g):
        return ["hoi"]
    got = {t for w, ts in WORDS if rx(w).search(g) for t in ts}
    return [t for t in ORDER if t in got] or ORDER


class Agent:
    def __init__(self, svc, rid: str, profile: dict, goal: str = "", write: bool = True):
        self.s = State(svc, rid, profile, write, goal, svc.get(rid))
        self.trace = Trace(svc.var / "trace" / f"{rid}.jsonl") if write else Trace()

    def view(self) -> dict:
        """Tất cả những gì phần lập kế hoạch được thấy: con số, không có chữ nào của tài liệu."""
        r = self.s.r
        return {"trang": r["trang"], "trang_chua_doc": r["chua_doc"], "phat_hien": len(r["phat_hien"]), "da_duyet": sum(bool(c.get("duyet")) for c in r["phat_hien"]),
                "loi_ho_so_du_thau": (r["hsdt"] or {}).get("dem", {}).get("LOI"), "ket_qua_cu": bool(r["can_chay_lai"])}

    def plan(self) -> tuple[list[tuple[str, str]], str]:
        """Danh sách (công cụ, vì sao) và ai lập. Mô hình xếp thứ tự, mã giữ phần bắt buộc."""
        need = wanted(self.s.goal)
        if need == ["hoi"]:
            return [("hoi", "Người dùng hỏi một điều về hồ sơ.")], "quy tắc"
        need, llm = [t for t in need if not TOOLS[t].skip(self.s)], self.s.svc.llm
        base = [(t, "") for t in need]
        if not llm:
            return base, "quy tắc"
        try:
            menu = "\n".join(f"{t}: {TOOLS[t].mo_ta}" for t in need)
            rows = llm.ask_json(SYS, f"MỤC TIÊU: {self.s.goal or 'chuẩn bị trọn gói'}\nTRẠNG THÁI: {json.dumps(self.view(), ensure_ascii=False)}\nCÔNG CỤ:\n{menu}")["ke_hoach"]
            got = {x["cong_cu"]: str(x.get("vi_sao", ""))[:160] for x in rows if x.get("cong_cu") in need}
            return list(got.items()) + [x for x in base if x[0] not in got], llm.models[0]
        except (LLMError, KeyError, TypeError, AttributeError):
            return base, "quy tắc, vì mô hình không trả kế hoạch hợp lệ"

    def run(self) -> dict:
        s, t0, steps = self.s, time.monotonic(), []
        queue, who = self.plan()
        queue = [x for x in queue]
        done: set[str] = set()
        while queue and len(steps) < MOST and time.monotonic() - t0 < SECONDS:
            t, why = queue.pop(0)
            tool, t1 = TOOLS.get(t) or Tool("Tìm trong hồ sơ", "", _answer), time.monotonic()
            done.add(t)
            try:
                got = tool.run(s)
                ok, seen = tool.check(s) if tool.check else (True, "")
            except (ValueError, RuntimeError, OSError, KeyError, LookupError) as e:      # một công cụ hỏng không được làm hỏng cả lượt
                got, ok, seen = f"Không làm được: {type(e).__name__}.", False, ""
                s.task(LOOK, f"Tự làm bước “{tool.ten}”", "Trợ lý gặp lỗi ở bước này.", "")
            steps.append({"cong_cu": t, "ten": tool.ten, "vi_sao": why, "ket_qua": got, "kiem": seen, "dat": ok, "giay": round(time.monotonic() - t1, 2)})
            self.trace.log("tro_ly", buoc=len(steps), cong_cu=t, dat=ok, ket_qua=got[:200], kiem=seen[:200])
            if "doc_lai" in s.again and "doc_lai" not in done:          # kiểm không đạt: đọc lại rồi làm lại các việc đã làm trên bản cũ
                s.todo, s.made = [], []
                queue = [("doc_lai", "Bước kiểm thấy tệp đã đổi sau lần soát trước.")] + [(x, "Làm lại trên bản vừa đọc.") for x in ORDER if x in done and x != "an_toan"] + queue
        s.todo.sort(key=lambda x: (x["muc"], x["han"] or "9999"))
        left = [TOOLS[t].ten for t, _ in queue if t in TOOLS]
        n = sum(x["muc"] == BLOCK for x in s.todo)
        out = {"muc_tieu": s.goal, "luc": dt.datetime.now().isoformat(timespec="seconds"), "nguoi_lap": who, "buoc": steps, "viec": s.todo, "tep": s.made, "tra_loi": s.said, "chua_lam": left,
               "giay": round(time.monotonic() - t0, 2),
               "tom_tat": f"Đã làm {len(steps)} bước" + (f", soạn {len(s.made)} tệp." if s.made else ".") + (f" Còn {len(s.todo)} việc cần bạn quyết" + (f", {n} việc phải xong mới nộp được." if n else ".") if s.todo else "")}
        self.trace.log("tro_ly_xong", so_buoc=len(steps), so_viec=len(s.todo), giay=out["giay"])
        return out


def stamp(r: dict, profile: dict) -> str:
    """Dấu của trạng thái: đổi tệp, đổi lựa chọn hay đổi năng lực thì trợ lý phải làm lại."""
    x = [r["luc"], r["can_chay_lai"], [(c["claim_id"], c.get("duyet")) for c in r["phat_hien"]], (r["hsdt"] or {}).get("tai_lieu"), profile, dt.date.today().isoformat()]
    return hashlib.sha1(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]
