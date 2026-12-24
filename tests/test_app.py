from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_whole_flow(c):
    """Từ chọn gói tới văn bản làm rõ, kiểm bảo lãnh và quy định đổi, đi qua HTTP như người dùng."""
    assert c.get("/").status_code == 200 and "ngoại tuyến" in c.get("/api/status").json()["che_do"]
    rows = c.post("/api/samples").json()
    assert len(rows) == 5 and rows[0]["nang_luc"]["quyet_dinh"] == "NEN_DU" and rows[-1]["nang_luc"]["quyet_dinh"] == "KHONG_NEN"
    assert len(c.post("/api/samples").json()) == 5
    rid = next(r["id"] for r in rows if "xã Mẫu A" in r["goi"]["ten_goi"])
    r = c.get(f"/api/reports/{rid}").json()
    assert c.get(f"/api/reports/{rid}/clarification.docx").status_code == 409
    c.post(f"/api/reports/{rid}/decide", json={"claim_id": r["phat_hien"][0]["claim_id"], "value": "chấp nhận"})
    assert c.get(f"/api/reports/{rid}/clarification.docx").content[:2] == b"PK"
    e = r["phat_hien"][0]["evidence"][0]
    q = {"path": e["path"], "page": e["page"], "start": e["char"][0], "end": e["char"][1]}
    p = c.get(f"/api/reports/{rid}/page", params=q).json()
    assert p["doan"] == e["value"] and 0.3 < p["ty_le"] < 0.7          # đoạn này nằm giữa trang 1
    assert c.get(f"/api/reports/{rid}/page.png", params=q).content[:4] == b"\x89PNG"
    h = c.post(f"/api/reports/{rid}/bid-sample", json=["guarantee-amount-mismatch"]).json()["hsdt"]
    assert h["ket_luan"] == "CHUA_NEN_NOP"
    ev = c.post("/api/laws/change", json={"van_ban": "214/2025/NĐ-CP", "dieu": ["26"]}).json()
    assert len(ev["luat_khoa"]) >= 7 and rid in ev["bien_ban"]


def test_upload_and_bad_input(c, tmp_path):
    f = ROOT / "data/samples/02-school-b.pdf"
    r = c.post("/api/reports", files={"files": ("../../x y.pdf", f.read_bytes())})
    assert r.status_code == 200 and Path(r.json()["path"]).resolve().is_relative_to(tmp_path.resolve())
    rid = r.json()["id"]
    assert c.post("/api/reports", files={"files": ("a.exe", b"MZ")}).status_code == 415
    assert c.post("/api/reports", files={"files": ("a.pdf", b"khong phai pdf")}).status_code == 422
    assert c.get(f"/api/reports/{rid}/page", params={"path": str(ROOT / "requirements.txt"), "page": 1, "start": 0, "end": 5}).status_code == 404
    assert c.get("/api/reports/khongco").status_code == 404
    assert c.post(f"/api/reports/{rid}/bid-sample", json=["../samples/01"]).status_code == 404
    assert c.put("/api/profile", json={"ten": 1}).status_code == 422


def test_notice_over_http(c):
    f = ROOT / "data/samples/02-school-b.pdf"
    rid = c.post("/api/reports", files={"files": ("a.pdf", f.read_bytes())}).json()["id"]
    u = f"/api/reports/{rid}/notice"
    r = c.put(u, json={"phat_hanh": "2026-12-20", "dong_thau": "2026-12-23"}).json()
    hit = next(x for x in r["phat_hien"] if x["checks"]["rule"] == "D3-THOIGIAN")
    e = hit["evidence"][0]
    q = {"path": e["path"], "page": e["page"], "start": e["char"][0], "end": e["char"][1]}
    assert "20/12/2026" in e["value"] and c.get(f"/api/reports/{rid}/page", params=q).json()["doan"] == e["value"]
    assert c.put(u, json={"phat_hanh": "2026-12-20", "dong_thau": "2026-12-19"}).status_code == 422
    assert c.put(u, json={"loai": "abc"}).status_code == 422


def test_static_history_and_delete(c, tmp_path):
    for f in ("app.css", "js/app.js", "js/api.js"):
        assert c.get(f"/static/{f}").status_code == 200
    f = ROOT / "data/samples/01-road-a.pdf"
    r = c.post("/api/reports", files={"files": ("a.pdf", f.read_bytes())}).json()
    rid = r["id"]
    for v in ("chấp nhận", "bác bỏ"):
        c.post(f"/api/reports/{rid}/decide", json={"claim_id": r["phat_hien"][0]["claim_id"], "value": v})
    c.post(f"/api/reports/{rid}/rerun")                     # chạy lại không được làm đứt chuỗi hash
    h = c.get(f"/api/reports/{rid}/history").json()
    assert h["nguyen_ven"] and sum(x["event"] == "doc" for x in h["dong"]) == 2 and sum(x["event"] == "duyet" for x in h["dong"]) == 2
    p = tmp_path / "trace" / f"{rid}.duyet.jsonl"
    p.write_text(p.read_text(encoding="utf-8").replace("bác bỏ", "chấp nhận"), encoding="utf-8")
    lines = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join([lines[0], lines[1].replace("chấp nhận", "bác bỏ"), *lines[2:]]) + "\n", encoding="utf-8")
    assert not c.get(f"/api/reports/{rid}/history").json()["nguyen_ven"]
    assert Path(r["path"]).is_file() and c.delete(f"/api/reports/{rid}").status_code == 200
    assert not Path(r["path"]).exists() and c.get(f"/api/reports/{rid}").status_code == 404
    rid = c.post("/api/samples").json()[0]["id"]
    c.delete(f"/api/reports/{rid}")
    assert len(list((ROOT / "data/samples").glob("*.pdf"))) == 5        # xóa gói mẫu không xóa tệp gốc của dự án


def test_every_bid_sample_has_a_file(c):
    assert {x["id"] for x in c.get("/api/bid-samples").json()} == {p.stem for p in (ROOT / "data/bids").glob("*.*")}


def test_letter_lists_both_places_and_rerun_keeps_bid(c):
    rid = next(r["id"] for r in c.post("/api/samples").json() if "xã Mẫu A" in r["goi"]["ten_goi"])
    r = c.get(f"/api/reports/{rid}").json()
    hit = next(x for x in r["phat_hien"] if x["checks"]["rule"] == "D4-MAUTHUAN")
    c.post(f"/api/reports/{rid}/decide", json={"claim_id": hit["claim_id"], "value": "chấp nhận"})
    text = c.get(f"/api/reports/{rid}/clarification").json()["noi_dung"]
    assert "Chương II" in text and "Chương III" in text and text.count("Nội dung tại") == 2 and "Căn cứ" not in text
    c.post(f"/api/reports/{rid}/bid-sample", json=["guarantee-amount-mismatch"])
    assert c.post(f"/api/reports/{rid}/rerun").json()["hsdt"]["dem"]["LOI"] == 1
    assert next(x for x in c.get("/api/status").json()["van_ban"] if x["id"] == "22/2023/QH15")["trang_thai"] == "AMENDED"


def test_locked_rules_are_reported_not_hidden(c):
    rid = next(r["id"] for r in c.post("/api/samples").json() if "Mẫu D" in r["goi"]["ten_goi"])
    c.post("/api/laws/change", json={"van_ban": "214/2025/NĐ-CP", "dieu": ["26"]})
    r = c.post(f"/api/reports/{rid}/rerun").json()
    assert not r["phat_hien"] and any("đang khóa" in x for x in r["canh_bao"])
