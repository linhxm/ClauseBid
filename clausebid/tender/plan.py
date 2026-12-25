"""Nhiều gói cùng lúc: nhân sự và thiết bị trùng thời gian, tổ hợp gói vừa sức, và lịch lùi từ ngày đóng thầu."""
from __future__ import annotations

import datetime as dt
from itertools import combinations

from ..core.textvi import fold, workdays_before
from .checks import holidays

# Số ngày làm việc trước đóng thầu. Chỉ hạn đề nghị làm rõ là do luật định, các mốc còn lại là gợi ý.
STEPS = ((10, "Chốt liên danh, nhân sự và thiết bị"), (7, "Gửi ngân hàng đề nghị phát hành thư bảo lãnh"), (4, "Chốt đề xuất kỹ thuật và giá dự thầu"),
         (2, "Kiểm hồ sơ dự thầu lần cuối"), (1, "Nộp hồ sơ trên Hệ thống"))
MOST = 14                       # quá số gói này thì không thử hết mọi tổ hợp


def _day(s) -> dt.date | None:
    return dt.date.fromisoformat(s[:10]) if s else None


def steps(r: dict) -> list[dict]:
    """Lịch lùi của một gói. Mốc rơi trước ngày phát hành thì bỏ."""
    end, start = _day(r["goi"]["dong_thau"]), _day(r["goi"]["phat_hanh"])
    if not end:
        return []
    hol, _ = holidays()
    out = [{"ngay": workdays_before(end, n, hol).isoformat(), "ten": t, "luat": False} for n, t in STEPS]
    if (ask := r["han"].get("han_lam_ro")):
        out.append({"ngay": str(ask)[:10], "ten": "Hạn gửi đề nghị làm rõ", "luat": True})
    out.append({"ngay": end.isoformat(), "ten": "Đóng thầu", "luat": True})
    return sorted((x for x in out if not start or x["ngay"] >= start.isoformat()), key=lambda x: (x["ngay"], x["ten"] == "Đóng thầu"))


def ics(rs: list[dict]) -> str:
    """Tệp lịch chuẩn iCalendar, mở được bằng Google Calendar, Outlook và lịch trên điện thoại."""
    esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", " ")         # noqa: E731

    def fold_line(s: str) -> str:                   # mỗi dòng tối đa 75 byte, không cắt giữa một chữ có dấu
        out, cur = [], ""
        for c in s:
            if len((cur + c).encode()) > 73:
                out.append(cur)
                cur = " "
            cur += c
        return "\r\n".join([*out, cur])

    now, lines = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"), ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ClauseBid//VI", "CALSCALE:GREGORIAN"]
    for r in rs:
        for i, x in enumerate(steps(r)):
            d = _day(x["ngay"])
            lines += ["BEGIN:VEVENT", f"UID:{r['id']}-{i}@clausebid", f"DTSTAMP:{now}", f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + dt.timedelta(1):%Y%m%d}",
                      f"SUMMARY:{esc(x['ten'])}", f"DESCRIPTION:{esc(r['goi']['ten_goi'] or r['tep'])}", "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:ClauseBid", "TRIGGER:-PT15H", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(fold_line(x) for x in [*lines, "END:VCALENDAR"]) + "\r\n"


def _need(r: dict, prof: dict) -> list[dict]:
    """Nhân sự và thiết bị gói này giữ chỗ, và số công ty đang có."""
    out: dict[tuple, dict] = {}
    for q in r["yeu_cau"]:
        if q["loai"] not in {"nhan_su", "thiet_bi"}:
            continue
        name = fold(str(q["gia_tri"]))
        pool = [x for x in prof.get(q["loai"], []) if fold(x["ten"]) in name or name in fold(x["ten"])]
        k = (q["loai"], fold(pool[0]["ten"]) if pool else name)       # cùng nguồn lực thì gộp dù hồ sơ gọi tên khác nhau
        row = out.setdefault(k, {"khoa": "|".join(k), "loai": q["loai"], "ten": pool[0]["ten"] if pool else str(q["gia_tri"]), "can": 0, "co": sum(x["so_luong"] for x in pool), "trang": q["evidence"]["page"]})
        row["can"] = max(row["can"], (q["them"] or {}).get("so_luong") or 1)
    return list(out.values())


def _over(rows: list[dict]) -> list[dict]:
    """Nguồn lực bị thiếu nếu làm cùng lúc các gói này. Chỉ cần xét tại ngày bắt đầu của từng gói."""
    worst: dict[str, dict] = {}
    for a in rows:
        live = [b for b in rows if b["tu"] <= a["tu"] <= b["den"]]
        total: dict[str, dict] = {}
        for b in live:
            for n in b["can"]:
                t = total.setdefault(n["khoa"], {"loai": n["loai"], "ten": n["ten"], "can": 0, "co": n["co"], "goi": []})
                t["can"] += n["can"]
                t["goi"].append(b["id"])
        for k, t in total.items():
            if t["can"] > t["co"] and len(t["goi"]) > 1 and t["can"] > worst.get(k, {"can": 0})["can"]:
                worst[k] = t
    return list(worst.values())


def portfolio(reports: list[dict], prof: dict, today: dt.date, skip: set[str] = frozenset()) -> dict:
    rows, out = [], []
    for r in reports:
        g, d = r["goi"], _day(r["goi"]["dong_thau"])
        base = {"id": r["id"], "ten": g["ten_goi"] or r["tep"], "gia": g["gia"], "dong_thau": g["dong_thau"], "quyet_dinh": (r["nang_luc"] or {}).get("quyet_dinh")}
        if d and d < today:
            continue
        if not d:
            out.append(base | {"ly_do": "Chưa có ngày đóng thầu"})
            continue
        months = g.get("thoi_gian")
        need = _need(r, prof)
        rows.append(base | {"tu": d.isoformat(), "den": (d + dt.timedelta(days=round((months or 12) * 30.4))).isoformat(), "uoc": not months, "can": need, "moc": steps(r),
                            "thieu": [n for n in need if n["can"] > n["co"]], "bo": r["id"] in skip})
    live = [x for x in rows if not x["bo"]]
    ok = [x for x in live if not x["thieu"] and x["quyet_dinh"] != "KHONG_NEN"]
    pick, full = [], len(ok) <= MOST
    if full:
        value = lambda c: (sum(x["gia"] or 0 for x in c), len(c))       # noqa: E731
        for k in range(len(ok), 0, -1):
            for c in combinations(ok, k):
                if value(c) > value(pick) and not _over(list(c)):
                    pick = list(c)
    else:
        for x in sorted(ok, key=lambda x: -(x["gia"] or 0)):
            if not _over([*pick, x]):
                pick.append(x)
    return {"goi": sorted(rows, key=lambda x: x["tu"]), "chua_ro": out, "xung_dot": _over(live), "chon": [x["id"] for x in pick], "tong_gia": sum(x["gia"] or 0 for x in pick), "tim_het": full}
