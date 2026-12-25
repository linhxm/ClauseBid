"""python -m clausebid.harness --task de.txt --workdir /app --out /app/output --log /tmp/clausebid-log"""
import argparse
import json
import sys
from pathlib import Path

from ..core.budget import Budget
from ..core.llm import Gateway
from .loop import run

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")        # cửa sổ lệnh Windows mặc định không in được tiếng Việt
a = argparse.ArgumentParser()
a.add_argument("--task", required=True, help="tệp chứa đề bài")
a.add_argument("--workdir", default="/app")
a.add_argument("--out", default="/app/output")
a.add_argument("--log", default="/tmp/clausebid-log")
a.add_argument("--allow-host", action="append", default=[], help="máy chủ dịch vụ của nhiệm vụ")
a.add_argument("--budget", type=float, default=570)
a.add_argument("--no-gate", action="store_true", help="cấu hình A0 để so sánh")
x = a.parse_args()
llm = Gateway.from_env()
if llm is None:
    sys.exit("Thiếu VNPT_GATEWAY_URL hoặc VNPT_MODELS (xem .env.example)")
r = run(Path(x.task).read_text(encoding="utf-8"), x.workdir, x.out, llm, allow_hosts=set(x.allow_host),
        log_dir=x.log, budget=Budget(x.budget), use_gate=not x.no_gate)
print(json.dumps(r, ensure_ascii=False, indent=1))
sys.exit(0 if r["status"] == "XONG" else 1)
