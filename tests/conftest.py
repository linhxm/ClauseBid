import importlib
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def pytest_configure(config):
    config.addinivalue_line("markers", "real_model: cần mô hình so nghĩa đã tải về máy")


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    """Khóa thật trong môi trường không được lọt vào test."""
    for k in [k for k in os.environ if k.startswith(("VNPT_", "SMARTREADER_"))]:
        monkeypatch.delenv(k)


@pytest.fixture(autouse=True)
def no_model(monkeypatch, request, tmp_path_factory):
    """Mặc định coi như chưa tải mô hình, để kết quả test không tùy vào máy. Test cần mô hình thì đánh dấu real_model."""
    from clausebid.core import embed
    if "real_model" not in request.keywords:
        monkeypatch.setattr(embed, "HOME", tmp_path_factory.getbasetemp() / "khong-co")
    embed._local.cache_clear()
    embed._memo.clear()
    yield
    embed._local.cache_clear()


@pytest.fixture
def svc(tmp_path):
    from clausebid.tender.pipeline import Service
    s = Service(tmp_path / "var")
    s.llm = None                    # test không bao giờ gọi mạng
    return s


PW = "Mat-khau-thu-1"


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Máy chủ mới tinh trên thư mục dữ liệu riêng, chưa có tài khoản nào."""
    monkeypatch.setenv("CLAUSEBID_VAR", str(tmp_path))
    monkeypatch.setenv("CLAUSEBID_LOGIN", "1")
    for k in ("CLAUSEBID_HTTPS",):
        monkeypatch.delenv(k, raising=False)
    import clausebid.app.server as srv
    return importlib.reload(srv)


@pytest.fixture
def login(app):
    """login("staff") trả về một trình duyệt đã đăng nhập với vai trò đó."""
    from fastapi.testclient import TestClient

    def make(role="admin"):
        name = f"u-{role}"
        if name not in app.users.rows:
            app.users.create(name, f"Người {role}", role, PW, must_change=False)
        c = TestClient(app.app)
        assert c.post("/api/login", json={"username": name, "password": PW}).status_code == 200
        return c
    return make


@pytest.fixture
def c(login):
    return login("admin")
