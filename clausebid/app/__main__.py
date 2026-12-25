import getpass
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn


def load_env(path: Path = Path(".env")) -> None:
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.strip().startswith("#"):
                os.environ.setdefault(k.strip(), v.strip())


load_env()                  # phải trước khi server tạo Service
from .server import LOGIN, app, svc     # noqa: E402

if len(sys.argv) == 3 and sys.argv[1] == "reset-password":      # quản trị quên mật khẩu: đặt lại ngay trên máy chạy ClauseBid
    from .server import users
    try:
        users.update(sys.argv[2], password=getpass.getpass("Mật khẩu tạm, ít nhất 10 ký tự: "))
        sys.exit("Đã đặt lại. Khởi động lại ClauseBid rồi đăng nhập bằng mật khẩu tạm.")
    except (KeyError, ValueError) as e:
        sys.exit(f"Không đặt lại được: {e}")

if len(sys.argv) == 3 and sys.argv[1] == "create-admin":        # tài khoản đầu tiên khi chạy trên máy chủ, nơi không mở được trang thiết lập
    from .server import users
    try:
        users.setup(sys.argv[2], sys.argv[2], getpass.getpass("Mật khẩu, ít nhất 10 ký tự: "))
        sys.exit("Đã tạo tài khoản quản trị. Khởi động lại ClauseBid rồi đăng nhập.")
    except ValueError as e:
        sys.exit(f"Không tạo được: {e}")


def watch() -> None:
    """Mỗi giờ xem đã tới lượt cập nhật chưa. Mất mạng thì bỏ qua lượt đó, dữ liệu cũ vẫn dùng được."""
    time.sleep(20)
    while True:
        try:
            if svc.feed.due():
                svc.feed.update(svc.laws)
        except Exception as e:          # luồng nền không được làm dừng ứng dụng
            print(f"Chưa cập nhật được nguồn công khai: {type(e).__name__}")
        time.sleep(3600)


if os.getenv("CLAUSEBID_OFFLINE") != "1":
    threading.Thread(target=watch, daemon=True).start()
host, port = os.getenv("CLAUSEBID_HOST", "127.0.0.1") if LOGIN else "127.0.0.1", int(os.getenv("PORT", "8010"))
if os.getenv("CLAUSEBID_BROWSER", "1") == "1":
    webbrowser.open(f"http://127.0.0.1:{port}")
uvicorn.run(app, host=host, port=port, log_level="warning", proxy_headers=False)
