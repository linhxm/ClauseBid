"""Word, Excel, CSV, ảnh, chữ viết tay và gói gồm nhiều tệp."""
import datetime as dt
import io
from pathlib import Path

import pymupdf
import pytest

from clausebid.tender import ingest

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/samples/01-road-a.pdf"
BAD = "Nhà thầu có tối thiểu 02 hợp đồng xây lắp tương tự đã thực hiện tại tỉnh Mẫu A trong 3 năm gần đây."


def picture(path, text="scan"):
    d = pymupdf.open()
    pg = d.new_page()
    pg.insert_text((60, 90), text, fontsize=20)
    pg.get_pixmap(dpi=60).save(path)
    return path


def book(path):
    import openpyxl
    w = openpyxl.Workbook()
    s = w.active
    s.title = "Khối lượng"
    s.append(["STT", "Hạng mục", "Ngày", "Đơn giá", "Tỷ lệ", "Năm"])
    s.append([1, "Đào đất\nnền đường", dt.datetime(2026, 12, 5), 1500000, 0.05, 2026])
    s["D2"].number_format, s["E2"].number_format = "#,##0", "0%"
    s.append([None])
    s.append([2, BAD, None, "=D2*2"])
    w.create_sheet("Ẩn").append(["ghi chú"])
    w["Ẩn"].sheet_state = "hidden"
    w.save(path)
    return path


def test_excel(tmp_path):
    d = ingest.load(book(tmp_path / "a.xlsx"))
    assert d.pages[0].text.splitlines()[:3] == ["Trang tính: Khối lượng", "STT | Hạng mục | Ngày | Đơn giá | Tỷ lệ | Năm",
                                                "1 | Đào đất nền đường | 05/12/2026 | 1.500.000 | 5% | 2026"]
    assert "(đang ẩn)" in d.pages[1].text and "1 ô công thức" in d.note
    e = d.span(1, 0, 10)
    assert ingest.read_span(e.path, 1, e.char) == "Trang tính"


@pytest.mark.parametrize("raw", ["STT;Tên\n1;Máy đào\n".encode("utf-8-sig"), "STT\tTên\n1\tMáy đào\n".encode("utf-16")])
def test_csv(tmp_path, raw):
    (tmp_path / "a.csv").write_bytes(raw)
    assert ingest.load(tmp_path / "a.csv").pages[0].text == "STT | Tên\n1 | Máy đào"


def test_word_reports_pictures_and_merged_cells(tmp_path):
    import docx
    d = docx.Document()
    d.add_paragraph("Mục 1. Yêu cầu")
    t = d.add_table(1, 3)
    t.cell(0, 0).merge(t.cell(0, 1)).text = "gộp"
    t.cell(0, 2).text = "riêng"
    d.add_picture(str(picture(tmp_path / "p.png")))
    d.save(tmp_path / "a.docx")
    got = ingest.load(tmp_path / "a.docx")
    assert "gộp | riêng" in got.pages[0].text and "1 ảnh" in got.note


@pytest.mark.parametrize("name,raw", [("a.xlsx", b"hong"), ("a.docx", b"hong"), ("a.pdf", b"hong"), ("a.png", b"hong"), ("a.webp", b"hong"), ("a.csv", b"")])
def test_broken_files_do_not_crash(login, name, raw):
    assert login("staff").post("/api/reports", files={"files": (name, raw)}).status_code in (200, 422)


@pytest.mark.parametrize("name", ["a.doc", "a.xls", "a.heic", "a.zip"])
def test_old_formats_say_what_to_do(login, name):
    r = login("staff").post("/api/reports", files={"files": (name, b"x")})
    assert r.status_code == 415 and ("lưu thành" in r.json()["detail"] or "Lưu ảnh" in r.json()["detail"] or "Giải nén" in r.json()["detail"])


def test_package_of_many_files(login, tmp_path):
    c = login("approver")
    files = [("files", ("khoi-luong.xlsx", book(tmp_path / "a.xlsx").read_bytes())), ("files", ("hsmt.pdf", PDF.read_bytes()))]
    r = c.post("/api/reports", files=files).json()
    u = f"/api/reports/{r['id']}"
    assert r["tep"] == "hsmt.pdf" and [x["tep"] for x in r["tep_kem"]] == ["khoi-luong.xlsx"]
    hit = next(x for x in r["phat_hien"] if x["evidence"][0]["path"].endswith("khoi-luong.xlsx"))
    e = hit["evidence"][0]
    assert "tệp khoi-luong.xlsx" in e["label"] and "@" in hit["claim_id"] and any("ô công thức" in x for x in r["canh_bao"])
    q = {"path": e["path"], "page": e["page"], "start": e["char"][0], "end": e["char"][1]}
    assert c.get(u + "/page", params=q).json()["doan"] == e["value"]
    c.post(u + "/decide", json={"claim_id": hit["claim_id"], "value": "chấp nhận"})
    r = c.post(u + "/files", files=[("files", ("phu-luc.txt", BAD.encode()))]).json()
    assert len(r["tep_kem"]) == 2 and next(x for x in r["phat_hien"] if x["claim_id"] == hit["claim_id"])["duyet"] == "chấp nhận"
    assert c.post(u + "/files", files=[("files", ("hong.pdf", b"x"))]).status_code == 422 and len(c.get(u).json()["tep_kem"]) == 2
    r = c.post(u + "/files/remove", json={"path": e["path"]}).json()
    assert len(r["tep_kem"]) == 1 and not Path(e["path"]).exists() and c.post(u + "/files/remove", json={"path": r["path"]}).status_code == 404
    c.delete(u)
    assert not Path(r["path"]).exists() and not Path(r["tep_kem"][0]["path"]).exists()


@pytest.mark.parametrize("ext", ["png", "jpg"])
def test_picture_needs_a_reader_then_never_confirms(login, tmp_path, ext):
    c = login("staff")
    r = c.post("/api/reports", files={"files": (f"anh.{ext}", picture(tmp_path / f"a.{ext}").read_bytes())}).json()
    u = f"/api/reports/{r['id']}"
    assert r["chua_doc"] == 1 and any("CHƯA được kiểm" in x for x in r["canh_bao"]) and not r["phat_hien"]
    img = c.get(u + "/images").json()
    assert len(img) == 1 and img[0]["chua_doc"]
    assert c.get(u + "/page.png", params={"path": img[0]["path"], "page": 1, "start": 0, "end": 0}).content[:4] == b"\x89PNG"
    text = "Tên gói thầu: Đường Mẫu\nNgày phát hành HSMT: 01/12/2026\nĐóng thầu: 03/12/2026\nMục 3. " + BAD
    r = c.put(u + "/images", json={"path": img[0]["path"], "page": 1, "text": text}).json()
    by = {x["checks"]["rule"]: x for x in r["phat_hien"]}
    assert r["chua_doc"] == 0 and r["goi"]["ten_goi"] == "Đường Mẫu"
    assert by["D3-THOIGIAN"]["verdict"] == "REVIEW" and by["D3-THOIGIAN"]["checks"]["tu_anh"] == ["Người staff"]     # chữ chép tay không bao giờ là "đã xác định"
    assert "HSMT-HDTT-DIABAN" in by and any("đối chiếu bản gốc" in x for x in r["canh_bao"])
    r = c.put(u + "/images", json={"path": img[0]["path"], "page": 1, "text": " "}).json()
    assert r["chua_doc"] == 1 and not r["phat_hien"]


def test_typed_text_cannot_replace_real_text(login):
    c = login("staff")
    r = c.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()
    assert c.get(f"/api/reports/{r['id']}/images").json() == []
    assert c.put(f"/api/reports/{r['id']}/images", json={"path": r["path"], "page": 1, "text": "giả"}).status_code == 422
    assert c.put(f"/api/reports/{r['id']}/images", json={"path": str(ROOT / "README.md"), "page": 1, "text": "giả"}).status_code == 404


def test_handwritten_guarantee_says_who_read_it(login, tmp_path):
    c = login("staff")
    rid = c.post("/api/reports", files={"files": ("a.pdf", PDF.read_bytes())}).json()["id"]
    r = c.post(f"/api/reports/{rid}/bid", files=[("files", ("thu.png", picture(tmp_path / "t.png").read_bytes()))]).json()
    assert r["hsdt"]["tai_lieu"][0]["muc"][0]["id"] == "DOC"
    good = ingest.load(ROOT / "data/bids/guarantee-valid.pdf").pages[0].text
    r = c.put(f"/api/reports/{rid}/images", json={"path": r["hsdt"]["tai_lieu"][0]["path"], "page": 1, "text": good}).json()
    items = r["hsdt"]["tai_lieu"][0]["muc"]
    assert items[0]["id"] == "NHAP" and "Người staff" in items[0]["detail"] and items[0]["status"] == "CAN_XEM" and len(items) > 4


def test_smartreader_result_is_used_and_labelled(login, tmp_path, monkeypatch):
    c = login("staff")
    f = picture(tmp_path / "s.png", "khac")
    r = c.post("/api/reports", files={"files": ("s.png", f.read_bytes())}).json()
    assert r["chua_doc"] == 1

    for k in ("TOKEN", "TOKEN_ID", "TOKEN_KEY"):
        monkeypatch.setenv(f"VNPT_{k}", "x")
    monkeypatch.setattr(ingest.vnpt, "read_image", lambda data, name="": "Tên gói thầu: Đọc máy")
    r = c.post(f"/api/reports/{r['id']}/rerun").json()                  # nối SmartReader rồi thì soát lại phải đọc được
    assert r["goi"]["ten_goi"] == "Đọc máy" and any("SmartReader" in x for x in r["canh_bao"])
