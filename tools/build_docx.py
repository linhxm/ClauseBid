"""Dựng bản đề xuất song ngữ thành một tệp Word, và xuất PDF nếu máy có Microsoft Word.

    python tools/build_docx.py docs/ClauseBid-Proposal.docx docs/ClauseBid-Proposal-EN.md docs/ClauseBid-Proposal.md

Tệp ghi trước trong lệnh nằm ở phần đầu. Mỗi ngôn ngữ mở đầu bằng trang bìa, trang mục lục, rồi vào nội dung. Mẫu: Times New Roman, đen trắng (trừ bìa), bảng kẻ mảnh, chữ đậm chỉ ở đề mục và hàng đầu bảng. Hình SVG được chuyển thành ảnh bằng Chrome hoặc Edge.
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from markdown_it import MarkdownIt

BROWSERS = [os.getenv("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"]
FONT, WIDE, GREY = "Times New Roman", 165, RGBColor(0x55, 0x55, 0x55)
SIZE = {"screen-find": 100, "screen-panel": 122, "screen-bid-check": 100, "screen-review": 112, "screen-price": 84, "agent-loop": 146, "gate": 146, "architecture": 146, "plan": 150}  # thu nhỏ để các hình của cùng một bước nằm chung trang
WHITE, SOFT = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xCB, 0xD3, 0xDD)  # chữ trên nền bìa
TOC, PART2 = {"vi": "Mục lục", "en": "Contents"}, {"vi": "Part 2: Vietnamese version", "en": "Phần 2: Bản tiếng Anh"}  # dòng dẫn ở mục lục phần đầu, theo ngôn ngữ của phần sau


def el(tag: str, **a):
    x = OxmlElement(tag)
    for k, v in a.items():
        x.set(qn("w:" + k), str(v))
    return x


def language(src: Path) -> str:
    return "en" if src.stem.endswith("-EN") else "vi"


def picture(src: Path, tmp: Path) -> Path:
    """SVG thành PNG nét gấp ba."""
    if src.suffix != ".svg":
        return src
    text, out = src.read_text(encoding="utf-8"), tmp / (src.stem + ".png")
    if out.exists():
        return out
    w, h = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', text).groups())
    page = tmp / (src.stem + ".html")
    page.write_text(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;background:#fff}}svg{{display:block;width:{w}px;height:{h}px}}</style>{text}', encoding="utf-8")
    exe = next((b for b in BROWSERS if b and Path(b).is_file()), None) or sys.exit("Không thấy Chrome hoặc Edge. Đặt biến môi trường CHROME.")
    pdf = tmp / (src.stem + ".pdf")
    page.write_text(page.read_text(encoding="utf-8").replace("<style>", f"<style>@page{{size:{w}px {h}px;margin:0}}"), encoding="utf-8")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp / ('p-' + src.stem)}", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.as_uri()],
                   check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with pymupdf.open(pdf) as d:
        d[0].get_pixmap(dpi=300).save(out)
    return out


class Book:
    def __init__(self, tmp: Path):
        self.d, self.tmp, self.mark = Document(), tmp, 0
        self.pages = {}  # tên dấu trang của đề mục: ô chữ ghi số trang trong mục lục
        s = self.d.styles["Normal"]
        s.font.name, s.font.size = FONT, Pt(11.5)
        s.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        s.paragraph_format.space_after, s.paragraph_format.line_spacing = Pt(5.5), 1.08
        for name, size, before, after, it in (("Title", 23, 0, 2, False), ("Heading 1", 13.5, 12, 4, False), ("Heading 2", 11.5, 8, 3, True)):
            h = self.d.styles[name]
            h.font.name, h.font.size, h.font.bold, h.font.italic, h.font.color.rgb = FONT, Pt(size), True, it, RGBColor(0x11, 0x11, 0x11)
            f = h.element.get_or_add_rPr().get_or_add_rFonts()
            for k in list(f.attrib):
                del f.attrib[k]
            for k in ("ascii", "hAnsi", "cs", "eastAsia"):
                f.set(qn("w:" + k), FONT)
            h.paragraph_format.space_before, h.paragraph_format.space_after, h.paragraph_format.keep_with_next = Pt(before), Pt(after), True
            if (b := h.element.pPr.find(qn("w:pBdr"))) is not None:
                h.element.pPr.remove(b)
        for name, left, before, bold in (("toc 1", 0, 9, True), ("toc 2", 7, 3, False)):
            h = self.d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            h.base_style, h.font.size, h.font.bold = s, Pt(12 if bold else 11.5), bold
            h.paragraph_format.left_indent, h.paragraph_format.space_before, h.paragraph_format.space_after = Mm(left), Pt(before), Pt(2)
            h.paragraph_format.tab_stops.add_tab_stop(Mm(WIDE), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        self.setup(self.d.sections[0])

    @staticmethod
    def setup(s):
        s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Mm(210), Mm(297), Mm(25), Mm(20), Mm(20), Mm(18)
        s.footer_distance = Mm(9)

    def footer(self, s, word: str):
        s.footer.is_linked_to_previous = False
        p = s.footer.paragraphs[0]
        for t in ("ClauseBid\t\t" + word + " ", "PAGE", "/", "NUMPAGES"):
            r = p.add_run() if t.isupper() else p.add_run(t)
            r.font.size, r.font.color.rgb = Pt(9), GREY
            if t.isupper():
                for x in (el("w:fldChar", fldCharType="begin"), None, el("w:fldChar", fldCharType="end")):
                    if x is None:
                        x = el("w:instrText")
                        x.text = t
                    r._r.append(x)

    # ---- bìa và mục lục ----
    def bookmark(self, p, name: str):
        self.mark += 1
        p._p.append(el("w:bookmarkStart", id=self.mark, name=name))
        p._p.append(el("w:bookmarkEnd", id=self.mark))

    def cover(self, art: Path, head: str, lang: str):
        """Ảnh nền tràn trang nằm sau chữ; chữ là chữ thật của Word nên chọn, tìm và sửa được."""
        from docx.oxml import parse_xml
        self.d.sections[-1].footer.is_linked_to_previous = False
        p = self.d.add_paragraph()
        p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(0), Pt(1)
        self.bookmark(p, f"part_{lang}")
        p.add_run().add_picture(str(picture(art, self.tmp)), width=Mm(211), height=Mm(298))
        inline = p._p.find(".//" + qn("wp:inline"))
        inline.find(qn("wp:docPr")).set("descr", "Hình minh họa: thư bảo lãnh thiếu hai chữ so với mẫu" if lang == "vi" else "Illustration: a bid bond with two words missing")
        a = parse_xml('<wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="0" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1">'
                      '<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>-18000</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page"><wp:posOffset>-18000</wp:posOffset></wp:positionV></wp:anchor>')
        for x in list(inline):
            a.append(x)
            if x.tag == qn("wp:extent"):
                a.append(parse_xml('<wp:wrapNone xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"/>'))
        inline.getparent().replace(inline, a)
        info = [[c.strip() for c in x.strip("| ").split(" | ")][1] for x in head.splitlines() if x.startswith("|")][2:]
        contest, authors, contact = info
        for text, style, size, color, before, right in ((re.search(r"^# (.+)$", head, re.M)[1], "Title", 50, WHITE, 62, 0), (re.search(r"^\*(.+)\*$", head, re.M)[1], None, 17, WHITE, 4, 45),
                                                        (authors, None, 13, WHITE, 0, 0), (contact, None, 11.5, SOFT, 0, 0), (contest, None, 11.5, SOFT, 0, 0)):
            p = self.d.add_paragraph(style=style)
            p.alignment, p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.right_indent = AL.LEFT, Pt(before), Pt(3), Mm(right)
            r = p.add_run(text)
            r.font.size, r.font.color.rgb = Pt(size), color
            if text in info:  # khối tác giả nằm cố định cuối trang, không phụ thuộc độ dài câu giới thiệu
                later = ("w:widowControl", "w:numPr", "w:pBdr", "w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr")
                pr = p._p.get_or_add_pPr()
                pr.insert_element_before(el("w:framePr", w=6800, hSpace=0, wrap="around", vAnchor="page", hAnchor="margin", x=1, y=14160), *later)
                if text == authors:
                    line = el("w:pBdr")
                    line.append(el("w:top", val="single", sz=6, space=8, color="6F7F96"))
                    pr.insert_element_before(line, *later[3:])

    def entry(self, level: int, text: str, name: str):
        """Một dòng mục lục: bấm được, số trang là trường PAGEREF."""
        p = self.d.add_paragraph(style=f"toc {level}")
        h = el("w:hyperlink", anchor=name, history=1)
        p._p.append(h)

        def run(*xs):
            r = p.add_run()
            for x in xs:
                r._r.append(x)
            h.append(r._r)

        def words(tag, s):
            x = el(tag)
            x.text = s
            return x
        num = words("w:t", "0")
        run(words("w:t", text))
        run(el("w:tab"))
        run(el("w:fldChar", fldCharType="begin"))
        run(words("w:instrText", f"PAGEREF {name} \\h"))
        run(el("w:fldChar", fldCharType="separate"))
        run(num)
        run(el("w:fldChar", fldCharType="end"))
        self.pages[name] = num
        return p

    def contents(self, heads: list[tuple[int, str]], lang: str, after: str):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(TOC[lang])
        r.bold, r.font.size = True, Pt(18)
        rows = [self.entry(k, t, f"toc_{lang}_{i}") for i, (k, t) in enumerate(heads)]
        # bọc cả danh sách trong trường TOC để cập nhật được bằng Word (F9)
        code = el("w:instrText")
        code.set(qn("xml:space"), "preserve")
        code.text = f' TOC \\o "1-2" \\h \\z \\b body_{lang} '
        for at, x in enumerate((el("w:fldChar", fldCharType="begin"), code, el("w:fldChar", fldCharType="separate"))):
            r = el("w:r")
            r.append(x)
            rows[0]._p.insert(1 + at, r)
        r = el("w:r")
        r.append(el("w:fldChar", fldCharType="end"))
        rows[-1]._p.append(r)
        if after:
            self.entry(1, PART2[after], f"part_{after}").paragraph_format.space_before = Pt(20)

    def fill_pages(self, outline: list):
        """Ghi số trang thật (lấy từ PDF do Word xuất) vào mục lục, để mở tệp ra là đúng ngay."""
        names = [n for n in self.pages if n.startswith("toc_")]
        assert len(names) == len(outline), (len(names), len(outline))
        for n, (_, _, page) in zip(names, outline):
            self.pages[n].text = str(page)
        for n in [n for n in self.pages if n.startswith("part_")]:
            self.pages[n].text = str(int(self.pages[f"toc_{n[5:]}_0"].text) - 2)

    # ---- chữ trong dòng ----
    def link(self, p, href: str, text: str, size=None):
        h = el("w:hyperlink")
        if href.startswith("#"):
            h.set(qn("w:anchor"), href[1:])
        else:
            h.set(qn("r:id"), p.part.relate_to(href, RT.HYPERLINK, is_external=True))
        r = p.add_run(text)
        if size:
            r.font.size = size
        h.append(r._r)
        p._p.append(h)

    def inline(self, p, tok, size=None, bold=False, lang="vi"):
        it, href, held = False, "", ""
        for t in tok.children or []:
            if t.type in ("em_open", "em_close"):
                it = t.type == "em_open"
            elif t.type == "link_open":
                href, held = t.attrGet("href"), ""
            elif t.type == "link_close":
                self.link(p, href, held, size)
                href = ""
            elif t.type in ("text", "softbreak", "code_inline"):
                s = " " if t.type == "softbreak" else t.content
                if href:
                    held += s
                    continue
                for part in re.split(r"(\[\d+\])", s):
                    if re.fullmatch(r"\[\d+\]", part):
                        self.link(p, f"#ref_{lang}_{part[1:-1]}", part, size)
                    elif part:
                        r = p.add_run(part)
                        r.italic, r.bold = it or None, bold or None
                        if size:
                            r.font.size = size

    # ---- bảng ----
    def table(self, rows, kind: str, lang: str):
        head, body = rows[0], rows[1:]
        t = self.d.add_table(rows=0, cols=len(head))
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        pr = t._tbl.tblPr
        b = el("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b.append(el("w:" + side, val="single", sz=4, space=0, color="8C8C8C"))
        pr.append(b)
        m = el("w:tblCellMar")
        for side, v in (("top", 50), ("left", 90), ("bottom", 50), ("right", 90)):
            m.append(el("w:" + side, w=v, type="dxa"))
        pr.append(m)
        share = (13, 37, 13, 37) if kind == "kpi" else self.share(rows)
        for i, row in enumerate(body if kind == "kpi" else rows):
            r = t.add_row()
            r._tr.get_or_add_trPr().append(el("w:cantSplit"))
            top = i == 0 and kind != "kpi"
            if top:
                r._tr.trPr.append(el("w:tblHeader"))
            for k, (c, tok) in enumerate(zip(r.cells, row)):
                c.width = Mm(WIDE * share[k] / 100)
                p = c.paragraphs[0]
                p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(0), 1.0
                p.paragraph_format.keep_with_next = i < len(rows) - 1 and (len(rows) < 8 or i < 2)
                big = kind == "kpi" and k % 2 == 0
                self.inline(p, tok, Pt(15 if big else 10.5), top, lang)
                if big:
                    p.alignment = AL.CENTER
                if kind == "kpi":
                    c.vertical_alignment = 1
                    x = el("w:tcBorders")
                    x.append(el("w:" + ("right" if big else "left"), val="nil"))
                    c._tc.get_or_add_tcPr().append(x)
                if top:
                    c._tc.get_or_add_tcPr().append(el("w:shd", val="clear", color="auto", fill="F0F0F0"))
        for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), share):
            g.set(qn("w:w"), str(round(WIDE * w / 100 * 56.7)))
        self.gap(4)

    @staticmethod
    def share(rows) -> list[float]:
        """Cột nhiều chữ thì rộng hơn, nhưng không cột nào quá hẹp."""
        n = len(rows[0])
        w = [max(5, sum(len(r[k].content) for r in rows) / len(rows)) ** .62 for k in range(n)]
        w = [max(x / sum(w), .44 / n) for x in w]
        # từ dài nhất phải nằm trọn một dòng (khoảng 2 mm mỗi chữ cái, cộng lề ô); phần thêm lấy từ các cột còn dư
        least = [(3.6 + 2.0 * max(len(x) for r in rows for x in re.sub(r"\]\([^)]*\)", "", r[k].content).split() or [""])) / WIDE for k in range(n)]
        w = [x / sum(w) for x in w]
        lack = sum(max(0, m - x) for x, m in zip(w, least))
        room = sum(max(0, x - m) for x, m in zip(w, least))
        w = [m if x < m else x - (x - m) * lack / room for x, m in zip(w, least)] if 0 < lack < room else w
        return [100 * x / sum(w) for x in w]

    def gap(self, pt: float):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(0), Pt(pt)

    # ---- hình ----
    def figure(self, files: list[Path]):
        p = self.d.add_paragraph()
        p.alignment, p.paragraph_format.keep_with_next, p.paragraph_format.space_after, p.paragraph_format.space_before = AL.CENTER, True, Pt(3), Pt(4)
        for i, f in enumerate(files):
            if i:
                p.add_run("  ")
            p.add_run().add_picture(str(picture(f, self.tmp)), width=Mm(WIDE / 2 - 5 if len(files) > 1 else SIZE.get(f.stem.removesuffix("-en"), WIDE if f.suffix == ".svg" else 146)))
            shape = p._p.findall(".//" + qn("wp:docPr"))[-1]
            shape.set("descr", f.stem)
            if f.suffix != ".svg":
                pic = p._p.findall(".//" + qn("pic:spPr"))[-1]
                pic.append(self.frame())

    @staticmethod
    def frame():
        from docx.oxml import parse_xml
        return parse_xml('<a:ln xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="6350"><a:solidFill><a:srgbClr val="8C8C8C"/></a:solidFill></a:ln>')

    # ---- cả bài ----
    def add(self, src: Path, first: bool, after: str = ""):
        lang = language(src)
        text = src.read_text(encoding="utf-8")
        head, body = text.split("\n## ", 1)
        if not first:
            self.setup(self.d.add_section(WD_SECTION.NEW_PAGE))
        self.cover(src.parent / "figures" / ("cover.svg" if lang == "vi" else "cover-en.svg"), head, lang)
        self.setup(self.d.add_section(WD_SECTION.NEW_PAGE))
        self.footer(self.d.sections[-1], {"vi": "Trang", "en": "Page"}[lang])
        toks, i, kind = MarkdownIt("commonmark").enable("table").parse("## " + body), 0, ""
        quote = refs = False
        n = at = 0
        self.contents([(1 if t.tag == "h2" else 2, toks[k + 1].content) for k, t in enumerate(toks) if t.type == "heading_open"], lang, after)
        while i < len(toks):
            t = toks[i]
            if t.type == "heading_open":
                h = self.d.add_heading(level=1 if t.tag == "h2" else 2)
                h.paragraph_format.page_break_before = at == 0 or None
                if at == 0:
                    self.mark += 1
                    span = self.mark
                    h._p.append(el("w:bookmarkStart", id=span, name=f"body_{lang}"))
                self.bookmark(h, f"toc_{lang}_{at}")
                h.add_run(toks[i + 1].content)
                at += 1
                refs = toks[i + 1].content in ("Tài liệu tham khảo", "References")
                i += 2
            elif t.type == "html_block":
                kind = re.search(r"<!-- (\w+) -->", t.content)[1]
            elif t.type in ("blockquote_open", "blockquote_close"):
                quote = t.type.endswith("open")
            elif t.type == "table_open":
                rows = []
                while toks[i].type != "table_close":
                    if toks[i].type == "tr_open":
                        rows.append([])
                    if toks[i].type == "inline":
                        rows[-1].append(toks[i])
                    i += 1
                self.table(rows, kind, lang)
                kind = ""
            elif t.type == "inline":
                pics = [c.attrGet("src") for c in t.children if c.type == "image"]
                if pics:
                    self.figure([src.parent / x for x in pics])
                elif refs:
                    n += 1
                    p = self.d.add_paragraph()
                    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent, p.paragraph_format.space_after = Mm(7), Mm(-7), Pt(1.5)
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.tab_stops.add_tab_stop(Mm(7))
                    self.mark += 1
                    p._p.append(el("w:bookmarkStart", id=self.mark, name=f"ref_{lang}_{n}"))
                    p.add_run(f"{n}.\t").font.size = Pt(9.5)
                    p._p.append(el("w:bookmarkEnd", id=self.mark))
                    self.inline(p, t, Pt(9.5), lang=lang)       # tên nguồn là liên kết bấm được, không in địa chỉ cho gọn
                else:
                    p = self.d.add_paragraph()
                    cap = re.match(r"\*(Hình|Bảng|Figure|Table) \d+\.", t.content)
                    self.inline(p, t, Pt(10.5) if cap else Pt(10) if quote else None, lang=lang)
                    if cap:
                        up = cap[1] in ("Bảng", "Table")
                        p.alignment, p.paragraph_format.keep_with_next = AL.CENTER, up
                        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(6 if up else 0), Pt(3 if up else 9)
                    elif quote:
                        p.paragraph_format.keep_with_next, p.paragraph_format.space_after = True, Pt(3)
                    else:
                        p.alignment = AL.JUSTIFY
                        nxt = toks[i + 2] if i + 2 < len(toks) else None
                        p.paragraph_format.keep_with_next = bool(nxt and nxt.type == "html_block")
            i += 1
        self.d.paragraphs[-1]._p.append(el("w:bookmarkEnd", id=span))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, parts = Path(sys.argv[1]).resolve(), [Path(x).resolve() for x in sys.argv[2:]]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        b = Book(Path(d))
        svg = {x.parent / f for x in parts for f in re.findall(r"\]\((figures/[\w-]+\.svg)\)", x.read_text(encoding="utf-8")) + ["figures/cover.svg", "figures/cover-en.svg"]}
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda f: picture(f, Path(d)), sorted(svg)))
        for i, x in enumerate(parts):
            b.add(x, i == 0, language(parts[1]) if i == 0 and len(parts) > 1 else "")
        c = b.d.core_properties
        c.title, c.author, c.language, c.comments = "ClauseBid Proposal", "Nguyễn Văn Linh, Nguyễn Minh Nhật", {"vi": "vi-VN", "en": "en-US"}[language(parts[0])], ""
        b.d.save(out)
    print(f"Đã ghi {out.name}")
    if os.name == "nt":
        ps = (f"$w=New-Object -ComObject Word.Application;$w.Visible=$false;$w.DisplayAlerts=0;try{{$d=$w.Documents.Open('{out}',$false,$true);$d.Repaginate();foreach($f in $d.Fields){{if($f.Type -eq 37){{[void]$f.Update()}}}};"
              f"$d.ExportAsFixedFormat('{out.with_suffix('.pdf')}',17,$false,0,0,1,1,0,$true,$true,1);$d.Close(0)}}finally{{$w.Quit()}}")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=150)
        if r.returncode == 0 and out.with_suffix(".pdf").is_file():
            with pymupdf.open(out.with_suffix(".pdf")) as p:
                b.fill_pages(p.get_toc())
                b.d.save(out)
                print(f"Đã xuất {out.stem}.pdf, {len(p)} trang")
        else:
            print("Không xuất được PDF bằng Word, số trang trong mục lục chưa điền (mở tệp, Ctrl+A rồi F9):", r.stderr.decode("utf-8", "replace")[:200])


if __name__ == "__main__":
    main()
