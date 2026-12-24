"""Dựng PDF từ tệp Markdown của bản đề xuất.

Chạy: python tools/build_pdf.py docs/BidProof-Proposal.md docs/BidProof-Proposal.pdf
Cần Chrome hoặc Edge. Đặt biến CHROME nếu trình duyệt nằm ở chỗ khác.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
BROWSERS = [os.getenv("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"]


def page(src: Path) -> tuple[str, str]:
    md = MarkdownIt("commonmark").enable("table")
    head, body = src.read_text(encoding="utf-8").split("\n## ", 1)
    title = re.search(r"^# (.+)$", head, re.M)[1]
    sub = re.search(r"^\*(.+)\*$", head, re.M)[1]
    rows = [[c.strip() for c in x.strip("| ").split(" | ")] for x in head.splitlines() if x.startswith("|")][2:]
    meta = "".join(f"<div><b>{k}</b>{v}</div>" for k, v in rows)
    out = md.render("## " + body)
    out = re.sub(r"<p><em>(Hình \d+\..*?)</em></p>", r'<p class="cap fig">\1</p>', out)
    out = re.sub(r"<p><em>(Bảng \d+\..*?)</em></p>", r'<p class="cap tab">\1</p>', out)
    out = re.sub(r"<blockquote>\s*<p>(.*?)</p>\s*</blockquote>", lambda m: '<p class="keys">' + re.sub(r"\((\d)\)", r"<b>\1</b>", m[1]) + "</p>", out, flags=re.S)       # chú thích đánh số trên hình
    out = re.sub(r"<p>((?:<img[^>]*>\s*)+)</p>\s*(<p class=\"keys\">.*?</p>)?\s*(<p class=\"cap fig\">.*?</p>)",
                 lambda m: f'<figure><div class="{"pair" if m[1].count("<img") > 1 else "one"}">{m[1]}</div>{m[2] or ""}{m[3]}</figure>', out, flags=re.S)
    out = re.sub(r"<!-- ([a-z]+) -->\s*<(table|p)>", r'<\2 class="\1">', out)                        # <!-- tên lớp --> đặt trước bảng hoặc đoạn
    out = re.sub(r'<img src="([^"]+\.svg)"[^>]*>', lambda m: (src.parent / m[1]).read_text(encoding="utf-8"), out)     # nhúng thẳng để chữ trong hình sắc nét
    out, refs = out.split("Tài liệu tham khảo</h2>")
    n = iter(range(1, 999))
    refs = re.sub("<li>", lambda _: f'<li id="r{next(n)}">', refs)
    out = re.sub(r"\[(\d+)\]", r'<a href="#r\1">[\1]</a>', out)
    css = (HERE / "report.css").read_text(encoding="utf-8").replace("{{TITLE}}", title)
    todo = lambda t: re.sub(r"\[(CẦN ĐIỀN: [^\]]+)\]", r"<mark>[\1]</mark>", t)
    return title, (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><base href="{src.parent.as_uri()}/"><title>{title}</title><style>{css}</style></head><body>'
                   f'<header class="head"><h1>{title}</h1><p>{sub}</p></header><div class="meta">{todo(meta)}</div>'
                   f'<main>{todo(out)}Tài liệu tham khảo</h2><div class="refs">{refs}</div></main></body></html>')


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    browser = next((b for b in BROWSERS if b and Path(b).is_file()), None)
    if not browser:
        sys.exit("Không thấy Chrome hoặc Edge. Đặt biến môi trường CHROME.")
    title, text = page(src)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        page_file, tmp = Path(d) / "in.html", Path(d) / "out.pdf"
        page_file.write_text(text, encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/profile", "--allow-file-access-from-files",
                        "--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={tmp}", page_file.as_uri()],
                       check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with pymupdf.open(tmp) as doc:
            toc = doc.get_toc(simple=False)             # Chrome lặp đôi chữ của đề mục đứng đầu trang
            for x in toc:
                h = len(x[1]) // 2
                x[1] = x[1][:h] if x[1] == x[1][:h] * 2 else x[1]
            doc.set_toc(toc)
            doc.set_metadata({"title": f"{title}: {re.search(chr(60) + "p>(.+?)</p></header>", text)[1]}", "creator": "BidProof"})
            doc.save(out, garbage=4, deflate=True)
            print(f"{out.name}: {len(doc)} trang")


if __name__ == "__main__":
    main()
