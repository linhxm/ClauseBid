"""Tìm gói đang mời thầu, mô hình so nghĩa chạy tại máy, và che dữ liệu cá nhân trước khi gửi mô hình."""
import datetime as dt
import io
import json
from pathlib import Path

import openpyxl
import pytest

from clausebid.core import embed, privacy, vnpt
from clausebid.tender import find, market

ROOT = Path(__file__).resolve().parents[1]
DAY = dt.date(2026, 12, 24)
PROF = {"ten": "Công ty thử", "hop_dong": [
    {"ten": "Nâng cấp đường giao thông liên xã", "loai": "xay_lap", "dia_phuong": "Đắk Lắk", "gia_tri": 20_000_000_000, "hoan_thanh": True},
    {"ten": "Xây dựng trường tiểu học", "loai": "xay_lap", "dia_phuong": "Đắk Lắk", "gia_tri": 10_000_000_000, "hoan_thanh": True}]}


def n(i, name, place="", kind="xay_lap", price=None, close="", posted="2026-12-20", **k):
    return find.Notice(str(i), name, place=place, kind=kind, price=price, close=close, posted=posted, **k)


def ranked(*rows, prof=PROF):
    return {g["id"]: g for g in find.rank(list(rows), prof, [], DAY)["goi"]}


def test_seed_has_source_and_known_province():
    rows = find.seed()
    assert len(rows) >= 50 and len({x.id for x in rows}) == len(rows)
    for x in rows:
        assert x.source.startswith("https://baodauthau.vn/") and x.name and x.kind and x.posted
        assert not x.place or x.place in market.PLACES


def test_right_work_right_place_comes_first():
    out = find.rank([n(1, "Mua sắm máy tính", "Hà Nội", "hang_hoa"), n(2, "Xây lắp", "Đắk Lắk", project="Nâng cấp đường giao thông nội buôn"), n(3, "Thi công kè biển", "Cà Mau")], PROF, [], DAY)["goi"]
    assert [g["id"] for g in out] == ["2", "3", "1"]
    assert out[0]["muc"] == "NEN_XEM" and any("đường giao thông liên xã" in r["chu"] for r in out[0]["ly_do"])
    assert out[-1]["muc"] == "KHAC_LINH_VUC"


def test_closed_and_stale_notices_are_dropped():
    r = find.rank([n(1, "Thi công A", close="2026-12-23"), n(2, "Thi công B", close="2026-12-24"), n(3, "Thi công C", posted="2026-11-01"), n(4, "Thi công D", posted="")], PROF, [], DAY)
    assert {g["id"] for g in r["goi"]} == {"2", "4"} and r["da_qua"] == 2
    assert next(g for g in r["goi"] if g["id"] == "2")["gap"]


def test_too_big_is_never_recommended_and_unknowns_are_said():
    g = ranked(n(1, "Nâng cấp đường giao thông", "Đắk Lắk", price=900_000_000_000), n(2, "Nâng cấp đường giao thông", "Đắk Lắk"))
    assert g["1"]["muc"] == "IT_KHOP" and "2%" in g["1"]["ly_do"][-1]["chu"]
    assert g["2"]["chua_ro"] == ["giá gói", "ngày đóng thầu"]


def test_empty_profile_and_empty_list_do_not_crash():
    assert find.rank([], PROF, [], DAY)["goi"] == []
    r = find.rank([n(1, "Thi công")], {"ten": "A", "hop_dong": []}, [], DAY)
    assert r["thieu_ho_so"] and r["goi"][0]["muc"] == "IT_KHOP"


@pytest.mark.parametrize("name,want", [("Tư vấn giám sát thi công", "tu_van"), ("Thi công xây dựng công trình", "xay_lap"), ("Mua sắm xe ô tô", "hang_hoa"), ("Thu gom rác thải sinh hoạt", "phi_tu_van"), ("Gói số 5", "")])
def test_kind(name, want):
    assert find.kind_of(name) == want


def test_paste_reads_many_notices_and_ignores_the_rest():
    rows = find.paste("Thông tin cơ bản\nMã TBMT: IB2600123456\nTên gói thầu: Thi công cầu A\nBên mời thầu: UBND xã B, tỉnh Lào Cai\nGiá gói thầu: 5.250.000.000 VND\n"
                      "Thời điểm đóng thầu: 08/01/2027 09:00\n\n2. Tên gói thầu\tMua máy in\nChủ đầu tư: Sở C")
    assert [(x.id, x.name, x.place, x.price, x.close) for x in rows][0] == ("IB2600123456", "Thi công cầu A", "Lào Cai", 5_250_000_000, "2027-01-08")
    assert rows[1].name == "Mua máy in" and find.paste("không có gì ở đây") == []


def test_read_excel_needs_only_the_name(tmp_path):
    wb = openpyxl.Workbook()
    for r in (["Kết quả tra cứu"], ["Tên gói thầu", "Thời điểm đóng thầu", "Link"], ["Thi công A", dt.datetime(2027, 1, 5), "javascript:alert(1)"], [None, dt.datetime(2027, 1, 5), ""]):
        wb.active.append(r)
    wb.save(tmp_path / "a.xlsx")
    rows, bad = find.read(tmp_path / "a.xlsx")
    assert [(x.name, x.close, x.source) for x in rows] == [("Thi công A", "2027-01-05", "")] and len(bad) == 1
    (tmp_path / "b.csv").write_text("Cột lạ\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tên gói thầu"):
        find.read(tmp_path / "b.csv")


def test_backtest_uses_only_the_past(monkeypatch):
    seen = []
    real = find.score
    monkeypatch.setattr(find, "score", lambda t, p, c, past: seen.append(len(past)) or real(t, p, c, past))
    a = lambda i, d, f: market.Award(str(i), f"Gói {i}", "", "Hà Nội", "xay_lap", 10**9, d, 1, "", bids=[market.Bid([f], 10**9, True)])      # noqa: E731
    r = find.backtest([a(1, "2026-01-01", "X"), a(2, "2026-01-01", "X"), a(3, "2026-02-01", "X"), a(4, "2026-03-01", "Y")])
    assert r["so_lan"] == 1 and seen == [2]             # hai gói cùng ngày không được dùng để đoán nhau


def test_backtest_on_real_awards_beats_chance():
    r = find.backtest(list(market.seed()))
    assert r["so_lan"] >= 90 and r["cach"]["ket_hop"]["trong_k"] >= 3 * r["chon_bua"] and "so_nghia" not in r["cach"]


# ---------- mô hình tại máy ----------
def test_without_model_everything_falls_back(svc):
    assert embed.ready() == ""
    r = svc.find(PROF)
    assert r["nguon_ai"] == "" and r["goi"]


def test_vnpt_embedding_wins_over_local(monkeypatch):
    for k in ("TOKEN", "TOKEN_ID", "TOKEN_KEY"):
        monkeypatch.setenv(f"VNPT_EMBED_{k}", "x")
    calls = []
    monkeypatch.setattr(vnpt, "embed", lambda t: calls.append(len(t)) or [[3.0, 4.0]] * len(t))
    assert embed.ready() == "VNPT Embedding"
    assert embed.vectors(["một", "hai", "một"]) == [[.6, .8]] * 3 and embed.vectors(["một"]) and calls == [2]


@pytest.mark.real_model
def test_local_model_knows_meaning():
    if not embed.ready():
        pytest.skip("chưa tải mô hình")
    road, school, car = embed.vectors(["Nâng cấp đường giao thông nội buôn", "Xây dựng phòng học", "Mua xe ô tô bảy chỗ"])
    q = embed.vectors(["Bê tông hóa tuyến đường liên thôn"])[0]
    assert embed.near(q, road) > max(embed.near(q, school), embed.near(q, car))
    assert abs(embed.near(q, q) - 1) < 1e-6


# ---------- che dữ liệu cá nhân ----------
def test_mask_hides_people_not_bid_data():
    out = privacy.mask("Người liên hệ: Ông Nguyễn Văn An, CCCD số 001099012345, điện thoại 0912.345.678 hoặc +84 987 654 321, thư an.nguyen@congty.vn, số tài khoản 1903 4455 6677.")
    for x in ("Nguyễn", "0010990", "0912", "987 654", "an.nguyen", "1903"):
        assert x not in out
    keep = "Giá gói thầu 31.200.000.000 đồng, bảo đảm 468.000.000 đồng, đóng thầu 09:00 ngày 08/01/2027, mã IB2600123456, Nghị định 214/2025/NĐ-CP, 120 ngày, mã số thuế 0100109106. Bà con trong xã."
    assert privacy.mask(keep) == keep


def test_every_llm_message_is_masked_for_the_app_only(monkeypatch):
    from clausebid.core.llm import Gateway
    monkeypatch.setenv("VNPT_GATEWAY_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("VNPT_MODELS", "m")
    sent = []
    monkeypatch.setattr(Gateway, "_post", lambda self, messages, model, timeout: sent.append(messages[0]["content"]) or "{}")
    msg = [{"role": "user", "content": "Gọi 0912345678"}]
    vnpt.llm().chat(msg)
    Gateway.from_env().chat(msg)                    # harness Track 2 dùng thẳng lớp này, đề bài không được đổi chữ
    assert sent == ["Gọi [điện thoại]", "Gọi 0912345678"] and msg[0]["content"] == "Gọi 0912345678"


# ---------- qua giao diện lập trình ----------
def test_api_add_paste_follow_and_remove(c):
    csv = "Tên gói thầu,Chủ đầu tư,Địa điểm,Giá gói thầu,Thời điểm đóng thầu,Mã TBMT\nThi công đường liên xã,UBND xã Z,Đắk Lắk,30.000.000.000,31/12/2099,IB99\n"
    assert c.post("/api/find", files={"file": ("ds.csv", csv.encode(), "text/csv")}).json()["so_goi"] == 1
    assert c.post("/api/find/paste", json={"chu": "Tên gói thầu: Thi công kè sông Q\nChủ đầu tư: Ban R"}).json()["so_goi"] == 1
    d = c.get("/api/find").json()
    assert {"IB99"} <= {g["id"] for g in d["goi"]} and len(d["tep"]) == 2
    pdf = next((ROOT / "data/samples").glob("*.pdf"))
    r = c.post("/api/reports", files={"files": (pdf.name, pdf.read_bytes(), "application/pdf")}, data={"goi": "IB99"}).json()
    assert r["tbmt"]["dong_thau"] == "31/12/2099" and r["tbmt"]["gia"] == "30.000.000.000 đồng"
    assert c.post("/api/reports", files={"files": (pdf.name, pdf.read_bytes(), "application/pdf")}, data={"goi": "khong-co"}).status_code == 404
    assert all(c.delete(f"/api/find/{x}").status_code == 200 for x in d["tep"])
    assert "IB99" not in {g["id"] for g in c.get("/api/find").json()["goi"]}


def test_api_rejects_junk(c):
    assert c.post("/api/find", files={"file": ("a.pdf", b"x", "application/pdf")}).status_code == 415
    assert c.post("/api/find", files={"file": ("a.xlsx", b"khong phai excel", "")}).status_code == 422
    assert c.post("/api/find/paste", json={"chu": "một đoạn chữ không có gói nào"}).status_code == 422
    assert c.get("/api/find").json()["tep"] == []
    assert io.StringIO(c.get("/api/find/template.csv").text).readline().count(",") == 9


def test_sample_profile_matches_generator():
    p = json.loads((ROOT / "data/profiles/sample-company.json").read_text(encoding="utf-8"))
    assert all(h["dia_phuong"] in market.PLACES for h in p["hop_dong"])


def test_unknown_field_is_not_called_a_match():
    """Gói chưa rõ lĩnh vực đứng một mình trong nhóm của nó: không được so với chính nó rồi báo hợp."""
    g = ranked(n(1, "Nâng cấp đường giao thông liên xã Ea Kar", "Đắk Lắk"), n(2, "Phần còn lại của kế hoạch năm", kind="", price=200_000_000))["2"]
    assert g["muc"] not in ("NEN_XEM", "DANG_XEM") and "lĩnh vực" in g["chua_ro"]
    assert find.kind_of("Thẩm định giá hàng tồn kho") == "tu_van" and find.kind_of("Gói thầu Thuốc generic") == "hang_hoa"
    assert find.kind_of("Sửa chữa trường học thuộc dự án A") == "xay_lap"
