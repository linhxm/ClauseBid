"""Hỏi hồ sơ và các API VNPT, đi qua HTTP thật tới một máy chủ giả dựng theo tài liệu công bố."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from clausebid.core import vnpt
from clausebid.tender import ask, ingest

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data/public"


@pytest.fixture
def fake(monkeypatch):
    st = {"calls": [], "auth": [], "llm": {"khong_co": True}, "status": 200}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            st["calls"].append(self.path)
            st["auth"].append((self.headers["Authorization"], self.headers["Token-id"], self.headers["Token-key"]))
            b = json.loads(raw) if self.headers["Content-Type"].startswith("application/json") else {}
            st["last"] = b
            if self.path.startswith("/data-service/v1/chat/completions/"):
                out = {"choices": [{"message": {"content": json.dumps(st["llm"], ensure_ascii=False)}}]}
            elif self.path == "/data-service/vnptai-hackathon-embedding":
                out = {"data": [{"index": i, "embedding": [1.0, float("bảo hành" in t)]} for i, t in enumerate(b["input"])]}
            elif self.path == "/file-service/v1/addFile":
                out = {"message": "IDG-00000000", "object": {"hash": "idg/abc"}}
            elif self.path == "/rpa-service/aidigdoc/v1/ocr/scan-table":
                out = {"object": {"title": "Tên gói thầu: Mua máy bơm", "tables": [{"rows": [{"cells": [{"text": "Stt"}, {"text": "Hàng hóa"}]}, {"cells": [{"text": "1"}, {"text": "Bơm"}]}]}]}}
            elif self.path == "/tts-service/v2/standard":
                out = {"object": {"code": "pending", "text_id": "t1"}}
            elif self.path == "/tts-service/v1/check-status":
                out = {"object": {"code": "success", "playlist": [{"audio_link": "https://a.vnpt.vn/x.mp3"}]}}
            elif self.path == "/stt-service/v3/standard":
                out = {"object": {"transcript": "bảo đảm dự thầu bao nhiêu"}}
            else:
                out = {"object": {"sb": {"card_data": [{"text": json.dumps(st["llm"], ensure_ascii=False)}]}}}
            body = json.dumps(out).encode()
            self.send_response(st["status"])
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}"
    monkeypatch.setenv("VNPT_BASE", url)
    monkeypatch.setenv("VNPT_BOT_URL", url + "/v1/conversation")
    monkeypatch.setattr(vnpt.time, "sleep", lambda s: None)
    st["keys"] = lambda *names: [monkeypatch.setenv(f"VNPT_{n}_{k}", f"{n}-{k}") for n in names for k in ("TOKEN", "TOKEN_ID", "TOKEN_KEY")]
    yield st
    s.shutdown()


def test_every_service_follows_the_published_contract(fake):
    fake["keys"]("LLM", "EMBED", "READER", "VOICE")
    fake["llm"] = {"a": 1}
    assert vnpt.llm().ask_json("s", "u") == {"a": 1} and fake["calls"][-1].endswith("/vnptai-hackathon-large") and fake["last"]["model"] == "vnptai_hackathon_large"
    assert fake["auth"][-1] == ("Bearer LLM-TOKEN", "LLM-TOKEN_ID", "LLM-TOKEN_KEY")
    assert vnpt.embed(["bảo hành", "x"]) == [[1.0, 1.0], [1.0, 0.0]]
    assert vnpt.read_image(b"png") == "Tên gói thầu: Mua máy bơm\nStt | Hàng hóa\n1 | Bơm" and fake["last"]["file_hash"] == "idg/abc"
    assert vnpt.speak("xin chào") == "https://a.vnpt.vn/x.mp3" and vnpt.listen(b"RIFF") == "bảo đảm dự thầu bao nhiêu"
    assert {x["id"]: x["da_noi"] for x in vnpt.services()} == {"LLM": True, "EMBED": True, "READER": True, "VOICE": True, "BOT": False}


@pytest.mark.parametrize("code,text", [(401, "từ chối khóa"), (500, "mã 500")])
def test_errors_are_readable_and_never_show_the_key(fake, code, text):
    fake["keys"]("VOICE")
    fake["status"] = code
    with pytest.raises(vnpt.VnptError) as e:
        vnpt.speak("a")
    assert text in str(e.value) and "VOICE-TOKEN" not in str(e.value)


def test_no_key_means_no_call(fake):
    assert vnpt.llm() is None
    with pytest.raises(vnpt.VnptError, match="Chưa có khóa"):
        vnpt.read_image(b"x")
    assert not fake["calls"]


def test_offline_answer_opens_the_right_page(svc, fake):
    rid = svc.review(PUB / "pvsm.pdf")["id"]
    a = svc.ask(rid, "bao dam du thau bao nhieu tien")
    e = a["tra_loi"][0]["nguon"][0]["evidence"]
    assert "524.475.000 đồng" in a["tra_loi"][0]["cau"] and ingest.read_span(e["path"], e["page"], tuple(e["char"])) == e["value"] and e["page"] == 29
    assert a["may"] == "ngoại tuyến" and svc.ask(rid, "giá vàng hôm nay")["khong_co"] and not fake["calls"]


def test_model_sentences_need_a_real_quote(svc, fake):
    """Trích sai nguyên văn, bịa con số hoặc trỏ đoạn không có thì câu bị bỏ."""
    fake["keys"]("LLM")
    svc.llm = vnpt.llm()
    rid = svc.review(PUB / "pvsm.pdf")["id"]
    svc.llm = vnpt.llm()
    src = svc.desk(rid).passages("cam kết bảo hành hàng hóa", 1)[0]
    quote = " ".join(src["text"].split())[:60]
    fake["llm"] = {"tra_loi": [{"cau": "Nhà thầu phải cam kết bảo hành.", "doan": 1, "trich": quote}, {"cau": "Bảo hành 99 tháng.", "doan": 1, "trich": quote},
                               {"cau": "Bịa trích dẫn.", "doan": 1, "trich": "câu này không có trong hồ sơ"}, {"cau": "Sai đoạn.", "doan": 77, "trich": quote}, {"cau": "Đoạn âm.", "doan": -1, "trich": quote}]}
    a = svc.ask(rid, "cam kết bảo hành hàng hóa")
    assert [t["cau"] for t in a["tra_loi"]] == ["Nhà thầu phải cam kết bảo hành."] and a["bo"] == 4 and a["may"].startswith("vnptai")


def test_broken_model_falls_back_to_the_text(svc, fake):
    rid = svc.review(PUB / "pvsm.pdf")["id"]
    fake["keys"]("LLM", "EMBED")
    fake["status"], svc.llm = 500, vnpt.llm()
    a = svc.ask(rid, "bảo đảm dự thầu bao nhiêu tiền")
    assert "524.475.000" in a["tra_loi"][0]["cau"] and a["luu_y"] and a["may"] == "ngoại tuyến"


def test_ask_api(login, fake):
    c = login("viewer")
    rid = login("staff").post("/api/reports", files={"files": ("a.txt", "Tên gói thầu: Mua bơm\nGiá trị bảo đảm dự thầu: 30.000.000 đồng\n".encode())}).json()["id"]
    assert "30.000.000" in c.get(f"/api/reports/{rid}/ask", params={"q": "bảo lãnh dự thầu bao nhiêu"}).json()["tra_loi"][0]["cau"]
    assert c.get(f"/api/reports/{rid}/ask", params={"q": "a"}).status_code == 422 and "Mua bơm" in c.get(f"/api/reports/{rid}/brief").json()["text"]
    assert c.get(f"/api/reports/{rid}/brief.mp3").status_code == 503 and c.get(f"/api/reports/{rid}/suggest").json()
    assert c.get("/api/laws/search", params={"q": "sửa lỗi số học"}).json()[0]["dieu"] == "31"


def test_brief_has_only_known_facts(svc):
    t = ask.brief(svc.review(PUB / "hsyc.pdf"))
    assert "None" not in t and "Giá gói thầu" not in t
