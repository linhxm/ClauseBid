"""Dựng kho chữ mẫu từ bộ mẫu hồ sơ Word chính thức (Thông tư 79/2025/TT-BTC và 134/2026/TT-BTC).

Chạy: python -I -X utf8 tools/build_templates.py <thư mục tt79> <thư mục tt134>. Mỗi thư mục chứa các tệp .docx đã giải nén.
Kết quả: data/templates/forms.txt.gz, mỗi dòng là một đoạn không trùng.
"""
import gzip
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clausebid.tender import ingest  # noqa: E402
from clausebid.tender.template import words  # noqa: E402

TITLE = re.compile(r"MẪU SỐ (\d{1,2}[A-Z])\b")


def read(f: str) -> tuple[str, str]:
    t = ingest._docx(f)[0][0]
    m = TITLE.search(t[:600])
    keep = m and "BÁO CÁO" not in t[:400].upper()      # bỏ mẫu báo cáo, kế hoạch: chúng không nằm trong HSMT
    return (m[1] if keep else ""), t if keep else ""


def main() -> None:
    files = [str(f) for d in sys.argv[1:] for f in sorted(Path(d).glob("*.docx"))]
    seen, out, names = set(), [], []
    with ProcessPoolExecutor(6) as ex:
        for name, text in ex.map(read, files):
            if not name:
                continue
            names.append(name)
            for ln in text.split("\n"):
                key = tuple(words(ln))
                if len(key) >= 4 and key not in seen:
                    seen.add(key)
                    out.append(" ".join(ln.split()))
    dest = ROOT / "data" / "templates" / "forms.txt.gz"
    dest.write_bytes(gzip.compress("\n".join(out).encode(), 9, mtime=0))
    print(len(names), "mẫu:", " ".join(names), "\n", len(out), "đoạn,", dest.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
