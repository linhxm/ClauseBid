"""Dựng data/laws/*.txt từ chữ đã xuất của văn bản gốc: python -I -X utf8 tools/build_laws.py <thư mục tệp gốc>

Mỗi điều nằm trên một khối, mỗi khoản một dòng, bỏ số trang, mục lục và chú thích cuối trang của bản hợp nhất.
"""
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "laws"
SOURCES = {"22-2023-QH15.txt": "vbhn74.pdf", "214-2025-ND-CP.txt": "vbhn36.html.txt", "60-2026-QH16.txt": "luat60.html.txt",
           "79-2025-TT-BTC.txt": "tt79.pdf", "217-2026-ND-CP.txt": "try/91.pdf"}
HEAD = re.compile(r"^\s*Điều (\d+[a-z]?)\d?\.(?=\s*\S|\s*$)", re.M)
START = re.compile(r"^\s*(?:Điều \d+|Chương [IVX]+|Mục \d+|\d{1,2}\.\s|[a-zđ]\d?\)\s|-\s|“)", re.U)


def read(p: Path) -> str:
    """PDF: bỏ chữ nhỏ hơn thân bài (chú thích chân trang và chỉ số trên), thứ làm lẫn nội dung điều luật."""
    if p.suffix != ".pdf":
        return p.read_text(encoding="utf-8")
    import pymupdf
    sizes, pages = Counter(), []
    with pymupdf.open(p) as d:
        for pg in d:
            lines = [[(s["size"], s["text"]) for s in ln["spans"]] for b in pg.get_text("dict")["blocks"] for ln in b.get("lines", [])]
            pages.append(lines)
            for ln in lines:
                for size, t in ln:
                    sizes[round(size)] += len(t)
    main = sizes.most_common(1)[0][0]
    return "\n".join("".join(t for size, t in ln if size > main * 0.87) for lines in pages for ln in lines)


def body(t: str) -> str:
    """Chuỗi Điều 1, 2, 3... dài nhất: loại mục lục và các mẫu quyết định trong phụ lục."""
    hs = list(HEAD.finditer(t))
    best = ""
    for i, h in enumerate(hs):
        if h[1] != "1":
            continue
        end, want = len(t), 1
        for k in hs[i + 1:]:
            n = int(re.match(r"\d+", k[1])[0])
            if n < want or n > want + 8:
                end = k.start()
                break
            want = n
        if end - h.start() > len(best):
            best = t[h.start():end]
    return best


def tidy(t: str) -> str:
    out: list[str] = []
    for ln in (x.strip() for x in t.split("\n")):
        if not ln or re.fullmatch(r"\d{1,3}|_+|-+", ln):
            continue
        glue = out and not START.match(ln) and not re.match(r"^(?:Chương|Mục|Điều) ", out[-1][:7]) and not out[-1].endswith((".", ";", ":"))
        if glue or (out and re.match(r"^Điều \d+", out[-1]) and not START.match(ln) and len(out[-1]) < 160 and ln[:1].islower()):
            out[-1] += " " + ln
        else:
            out.append(ln)
    return "\n".join(re.sub(r"\s+", " ", re.sub(r"\[\d{1,3}\]", "", x)).strip() for x in out)


if __name__ == "__main__":
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, f in SOURCES.items():
        t = unicodedata.normalize("NFC", read(src / f))
        t = tidy(body(t))
        t = re.sub(r"\n(?:Nơi nhận|TM\. CHÍNH PHỦ|Luật này được Quốc hội|XÁC THỰC VĂN BẢN|HQI /VDI|QUỐC HỘI/VĂN PHÒNG).*", "", t, flags=re.S)
        (OUT / name).write_text(t + "\n", encoding="utf-8")
        arts = [m[1] for m in HEAD.finditer(t)]
        print(name, len(t), "ký tự,", len(arts), "điều, từ", arts[0], "đến", arts[-1], "| thiếu:", sorted(set(map(str, range(1, int(re.match(r"\d+", arts[-1])[0]) + 1))) - {re.match(r"\d+", a)[0] for a in arts}, key=int)[:12])
