"""Các kiểm tra tất định trên HSMT. Chỉ nhóm này được phép ra nhãn CONFIRMED."""
from __future__ import annotations

import dataclasses as dc
import datetime as dt

import yaml

from ..core.gate import Gate
from ..core.ledger import Claim
from ..core.textvi import fmt_date, fmt_money, rx, workdays_before
from .extract import LABELS, Package
from .laws import CITE, ROOT, LawTable, norm_id

ND214 = {"van_ban_id": "214/2025/NĐ-CP"}
GUAR_FORM = rx(r"(?:mẫu (?:số )?0?4 ?[ab]\b|bảo lãnh dự thầu|bảo đảm dự thầu)")


def holidays() -> tuple[set[dt.date], bool]:
    rows = yaml.safe_load((ROOT / "data" / "holidays.yaml").read_text(encoding="utf-8"))["ngay_nghi"]
    return {r["ngay"] for r in rows}, any(r.get("gia_dinh") for r in rows)


def run_checks(p: Package, laws: LawTable, gate: Gate) -> list[Claim]:
    out: list[Claim] = []

    def add(cid: str, ten: str, cond: str, ev: list, can_cu: dict, goi_y: str, cau_hoi: str, verified=True, usual=False):
        c = Claim(cid, cond, ev, kind="deterministic")
        gate.judge(c, basis_verified=verified)
        if usual and c.verdict == "UNCERTAIN":
            c.verdict, c.reason = "REVIEW", "Con số trích đúng. Mức so sánh là mức thông thường của mẫu hồ sơ, chủ đầu tư có thể có lý do riêng."
        c.checks |= {"rule": cid.split("#")[0], "rule_version": 1, "ten": ten, "can_cu": can_cu,
                     "goi_y": goi_y, "cau_hoi": cau_hoi}
        if c.verdict != "REJECTED":
            out.append(c)

    # D1 và D2: văn bản viện dẫn tại ngày phát hành
    if p.phat_hanh:
        seen = set()
        for c in p.clauses:
            for m in CITE.finditer(c.text):
                id_ = norm_id(m)
                law = laws.get(id_)
                ev = c.span(p.doc)
                if not law:
                    continue
                st = law.status(p.phat_hanh)
                if st == "REPLACED" and id_ not in seen and not rx(r"thay thế|hết hiệu lực").search(c.text):
                    seen.add(id_)
                    add(f"D1-HETHIEULUC#{id_}", "Viện dẫn văn bản đã hết hiệu lực",
                        f"{id_} đã hết hiệu lực từ {fmt_date(law.den + dt.timedelta(days=1))}, "
                        f"trước ngày phát hành HSMT {fmt_date(p.phat_hanh)}",
                        [ev], {"van_ban_id": id_, "trich": f"Thay bởi {law.thay_boi}", "nguon": law.nguon},
                        f"Thay viện dẫn {id_} bằng {law.thay_boi} và rà lại nội dung yêu cầu theo văn bản mới.",
                        f"Hồ sơ mời thầu viện dẫn {id_} đã hết hiệu lực. Nhà thầu áp dụng yêu cầu theo văn bản nào?",
                        verified=bool(law.kiem))
                if id_ == "79/2025/TT-BTC" and st == "AMENDED" and "mau" not in seen \
                        and GUAR_FORM.search(c.text) and not any(
                            x and norm_id(x) == "134/2026/TT-BTC" for d in p.files for pg in d.pages for x in CITE.finditer(pg.text)):
                    seen.add("mau")
                    add("D2-MAUBAOLANH", "Dùng mẫu bảo lãnh dự thầu đã bị sửa",
                        f"HSMT phát hành {fmt_date(p.phat_hanh)} dẫn mẫu bảo lãnh dự thầu của 79/2025/TT-BTC, trong khi "
                        "134/2026/TT-BTC đã sửa mẫu này từ 09/09/2026",
                        [ev], {"van_ban_id": "134/2026/TT-BTC", "trich": "sửa đổi, bổ sung Mẫu số 04A",
                               "nguon": laws.get("134/2026/TT-BTC").nguon},
                        "Thay bằng mẫu bảo lãnh dự thầu theo 134/2026/TT-BTC.",
                        "Nhà thầu phải dùng mẫu bảo lãnh dự thầu theo 79/2025/TT-BTC hay theo 134/2026/TT-BTC?",
                        verified=bool(laws.get("134/2026/TT-BTC").kiem))

    # D3: thời gian chuẩn bị HSDT tối thiểu (điểm a khoản 2 Điều 28 NĐ 214/2025)
    if p.phat_hanh and p.dong_thau and p.phat_hanh >= dt.date(2025, 8, 4) and p.loai != "tu_van":
        days = (p.dong_thau - p.phat_hanh).days
        small = p.gia is not None and p.gia <= (20 * 10**9 if p.loai == "xay_lap" else 10 * 10**9)
        need = (18 if small else 35) if p.quoc_te else (9 if small else 18)
        if days < need:
            sure = days < (18 if p.quoc_te else 9)      # dưới mức thấp nhất thì chắc chắn
            add("D3-THOIGIAN", "Thời gian chuẩn bị hồ sơ dự thầu quá ngắn",
                f"Từ phát hành đến đóng thầu chỉ có {days} ngày, mức tối thiểu là {need} ngày"
                + ("" if sure else " (trừ khi gói đủ điều kiện chỉ định thầu, khi đó là 9 ngày)"),
                [p.ev["phat_hanh"], p.ev["dong_thau"]],
                ND214 | {"dieu": "28", "khoan": "2", "trich": "Thời gian chuẩn bị hồ sơ dự thầu tối thiểu là 18 ngày"},
                f"Gia hạn thời điểm đóng thầu để đủ {need} ngày.",
                f"Thời gian chuẩn bị hồ sơ dự thầu là {days} ngày. Đề nghị chủ đầu tư xem xét gia hạn cho đủ {need} ngày.",
                verified=sure)

    # D4: một yêu cầu mang hai giá trị
    for kind in ("bao_dam_gia_tri", "bao_dam_ngay", "hsdt_ngay", "doanh_thu"):
        rs = p.find(kind)
        if len({r.value for r in rs}) > 1:
            show = (lambda v: fmt_money(v)) if kind in {"bao_dam_gia_tri", "doanh_thu"} else (lambda v: f"{v} ngày")
            uniq = list({r.value: r for r in rs}.values())
            detail = "; ".join(f"{show(r.value)} ({r.chapter.split(':')[0]}, {r.label})" for r in uniq)
            add(f"D4-MAUTHUAN#{kind}", "Hai phần của HSMT nêu hai ngưỡng khác nhau",
                f"{LABELS[kind]} không thống nhất: {detail}", [dc.replace(r.evidence, label=f"HSMT, {r.chapter}, {r.label}") for r in uniq],
                {"trich": "Mâu thuẫn nội bộ của HSMT, không cần viện dẫn văn bản"},
                f"Thống nhất một giá trị cho “{LABELS[kind].lower()}” ở mọi chương.",
                f"{LABELS[kind]} được nêu với các giá trị khác nhau: {detail}. Nhà thầu áp dụng giá trị nào?")
    ratios(p, laws, add)
    return out


# Mức thông thường của mẫu hồ sơ ban hành kèm TT 79/2025, tính trên giá gói thầu: (hợp đồng tương tự, hệ số k của doanh thu, mẫu)
NORM = {"xay_lap": (0.5, 2.0, "3A"), "hang_hoa": (0.5, 2.0, "4A"), "phi_tu_van": (0.3, 1.5, "5A")}


def ratios(p: Package, laws: LawTable, add) -> None:
    """D5 đến D9: các con số của HSMT có hợp với nhau và với giá gói thầu không."""
    old_law = not p.phat_hanh or laws.framework_at(p.phat_hanh) == "22/2023/QH15"
    law = {"van_ban_id": "22/2023/QH15", "dieu": "14"}
    known = bool(p.phat_hanh) and old_law

    sec, bid = p.one("bao_dam_ngay"), p.one("hsdt_ngay")
    if sec and bid and old_law and len(p.find("bao_dam_ngay")) == len(p.find("hsdt_ngay")) == 1 and sec.value != bid.value + 30:
        add("D9-HIEULUC-BAODAM", "Hiệu lực bảo đảm dự thầu không bằng hiệu lực hồ sơ dự thầu cộng 30 ngày",
            f"Hồ sơ dự thầu hiệu lực {bid.value} ngày nên bảo đảm dự thầu phải là {bid.value + 30} ngày, HSMT ghi {sec.value} ngày",
            [sec.evidence, bid.evidence], law | {"khoan": "5", "trich": "bằng thời gian có hiệu lực của hồ sơ dự thầu cộng thêm 30 ngày"},
            f"Sửa hiệu lực bảo đảm dự thầu thành {bid.value + 30} ngày.",
            f"Hiệu lực bảo đảm dự thầu là {sec.value} ngày hay {bid.value + 30} ngày (hiệu lực hồ sơ dự thầu cộng 30 ngày)?", verified=known)

    if not p.gia or p.phan:                 # gói chia phần: giá từng phần khác giá gói
        return
    price, gia_ev = p.gia, [p.ev["gia"]]
    pct = lambda v: f"{100 * v / price:.4g}%".replace(".", ",") if v < 100 * price else f"{v // price:,} lần giá gói".replace(",", ".")      # noqa: E731

    if (r := p.one("bao_dam_gia_tri")) and old_law and p.loai in NORM:
        lo, hi = (0.01, 0.015) if price <= (20 if p.loai == "xay_lap" else 10) * 10**9 else (0.015, 0.03)
        if not lo * price * 0.99 <= r.value <= hi * price * 1.01:
            add("D8-MUC-BAODAM", "Mức bảo đảm dự thầu ngoài khung luật định",
                f"Bảo đảm dự thầu {fmt_money(r.value)} bằng {pct(r.value)} giá gói thầu {fmt_money(price)}, khung cho gói này là {lo:.1%} đến {hi:.1%}".replace(".0%", "%").replace("1.5%", "1,5%"),
                [r.evidence, *gia_ev], law | {"khoan": "4", "trich": "mức bảo đảm dự thầu trong hồ sơ mời thầu được quy định như sau"},
                f"Đặt mức bảo đảm trong khoảng {fmt_money(round(price * lo))} đến {fmt_money(round(price * hi))}.",
                f"Giá trị bảo đảm dự thầu {fmt_money(r.value)} có đúng không, vì bằng {pct(r.value)} giá gói thầu?", verified=known)

    if p.loai == "tu_van":
        return
    part, k, mau = NORM.get(p.loai, NORM["hang_hoa"])       # chưa rõ lĩnh vực thì lấy mức rộng nhất
    form = {"van_ban_id": "79/2025/TT-BTC", "mau": mau}
    if (rs := p.find("hop_dong_tt")):
        r = max(rs, key=lambda x: x.value)
        if r.value > price * (part + 0.02):
            typo = r.value >= 10 * price
            add("D5-HDTT-QUYMO", "Quy mô hợp đồng tương tự lớn hơn cả giá gói thầu" if r.value > price else "Quy mô hợp đồng tương tự cao hơn mức thông thường",
                f"Yêu cầu hợp đồng tương tự {fmt_money(r.value)}, bằng {pct(r.value)} giá gói thầu {fmt_money(price)}, mức thông thường khoảng {part:.0%}"
                + (". Nhiều khả năng ghi thừa chữ số 0" if typo else ""),
                [r.evidence, *gia_ev], form | {"trich": f"giá trị thông thường khoảng {part:.0%}"},
                f"Đưa về khoảng {fmt_money(round(price * part))}, hoặc nêu rõ lý do gói thầu đặc thù.",
                f"Giá trị hợp đồng tương tự tối thiểu {fmt_money(r.value)} có đúng không, vì bằng {pct(r.value)} giá gói thầu?", verified=r.value > price, usual=True)
    months = p.thoi_gian
    if (r := p.one("nguon_luc")):
        need = 3 * price / months if months and months >= 12 else 0.3 * price
        if r.value > need * 1.05:
            add("D6-NGUONLUC", "Nguồn lực tài chính cao hơn công thức của mẫu",
                f"Yêu cầu nguồn lực tài chính {fmt_money(r.value)}, bằng {pct(r.value)} giá gói thầu. Theo công thức của mẫu là {fmt_money(round(need))}"
                + ("" if months else " (tính cho gói dưới 12 tháng, gói dài hơn thì còn thấp hơn)"),
                [r.evidence, *gia_ev], form | {"trich": "Yêu cầu về nguồn lực tài chính cho gói thầu = 30% x Giá gói thầu"},
                f"Tính lại theo ghi chú (8) của mẫu: {fmt_money(round(need))}.",
                f"Yêu cầu nguồn lực tài chính {fmt_money(r.value)} được tính theo công thức nào của mẫu hồ sơ?", verified=r.value > price, usual=True)
    if (r := p.one("doanh_thu")):
        top = price * k / max(1.0, (months or 0) / 12)
        if r.value > top * 1.05:
            add("D7-DOANHTHU", "Doanh thu bình quân cao hơn công thức của mẫu",
                f"Yêu cầu doanh thu bình quân {fmt_money(r.value)}, bằng {pct(r.value)} giá gói thầu. Với hệ số k cao nhất thường dùng là {k:g} thì mức trần là {fmt_money(round(top))}".replace("1.5 thì", "1,5 thì"),
                [r.evidence, *gia_ev], form | {"trich": "Yêu cầu tối thiểu về mức doanh thu bình quân hằng năm = (Giá gói thầu trừ giá trị thuế VAT) x k"},
                f"Tính lại theo công thức của mẫu, tối đa khoảng {fmt_money(round(top))}.",
                f"Mức doanh thu bình quân {fmt_money(r.value)} được tính với hệ số k bằng bao nhiêu?", verified=False, usual=True)


def deadlines(p: Package) -> dict:
    """Hạn chót theo Điều 28 NĐ 214/2025: đề nghị làm rõ trước 3 ngày làm việc (quốc tế: 5)."""
    if not p.dong_thau:
        return {}
    hol, assumed = holidays()
    n = 5 if p.quoc_te else 3
    return {"han_lam_ro": workdays_before(p.dong_thau, n, hol), "so_ngay_lam_viec": n,
            "luu_y": "Lịch nghỉ lễ có ngày giả định, cần đối chiếu thông báo chính thức." if assumed else ""}
