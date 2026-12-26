"""Chấm thử hồ sơ dự thầu theo đúng trình tự tổ chuyên gia: hợp lệ, năng lực, kỹ thuật, tài chính (Điều 32 NĐ 214/2025).

Mỗi điểm trừ ghi rõ còn cứu được sau khi đóng thầu không, vì luật cho sửa rất khác nhau: thư bảo lãnh sai là hết cách,
nhân sự và thiết bị được thay, lỗi số học trong bảng giá được sửa. Kết quả ghép từ các phép kiểm đã có bằng chứng, không chấm điểm cảm tính
và không phải xác suất trúng thầu.
"""
from __future__ import annotations

LUAT = "214/2025/NĐ-CP"
ROUNDS = (("hop_le", "Tính hợp lệ", "điểm a khoản 2 Điều 32"), ("nang_luc", "Năng lực, kinh nghiệm", "khoản 3 Điều 32"),
          ("ky_thuat", "Kỹ thuật", "điểm a khoản 4 Điều 32"), ("tai_chinh", "Tài chính", "điểm b khoản 4 Điều 32"))
# Lỗi được nêu đích danh là không hợp lệ, hoặc mẫu ghi rõ là điều kiện bất lợi. Lỗi khác ở vòng này thì tổ chuyên gia có thể xét khác nhau.
NAMED = {"BL-GIATRI", "BL-HIEULUC", "BL-THUHUONG", "BL-NGAYKY", "BL-CAMKET", "BL-VODIEUKIEN", "DON-HIEULUC", "DON-NGAYKY", "LD-CONGVIEC"}
PRICE_WORDS = {"DON-SOCHU"}     # lệch số và chữ của giá dự thầu là lỗi được sửa ở vòng tài chính
SAVE = {
    "TRUOC": ("Chỉ sửa được trước khi đóng thầu", "Khoản 3 Điều 30: làm rõ không được đổi nội dung cơ bản của hồ sơ đã nộp."),
    "THAY": ("Được thay sau khi đóng thầu", "Khoản 2 Điều 29: được bổ sung, thay thế nhân sự chủ chốt và thiết bị chủ yếu, số lần có hạn."),
    "THAY_HD": ("Được thay bằng hợp đồng khác nếu có", "Khoản 3 Điều 29: chủ đầu tư yêu cầu thay hợp đồng tương tự khác. Không còn hợp đồng nào đủ thì bị loại."),
    "SUA_GIA": ("Chủ đầu tư sửa lỗi, giá bị đổi", "Điều 31: sửa lỗi và hiệu chỉnh sai lệch. Không đồng ý với kết quả sửa thì bị loại."),
}
STOP, RISK, FIX, LOOK = "DUNG", "DE_DUNG", "CON_CUU", "CAN_XEM"
RANK = {STOP: 0, RISK: 1, FIX: 2, LOOK: 3}


def _point(muc: str, ten: str, vi_sao: str, sua: str, cuu: str, ev: list, tab: str) -> dict:
    return {"muc": muc, "ten": ten, "vi_sao": vi_sao, "sua": sua, "cuu": cuu, "cuu_chu": SAVE[cuu][0] if cuu else "", "can_cu": SAVE[cuu][1] if cuu else "", "evidence": ev, "tab": tab}


def _bid(items: list[tuple[str, dict]], price: bool) -> list[dict]:
    out = []
    for loai, i in items:
        if ((loai == "bang_gia" or i["id"] in PRICE_WORDS) != price) or i["status"] == "DAT":
            continue
        ev = (i["claim"] or {}).get("evidence", [])
        if i["status"] == "CAN_XEM":
            out.append(_point(LOOK, i["ten"], i["detail"], i["fix"], "", ev, "bid"))
        elif price:
            over = i["id"] == "GIA-GOI"
            out.append(_point(RISK if over else FIX, i["ten"], i["detail"], i["fix"], "TRUOC" if over else "SUA_GIA", ev, "bid"))
        else:
            out.append(_point(STOP if i["id"] in NAMED else RISK, i["ten"], i["detail"], i["fix"], "TRUOC", ev, "bid"))
    return out


def _able(rows: list[dict]) -> list[dict]:
    out = []
    for x in rows:
        if x["status"] == "DAT":
            continue
        say, ev = f"Cần {x['can']}, hiện {x['co']}.", [x["evidence"]]
        if x["status"] == "CHUA_RO":
            out.append(_point(LOOK, x["ten"], say, x["cach"], "", ev, "capability"))
        elif x["loai"] in ("nhan_su", "thiet_bi"):
            out.append(_point(FIX, x["ten"], say, x["cach"], "THAY", ev, "capability"))
        else:
            out.append(_point(STOP, x["ten"], say, x["cach"], "THAY_HD" if x["loai"] == "hop_dong_tt" else "TRUOC", ev, "capability"))
    return out


def grade(fit: dict | None, hsdt: dict | None, matrix: list[dict], marks: dict) -> dict:
    """Bốn vòng, vòng dừng lại đầu tiên, và các vòng còn vướng sau khi sửa xong vòng đó."""
    docs = (hsdt or {}).get("tai_lieu", [])
    items, kinds = [(d["loai"], i) for d in docs for i in d["muc"]], {d["loai"] for d in docs}
    tech = [x for x in matrix if x["nhom"] == "yeu_cau"]
    todo = sorted((x for x in tech if not marks.get(x["id"], {}).get("xong")), key=lambda x: not x["bi_loai"])
    points = {
        "hop_le": _bid(items, False),
        "nang_luc": _able((fit or {}).get("dong", [])),
        "ky_thuat": [_point(LOOK, "Không đáp ứng thì bị loại" if x["bi_loai"] else "Yêu cầu riêng của gói", x["yeu_cau"], "", "", [x["evidence"]], "capability") for x in todo],
        "tai_chinh": _bid(items, True),
    }
    lack = {"hop_le": "" if kinds & {"bao_lanh", "don", "lien_danh"} else "Chưa có thư bảo lãnh, đơn dự thầu để chấm.", "nang_luc": "" if (fit or {}).get("tong") else "Chưa so được năng lực: hồ sơ không nêu yêu cầu hoặc chưa có hồ sơ công ty.",
            "ky_thuat": "" if tech else "Không đọc được yêu cầu riêng nào về kỹ thuật.", "tai_chinh": "" if "bang_gia" in kinds else "Chưa có bảng giá dự thầu để chấm."}
    vong = []
    for k, ten, dieu in ROUNDS:
        a = sorted(points[k], key=lambda x: RANK[x["muc"]])
        ket = a[0]["muc"] if a and (a[0]["muc"] != LOOK or not lack[k]) else "CHUA_CHAM" if lack[k] else "QUA"
        vong.append({"id": k, "ten": ten, "dieu": f"{dieu} Nghị định {LUAT}", "ket": ket, "thieu": lack[k], "diem": a})
    stops = [v for v in vong if v["ket"] in (STOP, RISK)]
    late = sum(p["cuu"] == "TRUOC" for v in vong for p in v["diem"])
    if stops:
        a = stops[0]
        n = sum(p["muc"] in (STOP, RISK) for p in a["diem"])
        say = f"Nộp như hiện tại thì hồ sơ {'dừng' if a['ket'] == STOP else 'dễ bị dừng'} ở vòng {a['ten'].lower()}, vì {n} điểm."
        say += f" Sửa xong thì còn vướng ở vòng {', '.join(v['ten'].lower() for v in stops[1:])}." if stops[1:] else " Sửa xong thì không còn điểm nào trong phạm vi kiểm làm hồ sơ dừng."
    else:
        miss = [v["ten"].lower() for v in vong if v["ket"] == "CHUA_CHAM"]
        say = "Không thấy điểm nào làm hồ sơ dừng" + (f", nhưng chưa chấm được vòng {', '.join(miss)}." if miss else " trong phạm vi kiểm.")
    return {"vong": vong, "dung": stops[0]["id"] if stops else "", "con": [v["id"] for v in stops], "het_cach": late, "tom_tat": say}
