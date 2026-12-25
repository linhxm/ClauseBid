"""Tài khoản, vai trò và phiên đăng nhập. Chỉ dùng thư viện chuẩn, dữ liệu nằm trong thư mục var."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from pathlib import Path

from ..tender.pipeline import replace_file

# Quyền là việc cụ thể, vai trò chỉ là một nhóm quyền. Máy chủ kiểm quyền; giao diện chỉ ẩn nút cho gọn.
PERMS = {
    "package.write": "Thêm gói, nhập thông tin, kiểm hồ sơ dự thầu", "package.decide": "Duyệt phát hiện", "package.delete": "Xóa gói thầu",
    "profile.write": "Sửa hồ sơ năng lực", "rule.draft": "Soạn luật kiểm", "rule.approve": "Duyệt luật kiểm, bổ sung văn bản", "user.manage": "Quản lý người dùng",
}
ROLES = {
    "admin": ("Quản trị", set(PERMS)),
    "approver": ("Người duyệt", set(PERMS) - {"user.manage"}),
    "staff": ("Nhân viên hồ sơ", {"package.write", "profile.write", "rule.draft"}),
    "viewer": ("Chỉ xem", set()),
}
COOKIE = "clausebid_session"
HOURS = 12
MIN_LEN = 10
_N = {"n": 2**14, "r": 8, "p": 1}


class AuthError(ValueError):
    pass


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, **_N).hex()


class Users:
    def __init__(self, var: Path):
        self.path, self.sessions_path = var / "users.json", var / "sessions.json"
        self.lock = threading.RLock()
        self.rows: dict[str, dict] = json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}
        self.sessions: dict[str, dict] = json.loads(self.sessions_path.read_text(encoding="utf-8")) if self.sessions_path.is_file() else {}
        self.fails: dict[tuple[str, str], list[float]] = {}

    # ---- lưu ----
    def _save(self) -> None:
        replace_file(self.path, json.dumps(self.rows, ensure_ascii=False, indent=1))

    def _save_sessions(self) -> None:
        now = time.time()
        self.sessions = {k: v for k, v in self.sessions.items() if v["het"] > now}
        replace_file(self.sessions_path, json.dumps(self.sessions))

    # ---- tài khoản ----
    @staticmethod
    def public(u: dict) -> dict:
        return {k: u[k] for k in ("username", "ten", "vai_tro", "khoa", "tao_luc", "phai_doi", "lan_cuoi")} | {
            "vai_tro_ten": ROLES[u["vai_tro"]][0], "quyen": sorted(ROLES[u["vai_tro"]][1])}

    def list(self) -> list[dict]:
        return [self.public(u) for u in sorted(self.rows.values(), key=lambda u: (u["khoa"], u["username"]))]

    def _set_password(self, u: dict, password: str) -> None:
        if len(password) < MIN_LEN:
            raise AuthError(f"Mật khẩu cần ít nhất {MIN_LEN} ký tự")
        if password.lower() in {u["username"], u["ten"].lower()} or len(set(password)) < 4:
            raise AuthError("Mật khẩu quá dễ đoán")
        salt = secrets.token_bytes(16)
        u |= {"salt": salt.hex(), "hash": _hash(password, salt)}

    def create(self, username: str, ten: str, vai_tro: str, password: str, must_change: bool = True) -> dict:
        username, ten = username.strip().lower(), " ".join(ten.split())
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,31}", username):
            raise AuthError("Tên đăng nhập gồm 3 đến 32 ký tự: chữ không dấu, số, dấu chấm, gạch ngang")
        if not ten:
            raise AuthError("Chưa điền họ tên")
        if vai_tro not in ROLES:
            raise AuthError("Vai trò không hợp lệ")
        with self.lock:
            if username in self.rows:
                raise AuthError("Tên đăng nhập đã có người dùng")
            u = {"username": username, "ten": ten, "vai_tro": vai_tro, "khoa": False, "phai_doi": must_change,
                 "tao_luc": dt.datetime.now().isoformat(timespec="seconds"), "lan_cuoi": ""}
            self._set_password(u, password)
            self.rows[username] = u
            self._save()
            return self.public(u)

    def setup(self, username: str, ten: str, password: str) -> dict:
        """Tài khoản quản trị đầu tiên. Chỉ làm được khi chưa có ai."""
        with self.lock:
            if self.rows:
                raise AuthError("Đã có tài khoản quản trị")
            return self.create(username, ten, "admin", password, must_change=False)

    def update(self, username: str, ten: str | None = None, vai_tro: str | None = None, khoa: bool | None = None, password: str | None = None) -> dict:
        with self.lock:
            if not (u := self.rows.get(username)):
                raise KeyError(username)
            new = dict(u)
            if ten is not None:
                if not (t := " ".join(ten.split())):
                    raise AuthError("Chưa điền họ tên")
                new["ten"] = t
            if vai_tro is not None:
                if vai_tro not in ROLES:
                    raise AuthError("Vai trò không hợp lệ")
                new["vai_tro"] = vai_tro
            if khoa is not None:
                new["khoa"] = khoa
            if password:
                self._set_password(new, password)
                new["phai_doi"] = True
            if not any(x["vai_tro"] == "admin" and not x["khoa"] for x in [new, *(v for k, v in self.rows.items() if k != username)]):
                raise AuthError("Phải còn ít nhất một tài khoản quản trị đang hoạt động")
            self.rows[username] = new
            self._save()
            if password or new["khoa"]:             # đổi mật khẩu hay khóa thì đăng xuất ngay ở mọi máy
                self.end_all(username)
            return self.public(new)

    def change_password(self, username: str, old: str, new: str, keep: str = "") -> None:
        with self.lock:
            u = self.rows[username]
            if not hmac.compare_digest(_hash(old, bytes.fromhex(u["salt"])), u["hash"]):
                raise AuthError("Mật khẩu hiện tại không đúng")
            if old == new:
                raise AuthError("Mật khẩu mới phải khác mật khẩu cũ")
            self._set_password(u, new)
            u["phai_doi"] = False
            self._save()
            self.end_all(username, keep)

    # ---- phiên ----
    def login(self, username: str, password: str, ip: str = "") -> str:
        username, now = username.strip().lower(), time.time()
        with self.lock:
            got = self.fails[(ip, username)] = [t for t in self.fails.get((ip, username), []) if now - t < 300]
            if len(got) >= 5:
                raise AuthError("Sai quá nhiều lần. Thử lại sau 5 phút")
            got.append(now)                     # tính trước khi kiểm, để gửi dồn nhiều lượt cùng lúc cũng bị chặn
            u = self.rows.get(username)
        ok = hmac.compare_digest(_hash(password, bytes.fromhex(u["salt"]) if u else b"0" * 16), u["hash"] if u else "0" * 128)
        if not (ok and u) or u["khoa"]:         # cùng một câu cho mọi trường hợp, không để lộ tài khoản nào có thật
            raise AuthError("Sai tên đăng nhập hoặc mật khẩu")
        with self.lock:
            self.fails.pop((ip, username), None)
            return self.start(username)

    def start(self, username: str) -> str:
        token = secrets.token_urlsafe(32)
        with self.lock:                         # chỉ lưu hash của mã phiên, lộ tệp cũng không dùng lại được
            self.sessions[hashlib.sha256(token.encode()).hexdigest()] = {"u": username, "het": time.time() + HOURS * 3600}
            self._save_sessions()
            self.rows[username]["lan_cuoi"] = dt.datetime.now().isoformat(timespec="seconds")
            self._save()
        return token

    def who(self, token: str | None) -> dict | None:
        s = self.sessions.get(hashlib.sha256((token or "").encode()).hexdigest())
        u = self.rows.get(s["u"]) if s and s["het"] > time.time() else None
        return u if u and not u["khoa"] else None

    def end(self, token: str | None) -> None:
        with self.lock:
            self.sessions.pop(hashlib.sha256((token or "").encode()).hexdigest(), None)
            self._save_sessions()

    def end_all(self, username: str, keep: str = "") -> None:
        k = hashlib.sha256(keep.encode()).hexdigest() if keep else ""
        self.sessions = {h: s for h, s in self.sessions.items() if s["u"] != username or h == k}
        self._save_sessions()


def can(u: dict | None, perm: str) -> bool:
    return bool(u) and perm in ROLES[u["vai_tro"]][1]
