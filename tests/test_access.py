"""Đăng nhập, vai trò, phiên và nhật ký ai làm gì."""
import json
from pathlib import Path

import pytest
from conftest import PW
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/samples/01-road-a.pdf"


def test_every_write_route_declares_a_permission(app):
    """Thêm một lệnh ghi mà quên khai quyền thì test này phải đỏ."""
    free = {"/api/login", "/api/setup", "/api/logout", "/api/password"}
    for r in app.app.routes:
        if getattr(r, "methods", None) and r.methods - {"GET", "HEAD"} and r.path not in free:
            assert any(hasattr(d.dependency, "perm") for d in r.dependencies), r.path


def test_nothing_readable_before_login(app):
    c = TestClient(app.app)
    assert c.get("/").status_code == 200 and c.get("/static/app.css").status_code == 200
    assert c.get("/api/session").json() == {"dang_nhap": True, "nguoi": None, "chua_co_ai": True}
    for u in ("status", "reports", "profile", "users", "people", "reports/000000000000/page.png", "laws/article?id=a&dieu=1"):
        assert c.get("/api/" + u).status_code == 401, u
    assert c.post("/api/samples").status_code == 401 and c.get("/docs").status_code == 404


def test_first_admin_only_once_and_only_here(app):
    d = {"username": "Chu", "ten": "Chủ  hệ thống", "password": PW}
    far = TestClient(app.app, client=("10.0.0.9", 5000))
    assert far.post("/api/setup", json=d).status_code == 403
    c = TestClient(app.app)
    assert c.post("/api/setup", json=d | {"password": "ngan"}).status_code == 422
    assert c.post("/api/setup", json=d).json()["nguoi"]["vai_tro"] == "admin" and c.get("/api/status").status_code == 200
    assert TestClient(app.app).post("/api/setup", json=d | {"username": "khac"}).status_code == 422
    raw = (app.svc.var / "users.json").read_text(encoding="utf-8") + (app.svc.var / "sessions.json").read_text(encoding="utf-8")
    assert PW not in raw and c.cookies["clausebid_session"] not in raw


def test_cookie_and_cross_site(app, login):
    c = TestClient(app.app)
    login("admin")
    h = c.post("/api/login", json={"username": "u-admin", "password": PW}).headers["set-cookie"].lower()
    assert "httponly" in h and "samesite=strict" in h
    assert c.post("/api/samples", headers={"origin": "http://xau.example"}).status_code == 403
    assert c.post("/api/logout", headers={"origin": "http://testserver"}).status_code == 200 and c.get("/api/status").status_code == 401


@pytest.mark.parametrize("role,can", [
    ("viewer", {"upload": 0, "decide": 0, "delete": 0, "profile": 0, "draft": 0, "law": 0, "users": 0}),
    ("staff", {"upload": 1, "decide": 0, "delete": 0, "profile": 1, "draft": 1, "law": 0, "users": 0}),
    ("approver", {"upload": 1, "decide": 1, "delete": 1, "profile": 1, "draft": 1, "law": 1, "users": 0}),
    ("admin", {"upload": 1, "decide": 1, "delete": 1, "profile": 1, "draft": 1, "law": 1, "users": 1})])
def test_roles(login, role, can):
    boss, me = login("admin"), login(role)
    r = boss.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()
    u, claim = f"/api/reports/{r['id']}", r["phat_hien"][0]["claim_id"]
    assert me.get(u).status_code == 200
    got = {"upload": me.post("/api/reports", files={"files": ("b.pdf", PDF.read_bytes())}), "decide": me.post(u + "/decide", json={"claim_id": claim, "value": "bác bỏ"}),
           "profile": me.put("/api/profile", json=boss.get("/api/profile").json()), "draft": me.post("/api/rules/draft", json={}),
           "law": me.post("/api/laws/change", json={"van_ban": "214/2025/NĐ-CP", "dieu": ["26"]}), "users": me.get("/api/users"), "delete": me.delete(u)}
    assert {k: int(v.status_code != 403) for k, v in got.items()} == can


def test_user_management(app, login):
    a = login("admin")
    new = {"username": "lan", "ten": "Lan", "vai_tro": "staff", "password": PW}
    assert a.post("/api/users", json=new).status_code == 200 and a.post("/api/users", json=new).status_code == 422
    assert a.post("/api/users", json=new | {"username": "có dấu"}).status_code == 422 and a.post("/api/users", json=new | {"username": "x1x", "vai_tro": "vua"}).status_code == 422
    b = TestClient(app.app)
    assert b.post("/api/login", json={"username": "lan", "password": PW}).json()["nguoi"]["phai_doi"]
    assert b.get("/api/status").status_code == 403                                   # mật khẩu tạm: phải đổi trước
    assert b.post("/api/password", json={"cu": "sai", "moi": "Mat-khau-moi-9"}).status_code == 422
    assert b.post("/api/password", json={"cu": PW, "moi": "Mat-khau-moi-9"}).status_code == 200 and b.get("/api/status").status_code == 200
    assert a.put("/api/users/lan", json={"khoa": True}).status_code == 200
    assert b.get("/api/status").status_code == 401                                   # khóa là mất phiên ngay
    assert b.post("/api/login", json={"username": "lan", "password": "Mat-khau-moi-9"}).status_code == 401
    assert a.put("/api/users/u-admin", json={"vai_tro": "viewer"}).status_code == 422       # không tự làm mất quản trị cuối cùng
    assert a.put("/api/users/khongco", json={"khoa": True}).status_code == 404
    log = a.get("/api/users").json()["nhat_ky"]
    assert log["nguyen_ven"] and {"them_nguoi", "sua_nguoi", "dang_nhap_hong", "doi_mat_khau"} <= {x["event"] for x in log["dong"]}
    assert PW not in json.dumps(log)


def test_guessing_is_slowed(app, login):
    login("staff")
    c = TestClient(app.app)
    codes = [c.post("/api/login", json={"username": "u-staff", "password": f"sai{i}"}).json()["detail"] for i in range(6)]
    assert "Sai quá nhiều" in codes[5] and c.post("/api/login", json={"username": "u-staff", "password": PW}).status_code == 401
    assert c.post("/api/login", json={"username": "ma", "password": "x"}).json()["detail"] == codes[0]     # không lộ tên nào có thật


def test_who_did_it_is_recorded(login):
    s, a = login("staff"), login("approver")
    r = s.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()
    u = f"/api/reports/{r['id']}"
    assert r["phu_trach"] == "u-staff"
    got = a.post(u + "/decide", json={"claim_id": r["phat_hien"][0]["claim_id"], "value": "chấp nhận"}).json()["phat_hien"][0]
    assert got["duyet_boi"] == "Người approver (u-approver)"
    assert a.put(u + "/assign", json={"username": "u-approver"}).json()["phu_trach"] == "u-approver"
    login("viewer")
    assert a.put(u + "/assign", json={"username": "u-viewer"}).status_code == 422
    again = s.post(u + "/rerun").json()
    assert again["phu_trach"] == "u-approver" and again["phat_hien"][0]["duyet_boi"].startswith("Người approver")
    h = a.get(u + "/history").json()
    assert h["nguyen_ven"] and {x["nguoi"] for x in h["dong"]} == {"Người staff (u-staff)", "Người approver (u-approver)"}


def test_parallel_work_loses_nothing(login):
    """Hai người duyệt trong lúc người thứ ba soát lại: không mất lựa chọn, không đứt chuỗi hash."""
    from concurrent.futures import ThreadPoolExecutor
    a = login("approver")
    r = a.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()
    u, ids = f"/api/reports/{r['id']}", [x["claim_id"] for x in r["phat_hien"]]
    jobs = [lambda i=i: a.post(u + "/decide", json={"claim_id": i, "value": "chấp nhận"}) for i in ids] + [lambda: a.post(u + "/rerun")] * 3
    with ThreadPoolExecutor(8) as ex:
        assert all(x.status_code == 200 for x in ex.map(lambda f: f(), jobs))
    assert all(x["duyet"] == "chấp nhận" for x in a.get(u).json()["phat_hien"]) and a.get(u + "/history").json()["nguyen_ven"]


def test_login_is_off_by_default(app, monkeypatch):
    """Không đăng nhập: vào thẳng, làm được mọi việc của gói thầu, nhưng chỉ trên máy này."""
    import importlib
    monkeypatch.delenv("CLAUSEBID_LOGIN")
    srv = importlib.reload(app)
    c = TestClient(srv.app)
    s = c.get("/api/session").json()
    assert s["nguoi"]["phai_doi"] is False      # thiếu trường này giao diện từng mất thanh bên
    assert not s["dang_nhap"] and "package.decide" in s["nguoi"]["quyen"] and "user.manage" not in s["nguoi"]["quyen"]
    r = c.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()
    u = f"/api/reports/{r['id']}"
    assert r["phu_trach"] == "" and c.get("/api/people").json() == []
    assert c.post(u + "/decide", json={"claim_id": r["phat_hien"][0]["claim_id"], "value": "chấp nhận"}).status_code == 200
    assert c.post(u + "/rerun").json()["phat_hien"][0]["duyet"] == "chấp nhận" and c.get(u + "/history").json()["nguyen_ven"]
    assert c.post("/api/laws/change", json={"van_ban": "214/2025/NĐ-CP", "dieu": ["26"]}).status_code == 200
    assert c.post("/api/setup", json={"username": "abc", "ten": "A", "password": PW}).status_code == 404 and c.get("/api/users").status_code == 403
    assert TestClient(srv.app, client=("10.0.0.9", 5000)).get("/api/reports").status_code == 403
    assert c.get("/api/reports", headers={"host": "xau.example"}).status_code == 403
    assert c.post(u + "/rerun", headers={"origin": "http://xau.example"}).status_code == 403
    assert c.delete(u).status_code == 200
