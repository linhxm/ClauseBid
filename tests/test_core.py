import os
import random
import time

import pytest

from clausebid.core.gate import Gate
from clausebid.core.ledger import Claim, Evidence, sha_file
from clausebid.core.llm import Gateway, LLMError, ModelNotAllowed, parse_json
from clausebid.core.textvi import MONEY, money_value, number_to_words, rx, words_to_number
from clausebid.core.trace import Trace, verify_chain
from clausebid.tender.ingest import read_span


@pytest.mark.parametrize("text,val", [
    ("Hai tỷ năm trăm triệu đồng", 2_500_000_000), ("Hai tỷ, năm triệu đồng chẵn", 2_005_000_000),
    ("hai tỉ rưỡi", 2_500_000_000), ("một nghìn hai trăm tỷ đồng", 1_200_000_000_000),
    ("năm trăm bốn mươi triệu", 540_000_000), ("một trăm linh năm nghìn", 105_000), ("mười lăm triệu", 15_000_000),
    ("abc triệu", None), ("", None)])
def test_words(text, val):
    assert words_to_number(text) == val


def test_words_roundtrip():
    rnd = random.Random(1)
    for n in [0, 1, 10, 15, 21, 101, 1_000_001] + [rnd.randrange(1, 10**12) for _ in range(5000)]:
        assert words_to_number(number_to_words(n)) == n


@pytest.mark.parametrize("text,val", [
    ("2.500.000.000 đồng", 2_500_000_000), ("2,5 tỷ đồng", 2_500_000_000), ("540 triệu đồng", 540_000_000),
    ("1.200 tỷ đồng", 1_200_000_000_000), ("115,433 tỷ đồng", 115_433_000_000), ("2.500.000.000 VNĐ", 2_500_000_000)])
def test_money(text, val):
    assert money_value(MONEY.search(text)) == val


def test_rx_optional_space():
    assert rx("a ?: b").search("a: b") and rx("a ?: b").search("a  :\n b")


class Fake(Gateway):
    """Mô hình giả cho test. votes: trả lời theo từng mô hình."""
    def __init__(self, label="SUPPORTED", votes=("YES", "YES", "YES")):
        super().__init__("http://x", "k", ["m1", "m2", "m3"])
        self.label, self.votes, self.calls = label, dict(zip(self.models, votes)), []

    def _post(self, messages, model, timeout):
        self.calls.append((model, messages))
        if "ĐOẠN TRÍCH và KẾT LUẬN" in messages[0]["content"]:
            return f'{{"label":"{self.label}"}}'
        return f'{{"answer":"{self.votes[model]}"}}'


@pytest.fixture
def doc(tmp_path):
    p = tmp_path / "d.txt"
    p.write_text("Nhà thầu có hợp đồng tương tự tại tỉnh A.", encoding="utf-8")
    return p


def ev(p, a=0, b=8, value=None, **k):
    return Evidence("span", str(p), k.pop("sha", sha_file(p)), read_span(str(p), 1, (a, b)) if value is None else value,
                    page=1, char=(a, b), **k)


# ---- bộ đối kháng tầng tất định: phải từ chối 100% ----
@pytest.mark.parametrize("case", ["bia", "sai_vi_tri", "hash_khac", "mat_tep", "neo_trong", "khong_bang_chung", "tep_bi_sua"])
def test_adversarial_input(doc, case):
    good = ev(doc)
    evs = {"bia": [ev(doc, value="câu bịa ra")], "sai_vi_tri": [ev(doc, 5, 13, value=good.value)],
           "hash_khac": [ev(doc, sha="0" * 64)], "mat_tep": [Evidence("span", "khong/co.txt", "0" * 64, "x", page=1, char=(0, 1))],
           "neo_trong": [ev(doc, 900, 950)], "khong_bang_chung": [], "tep_bi_sua": [good]}[case]
    if case == "tep_bi_sua":
        doc.write_text("nội dung khác hẳn", encoding="utf-8")
    c = Gate(None, read_span).judge(Claim("x", "k", evs, kind="deterministic"))
    assert c.verdict == "REJECTED", c.reason


@pytest.mark.parametrize("case", ["cu", "rong", "ngoai"])
def test_adversarial_output(tmp_path, case):
    out = tmp_path / "out"
    out.mkdir()
    p = (tmp_path if case == "ngoai" else out) / "r.txt"
    p.write_text("" if case == "rong" else "x", encoding="utf-8")
    start = time.time() - 1
    if case == "cu":
        os.utime(p, (start - 100, start - 100))
    c = Gate(None, read_span, started_at=start, output_dir=out).judge(
        Claim("x", "k", [Evidence("file", str(p), sha_file(p), role="output")], kind="deterministic"))
    assert c.verdict == "REJECTED"


def test_old_input_is_fine(doc):
    """HSMT luôn có từ trước khi chạy; luật 'phải mới' chỉ áp cho output."""
    os.utime(doc, (1, 1))
    assert Gate(None, read_span, started_at=time.time()).judge(Claim("x", "k", [ev(doc)], kind="deterministic")).verdict == "CONFIRMED"


@pytest.mark.parametrize("label,votes,high,want", [
    ("SUPPORTED", "YYY", False, "REVIEW"), ("SUPPORTED", "YNN", True, "UNCERTAIN"), ("SUPPORTED", "YYN", True, "REVIEW"),
    ("PARTIAL", "YYN", False, "REVIEW"), ("PARTIAL", "YNN", False, "UNCERTAIN"), ("UNSUPPORTED", "YYY", True, "REJECTED")])
def test_decision_table(doc, label, votes, high, want):
    f = Fake(label, ["YES" if v == "Y" else "NO" for v in votes])
    c = Gate(f, read_span).judge(Claim("x", "k", [ev(doc)], high_impact=high))
    assert c.verdict == want
    voted = {m for m, msgs in f.calls if "CÂU HỎI" in msgs[1]["content"]}
    assert len(voted) == (3 if (high or label == "PARTIAL") and label != "UNSUPPORTED" else 0)


def test_unverified_basis_never_confirmed(doc):
    assert Gate(None, read_span).judge(Claim("x", "k", [ev(doc)], kind="deterministic"), basis_verified=False).verdict == "UNCERTAIN"


def test_model_allowlist():
    with pytest.raises(ModelNotAllowed):
        Fake().chat([], model="gpt-ngoai-danh-sach")


def test_parse_json():
    assert parse_json('Đây:\n```json\n{"a": {"b": 1}}\n```') == {"a": {"b": 1}}
    assert parse_json("không có gì") is None and parse_json("{hỏng") is None


def test_gateway_error_is_reported(monkeypatch):
    g = Gateway("http://127.0.0.1:9", "k", ["m"], timeout=1)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    with pytest.raises(LLMError):
        g.chat([{"role": "user", "content": "x"}])


def test_trace_chain(tmp_path):
    t = Trace(tmp_path / "a.jsonl")
    for i in range(3):
        t.log("e", v=i)
    assert verify_chain(t.path)
    t.path.write_text(t.path.read_text(encoding="utf-8").replace('"v": 1', '"v": 9'), encoding="utf-8")
    assert not verify_chain(t.path)
