"""Tải mô hình so nghĩa chạy tại máy: python tools/get_model.py

multilingual-e5-small, giấy phép MIT (https://huggingface.co/intfloat/multilingual-e5-small), bản ONNX nén 8 bit do Xenova chuyển đổi.
Khoảng 135 MB, đặt ở var/models. Kiểm mã băm trước khi dùng. Không có mô hình này ClauseBid vẫn chạy, chỉ so theo từ.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clausebid.core.embed import HOME  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
BASE = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/main/"
FILES = {"onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
         "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"}


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


HOME.mkdir(parents=True, exist_ok=True)
for name, want in FILES.items():
    out = HOME / Path(name).name
    if out.is_file() and digest(out) == want:
        print(f"Đã có {out.name}")
        continue
    print(f"Đang tải {out.name}")
    tmp = out.with_suffix(".tmp")
    with urllib.request.urlopen(BASE + name, timeout=60) as r, tmp.open("wb") as f:
        while b := r.read(1 << 20):
            f.write(b)
    if digest(tmp) != want:
        tmp.unlink()
        sys.exit(f"{out.name}: tệp tải về không khớp mã băm, đã bỏ. Chạy lại sau.")
    tmp.replace(out)
print(f"Xong, mô hình ở {HOME}")
