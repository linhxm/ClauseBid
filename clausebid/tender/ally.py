"""Gợi ý đơn vị để hỏi liên danh khi công ty còn thiếu hợp đồng tương tự hoặc doanh thu.

Nguồn là kết quả đấu thầu đã công bố. Một đơn vị từng trúng gói cùng loại, giá không nhỏ hơn mức yêu cầu, thì đã được một tổ chuyên gia khác
chấm đạt năng lực ở cỡ gói đó. Đây là danh sách để liên hệ, không phải xác nhận năng lực: hợp đồng mới trúng có thể chưa hoàn thành.
"""
from __future__ import annotations

from . import find, market
from .extract import Package

CHECK = ("Hợp đồng dùng để chứng minh đã hoàn thành phần lớn chưa, và phần việc đơn vị đó tự làm có giá trị bao nhiêu",
         "Hồ sơ mời thầu yêu cầu từng thành viên liên danh đáp ứng thế nào với phần việc mình nhận",
         "Đơn vị đó có tự dự gói này không, vì một tên không được có trong hai hồ sơ dự thầu (điểm đ khoản 3 Điều 26 Nghị định 214/2025/NĐ-CP)")


def pick(rows: list[market.Award], name: str, kind: str, place: str, need: int, me: str = "", k: int = 5) -> list[dict]:
    """Đơn vị từng trúng gói cùng lĩnh vực, giá từ mức `need` trở lên. Trúng một mình đứng trước, rồi tới gần việc, gần nơi, gần cỡ."""
    won = [a for a in rows if a.winner and a.kind == kind and a.winner.price >= need]
    if not won:
        return []
    s = find.score([a.name for a in won], [a.place for a in won], [a.price for a in won], [find.Past(name, need, place)])["tong"]
    d: dict[str, dict] = {}
    for a, v in zip(won, s):
        for f in a.winner.firms:
            if market.key(f) == me or "phê duyệt" in f:         # vài dòng nguồn báo ghi nhầm cơ quan phê duyệt vào ô nhà thầu
                continue
            x = d.setdefault(market.key(f), {"ten": f, "mot_minh": 0, "lien_danh": 0, "gan": -9.0, "noi": False, "goi": []})
            alone = len(a.winner.firms) == 1
            x["mot_minh"] += alone
            x["lien_danh"] += not alone
            x["gan"], x["noi"] = max(x["gan"], v), x["noi"] or bool(place) and a.place == place
            x["goi"].append((not alone, -v, a))
    top = sorted(d.values(), key=lambda x: (not x["mot_minh"], -x["gan"], x["ten"]))[:k]
    return [x | {"gan": round(x["gan"], 2), "goi": [market.view(a) for *_, a in sorted(x["goi"], key=lambda t: t[:2])[:2]]} for x in top]


def suggest(rows: list[market.Award], p: Package, fit: dict | None, me: str = "") -> dict | None:
    """None khi không có khoảng trống nào mà liên danh giúp được."""
    gaps = [x for x in (fit or {}).get("dong", []) if x["status"] == "THIEU" and x["loai"] in ("hop_dong_tt", "doanh_thu")]
    if not gaps:
        return None
    like = [r.value for r in p.find("hop_dong_tt")]
    need = max(like) if like else round((p.gia or 0) / 2)
    place = market.place_of(p.dia_diem or "", p.chu_dau_tu, p.ten_goi)
    got = pick(rows, p.ten_goi, p.loai, place, need, market.key(me)) if need else []
    return {"thieu": [f"{x['ten']}: cần {x['can']}, hiện {x['co']}" for x in gaps], "muc": need, "noi": place, "don_vi": got, "can_hoi": list(CHECK),
            "so_goi": sum(bool(a.winner) and a.kind == p.loai and a.winner.price >= need for a in rows)}


def backtest(rows: list[market.Award], warm: int = 100, k: int = 5) -> dict:
    """Đứng ở từng gói, chỉ dùng kết quả công bố trước đó để gợi ý, rồi xem đơn vị được gợi ý về sau có trúng tiếp gói đủ cỡ không.

    Hai mốc so sánh: một đơn vị bất kỳ từng trúng gói cùng lĩnh vực, và một đơn vị bất kỳ từng trúng gói đủ cỡ.
    """
    rows = sorted((a for a in rows if a.winner and a.day and a.kind), key=lambda a: a.day)
    n = named = good = base = base_good = fit_ = fit_good = pair = pair_n = 0
    for i, a in enumerate(rows):
        past, later = [x for x in rows[:i] if x.day < a.day], [x for x in rows[i:] if x.day > a.day]
        if len(past) < warm or not later:
            continue
        need = a.price // 2
        able = {market.key(f) for x in later if x.kind == a.kind and x.winner.price >= need for f in x.winner.firms}
        got = {market.key(x["ten"]) for x in pick(past, a.name, a.kind, a.place, need, k=k)}
        pool = {market.key(f) for x in past if x.kind == a.kind for f in x.winner.firms}
        n, named, good = n + 1, named + len(got), good + len(got & able)
        size = {market.key(f) for x in past if x.kind == a.kind and x.winner.price >= need for f in x.winner.firms}
        fit_, fit_good = fit_ + len(size), fit_good + len(size & able)
        base, base_good = base + len(pool), base_good + len(pool & able)
        if len(a.winner.firms) > 1:
            pair_n += 1
            pair += bool({market.key(f) for f in a.winner.firms} & got)
    return {"so_goi": n, "goi_y": named, "trung_tiep": good, "ty_le": round(100 * good / named, 1) if named else 0, "bat_ky": round(100 * base_good / base, 1) if base else 0, "du_co": round(100 * fit_good / fit_, 1) if fit_ else 0, "lien_danh": pair_n, "co_ten": pair, "k": k}
