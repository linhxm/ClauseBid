"""Đọc HSMT thật, kho luật toàn văn và các kiểm về con số."""
import datetime as dt
import hashlib
from pathlib import Path

import pytest
import yaml

from clausebid.core.budget import Budget
from clausebid.core.gate import Gate
from clausebid.core.search import Index
from clausebid.tender import checks, extract, ingest, laws, rules

ROOT = Path(__file__).resolve().parents[1]
HEAD = "Tên gói thầu: Mua sắm vật tư\nNgày phát hành HSMT: 01/12/2026\nThời điểm đóng thầu: 25/12/2026\nGiá gói thầu: 2.000.000.000 đồng\nChương III. TIÊU CHUẨN ĐÁNH GIÁ\n"


def run(tmp_path, body, head=HEAD):
    f = tmp_path / "a.txt"
    f.write_text(head + body + "\n", encoding="utf-8")
    p = extract.parse(ingest.load(f))
    return p, {c.checks["rule"]: c for c in checks.run_checks(p, laws.LawTable.load(), Gate(None, ingest.read_span, Budget(60, 5)))}


def contract(v):
    return f"Nhà thầu đã hoàn thành tối thiểu 01 hợp đồng tương tự, có quy mô (giá trị) tối thiểu: {v} VND."


@pytest.mark.parametrize("body,want,verdict", [
    (contract("1.000.000.000"), None, None), (contract("1.400.000.000"), "D5-HDTT-QUYMO", "REVIEW"), (contract("1.000.000.000.000"), "D5-HDTT-QUYMO", "CONFIRMED"),
    ("Yêu cầu về nguồn lực tài chính cho gói thầu: giá trị tối thiểu: 600.000.000 VND.", None, None),
    ("Yêu cầu về nguồn lực tài chính cho gói thầu: giá trị tối thiểu: 6.000.000.000 VND.", "D6-NGUONLUC", "CONFIRMED"),
    ("Doanh thu bình quân 03 năm gần nhất tối thiểu là 3.000.000.000 đồng.", None, None),
    ("Doanh thu bình quân 03 năm gần nhất tối thiểu là 9.000.000.000 đồng.", "D7-DOANHTHU", "REVIEW"),
    ("Giá trị bảo đảm dự thầu: 30.000.000 đồng.", None, None), ("Giá trị bảo đảm dự thầu: 60.000.000 đồng.", "D8-MUC-BAODAM", "CONFIRMED"),
    ("Thời hạn hiệu lực của HSDT là 90 ngày.\nThời gian có hiệu lực của bảo đảm dự thầu: 120 ngày.", None, None),
    ("Thời hạn hiệu lực của HSDT là 90 ngày.\nThời gian có hiệu lực của bảo đảm dự thầu: 150 ngày.", "D9-HIEULUC-BAODAM", "CONFIRMED")])
def test_numbers_against_price(tmp_path, body, want, verdict):
    p, got = run(tmp_path, body)
    assert p.gia == 2_000_000_000 and set(got) == ({want} if want else set())
    if want:
        assert got[want].verdict == verdict and got[want].checks["goi_y"]


def test_long_package_lowers_the_finance_formula(tmp_path):
    body = "Thời gian thực hiện gói thầu: 24 tháng\nYêu cầu về nguồn lực tài chính cho gói thầu: giá trị tối thiểu: 600.000.000 VND."
    p, got = run(tmp_path, body)
    assert p.thoi_gian == 24 and "250.000.000" in got["D6-NGUONLUC"].condition


def test_every_quote_is_in_the_full_text(svc):
    """Căn cứ của mọi luật kiểm phải có nguyên văn trong toàn văn đã nạp."""
    flat = lambda s: " ".join(s.lower().split())        # noqa: E731
    for r in rules.load_rules():
        assert flat(r.can_cu["trich"]) in flat(svc.article(r.can_cu["van_ban_id"], r.can_cu["dieu"])), r.id
    art = flat(svc.article("22/2023/QH15", "14"))
    assert "cộng thêm 30 ngày" in art and "từ 1% đến 1,5% giá gói thầu" in art and "từ 1,5% đến 3% giá gói thầu" in art


@pytest.mark.parametrize("id_,n", [("22/2023/QH15", 96), ("214/2025/NĐ-CP", 146), ("60/2026/QH16", 59), ("79/2025/TT-BTC", 35), ("217/2026/NĐ-CP", 76)])
def test_full_texts_have_every_article(svc, id_, n):
    assert {str(i) for i in range(1, n + 1)} <= set(laws.split_articles(svc.law_text(id_)))


@pytest.mark.parametrize("q,want", [("giấy phép bán hàng của nhà sản xuất", ("214/2025/NĐ-CP", "26", "12")), ("hiệu lực bảo đảm dự thầu cộng thêm 30 ngày", ("22/2023/QH15", "14", "5")),
                                    ("thoi gian co hieu luc cua bao dam du thau cong them 30 ngay", ("22/2023/QH15", "14", "5")), ("sửa lỗi số học", ("214/2025/NĐ-CP", "31", "1"))])
def test_law_search_finds_the_clause(svc, q, want):
    got = [(x["van_ban_id"], x["dieu"], x["khoan"]) for x in svc.find_law(q, dt.date(2026, 12, 24), 3)]
    assert want in got, got


def test_law_search_respects_the_date(svc):
    ids = lambda d: {x["van_ban_id"] for x in svc.find_law("bảo đảm dự thầu", d, 20)}      # noqa: E731
    assert "60/2026/QH16" not in ids(dt.date(2026, 12, 1)) and "22/2023/QH15" not in ids(dt.date(2027, 3, 1)) and "60/2026/QH16" in ids(dt.date(2027, 3, 1))


def test_index_is_stable_and_ignores_unknown_words():
    ix = Index(["bảo đảm dự thầu", "doanh thu bình quân", ""])
    assert ix.search("doanh thu")[0][0] == 1 and ix.search("xyzt") == [] and ix.search("bảo đảm") == ix.search("bảo đảm")


def test_real_files_are_the_published_ones():
    for x in yaml.safe_load((ROOT / "data/public/sources.yaml").read_text(encoding="utf-8"))["tep"]:
        assert hashlib.sha256((ROOT / "data/public" / x["tep"]).read_bytes()).hexdigest() == x["sha256"] and x["nguon"].startswith("https://")


def test_real_tender_table_is_read(svc):
    """Bảng năng lực ngắt trang, có chữ cột bên xen giữa."""
    r = svc.review(ROOT / "data/public/pvsm.pdf")
    v = {q["loai"]: q["gia_tri"] for q in r["yeu_cau"]}
    assert (v["bao_dam_gia_tri"], v["bao_dam_ngay"], v["hsdt_ngay"], v["doanh_thu"], v["hop_dong_tt"]) == (524475000, 120, 90, 48562500000, 17500000000)
    assert r["goi"]["loai"] == "hang_hoa" and not r["phat_hien"]


def test_broken_font_is_reported_not_guessed(svc):
    r = svc.review(ROOT / "data/public/hsyc.pdf")
    assert any("phông chữ lỗi" in w for w in r["canh_bao"]) and not [q for q in r["yeu_cau"] if q["loai"] in ("hsdt_ngay", "bao_dam_gia_tri")]


def test_one_demand_over_two_pages_is_one_finding(svc):
    r = svc.review(ROOT / "data/public/vista-phanmem.pdf")
    assert [c["checks"]["rule"] for c in r["phat_hien"]] == ["HSMT-GIAYPHEP-BANHANG"] and len(r["phat_hien"][0]["evidence"]) == 2


@pytest.mark.parametrize("answer, label, want", [("YES", "SUPPORTED", {"UNCERTAIN"}), ("YES", "UNSUPPORTED", {"UNCERTAIN"}), ("NO", "SUPPORTED", set())])
def test_model_finds_new_wording_and_contradiction_goes_to_a_person(tmp_path, answer, label, want):
    """Câu lấy từ hồ sơ mời thầu thật mà quy tắc bỏ sót. Hai bước của mô hình trái ý nhau thì người xem quyết định, không lặng lẽ bỏ."""
    from clausebid.core.llm import Gateway
    asked = []

    class Said(Gateway):
        def _post(self, messages, model, timeout):
            if "phân loại điều khoản" in messages[0]["content"]:
                return '{"chon":[]}'
            asked.append(messages[1]["content"])
            return f'{{"answer":"{answer}","exception_hit":"NL1","confidence":0.95,"label":"{label}"}}'

    f = tmp_path / "h.txt"
    f.write_text("Đối với mỗi loại thiết bị dự kiến huy động, có tối thiểu 50% số lượng thuộc sở hữu của nhà thầu.", encoding="utf-8")
    p, llm, rs, table = extract.parse(ingest.load(f)), Said("http://x", "k", ["m"]), rules.load_rules(), laws.LawTable.load()
    assert not rules.run_rules(p, rs, table, Gate(None, ingest.read_span, Budget(60, 5)))[0]
    got = rules.run_rules(p, rs, table, Gate(llm, ingest.read_span, Budget(60, 5)), llm)[0]
    assert {c.verdict for c in got if c.checks["rule"] == "HSMT-SOHUU-THIETBI"} == want
    assert "VÍ DỤ VI PHẠM" in asked[0] and "VÍ DỤ HỢP LỆ" in asked[0]


@pytest.mark.parametrize("answer, label", [("NO", "SUPPORTED"), ("YES", "UNSUPPORTED"), ("exception", "SUPPORTED")])
def test_model_cannot_delete_what_a_rule_already_proved(tmp_path, answer, label):
    """Mô hình bất đồng thì phát hiện chuyển sang cần người xem, không biến mất."""
    from clausebid.core.llm import Gateway

    class Said(Gateway):
        def __init__(self):
            super().__init__("http://x", "k", ["m"])

        def _post(self, messages, model, timeout):
            if "phân loại điều khoản" in messages[0]["content"]:
                return '{"chon":[]}'
            if "đúng một luật kiểm" in messages[0]["content"]:
                ex = next(e["id"] for r in rs if r.id == "HSMT-SOHUU-THIETBI" for e in r.ngoai_le)
                return f'{{"exception_hit":"{ex}","answer":"NO","confidence":1}}' if answer == "exception" else f'{{"exception_hit":null,"answer":"{answer}","confidence":1}}'
            return f'{{"label":"{label}","answer":"NO"}}'

    rs = rules.load_rules()
    f = tmp_path / "h.txt"
    f.write_text("Máy đào và xe lu phải thuộc sở hữu của nhà thầu.", encoding="utf-8")
    p, llm = extract.parse(ingest.load(f)), Said()
    got = rules.run_rules(p, rs, laws.LawTable.load(), Gate(llm, ingest.read_span, Budget(60, 5)), llm)[0]
    c = next(c for c in got if c.checks["rule"] == "HSMT-SOHUU-THIETBI")
    assert c.verdict == "UNCERTAIN" and "mô hình cho là không vi phạm" in c.reason
