"""Vòng kiểm hồ sơ dự thầu theo ca bị loại thật, tách chữ mẫu, bảng đáp ứng."""
import datetime as dt
import io
import json
import re
from pathlib import Path

import pytest

from clausebid.core.budget import Budget
from clausebid.core.gate import Gate
from clausebid.core.textvi import fold
from clausebid.tender import bid, extract, ingest, laws, matrix, pledge, template
from clausebid.tender.draft import wording

ROOT = Path(__file__).resolve().parents[1]
PROF = json.loads((ROOT / "data/profiles/sample-company.json").read_text(encoding="utf-8"))


@pytest.fixture
def road(svc):
    return svc.review(ROOT / "data/samples/01-road-a.pdf", PROF)


def letter(name="guarantee-valid"):
    return "\n".join(p.text for p in ingest.load(ROOT / f"data/bids/{name}.pdf").pages)


def check(svc, road, tmp_path, **files):
    paths = []
    for k, v in files.items():
        (tmp_path / f"{k}.txt").write_text(v, encoding="utf-8")
        paths.append(str(tmp_path / f"{k}.txt"))
    got = svc.check_bid(road["id"], paths, PROF["ten"])["hsdt"]
    return got, {i["id"]: i for d in got["tai_lieu"] for i in d["muc"]}


def test_every_sample_letter_fails_for_its_own_reason_only(svc, road):
    want = {"amount-mismatch": "BL-SOCHU", "short-validity": "BL-HIEULUC", "wrong-beneficiary": "BL-THUHUONG", "wrong-package": "BL-TENGOI", "low-value": "BL-GIATRI",
            "signed-early": "BL-NGAYKY", "outdated-form": "BL-MAU", "missing-pledge": "BL-CAMKET"}
    for name, code in want.items():
        got = svc.check_bid(road["id"], [str(ROOT / f"data/bids/guarantee-{name}.pdf")], PROF["ten"])["hsdt"]
        assert {i["id"] for i in got["tai_lieu"][0]["muc"] if i["status"] == "LOI"} == {code}, name
    for name in ("valid", "conditional"):
        got = svc.check_bid(road["id"], [str(ROOT / f"data/bids/guarantee-{name}.pdf")], PROF["ten"])["hsdt"]
        assert got["dem"]["LOI"] == 0, name
        assert not [i for i in got["tai_lieu"][0]["muc"] if i["id"].startswith("SOI")]


def test_missing_pledges_are_named(svc, road):
    got = svc.check_bid(road["id"], [str(ROOT / "data/bids/guarantee-missing-pledge.pdf")])["hsdt"]
    x = next(i for i in got["tai_lieu"][0]["muc"] if i["id"] == "BL-CAMKET")
    assert "đối chiếu tài liệu" in x["detail"] and "ký kết hợp đồng" in x["detail"] and "2 trên 6" in x["detail"]


JV = ("THỎA THUẬN LIÊN DANH\nGói thầu: Thi công xây dựng đường giao thông xã Mẫu A\nThành viên 1: Công ty Xây dựng Mẫu, nền đường, tỷ lệ 60 %\n"
      "Thành viên 2: Công ty Cầu đường Mẫu Hai, mặt đường, tỷ lệ 40 %\n")


def test_joint_venture_needs_form_04b(svc, road, tmp_path):
    """Ca thật: nhà thầu liên danh nộp bảo lãnh theo mẫu của nhà thầu độc lập nên bị loại."""
    _, x = check(svc, road, tmp_path, bl=letter(), ld=JV)
    assert x["BL-LIENDANH"]["status"] == "LOI" and "Mẫu Hai" in x["BL-LIENDANH"]["detail"]
    assert x["BL-CAMKET"]["status"] == "LOI" and "thành viên liên danh" in x["BL-CAMKET"]["detail"]
    good = letter().replace("Bên được bảo lãnh: Công ty Xây dựng Mẫu", "Bên được bảo lãnh: Nhà thầu liên danh Công ty Xây dựng Mẫu và Công ty Cầu đường Mẫu Hai")
    good = good.replace("Đại diện hợp pháp", "Đại diện hợp pháp").replace("trừ trường hợp bất khả kháng.\n", "trừ trường hợp bất khả kháng;\n" + next(x for x in wording("04B", None) if x.startswith("7.")).replace("____ [ghi đầy đủ tên của nhà thầu liên danh]", "Mẫu và Mẫu Hai") + "\n")
    got, x = check(svc, road, tmp_path, bl=good, ld=JV)
    assert x["BL-LIENDANH"]["status"] == x["BL-CAMKET"]["status"] == "DAT" and got["dem"]["LOI"] == 0


def test_one_missing_word_is_found_wherever_it_is(road, tmp_path):
    """Gói 90,22 tỷ đồng ở Vĩnh Long bị loại vì thư thiếu chữ “hoặc không”. Bỏ lần lượt từng chữ của phần cam kết: phải báo lỗi hoặc chuyển người xem."""
    lines = [x for x in wording("04A", None) if re.match(r"\d\. ", x)]
    quiet, tried = [], 0
    for i, line in enumerate(lines):
        words = line.split(" ")
        for j in range(1, len(words)):
            bad = " ".join(words[:j] + words[j + 1:])
            f = tmp_path / "x.txt"
            f.write_text("BẢO LÃNH DỰ THẦU\nvi phạm của nhà thầu trong các trường hợp sau đây:\n" + "\n".join([*lines[:i], bad, *lines[i + 1:]]) + "\nTrường hợp trúng thầu", encoding="utf-8")
            _, score, gaps, _ = pledge.compare(ingest.load(f), "04A", None)
            tried += 1
            if len(score) == 6 and not gaps:
                quiet.append((i + 1, words[j]))
    left = {w.strip(",;.").lower() for _, w in quiet}
    assert tried > 150 and left <= pledge.SMALL | {"thỏa", "thuận", "khung", "nghị", "định"}, left
    assert not left & {"hoặc", "không", "từ", "chối", "phải", "vi", "phạm"}


@pytest.mark.parametrize("change", [lambda t: t.replace("E-HSDT", "hồ sơ dự thầu").replace("E-HSMT", "E-Hồ sơ mời thầu"), lambda t: t.replace("hủy", "huỷ").replace("thỏa thuận", "thoả thuận"),
                                    lambda t: t.replace(", thỏa thuận khung", ""), lambda t: t.replace("05 ngày", "5 ngày"),
                                    lambda t: re.sub(r"(\d)\. ", r"\1) ", t), lambda t: t.replace(" hợp đồng", "\nhợp đồng"), lambda t: t.replace("Nhà thầu", "Bên được bảo lãnh")])
def test_harmless_rewriting_is_not_an_error(road, tmp_path, change):
    f = tmp_path / "x.txt"
    f.write_text(change("BẢO LÃNH DỰ THẦU\nvi phạm trong các trường hợp sau đây:\n" + "\n".join(x for x in wording("04A", None) if re.match(r"\d\. ", x)) + "\nTrường hợp Nhà thầu trúng thầu, bảo lãnh hết hiệu lực."), encoding="utf-8")
    _, score, gaps, _ = pledge.compare(ingest.load(f), "04A", None)
    assert len(score) == 6 and not gaps, gaps


BUYER, PACK, FIRM = "Ban Quản lý dự án xã Mẫu A", "Thi công xây dựng đường giao thông xã Mẫu A", "Công ty Xây dựng Mẫu"


@pytest.mark.parametrize("code,name", [("BL-THUHUONG", BUYER), ("BL-TENGOI", PACK), ("BL-NHATHAU", FIRM)])
def test_one_missing_word_in_a_name_is_an_error(svc, road, tmp_path, code, name):
    """Thư ghi sai tên đơn vị thụ hưởng là không hợp lệ, nên không được bỏ qua chữ nào, kể cả chỗ nhắc lại phía sau."""
    base = letter() + f"\nThư phát hành theo đề nghị của {FIRM} để nộp cho {BUYER}, gói thầu {PACK}."
    w = name.split(" ")
    for at in (base.index(name), base.rindex(name)):
        for j in {0, len(w) // 2, len(w) - 1}:
            _, x = check(svc, road, tmp_path, bl=base[:at] + " ".join(w[:j] + w[j + 1:]) + base[at + len(name):])
            assert x[code]["status"] == "LOI" and w[j].lower() in x[code]["detail"].lower(), (at, w[j], x[code]["detail"])
    _, x = check(svc, road, tmp_path, bl=base)
    assert x[code]["status"] == "DAT"


def test_name_details(svc, road, tmp_path):
    """Sai dấu là lỗi; ghi thêm địa chỉ sau tên thì đúng theo mẫu; viết tắt thì để người xem; viết hoa không sao."""
    st = lambda a, b: check(svc, road, tmp_path, bl=letter().replace(a, b))[1]          # noqa: E731
    assert st(BUYER, BUYER.replace("dự án", "dự an"))["BL-THUHUONG"]["status"] == "LOI"
    assert st(BUYER, BUYER + ", số 1 đường Mẫu, tỉnh Mẫu")["BL-THUHUONG"]["status"] == "DAT"
    assert st(BUYER, "Ban QLDA xã Mẫu A")["BL-THUHUONG"]["status"] == "CAN_XEM"
    assert st(FIRM, FIRM.upper())["BL-NHATHAU"]["status"] == "DAT"


def test_small_words_are_reported_not_hidden(svc, road, tmp_path):
    _, x = check(svc, road, tmp_path, bl=letter().replace("trúng thầu của Chủ đầu tư", "trúng thầu Chủ đầu tư"))
    assert x["BL-CAMKET"]["status"] == "DAT" and "Khác chữ phụ" in x["BL-CAMKET"]["detail"] and "“của”" in x["BL-CAMKET"]["detail"]


def test_negotiation_pledge_follows_the_bid_form(svc, road, tmp_path):
    """Phụ lục I và II của TT 168/2026: gói hai túi hồ sơ và gói hỗn hợp phải có thêm cam kết về thương thảo hợp đồng."""
    P = lambda **k: extract.Package(None, [], loai="xay_lap", **k)          # noqa: E731
    new, old = dt.date(2026, 12, 1), dt.date(2026, 9, 1)
    assert [P(mau=m, phat_hanh=new).thuong_thao for m in ("3A", "4A", "5A", "11A", "12A")] == [False] * 5
    assert all(P(mau=m, phat_hanh=new).thuong_thao for m in ("3B", "7A", "8A", "9A", "10A", "11B", "12B")) and not P(mau="12B", phat_hanh=old).thuong_thao
    assert P(tui=2).thuong_thao and P(tui=1, gop=True).thuong_thao and P(tui=1).thuong_thao is False and P().thuong_thao is None
    for kind, n in (("04A", 6), ("04B", 7)):
        for day in (old, new):
            count = lambda t: [x for x in wording(kind, day, t) if re.match(r"\d\. ", x)]        # noqa: E731,B023
            assert len(count(False)) == n and [x[0] for x in count(True)] == [str(i) for i in range(1, n + 2)] and "thương thảo" in count(True)[4]
    svc.review(ROOT / "data/samples/01-road-a.pdf", PROF, road["id"], {"phuong_thuc": "Một giai đoạn hai túi hồ sơ"})
    _, x = check(svc, road, tmp_path, bl=letter())
    assert x["BL-CAMKET"]["status"] == "LOI" and "thương thảo hợp đồng" in x["BL-CAMKET"]["detail"] and "1 trên 7" in x["BL-CAMKET"]["detail"]
    lines = [t for t in wording("04A", None, True) if re.match(r"\d\. ", t)]
    good = letter()
    a, b = good.index("1. Sau thời điểm"), good.index("Chúng tôi cam kết thanh toán vô")
    _, x = check(svc, road, tmp_path, bl=good[:a] + "\n".join(lines) + "\n" + good[b:])
    assert x["BL-CAMKET"]["status"] == "DAT" and "thương thảo" in x["BL-CAMKET"]["detail"]


def test_unknown_method_is_sent_to_a_person(tmp_path):
    f = tmp_path / "bl.txt"
    f.write_text(letter(), encoding="utf-8")
    p = extract.Package(ingest.load(ROOT / "data/samples/01-road-a.pdf"), [], phat_hanh=dt.date(2026, 12, 1), chu_dau_tu=BUYER, ten_goi=PACK)
    x = {i.id: i for i in bid.check_guarantee(p, ingest.load(f), Gate(None, ingest.read_span, Budget(60, 5)))}["BL-CAMKET"]
    assert x.status == "CAN_XEM" and "hai túi" in x.detail


def test_the_missing_words_are_named_and_highlighted(svc, road):
    got = svc.check_bid(road["id"], [str(ROOT / "data/bids/guarantee-missing-words.pdf")])["hsdt"]
    x = next(i for i in got["tai_lieu"][0]["muc"] if i["id"] == "BL-CAMKET")
    assert x["status"] == "LOI" and "Cam kết 4 thiếu chữ “hoặc không”" in x["detail"] and "từ chối ký biên bản" in " ".join(x["claim"]["evidence"][0]["value"].split())


def test_form_follows_the_issue_date():
    form = lambda *d: laws.guarantee_form(dt.date(*d))[0]       # noqa: E731
    assert [form(2025, 9, 1), form(2026, 9, 8), form(2026, 9, 9), form(2026, 11, 13), form(2026, 11, 14)] == ["79/2025/TT-BTC"] * 2 + ["134/2026/TT-BTC"] * 2 + ["168/2026/TT-BTC"]
    assert not any("thỏa thuận khung" in x for x in wording("04A", dt.date(2026, 9, 1))) and any("thỏa thuận khung" in x for x in wording("04A", dt.date(2026, 12, 1)))


def test_joint_letter_without_agreement_is_reported(svc, road, tmp_path):
    got, _ = check(svc, road, tmp_path, bl=letter().replace("Bên được bảo lãnh: ", "Bên được bảo lãnh: Nhà thầu liên danh "))
    assert any("thỏa thuận liên danh" in x for x in got["thieu"])


def test_bid_form_words_must_match_figures(svc, road, tmp_path):
    """Ca thật: đơn dự thầu ghi số và chữ lệch nhau."""
    form = "ĐƠN DỰ THẦU\nNgày: 30/12/2026\nTổng số tiền là 98.500.000.000 đồng (bằng chữ: Chín mươi tám tỷ năm mươi triệu đồng).\nHồ sơ dự thầu này có hiệu lực trong thời gian 120 ngày.\n"
    _, x = check(svc, road, tmp_path, don=form)
    assert x["DON-SOCHU"]["status"] == "LOI" and "Chín mươi tám tỷ năm trăm triệu đồng" in x["DON-SOCHU"]["fix"]


def test_leftovers_from_another_bid_are_shown_not_judged(svc, road, tmp_path):
    text = "THUYẾT MINH BIỆN PHÁP THI CÔNG\nCông ty Xây dựng Mẫu xin trình bày.\nCông ty TNHH Hòa Phát Mẫu Ba cam kết đủ máy móc.\nCông suất: [ghi công suất máy]\n"
    got, x = check(svc, road, tmp_path, bien_phap=text)
    assert x["SOI-DONVI"]["status"] == "CAN_XEM" and "Hòa Phát Mẫu Ba" in x["SOI-DONVI"]["detail"] and "Công ty Xây dựng Mẫu," not in x["SOI-DONVI"]["detail"]
    assert x["SOI-CHOTRONG"]["status"] == "CAN_XEM" and got["dem"]["LOI"] == 0


def test_file_properties_reveal_another_company(svc, road, tmp_path):
    import docx
    d = docx.Document()
    d.add_paragraph("Thuyết minh biện pháp thi công của Công ty Xây dựng Mẫu")
    d.core_properties.author = "Công ty CP Mẫu Khác"
    d.save(tmp_path / "bp.docx")
    got = svc.check_bid(road["id"], [str(tmp_path / "bp.docx")], PROF["ten"])["hsdt"]
    assert any(i["id"] == "SOI-THUOCTINH" and "Mẫu Khác" in i["detail"] for i in got["tai_lieu"][0]["muc"])


def test_company_names_stop_at_ordinary_words():
    got = [x[0] for x in bid.orgs("Công ty TNHH MTV Petrolimex Quảng Ninh là chủ đầu tư. công ty có trách nhiệm. Công ty Cổ phần Xây dựng số 5, địa chỉ")]
    assert got == ["Công ty TNHH MTV Petrolimex Quảng Ninh", "Công ty Cổ phần Xây dựng số 5"]


# ---------- chữ mẫu ----------
def own(name):
    p = extract.parse(ingest.load(ROOT / f"data/public/{name}.pdf"))
    return p, template.split(p)


def test_standard_text_is_recognised_and_specifics_are_kept():
    p, r = own("vista-phanmem")
    assert r["chu_mau"] / r["tong_chu"] > 0.9 and r["trang_rieng"] < r["trang"] / 3
    text = fold(" ".join(d["text"] for d in r["doan"]))
    for must in ("900.000.000 VND", "Có yêu cầu Giấy phép hoặc Giấy ủy quyền bán hàng", "Next Genration", "trong vòng 05 giờ", "Ông Phùng Công Định"):
        assert fold(must) in text, must
    for d in r["doan"]:                         # mỗi đoạn mở lại được đúng chữ trên trang gốc
        e = d["evidence"]
        assert ingest.read_span(e["path"], e["page"], tuple(e["char"])) == d["text"] == e["value"]
        assert all(0 <= a < b <= len(d["text"]) for a, b in d["to"])


def test_official_form_has_nothing_specific(tmp_path):
    lines = [x for x in template.library()[0] if len(x) > 200][:40]
    f = tmp_path / "mau.txt"
    f.write_text("Chương III. TIÊU CHUẨN ĐÁNH GIÁ\n" + "\n".join(lines), encoding="utf-8")
    r = template.split(extract.parse(ingest.load(f)))
    assert r["chu_mau"] / r["tong_chu"] > 0.98 and len(r["doan"]) <= 1


# ---------- bảng đáp ứng ----------
@pytest.mark.parametrize("name,least,must", [("jeta1", 10, "phương án đảm bảo an toàn PCCC"), ("petrolimex", 9, "Báo cáo tài chính 03 năm"), ("vista-phanmem", 10, "kê khai thuế"), ("vietsov", 15, "Mục lục tài liệu")])
def test_papers_to_submit_come_from_the_tender(name, least, must):
    p = extract.parse(ingest.load(ROOT / f"data/public/{name}.pdf"))
    rows = matrix.papers(p)
    assert len(rows) >= least and rows[0]["yeu_cau"].startswith("Đơn dự thầu") and any(fold(must) in fold(x["yeu_cau"]) for x in rows)
    assert len({x["id"] for x in rows}) == len(rows)


def test_marks_survive_a_rerun_and_reach_excel(svc, road):
    import openpyxl
    rid, rows = road["id"], svc.matrix(road["id"])
    svc.mark(rid, rows[-1]["id"], True, "anh A gửi rồi")
    svc.review(road["path"], PROF, rid)
    r = svc.get(rid)
    assert r["dap_ung"][rows[-1]["id"]]["xong"] and [x["id"] for x in svc.matrix(rid)] == [x["id"] for x in rows]
    s = openpyxl.load_workbook(io.BytesIO(matrix.xlsx(r, rows, r["dap_ung"]))).active
    last = [c.value for c in s[s.max_row]]
    assert last[6] == "Xong" and last[7] == "anh A gửi rồi" and s.max_row == len(rows) + 3
    with pytest.raises(KeyError):
        svc.mark(rid, "khong-co", True, "")


def test_excel_never_runs_text_from_the_tender():
    import openpyxl
    row = {"id": "x", "nhom": "yeu_cau", "yeu_cau": "=HYPERLINK(\"http://x\")", "trang_thai": "CHUA_RO", "ghi": "", "evidence": {"path": "a.pdf", "page": 1}}
    s = openpyxl.load_workbook(io.BytesIO(matrix.xlsx({"goi": {"ten_goi": "=1+1"}, "tep": "a.pdf", "sha256": "0" * 64}, [row], {}))).active
    assert s["C4"].data_type == "s" and s["A1"].data_type == "s"


def test_matrix_endpoints(c):
    c.post("/api/samples")
    rid = c.get("/api/reports").json()[0]["id"]
    m = c.get(f"/api/reports/{rid}/matrix").json()
    assert m["dong"] and c.put(f"/api/reports/{rid}/matrix", json={"id": m["dong"][0]["id"], "xong": True}).status_code == 200
    assert c.get(f"/api/reports/{rid}/matrix").json()["da_danh_dau"][m["dong"][0]["id"]]["xong"]
    assert c.put(f"/api/reports/{rid}/matrix", json={"id": "la", "xong": True}).status_code == 404
    assert c.get(f"/api/reports/{rid}/matrix.xlsx").content[:2] == b"PK"
    o = c.get(f"/api/reports/{rid}/own").json()
    assert o["tong_chu"] > 0 and re.search(r"\w", o["doan"][0]["text"])
