"""So yêu cầu năng lực của HSMT với hồ sơ năng lực của nhà thầu: nên dự, cần bổ sung hay bỏ qua."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from ..core.textvi import fmt_date, fmt_money, fold
from .extract import LABELS, Package

# Khoảng trống nào còn cách xử lý hợp lệ trước khi đóng thầu
WAYS = {
    "doanh_thu": "Liên danh với đơn vị đủ doanh thu.",
    "hop_dong_tt": "Liên danh với đơn vị có hợp đồng tương tự.",
    "nhan_su": "Tuyển hoặc huy động nhân sự có chứng chỉ, kèm hợp đồng.",
    "thiet_bi": "Thuê thiết bị, kèm hợp đồng nguyên tắc và giấy tờ của bên cho thuê.",
    "chung_chi": "Kiểm tra kịp cấp chứng nhận trước đóng thầu không; nếu không thì hỏi làm rõ.",
}


def load_profile(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fit(p: Package, prof: dict, today: dt.date | None = None) -> dict:
    ref = p.dong_thau or today or dt.date.today()
    rows = []

    def row(r, ok: bool | None, need: str, have: str):
        rows.append({"loai": r.kind, "ten": LABELS[r.kind], "can": need, "co": have,
                     "status": "DAT" if ok else "CHUA_RO" if ok is None else "THIEU",
                     "cach": "" if ok else WAYS.get(r.kind, "Người xem xét thêm."),
                     "evidence": r.evidence.__dict__})

    # Cùng một yêu cầu thường được nhắc ở Chương II lẫn Chương III: chỉ tính một lần.
    once = {(r.kind, str(r.value), r.extra.get("so_luong")): r for r in reversed(p.reqs)}
    for r in reversed(once.values()):
        if r.kind == "doanh_thu":
            have = prof.get("doanh_thu_binh_quan")
            row(r, None if have is None else have >= r.value, f"≥ {fmt_money(r.value)}/năm", fmt_money(have))
        elif r.kind == "hop_dong_tt":
            same = [h for h in prof.get("hop_dong", []) if h["loai"] == p.loai and h["hoan_thanh"]]
            ok_ = [h for h in same if h["gia_tri"] >= r.value]
            n = r.extra["so_luong"]
            row(r, None if p.loai == "khac" else len(ok_) >= n, f"{n} hợp đồng ≥ {fmt_money(r.value)}",
                "chưa rõ lĩnh vực gói thầu nên chưa so được" if p.loai == "khac" else f"{len(ok_)} hợp đồng đạt" + (f": {', '.join(h['ten'] for h in ok_[:3])}" if ok_ else ""))
        elif r.kind in {"nhan_su", "thiet_bi"}:
            pool = prof.get(r.kind, [])
            hit = [x for x in pool if fold(x["ten"]) in fold(str(r.value)) or fold(str(r.value)) in fold(x["ten"])]
            have = sum(x["so_luong"] for x in hit)
            row(r, have >= r.extra["so_luong"], f"{r.extra['so_luong']} {r.value}", f"{have} trong hồ sơ năng lực")
        elif r.kind == "chung_chi":
            hit = [x for x in prof.get("chung_chi", [])
                   if "".join(x["ten"].upper().split()).split(":")[0] == str(r.value).split(":")[0]]
            live = [x for x in hit if dt.date.fromisoformat(x["het_han"]) >= ref]
            row(r, bool(live), str(r.value),
                f"còn hạn đến {fmt_date(dt.date.fromisoformat(live[0]['het_han']))}" if live else "đã hết hạn trước ngày đóng thầu" if hit else "chưa có")
    n = len(rows)
    met = sum(x["status"] == "DAT" for x in rows)
    gaps = [x for x in rows if x["status"] != "DAT"]
    lack = {x["loai"] for x in rows if x["status"] == "THIEU"}
    unknown = sum(x["status"] == "CHUA_RO" for x in rows)
    if not n:
        decision, why = "CHUA_DU_DU_LIEU", "Không trích được yêu cầu năng lực nào từ HSMT."
    elif not gaps:
        decision, why = "NEN_DU", "Đáp ứng mọi yêu cầu trích được."
    elif {"doanh_thu", "hop_dong_tt"} <= lack:
        decision, why = "KHONG_NEN", "Thiếu cả doanh thu lẫn hợp đồng tương tự."
    elif unknown:
        decision, why = "CHUA_DU_DU_LIEU", f"Còn {unknown} yêu cầu chưa đối chiếu được."
    else:
        decision, why = "CAN_BO_SUNG", f"Còn {len(gaps)} yêu cầu chưa đạt, có cách xử lý trước đóng thầu."
    return {"quyet_dinh": decision, "ly_do": why, "dat": met, "tong": n,
            "diem": round(100 * met / n) if n else 0, "dong": rows}
