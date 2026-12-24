"""Bổ sung văn bản pháp luật và luật kiểm ngay trong ứng dụng."""
import datetime as dt
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/samples/01-road-a.pdf"
TODAY = dt.date.today()
TEXT = """CHÍNH PHỦ
Số: 999/2026/NĐ-CP
NGHỊ ĐỊNH
Sửa đổi, bổ sung một số điều của Nghị định số 214/2025/NĐ-CP

Căn cứ Luật Đấu thầu số 22/2023/QH15;

Điều 1. Sửa đổi, bổ sung Điều 26 của Nghị định số 214/2025/NĐ-CP
1. Không được yêu cầu nhà thầu có trụ sở tại địa phương nơi thực hiện gói thầu.
Điều 2. Hiệu lực thi hành
1. Nghị định này có hiệu lực thi hành kể từ ngày 01 tháng 12 năm 2026.
"""
LAW = {"id": "999/2026/NĐ-CP", "ten": "Nghị định giả lập", "tu": TODAY.isoformat(), "nguon": "https://example.org/a", "da_doi_chieu": True}
RULE = {"ten": "Bắt buộc trụ sở tại địa phương", "van_ban_id": "214/2025/NĐ-CP", "dieu": "26", "khoan": "2", "trich": "hạn chế sự tham gia của nhà thầu",
        "pham_vi": ["xay_lap"], "dieu_kien": "Nhà thầu phải có trụ sở tại địa phương", "goi_y": "Bỏ điều kiện", "cau_hoi": "Căn cứ nào?",
        "bang_chung": [{"mo_ta": "trụ sở", "cum": ["trụ sở ... tại", "văn phòng tại"]}, {"mo_ta": "địa phương", "cum": ["tỉnh", "địa phương"]}],
        "ngoai_le": [{"mo_ta": "trụ sở của chủ đầu tư", "cum": ["trụ sở chủ đầu tư"]}],
        "phai_bat": ["Nhà thầu phải có trụ sở chính đặt tại tỉnh Mẫu A."], "khong_bat": ["Hồ sơ nộp tại trụ sở chủ đầu tư, tỉnh Mẫu A."]}


def rule(c, id_, key="luat"):
    return next((x for x in c.get("/api/status").json()[key] if x["id"] == id_), None)


def test_read_then_save_amendment_locks_rules(login):
    c = login("approver")
    rid = c.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()["id"]
    got = c.post("/api/laws/read", files={"file": ("nd.txt", TEXT.encode())}).json()
    d = got["de_xuat"]
    assert d["id"] == "999/2026/NĐ-CP" and d["tu"] == "2026-12-01" and d["sua"] == [{"id": "214/2025/NĐ-CP", "dieu": ["26"]}] and d["ten"].startswith("Nghị định sửa đổi")
    assert not c.get("/api/status").json()["su_kien"]                       # đọc xong chưa đụng gì tới bảng hiệu lực
    r = c.post("/api/laws", json=LAW | {"sua": d["sua"], "ma": got["ma"]}).json()
    assert len(r["su_kien"][0]["luat_khoa"]) >= 7 and c.get(f"/api/reports/{rid}").json()["can_chay_lai"]
    row = next(x for x in c.get("/api/status").json()["van_ban"] if x["id"] == "999/2026/NĐ-CP")
    assert row["them_boi"] == "Người approver (u-approver)" and row["co_toan_van"] and row["da_them"]
    assert "999/2026/NĐ-CP" in next(x for x in c.get("/api/status").json()["van_ban"] if x["id"] == "214/2025/NĐ-CP")["sua_boi"]
    assert "trụ sở" in c.get("/api/laws/article", params={"id": "999/2026/NĐ-CP", "dieu": "1"}).json()["noi_dung"]
    n = len(c.get("/api/status").json()["su_kien"])
    c.post("/api/laws", json=LAW | {"sua": d["sua"], "ten": "Sửa tên"})      # sửa lại thông tin thì không khóa thêm lần nữa
    assert len(c.get("/api/status").json()["su_kien"]) == n
    assert c.post("/api/laws/remove", json={"id": "999/2026/NĐ-CP"}).status_code == 200
    assert "999/2026/NĐ-CP" not in next(x for x in c.get("/api/status").json()["van_ban"] if x["id"] == "214/2025/NĐ-CP")["sua_boi"]
    assert c.post("/api/laws/remove", json={"id": "214/2025/NĐ-CP"}).status_code == 404


def test_future_law_locks_on_its_day(login, app):
    c, day = login("approver"), TODAY + dt.timedelta(days=30)
    r = c.post("/api/laws", json=LAW | {"tu": day.isoformat(), "sua": [{"id": "214/2025/NĐ-CP", "dieu": ["26"]}]}).json()
    assert not r["su_kien"] and len(r["cho"]) == 1 and not rule(c, "HSMT-HDTT-DIABAN")["khoa"]
    assert any(x["id"] == "999/2026/NĐ-CP" and len(x["luat_anh_huong"]) >= 7 for x in c.get("/api/status").json()["sap_co_hieu_luc"])
    assert len(app.svc.apply_due(day)[0]["luat_khoa"]) >= 7 and not app.svc.apply_due(day) and rule(c, "HSMT-HDTT-DIABAN")["khoa"]


def test_unverified_replacement_does_not_kill_a_law(login):
    c = login("approver")
    old = lambda: next(x for x in c.get("/api/status").json()["van_ban"] if x["id"] == "79/2025/TT-BTC")      # noqa: E731
    c.post("/api/laws", json=LAW | {"da_doi_chieu": False, "thay_the": ["79/2025/TT-BTC"]})
    assert old()["den"] is None
    c.post("/api/laws", json=LAW | {"thay_the": ["79/2025/TT-BTC"]})
    assert old()["trang_thai"] == "REPLACED" and old()["thay_boi"] == "999/2026/NĐ-CP"


@pytest.mark.parametrize("bad", [{"id": "abc"}, {"ten": " "}, {"nguon": "javascript:alert(1)"}, {"nguon": ""}, {"den": "2020-01-01"},
                                 {"sua": [{"id": "1/2020/NĐ-CP", "dieu": []}]}, {"thay_the": ["999/2026/NĐ-CP"]}, {"ma": "../../x"}, {"ma": "00000000"}])
def test_bad_law_is_refused(login, bad):
    assert login("approver").post("/api/laws", json=LAW | bad).status_code == 422


def test_rule_from_draft_to_running(login):
    s, a = login("staff"), login("approver")
    text = "Mục 1. Nhà thầu phải có văn phòng tại tỉnh Mẫu A.\nLĩnh vực: Xây lắp\n"
    rid = s.post("/api/reports", files={"files": ("a.txt", text.encode())}).json()["id"]
    t = s.post("/api/rules/try", json=RULE).json()
    assert t["loi"] == [] and t["so_trung"] == 1 and t["trung"][0]["id"] == rid and rule(a, "USER-001", "nhap") is None
    assert s.post("/api/rules/draft", json=RULE).json() == {"id": "USER-001", "loi": []}
    assert s.post("/api/rules/draft/USER-001/approve").status_code == 403 and rule(a, "USER-001") is None
    assert not s.post(f"/api/reports/{rid}/rerun").json()["phat_hien"]               # bản nháp không được chạy
    assert a.post("/api/rules/draft/USER-001/approve").json() == {"loi": []}
    r = rule(a, "USER-001")
    assert r["soan_boi"].startswith("Người staff") and r["duyet_boi"].startswith("Người approver") and a.get(f"/api/reports/{rid}").json()["can_chay_lai"]
    assert [x["checks"]["rule"] for x in s.post(f"/api/reports/{rid}/rerun").json()["phat_hien"]] == ["USER-001"]
    s.post("/api/rules/draft", json=r["bieu_mau"] | {"ten": "Tên mới"})
    assert rule(a, "USER-001")["ten"] == RULE["ten"] and rule(a, "USER-001", "nhap")["version"] == 2      # sửa thì bản cũ vẫn chạy
    a.post("/api/rules/draft/USER-001/approve")
    assert rule(a, "USER-001")["ten"] == "Tên mới" and rule(a, "USER-001", "nhap") is None
    a.post("/api/rules/USER-001/switch", json={"bat": False})
    assert not s.post(f"/api/reports/{rid}/rerun").json()["phat_hien"]
    a.post("/api/rules/USER-001/switch", json={"bat": True})
    assert len(s.post(f"/api/reports/{rid}/rerun").json()["phat_hien"]) == 1


def test_failing_rule_never_runs(login):
    a = login("approver")
    got = a.post("/api/rules/draft", json=RULE | {"khong_bat": ["Nhà thầu có trụ sở tại tỉnh Mẫu A."]}).json()
    assert any("báo nhầm" in x for x in got["loi"]) and a.post("/api/rules/draft/USER-001/approve").json()["loi"] and rule(a, "USER-001") is None
    assert a.delete("/api/rules/draft/USER-001").status_code == 200 and rule(a, "USER-001", "nhap") is None


def test_quote_is_checked_against_full_text(login):
    a = login("approver")
    ma = a.post("/api/laws/read", files={"file": ("nd.txt", TEXT.encode())}).json()["ma"]
    a.post("/api/laws", json=LAW | {"ma": ma})
    mine = RULE | {"van_ban_id": LAW["id"], "dieu": "1"}
    assert any("không có trong Điều 1" in x for x in a.post("/api/rules/try", json=mine).json()["loi"])
    assert a.post("/api/rules/try", json=mine | {"trich": "có trụ sở tại địa phương nơi thực hiện gói thầu"}).json()["loi"] == []
    assert any("không có Điều 9" in x for x in a.post("/api/rules/try", json=mine | {"dieu": "9"}).json()["loi"])
    a.post("/api/rules/draft", json=mine)
    assert a.post("/api/laws/remove", json={"id": LAW["id"]}).status_code == 409


def test_editing_a_built_in_rule_keeps_the_original(login):
    a, before = login("approver"), (ROOT / "rules/01-locality.yaml").read_bytes()
    f = rule(a, "HSMT-HDTT-DIABAN")["bieu_mau"]
    a.post("/api/rules/draft", json=f | {"goi_y": "Gợi ý mới"})
    assert a.post("/api/rules/draft/HSMT-HDTT-DIABAN/approve").json() == {"loi": []}
    r = rule(a, "HSMT-HDTT-DIABAN")
    assert r["goi_y"] == "Gợi ý mới" and r["version"] == 2 and (ROOT / "rules/01-locality.yaml").read_bytes() == before


@pytest.mark.parametrize("bad", [{"ten": ""}, {"van_ban_id": "1/2020/NĐ-CP"}, {"pham_vi": []}, {"bang_chung": []}, {"phai_bat": []}, {"tu": "hôm nay"}, {"id": "KHONG-CO"},
                                 {"bang_chung": [{"mo_ta": "a", "cum": ["re:(a+)+$"]}]}, {"bang_chung": [{"mo_ta": "a", "cum": ["re:(a"]}]}, {"bang_chung": [{"mo_ta": "a", "cum": ["."]}]}])
def test_bad_rule_is_refused(login, bad):
    assert login("approver").post("/api/rules/draft", json=RULE | bad).status_code == 422


def test_staff_cannot_add_regex(login):
    assert login("staff").post("/api/rules/draft", json=RULE | {"bang_chung": [{"mo_ta": "a", "cum": ["re:trụ sở"]}]}).status_code == 422
