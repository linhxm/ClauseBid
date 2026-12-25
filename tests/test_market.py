"""Kết quả đấu thầu, dự báo đối thủ, kế hoạch nhiều gói và so bản sửa đổi."""
import datetime as dt
import json
from pathlib import Path

import openpyxl
import pytest

from clausebid.tender import boq, compare, draft, extract, ingest, market, plan

ROOT = Path(__file__).resolve().parents[1]


def award(i, firm="Công ty CP A", buyer="Ban B", price=30_000_000_000, cut=1.0, n=2, day="2026-01-01", place="Hà Nội", kind="xay_lap"):
    return market.Award(f"G{i}", f"Gói {i}", buyer, place, kind, price, day, n, "", bids=[market.Bid([firm], round(price * (1 - cut / 100)), True)])


def test_seed_is_sane_and_sourced():
    rows = market.seed()
    assert len(rows) >= 250
    for a in rows:
        assert a.source.startswith("https://baodauthau.vn/") and a.winner and a.day and 0 <= a.cut <= 60
        assert all(3 < len(f) < 160 and "trúng thầu" not in f for b in a.bids for f in b.firms)


@pytest.mark.parametrize("a,b", [("Công ty CP Xây dựng ABC", "Công ty cổ phần xây dựng ABC"), ("CTCP Thành An 96", "Công ty CP Thành An 96"), ("Công ty TNHH MTV Minh Đức", "Công ty TNHH một thành viên Minh Đức")])
def test_same_company_different_spelling(a, b):
    assert market.key(a) == market.key(b)


def test_tone_marks_keep_companies_apart():
    assert market.key("Công ty TNHH Thành Đạt") != market.key("Công ty TNHH Thanh Đạt")


@pytest.mark.parametrize("v,want", [("31,2 tỷ", 31_200_000_000), ("31.200.000.000", 31_200_000_000), ("31,200,000,000 đồng", 31_200_000_000), (5e9, 5_000_000_000), ("850 triệu", 850_000_000), ("", None), ("abc", None), ("1.234.567,50", 1_234_567)])
def test_money(v, want):
    assert market.money(v) == want


def test_read_excel_with_title_rows(tmp_path):
    wb = openpyxl.Workbook()
    for r in (["Kết quả năm 2026"], [], ["Mã TBMT", "Tên gói thầu", "Bên mời thầu", "Giá gói thầu", "Nhà thầu", "Giá dự thầu", "Kết quả", "Ngày mở thầu"],
              ["IB1", "Cầu X", "Ban B", 10_000_000_000, "Liên danh Công ty A; Công ty C", 9_500_000_000, "Trúng thầu", dt.date(2026, 3, 1)],
              ["IB1", "Cầu X", "Ban B", 10_000_000_000, "Công ty D", 9_800_000_000, "Không trúng", dt.date(2026, 3, 1)], ["IB2", "Lỗi", "Ban B", 1, "", 2, "", ""]):
        wb.active.append(r)
    wb.save(tmp_path / "a.xlsx")
    rows, bad = market.read(tmp_path / "a.xlsx")
    assert len(rows) == 1 and rows[0].n == 2 and rows[0].cut == 5.0 and rows[0].winner.firms == ["Công ty A", "Công ty C"] and rows[0].day == "2026-03-01"
    assert len(bad) == 1


def test_missing_column_is_named(tmp_path):
    (tmp_path / "a.csv").write_text("Tên gói thầu,Nhà thầu\nX,Y\n", encoding="utf-8")
    with pytest.raises(ValueError, match="giá gói thầu"):
        market.read(tmp_path / "a.csv")


def test_rivals_prefer_same_buyer_and_skip_self():
    rows = [award(1, "Công ty X", "Ban B"), award(2, "Công ty Y", "Ban khác", place="Huế"), award(3, "Công ty CP Nhà Mình", "Ban B")]
    got = market.rivals(rows, "xay_lap", 30_000_000_000, "ban b", "Hà Nội", market.key("Công ty cổ phần Nhà Mình"))
    assert [x["ten"] for x in got] == ["Công ty X", "Công ty Y"] and got[0]["ben_mua"] == 1


def test_too_few_packages_gives_no_price():
    f = market.forecast([award(i) for i in range(5)], {"loai": "xay_lap", "gia": 30_000_000_000, "chu_dau_tu": "", "ten_goi": ""})
    assert f["chung"] is None and f["bac"] == [] and f["thieu"] == ["chủ đầu tư"]


def test_quote_floor_and_steps_add_up():
    rows = [award(i, cut=c) for i, c in enumerate([0.2, 0.4, 0.8, 1.5, 2.5, 4, 6, 8] * 3)] + [award(99, cut=9, n=1)]
    q = market.quote(rows, {"loai": "xay_lap", "gia": 30_000_000_000}, 27_900_000_000, 5)
    s = q["san"]
    assert s["gia"] == 29_368_421_053 and s["muc"] == "DAT" and s["lai"] / s["gia"] >= .05 > (s["gia"] - 1 - 27_900_000_000) / (s["gia"] - 1)
    assert s["giam"] == 2.11 and s["canh_tranh"] == 12 and q["so_canh_tranh"] == 24          # gói chỉ có một nhà thầu không tính
    b = {x["giam"]: x for x in q["bac"]}
    assert (b[2]["muc"], b[3]["muc"], b[10]["muc"]) == ("DAT", "DUOI_SAN", "LO") and b[2]["lai"] == 1_500_000_000 and b[10]["lai"] == -900_000_000
    assert [x["canh_tranh"] for x in q["bac"]] == sorted(x["canh_tranh"] for x in q["bac"])


def test_quote_above_package_price_and_bad_input():
    goi = {"loai": "xay_lap", "gia": 1_000_000_000}
    assert market.quote([], goi, 990_000_000, 5)["vuot_gia_goi"] and market.quote([], goi, 950_000_000, 5)["san"]["giam"] == 0
    for g, c, m in (({"loai": "xay_lap"}, 1, 5), (goi, 0, 5), (goi, 1, 100)):
        with pytest.raises(ValueError):
            market.quote([], g, c, m)


def test_backtest_never_uses_the_future():
    rows = [award(i, f"Công ty {i}", day=f"2026-01-{1 + i // 10:02d}") for i in range(120)]
    b = market.backtest(rows, warm=50)
    assert b["so_goi"] == 70 and b["tung_gap"] == 0 and b["trung_doi_thu"] == 0


def test_backtest_beats_counting_on_real_results():
    b = market.backtest(list(market.seed()))
    assert b["trung_doi_thu"] > 3 * b["chi_dem_tan_suat"] and b["trong_khoang_80"] / b["khoang"] > 0.7


def rep(i, days, price, people, months=12, name="chỉ huy trưởng"):
    d = dt.date(2027, 1, 4) + dt.timedelta(days)
    return {"id": f"{i:012d}", "tep": "a.pdf", "goi": {"ten_goi": f"Gói {i}", "gia": price, "dong_thau": d.isoformat(), "phat_hanh": None, "thoi_gian": months}, "han": {"han_lam_ro": "2026-12-30"},
            "nang_luc": {"quyet_dinh": "NEN_DU"}, "yeu_cau": [{"loai": "nhan_su", "gia_tri": name, "them": {"so_luong": people}, "evidence": {"page": 1}}]}


PROF = {"nhan_su": [{"ten": "chỉ huy trưởng", "so_luong": 2}]}


def test_best_mix_within_capacity():
    got = plan.portfolio([rep(1, 0, 50, 1), rep(2, 10, 40, 1), rep(3, 20, 80, 2)], PROF, dt.date(2027, 1, 1))
    assert got["xung_dot"][0]["can"] == 4 and got["tong_gia"] == 90 and len(got["chon"]) == 2


def test_no_clash_when_periods_do_not_overlap():
    got = plan.portfolio([rep(1, 0, 50, 2, months=1), rep(2, 200, 40, 2, months=1)], PROF, dt.date(2027, 1, 1))
    assert not got["xung_dot"] and len(got["chon"]) == 2


def test_calendar_lines_are_valid():
    text = plan.ics([rep(1, 0, 50, 1) | {"tep": "x"}])
    assert text.count("BEGIN:VEVENT") == text.count("END:VEVENT") == 7 and all(len(x.encode()) <= 75 for x in text.split("\r\n"))


def pkg(p):
    return extract.parse(ingest.load(p), None, [])


def test_compare_finds_every_edit_and_nothing_else():
    d = compare.compare(pkg(ROOT / "data/samples/01-road-a.pdf"), pkg(ROOT / "data/extra/road-a-revised.pdf"))
    assert {(x["ten"], x["cu"], x["moi"]) for x in d["yeu_cau"]} == {("Doanh thu bình quân năm tối thiểu", "90.000.000.000 đồng", "70.000.000.000 đồng"),
        ("Hợp đồng tương tự", "2 hợp đồng, 55.000.000.000 đồng", "2 hợp đồng, 40.000.000.000 đồng"), ("Thiết bị chủ yếu", "4 ô tô tự đổ", "3 ô tô tự đổ")}
    assert d["dem"] == {"sua": 3, "them": 0, "bo": 0} and not d["thong_tin"]


def test_compare_same_file_is_silent():
    p = pkg(ROOT / "data/public/hsyc.pdf") if (ROOT / "data/public/hsyc.pdf").is_file() else pkg(ROOT / "data/samples/02-school-b.pdf")
    d = compare.compare(p, p)
    assert not d["doan"] and not d["yeu_cau"] and not d["thong_tin"]


HS, PROF_NAME = ROOT / "data/samples/01-road-a.pdf", "Công ty Xây dựng Mẫu"


def prices(svc, name, more=("data/extra/quantities-road-a.xlsx",)):
    r = svc.review(str(HS), None, more=[str(ROOT / x) for x in more])
    return {i["id"]: i for i in svc.check_bid(r["id"], [str(name)], PROF_NAME)["hsdt"]["tai_lieu"][0]["muc"]}


def test_price_table_every_planted_error(svc):
    got = prices(svc, ROOT / "data/bids/price-table-errors.xlsx")
    assert {k for k, i in got.items() if i["status"] == "LOI"} == {"GIA-NHAN", "GIA-THAPPHAN", "GIA-CONG", "GIA-PHAMVI"} and got["GIA-BOTRONG"]["status"] == "CAN_XEM"
    assert "1.140.000.000" in got["GIA-NHAN"]["detail"] and "240, mời thầu 260" in got["GIA-PHAMVI"]["detail"]


def test_price_table_correct_is_clean(svc):
    got = prices(svc, ROOT / "data/bids/price-table-correct.xlsx")
    assert {i["status"] for i in got.values()} == {"DAT"}
    assert prices(svc, ROOT / "data/bids/price-table-correct.xlsx", ())["GIA-PHAMVI"]["status"] == "CAN_XEM"


@pytest.mark.parametrize("s,v", [("1.200", 1200), ("1,200", 1200), ("1.200,5", 1200.5), ("1,200.5", 1200.5), ("0,25", .25), ("12,5", 12.5), ("85000", 85000), ("m3", None), ("", None), ("K95", None)])
def test_number_styles(s, v):
    assert boq.num(s) == v


def test_blank_cells_follow_article_31(svc, tmp_path):
    wb = openpyxl.Workbook()
    for r in (["STT", "Hạng mục", "Đơn vị", "Khối lượng", "Đơn giá", "Thành tiền"], [1, "Việc A", "m3", 10, 1000, None], [2, "Việc B", "m3", 10, None, 5000], [3, "Việc C", "m3", None, 100, 700], ["", "Tổng cộng", "", "", "", 15700]):
        wb.active.append(r)
    wb.save(tmp_path / "g.xlsx")
    got = prices(svc, tmp_path / "g.xlsx", ())
    assert "10.000 đồng" in got["GIA-TRONG"]["detail"] and "500 đồng" in got["GIA-TRONG"]["detail"] and "là 7" in got["GIA-TRONG"]["detail"] and got["GIA-CONG"]["status"] == "DAT"


@pytest.mark.parametrize("kind,ally,n", [("04A", [], 6), ("04B", ["Công ty Cầu đường Mẫu Hai"], 7)])
def test_drafted_letter_passes_our_own_check(svc, tmp_path, kind, ally, n):
    r = svc.review(str(HS), None)
    data, holes = draft.docx_file(kind, svc.desk(r["id"]).p, PROF_NAME, ally)
    (tmp_path / "bl.docx").write_bytes(data)
    got = {i["id"]: i["status"] for i in svc.check_bid(r["id"], [str(tmp_path / "bl.docx")], PROF_NAME)["hsdt"]["tai_lieu"][0]["muc"]}
    assert "LOI" not in got.values() and all(got[k] == "DAT" for k in ("BL-SOCHU", "BL-GIATRI", "BL-HIEULUC", "BL-THUHUONG", "BL-TENGOI", "BL-CAMKET"))
    assert got["SOI-CHOTRONG"] == "CAN_XEM" and len(holes) == 5


def test_draft_keeps_official_wording():
    src = json.loads(draft.FILE.read_text(encoding="utf-8"))["04A-168"]["dong"]
    out = ["".join(t for t, _ in runs) for runs in draft.fill("04A", {})]
    assert len(out) == len(src) and [x for x in src if "_" not in x and "(" not in x] == [o for x, o in zip(src, out) if "_" not in x and "(" not in x]


def test_same_input_same_fingerprint(svc):
    a = svc.review(str(HS), None)
    b = svc.review(a["path"], None, a["id"])
    assert a["van_tay"] == b["van_tay"] and b["giong_truoc"] is True
    c2 = svc.review(str(ROOT / "data/extra/road-a-revised.pdf"), None, a["id"])
    assert c2["van_tay"] != a["van_tay"] and c2["giong_truoc"] is False


def test_api_round_trip(c):
    rid = c.post("/api/reports", files=[("files", ("a.pdf", (ROOT / "data/samples/01-road-a.pdf").read_bytes()))]).json()["id"]
    r = c.post(f"/api/reports/{rid}/revise", files={"file": ("moi.pdf", (ROOT / "data/extra/road-a-revised.pdf").read_bytes())})
    assert r.status_code == 200 and r.json()["sua_doi"]["dem"]["sua"] == 3 and r.json()["tep"] == "moi.pdf"
    assert c.get(f"/api/reports/{rid}/forecast").json()["doi_thu"]
    q = c.post(f"/api/reports/{rid}/quote", json={"gia_von": "105 tỷ", "lai": 5})
    assert q.status_code == 200 and q.json()["gia_von"] == 105_000_000_000 and q.json()["so_canh_tranh"] > 0
    assert "105000000000" not in json.dumps(c.get(f"/api/reports/{rid}").json()) and "gia_von" not in json.dumps(c.get(f"/api/reports/{rid}/history").json())
    assert c.post(f"/api/reports/{rid}/quote", json={"gia_von": "rẻ"}).status_code == 422
    assert c.get("/api/plan").json()["goi"] and "BEGIN:VCALENDAR" in c.get("/api/plan.ics").text
    n = c.get("/api/market").json()["thong_ke"]["so_goi"]
    csv = "Tên gói thầu,Giá gói thầu,Nhà thầu,Giá dự thầu,Lĩnh vực\nGói thử,10 tỷ,Công ty Thử,\"9,5 tỷ\",Xây lắp\n"
    assert c.post("/api/market", files={"file": ("kq.csv", csv.encode())}).json()["so_goi"] == 1
    assert c.get("/api/market").json()["thong_ke"]["so_goi"] == n + 1
    assert c.post("/api/market", files={"file": ("x.csv", b"a,b\n1,2\n")}).status_code == 422
    assert c.delete("/api/market/kq.csv").status_code == 200 and c.get("/api/market").json()["thong_ke"]["so_goi"] == n
