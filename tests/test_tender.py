import datetime as dt
from pathlib import Path

import pytest

from clausebid.core.textvi import workdays_before
from clausebid.tender import extract, ingest, laws, rules
from clausebid.tender.fit import load_profile
from clausebid.tender.report import clarify_docx, clarify_lines, review_md

ROOT = Path(__file__).resolve().parents[1]
HS, BD = ROOT / "data/samples", ROOT / "data/bids"
D = dt.date


@pytest.mark.parametrize("r", rules.load_rules(), ids=lambda r: r.id)
def test_rule_self(r):
    assert rules.self_test(r) == []
    assert laws.LawTable.load().get(r.can_cu["van_ban_id"]).kiem, "căn cứ của luật phải là văn bản đã đối chiếu"


@pytest.mark.parametrize("id_,day,want", [
    ("24/2024/NĐ-CP", D(2025, 8, 3), "IN_FORCE"), ("24/2024/NĐ-CP", D(2025, 8, 4), "REPLACED"),
    ("79/2025/TT-BTC", D(2026, 9, 8), "IN_FORCE"), ("79/2025/TT-BTC", D(2026, 9, 9), "AMENDED"),
    ("60/2026/QH16", D(2027, 2, 28), "ENACTED_NOT_EFFECTIVE"), ("60/2026/QH16", D(2027, 3, 1), "IN_FORCE"),
    ("22/2023/QH15", D(2027, 3, 1), "REPLACED")])
def test_law_status(id_, day, want):
    assert laws.LawTable.load().get(id_).status(day) == want


def test_amended_articles_split_by_target():
    t = ("NGHỊ ĐỊNH\nChương I\nSỬA NGHỊ ĐỊNH SỐ 214/2025/NĐ-CP\nĐiều 1. Sửa đổi khoản 2 Điều 18\n“2. abc”\n"
         "Chương II\nSỬA NGHỊ ĐỊNH SỐ 32/2019/NĐ-CP\nĐiều 2. Sửa đổi điểm b khoản 2 Điều 26\n“b) xyz”\n")
    assert laws.amended_articles(t) == {"214/2025/NĐ-CP": ["18"], "32/2019/NĐ-CP": ["26"]}


def test_diff_articles():
    d = laws.diff_articles("Điều 1. A\nĐiều 2. B\nĐiều 3. C", "Điều 1. A\nĐiều 2. B sửa\nĐiều 4. D")
    assert d["them"] == ["4"] and d["bo"] == ["3"] and [x["dieu"] for x in d["sua"]] == ["2"]


def test_workdays():
    assert workdays_before(D(2026, 10, 5), 3, set()) == D(2026, 9, 30)      # thứ Hai -> thứ Tư tuần trước
    assert workdays_before(D(2026, 10, 5), 3, {D(2026, 10, 1)}) == D(2026, 9, 29)


@pytest.fixture
def prof():
    return load_profile(ROOT / "data/profiles/sample-company.json")


EXPECT = {
    "01-road-a": ({"D2-MAUBAOLANH", "D4-MAUTHUAN", "HSMT-HDTT-DIABAN", "HSMT-SOHUU-THIETBI"}, "CAN_BO_SUNG"),
    "02-school-b": (set(), "NEN_DU"),
    "03-network-equipment-c": ({"D1-HETHIEULUC", "D3-THOIGIAN", "HSMT-NHANHIEU"}, "CAN_BO_SUNG"),
    "04-cleaning-service-d": ({"HSMT-CHUNGNHAN-QUAMUC", "HSMT-CHAMDUT-TUYETDOI"}, "HOI_TRUOC"),
    "05-bridge-e": (set(), "KHONG_NEN")}


@pytest.mark.parametrize("name", EXPECT)
def test_review(svc, prof, name):
    r = svc.review(HS / f"{name}.pdf", prof)
    want, decision = EXPECT[name]
    assert {c["checks"]["rule"] for c in r["phat_hien"]} == want
    assert r["nang_luc"]["quyet_dinh"] == decision and r["canh_bao"] == []
    for c in r["phat_hien"]:            # mọi trích dẫn đọc lại được đúng chỗ
        for e in c["evidence"]:
            assert ingest.read_span(e["path"], e["page"], e["char"]) == e["value"]
        assert (c["verdict"] == "CONFIRMED") == (c["kind"] == "deterministic")


def test_issue_date_decides_form(svc, tmp_path):
    """Cùng nội dung, phát hành một ngày trước khi TT 134 có hiệu lực thì không bị báo."""
    t = "Ngày phát hành HSMT: {}\nThời điểm đóng thầu: 05/10/2026\nMục 1. Bảo đảm dự thầu theo Mẫu số 04A của Thông tư số 79/2025/TT-BTC."
    for day, n in (("08/09/2026", 0), ("09/09/2026", 1)):
        p = tmp_path / "a.txt"
        p.write_text(t.format(day), encoding="utf-8")
        assert len(svc.review(p)["phat_hien"]) == n


BIDS = {"guarantee-valid": set(), "guarantee-amount-mismatch": {"BL-SOCHU"}, "guarantee-short-validity": {"BL-HIEULUC"},
        "guarantee-wrong-beneficiary": {"BL-THUHUONG"}, "guarantee-wrong-package": {"BL-TENGOI"}, "guarantee-low-value": {"BL-GIATRI"},
        "guarantee-signed-early": {"BL-NGAYKY"}, "guarantee-outdated-form": {"BL-MAU"}, "guarantee-conditional": set(),
        "guarantee-missing-words": {"BL-CAMKET"}, "guarantee-missing-last-line": {"BL-VODIEUKIEN"},
        "bid-form": set(), "joint-venture-wrong-share": {"LD-TYLE"}}


@pytest.mark.parametrize("name", BIDS)
def test_bid(svc, name):
    rid = svc.review(HS / "01-road-a.pdf")["id"]
    items = svc.check_bid(rid, [str(BD / f"{name}.pdf")])["hsdt"]["tai_lieu"][0]["muc"]
    assert {i["id"] for i in items if i["status"] == "LOI"} == BIDS[name]
    if name == "guarantee-valid":
        assert {i["id"] for i in items if i["status"] == "CAN_XEM"} == {"BL-CHUKY"}
    if name == "guarantee-conditional":
        assert any(i["id"] == "BL-DIEUKIEN" and i["status"] == "CAN_XEM" for i in items)


def test_unreadable_letter_is_not_ok(svc, tmp_path):
    rid = svc.review(HS / "01-road-a.pdf")["id"]
    p = tmp_path / "x.txt"
    p.write_text("BẢO LÃNH DỰ THẦU\nnội dung mờ không đọc được", encoding="utf-8")
    items = svc.check_bid(rid, [str(p)])["hsdt"]["tai_lieu"][0]["muc"]
    assert not [i for i in items if i["status"] == "DAT" and i["id"] != "BL-DIEUKIEN"]


def test_scan_page_is_flagged(svc, tmp_path):
    import pymupdf
    d = pymupdf.open()
    pg = d.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    pix.clear_with(200)
    pg.insert_image(pg.rect, pixmap=pix)
    d.save(tmp_path / "scan.pdf")
    r = svc.review(tmp_path / "scan.pdf")
    assert any("CHƯA được kiểm" in w for w in r["canh_bao"])


def test_law_change_locks_and_marks(svc):
    a = svc.review(HS / "01-road-a.pdf")["id"]
    b = svc.review(HS / "02-school-b.pdf")["id"]
    ev = svc.law_change("214/2025/NĐ-CP", ["26"], "giả lập sửa Điều 26")
    assert len(ev["luat_khoa"]) >= 7 and svc.get(a)["can_chay_lai"] and not svc.get(b)["can_chay_lai"]
    again = svc.review(HS / "01-road-a.pdf")
    assert {c["checks"]["rule"] for c in again["phat_hien"]} == {"D2-MAUBAOLANH", "D4-MAUTHUAN"}
    assert svc.unlock("HSMT-HDTT-DIABAN") == [] and "HSMT-HDTT-DIABAN" not in svc.state["khoa"]
    assert svc.law_change("214/2025/NĐ-CP", ["78"], "điều không liên quan")["luat_khoa"] == []


def test_only_accepted_findings_are_sent(svc):
    r = svc.review(HS / "01-road-a.pdf")
    assert "Căn cứ" not in "\n".join(clarify_lines(r))
    r = svc.decide(r["id"], r["phat_hien"][0]["claim_id"], "chấp nhận")
    assert "\n".join(clarify_lines(r)).count("Căn cứ:") == 1
    assert clarify_docx(r)[:2] == b"PK" and "Đã xác định" in review_md(r)


def test_report_id_is_not_a_path(svc):
    with pytest.raises(KeyError):
        svc.get("../../etc")


# ---- hồi quy từ lần chạy trên một E-HSMT thật (171 trang, mẫu 4A qua mạng); câu chữ dựng lại theo cấu trúc của mẫu ----
EHSMT = """HỒ SƠ MỜI THẦU
Tên gói thầu (theo nội dung E-TBMT
trên Hệ thống):
Gia hạn bản quyền phần mềm và
phần mềm quản trị cho đơn vị mẫu
Dự án/dự toán mua sắm (theo nội dung
E-TBMT trên Hệ thống):
Phát hành ngày: 7/2025
Chương II. BẢNG DỮ LIỆU ĐẤU THẦU
E-CDNT 1.1 Tên Chủ đầu tư: ___ [Hệ thống tự động trích xuất]
10.8 Doanh thu bình quân hằng năm (không
bao gồm thuế VAT) của 03 năm tài chính gần nhất so với thời
điểm đóng thầu của nhà thầu có giá trị tối thiểu là 1.900.000.000 (7)VND.
10.9 Tài liệu chứng minh 01 hợp đồng cung cấp phần mềm có giá trị 900.000.000 VND.
18.2 Giá trị bảo đảm dự thầu: [Hệ thống trích xuất từ E-TBMT]
18.3 Gói thầu có giá trị bảo đảm dự thầu nhỏ hơn 50 triệu đồng thì nộp bản cam kết.
18.4 Nhà thầu điền vào các Mẫu ở
Chương IV để cung cấp thông tin.
18.5 STT Danh mục hàng hóa Ký mã hiệu Nhãn hiệu Năm sản xuất Xuất xứ
18.6 Tuân thủ Nghị định số 24/2024/NĐ-CP.
"""


@pytest.fixture
def ehsmt(tmp_path):
    f = tmp_path / "ehsmt.txt"
    f.write_text(EHSMT, encoding="utf-8")
    return f


def test_real_ehsmt_layout(svc, ehsmt):
    p = extract.parse(ingest.load(ehsmt))
    assert p.ten_goi == "Gia hạn bản quyền phần mềm và phần mềm quản trị cho đơn vị mẫu"
    assert p.chu_dau_tu == "" and p.phat_hanh is None
    assert {(r.kind, r.value) for r in p.reqs} == {("doanh_thu", 1_900_000_000), ("hop_dong_tt", 900_000_000)}
    assert p.clauses[-1].chapter == "Chương II. BẢNG DỮ LIỆU ĐẤU THẦU"
    r = svc.review(ehsmt)
    assert r["phat_hien"] == [] and set(r["thieu"]) == {"chủ đầu tư", "ngày phát hành", "thời điểm đóng thầu"}


def test_notice_input_enables_date_checks(svc, ehsmt):
    rid = svc.review(ehsmt)["id"]
    r = svc.review(ehsmt, None, rid, {"chu_dau_tu": "Đơn vị Mẫu", "loai": "Hàng hóa", "phat_hanh": "10/09/2026",
                                      "dong_thau": "14/09/2026", "bao_dam": "20.000.000 đồng"})
    assert r["id"] == rid and r["thieu"] == [] and r["goi"]["phat_hanh"] == "2026-09-10" and r["goi"]["loai"] == "hang_hoa"
    assert {c["checks"]["rule"] for c in r["phat_hien"]} == {"D1-HETHIEULUC", "D3-THOIGIAN"}
    assert any(y["loai"] == "bao_dam_gia_tri" for y in r["yeu_cau"])
    svc.decide(rid, r["phat_hien"][0]["claim_id"], "chấp nhận")
    again = svc.review(ehsmt, None, rid)        # chạy lại giữ cả phần nhập tay lẫn lựa chọn đã duyệt
    assert again["goi"] == r["goi"] and again["phat_hien"][0]["duyet"] == "chấp nhận"


def test_repeated_requirement_and_unknown_field(svc, tmp_path):
    """Doanh thu nhắc hai lần không biến thành hai khoảng trống; chưa rõ lĩnh vực thì không kết luận thiếu hợp đồng."""
    f = tmp_path / "a.txt"
    f.write_text("Chương II. BẢNG DỮ LIỆU\n1.1 Doanh thu bình quân hằng năm tối thiểu là 900.000.000.000 đồng.\n"
                 "Chương III. TIÊU CHUẨN ĐÁNH GIÁ\n2.1 Doanh thu bình quân hằng năm tối thiểu là 900.000.000.000 đồng.\n"
                 "2.2 Có quy mô (giá trị) tối thiểu: 1.000.000 đồng.", encoding="utf-8")
    prof = load_profile(ROOT / "data/profiles/sample-company.json")
    n = svc.review(f, prof)["nang_luc"]
    assert n["tong"] == 2 and n["quyet_dinh"] == "CHUA_DU_DU_LIEU"
    assert [x["status"] for x in n["dong"]] == ["THIEU", "CHUA_RO"]


def test_cross_reference_is_not_a_chapter(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Chương III. TIÊU CHUẨN ĐÁNH GIÁ\n1.1 Đáp ứng tiêu chí tại Mục 1.3\nChương V. YÊU CẦU VỀ KỸ THUẬT\n1.2 Nội dung khác.\n"
                 "Chương VII\nĐIỀU KIỆN CỤ THỂ CỦA HỢP ĐỒNG\n2.1 Tạm ứng.", encoding="utf-8")
    c = extract.parse(ingest.load(f)).clauses
    assert next(x for x in c if x.label.startswith("1.2")).chapter.startswith("Chương III")
    assert c[-1].chapter == "Chương VII ĐIỀU KIỆN CỤ THỂ CỦA HỢP ĐỒNG"


def test_equipment_is_not_cut_mid_word():
    pat = dict(extract._PATTERNS)["thiet_bi"]
    m = extract.rx(pat).search("Tối thiểu 01 máy đào thuộc sở hữu của nhà thầu hoặc đi thuê, kèm hợp đồng nguyên tắc.")
    assert m["vai"].endswith("đi thuê")


def test_data_sheet_items_are_their_own_clause():
    """Mục "E-CDNT 16.2" đứng ngay sau "15.10" phải được gọi đúng tên; câu viện dẫn ngắt dòng thì không tách."""
    from clausebid.tender.ingest import Document, Page, clauses
    text = "15.10 Thời hạn sử dụng: 01 năm.\nE-CDNT 16.2 Có yêu cầu Giấy ủy quyền bán hàng theo Mục\nE-CDNT 10.8 của chương này.\nĐKC 8.2 (d) Bảo hành 12 tháng."
    doc = Document(path="x.pdf", sha256="0" * 64, pages=[Page(1, text)])
    assert [c.label for c in clauses(doc)] == ["15.10", "E-CDNT 16.2", "ĐKC 8.2 (d)"]
