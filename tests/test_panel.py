"""Chấm thử theo bốn vòng, gợi ý đơn vị liên danh, và tự thử bộ kiểm trên chính thư của người dùng."""
import json
from pathlib import Path

import pytest

from clausebid.tender import ally, bid, ingest, market, mutate, panel

ROOT = Path(__file__).resolve().parents[1]
PROF = json.loads((ROOT / "data/profiles/sample-company.json").read_text(encoding="utf-8"))
FULL = PROF | {"hop_dong": [dict(h, hoan_thanh=True) for h in PROF["hop_dong"]], "thiet_bi": [dict(x, so_luong=9) for x in PROF["thiet_bi"]]}
B = lambda *n: [str(next((ROOT / "data/bids").glob(f"{x}.*"))) for x in n]        # noqa: E731


@pytest.fixture
def road(svc):
    return svc.review(ROOT / "data/samples/01-road-a.pdf", PROF)["id"]


def test_stops_at_the_first_failed_round_and_says_what_is_left(svc, road):
    svc.check_bid(road, B("guarantee-missing-words", "bid-form"), PROF["ten"])
    g = svc.panel(road, PROF["ten"])
    assert g["dung"] == "hop_le" and g["con"] == ["hop_le", "nang_luc"] and "Sửa xong thì còn vướng ở vòng năng lực" in g["tom_tat"]
    p = g["vong"][0]["diem"][0]
    assert p["muc"] == panel.STOP and p["cuu"] == "TRUOC" and p["evidence"] and p["sua"]


def test_law_decides_what_can_still_be_fixed_after_closing(svc, road):
    svc.check_bid(road, B("guarantee-low-value", "price-table-errors"), PROF["ten"])
    v = {x["id"]: x for x in svc.panel(road)["vong"]}
    by = {p["ten"]: p for p in v["nang_luc"]["diem"]}
    assert by["Hợp đồng tương tự"]["cuu"] == "THAY_HD" and by["Thiết bị chủ yếu"]["cuu"] == "THAY" and by["Thiết bị chủ yếu"]["muc"] == panel.FIX
    assert v["tai_chinh"]["ket"] == panel.FIX and {p["cuu"] for p in v["tai_chinh"]["diem"] if p["muc"] == panel.FIX} == {"SUA_GIA"}
    assert all(p["evidence"] for x in v.values() for p in x["diem"] if p["muc"] != panel.LOOK)


def test_clean_bid_never_claims_a_pass(svc):
    rid = svc.review(ROOT / "data/samples/01-road-a.pdf", FULL)["id"]
    svc.check_bid(rid, B("guarantee-valid", "bid-form", "price-table-correct"), PROF["ten"])
    g = svc.panel(rid)
    assert not g["dung"] and "trong phạm vi kiểm" in g["tom_tat"] and g["doi_tac"] is None and g["vong"][0]["ket"] == panel.LOOK


def test_nothing_submitted_is_not_a_pass(svc, road):
    g = {x["id"]: x["ket"] for x in svc.panel(road)["vong"]}
    assert g["hop_le"] == g["tai_chinh"] == "CHUA_CHAM" and g["nang_luc"] == panel.STOP


def test_every_law_reference_is_in_the_decree():
    text = " ".join((ROOT / "data/laws/214-2025-ND-CP.txt").read_text(encoding="utf-8").split())
    for x in ("bổ sung, thay thế hợp đồng tương tự khác", "thì chủ đầu tư cho phép nhà thầu bổ sung, thay thế", "không làm thay đổi nội dung cơ bản của hồ sơ dự thầu đã nộp",
              "Không có tên trong hai hoặc nhiều hồ sơ dự thầu", "thì không phải đánh giá tiếp đối với các tiêu chí còn lại", "hiệu chỉnh sai lệch, áp đơn giá theo thông báo của chủ đầu tư thì hồ sơ dự thầu của nhà thầu đó bị loại"):
        assert x in text, x


def test_partners_have_really_won_big_enough_packages(svc, road):
    a = svc.allies(road, PROF["ten"])
    assert a["muc"] == 55_000_000_000 and len(a["don_vi"]) == 5 and a["can_hoi"]
    for x in a["don_vi"]:
        assert all(g["linh_vuc"] == "xay_lap" and next(b for b in g["du"] if b["trung"])["gia"] >= a["muc"] and g["nguon"].startswith("https://") for g in x["goi"])
    me = a["don_vi"][0]["ten"]
    assert me not in [x["ten"] for x in svc.allies(road, me)["don_vi"]]


def test_partner_backtest_only_looks_back():
    rows = [a for a in market.seed()][:140]
    b = ally.backtest(rows)
    assert 0 < b["so_goi"] <= 40 and b["trung_tiep"] <= b["goi_y"]


def test_selftest_counts_and_leaves_the_letter_alone(svc, road):
    f = Path(B("guarantee-valid")[0])
    before = f.read_bytes()
    svc.check_bid(road, [str(f)], PROF["ten"])
    t = svc.selftest(road, PROF["ten"])
    assert t["cai"] >= 60 and t["bat"] == t["cai"] and not t["bao_nham"] and t["vo_hai"] >= 4 and f.read_bytes() == before
    assert svc.panel(road)["tu_thu"]["bat"] == t["bat"] and any(x["event"] == "tu_thu" for x in svc.history(road)["dong"])
    svc.check_bid(road, B("guarantee-low-value"), PROF["ten"])
    assert svc.panel(road)["tu_thu"] is None            # thư khác thì kết quả thử cũ không còn giá trị


def test_selftest_admits_what_the_checker_misses(svc, road, monkeypatch):
    """Tắt phép so tên: các lỗi sai tên phải bị ghi là không nhận ra, không được tính là bắt được."""
    p, doc = svc.desk(road).p, ingest.load(B("guarantee-valid")[0])
    monkeypatch.setattr(bid, "_named", lambda *a, **k: None)
    t = mutate.run(p, doc, svc.gate(), [], PROF["ten"])
    assert t["bat"] < t["cai"] and any("Sai tên" in x for x in t["sot"])


def test_malformed_amount_is_reported_instead_of_crashing(svc, road, tmp_path):
    text = ingest.load(B("guarantee-valid")[0]).pages[0].text.replace("2.500.000.000", "2.500.000.00")
    (f := tmp_path / "thu.txt").write_text(text, encoding="utf-8")
    got = {i.id: i for i in bid.check_guarantee(svc.desk(road).p, ingest.load(f), svc.gate())}
    assert got["BL-SOCHU"].status == "LOI" and "sai dạng" in got["BL-SOCHU"].detail


def test_agent_uses_the_new_steps(svc, road):
    svc.check_bid(road, B("guarantee-missing-words"), PROF["ten"])
    o = svc.agent(road, PROF)
    got = {b["cong_cu"]: b for b in o["buoc"]}
    assert {"doi_tac", "tu_thu", "cham_thu"} <= set(got) and all(b["dat"] for b in o["buoc"]) and "dừng ở vòng tính hợp lệ" in got["cham_thu"]["ket_qua"]
    assert svc.history(road)["nguyen_ven"]             # trợ lý và công cụ cùng ghi nhật ký mà chuỗi hash không đứt
    assert any(v["tab"] == "panel" and "đơn vị để hỏi" in v["vi_sao"] for v in o["viec"])


def test_api(c):
    rid = c.post("/api/samples").json()
    rid = next(x["id"] for x in c.get("/api/reports").json() if "đường" in x["goi"]["ten_goi"])
    assert c.get(f"/api/reports/{rid}/panel").json()["vong"][0]["ten"] == "Tính hợp lệ"
    assert c.post(f"/api/reports/{rid}/selftest").status_code == 422
    c.post(f"/api/reports/{rid}/bid-sample", json=["guarantee-valid"])
    assert c.post(f"/api/reports/{rid}/selftest").json()["cai"] >= 60 and c.get("/api/ally/accuracy").json()["goi_y"]
