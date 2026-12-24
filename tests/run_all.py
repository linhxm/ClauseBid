"""Chạy các bộ test song song, mỗi bộ một thư mục tạm riêng: python tests/run_all.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")        # cửa sổ lệnh Windows mặc định không in được tiếng Việt
here = Path(__file__).parent
runs = {f: subprocess.Popen([sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
                             f"--basetemp={Path(tempfile.mkdtemp()) / 't'}", str(f)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=here.parent)
        for f in sorted(here.glob("test_*.py"))}
bad = 0
for f, p in runs.items():
    out = p.communicate(timeout=300)[0].decode("utf-8", "replace").strip()
    bad |= p.returncode
    print(f"{f.name}: {out.splitlines()[-1] if not p.returncode else out[-5000:]}")
sys.exit(bad)
