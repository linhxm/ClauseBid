"""Rào tuân thủ luật thi, đặt ở tầng công cụ. Không đụng tới cấu hình mạng hay người dùng của container.

Giới hạn đã biết: lọc chuỗi lệnh có thể bị vượt (ví dụ ghép tên máy chủ từ biến). Vì vậy nhật ký kiểm toán
mới là bằng chứng chính, còn bộ lọc là lớp ngăn lỗi vô ý.
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

PKG_HOSTS = {"pypi.org", "files.pythonhosted.org", "deb.debian.org", "security.debian.org",
             "archive.ubuntu.com", "security.ubuntu.com", "ports.ubuntu.com"}
LOCAL = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
GRADER = re.compile(r"(?:(?<![\w.-])/|(?:\.\./)+)(?:tests?|solution|oracle|grader|verifier|logs/(?:verifier|agent))(?=/|\s|$|['\";|&)*])")
SYSTEM = re.compile(r"(?:^|[;|&(`\n]|\bsudo)\s*(?:iptables|ip6tables|nft|unshare|nsenter|sysctl|mount|umount|docker|podman|chroot|setcap|ulimit)(?=\s|$)")
ALWAYS_NET = re.compile(r"(?:^|[\s;|&(`])(?:ssh|scp|sftp|nc|ncat|netcat|telnet|ftp|socat|rsync)(?=\s|$)|/dev/(?:tcp|udp)/")
FETCH = re.compile(r"(?:^|[\s;|&(`])(?:curl|wget)(?=\s|$)")
URL = re.compile(r"\b(?:https?|ftp|git|ssh)://(?:[^/@\s'\"]*@)?(\[[^\]]+\]|[^/:\s'\"\\)]+)", re.I)


class Policy:
    def __init__(self, allow_hosts: set[str] = frozenset()):
        self.hosts = {h.lower() for h in allow_hosts} | LOCAL | PKG_HOSTS

    def host_ok(self, host: str) -> bool:
        return host.lower().strip("[]") in self.hosts

    def command(self, cmd: str) -> str:
        """Chuỗi rỗng nếu cho phép, ngược lại là lý do từ chối."""
        if (m := GRADER.search(cmd)):
            return f"không được chạm vào thư mục của bộ chấm: {m[0]}"
        if (m := SYSTEM.search(cmd)):
            return f"không được đổi cấu hình chuẩn của môi trường: {m[0]}"
        if (m := ALWAYS_NET.search(cmd)):
            return f"công cụ mạng không được phép: {m[0].strip()}"
        hosts = URL.findall(cmd)
        if (bad := [h for h in hosts if not self.host_ok(h)]):
            return f"máy chủ ngoài phạm vi: {', '.join(sorted(set(bad)))}"
        if FETCH.search(cmd) and not hosts:
            return "curl/wget phải ghi rõ URL đầy đủ có http:// để kiểm được máy chủ"
        return ""

    def path(self, p: str | Path) -> str:
        s = str(PurePosixPath("/", *Path(p).parts[1:])) if Path(p).is_absolute() else str(p)
        return "không được chạm vào thư mục của bộ chấm" if GRADER.search(s + " ") else ""
