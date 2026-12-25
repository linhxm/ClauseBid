"""Bộ công cụ nhỏ cho agent: bash, read, write. Mọi lời gọi đều qua Policy và vào nhật ký."""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

from ..core.trace import Trace
from .policy import Policy

SECRET = ("KEY", "TOKEN", "SECRET", "PASSWORD")


def find_bash() -> str:
    if (b := os.getenv("CLAUSEBID_BASH")):
        return b
    if os.name == "nt":     # tránh bash.exe của WSL trong System32
        if (git := shutil.which("git")):
            for up in Path(git).resolve().parents:
                if (up / "bin" / "bash.exe").is_file():
                    return str(up / "bin" / "bash.exe")
    return shutil.which("bash") or "/bin/sh"


def clip(s: str, n: int = 6000) -> str:
    return s if len(s) <= n else f"{s[:n // 2]}\n…[cắt {len(s) - n} ký tự]…\n{s[-n // 2:]}"


class Tools:
    def __init__(self, workdir: str | Path, policy: Policy, trace: Trace):
        self.cwd, self.policy, self.trace, self.bash_path = Path(workdir).resolve(), policy, trace, find_bash()

    def call(self, name: str, args: dict, max_s: float = 60) -> tuple[bool, str]:
        t = time.monotonic()
        fn = {"bash": self.bash, "read": self.read, "write": self.write}.get(name)
        try:
            ok, out = fn(args, max_s) if fn else (False, f"Không có công cụ “{name}”. Dùng bash, read, write hoặc finish.")
        except (OSError, KeyError, TypeError, ValueError, UnicodeError) as e:
            ok, out = False, f"Lỗi gọi công cụ: {type(e).__name__}: {e}"
        self.trace.log("tool", name=name, args={k: clip(str(v), 1500) for k, v in args.items()}, ok=ok,
                       out=clip(out, 1500), s=round(time.monotonic() - t, 3))
        return ok, clip(out)

    def bash(self, a: dict, max_s: float) -> tuple[bool, str]:
        cmd = str(a["cmd"])
        if (why := self.policy.command(cmd)):
            return False, f"BỊ CHẶN: {why}"
        limit = max(1.0, min(float(a.get("timeout", 60)), max_s))
        env = {k: v for k, v in os.environ.items() if not any(s in k.upper() for s in SECRET)}
        kw = {} if os.name == "nt" else {"start_new_session": True}
        p = subprocess.Popen([self.bash_path, "-c", cmd], cwd=self.cwd, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
        try:
            out, _ = p.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            self._kill(p)
            return False, f"Quá {limit:g} giây, đã dừng lệnh. Chạy nền nếu là dịch vụ, hoặc chia nhỏ."
        return p.returncode == 0, f"[exit {p.returncode}]\n{out.decode('utf-8', 'replace')}"

    @staticmethod
    def _kill(p: subprocess.Popen) -> None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        try:
            p.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            pass

    def resolve(self, path: str) -> Path:
        p = Path(path)
        p = (p if p.is_absolute() else self.cwd / p).resolve()
        if (why := self.policy.path(path) or self.policy.path(p)):
            raise ValueError(why)
        return p

    def read(self, a: dict, _: float) -> tuple[bool, str]:
        lines = self.resolve(a["path"]).read_text(encoding="utf-8", errors="replace").splitlines()
        s, n = max(1, int(a.get("start", 1))), int(a.get("lines", 200))
        return True, f"[{len(lines)} dòng]\n" + "\n".join(lines[s - 1:s - 1 + n])

    def write(self, a: dict, _: float) -> tuple[bool, str]:
        p = self.resolve(a["path"])
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp~")
        tmp.write_text(str(a["content"]), encoding="utf-8", newline="\n")
        tmp.replace(p)          # hết giờ giữa chừng thì tệp cũ vẫn nguyên
        return True, f"Đã ghi {p.stat().st_size} byte vào {p}"
