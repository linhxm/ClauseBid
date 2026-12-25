"""Nhánh CÓ mô hình, đi qua HTTP thật tới một gateway giả theo đặc tả đang giả định."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from clausebid.core.llm import Gateway
from clausebid.tender.pipeline import Service

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = [{"loai": "json_keys", "mo_ta": "có khóa tong", "path": "output/kq.json", "keys": ["tong"]}]
STEPS = [{"tool": "bash", "cmd": "cat so.txt"}, {"tool": "finish"}, {"tool": "write", "path": "output/kq.json", "content": '{"tong": 6}'}, {"tool": "finish"}]


@pytest.fixture
def gw():
    seen = {"models": [], "auth": set(), "agent": 0, "vote": {"m1": "YES", "m2": "YES", "m3": "NO"}, "label": "SUPPORTED"}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            s, m = b["messages"][0]["content"], b["model"]
            seen["models"].append(m)
            seen["auth"].add(self.headers["Authorization"])
            if s.startswith("Bạn phân loại"):
                out = {"chon": seen.get("route", [])} if seen.get("route") != "hỏng" else {"sai": 1}
            elif s.startswith("Bạn rà soát"):
                out = {"exception_hit": None, "answer": "YES", "confidence": 0.9}
            elif s.startswith("Bạn là người kiểm chứng"):
                out = {"label": seen["label"]}
            elif s.startswith("Bạn đọc hồ sơ"):
                out = {"answer": seen["vote"][m]}
            elif s.startswith("Bạn đọc đề bài"):
                out = {"dieu_kien": CONTRACT}
            else:
                out = STEPS[min(seen["agent"], len(STEPS) - 1)]
                seen["agent"] += 1
            text = f"<action>{json.dumps(out)}</action>" if "tool" in out else json.dumps(out)
            body = json.dumps({"choices": [{"message": {"content": text}}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/v1", seen
    s.shutdown()


@pytest.mark.parametrize("label,vote3,want", [("SUPPORTED", "YES", "REVIEW"), ("SUPPORTED", "2NO", "UNCERTAIN"), ("UNSUPPORTED", "YES", "UNCERTAIN")])       # hai bước trái ý: người xem, không bỏ im lặng
def test_track1_online(gw, tmp_path, label, vote3, want):
    url, seen = gw
    seen["label"] = label
    if vote3 == "2NO":
        seen["vote"]["m2"] = "NO"
    r = Service(tmp_path, Gateway(url, "khoa", ["m1", "m2", "m3"])).review(ROOT / "data/samples/01-road-a.pdf")
    got = {c["verdict"] for c in r["phat_hien"] if c["checks"]["rule"] == "HSMT-HDTT-DIABAN"}
    assert got == {want} and seen["auth"] == {"Bearer khoa"}
    assert set(seen["models"]) == ({"m1", "m2", "m3"} if label == "SUPPORTED" else {"m1"})


def test_model_can_nominate_what_keywords_miss(gw, tmp_path):
    """Câu không chứa từ khóa nào của luật nhãn hiệu vẫn tới được bước xét; đề cử bậy thì bị bỏ."""
    url, seen = gw
    f = tmp_path / "a.txt"
    f.write_text("Hệ thống phải sử dụng đúng bộ lưu điện Voltanix VX-3000.", encoding="utf-8")
    llm = Gateway(url, "khoa", ["m1", "m2", "m3"])
    assert Service(tmp_path / "v0", llm).review(f)["phat_hien"] == []
    seen["route"] = [{"dieu_khoan": 0, "luat": "HSMT-NHANHIEU"}, {"dieu_khoan": 99, "luat": "HSMT-NHANHIEU"}, {"dieu_khoan": 0, "luat": "BIA"}]
    r = Service(tmp_path / "v1", llm).review(f)
    assert [c["checks"]["rule"] for c in r["phat_hien"]] == ["HSMT-NHANHIEU"] and r["thong_ke"]["mo_hinh_de_cu"] == 1
    seen["route"] = "hỏng"
    assert any("1 lô" in w for w in Service(tmp_path / "v2", llm).review(f)["canh_bao"])


def test_track2_cli(gw, tmp_path):
    url, _ = gw
    app = tmp_path / "app"
    app.mkdir()
    (app / "so.txt").write_text("1\n2\n3\n")
    (tmp_path / "de.txt").write_text("Tính tổng các số trong so.txt, ghi vào output/kq.json khóa tong.", encoding="utf-8")
    env = os.environ | {"VNPT_GATEWAY_URL": url, "VNPT_API_KEY": "khoa", "VNPT_MODELS": "m1,m2,m3", "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT)}
    p = subprocess.run([sys.executable, "-m", "clausebid.harness", "--task", str(tmp_path / "de.txt"), "--workdir", str(app),
                        "--out", str(app / "output"), "--log", str(tmp_path / "log")], env=env, capture_output=True, timeout=60)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    r = json.loads(p.stdout)
    assert r["status"] == "XONG" and r["false_done_blocked"] == 1 and json.loads((app / "output/kq.json").read_text()) == {"tong": 6}
    assert "khoa" not in (tmp_path / "log/audit.jsonl").read_text(encoding="utf-8").replace("khóa", "")
