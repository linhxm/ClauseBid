"""Đọc tài liệu thành từng trang văn bản (NFC). Mọi neo đều tính trên chính văn bản này."""
from __future__ import annotations

import csv
import dataclasses as dc
import datetime as dt
import io
import json
import os
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from ..core import vnpt
from ..core.ledger import Evidence, sha_file, sha_text
from ..core.textvi import nfc

CACHE = Path(os.getenv("CLAUSEBID_VAR", "var")) / "ocr"
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
SUFFIXES = {".pdf", ".docx", ".xlsx", ".xlsm", ".csv", ".txt", ".md"} | IMAGES
SAVE_AS = {".doc": "Mở bằng Word rồi lưu thành .docx", ".xls": "Mở bằng Excel rồi lưu thành .xlsx",
           ".heic": "Lưu ảnh thành .jpg trước khi tải lên", ".rar": "Giải nén rồi tải từng tệp", ".zip": "Giải nén rồi tải từng tệp"}


@dc.dataclass(frozen=True)
class Page:
    no: int
    text: str
    unread: bool = False        # trang ảnh chưa đọc được chữ
    broken: bool = False        # PDF nhúng phông lỗi nên chữ bị rụng ký tự, con số có thể thiếu
    by: str = ""                # chữ không đọc trực tiếp từ tệp: "SmartReader" hoặc tên người đã nhập


@dc.dataclass(frozen=True)
class Document:
    path: str
    sha256: str
    pages: tuple[Page, ...]
    note: str = ""              # phần của tệp mà công cụ không đọc, phải báo cho người dùng

    @property
    def name(self) -> str:
        return Path(self.path).name

    def span(self, page: int, start: int, end: int, label: str = "") -> Evidence:
        text = self.pages[page - 1].text[start:end]
        return Evidence("span", self.path, self.sha256, text, sha_text(text), page=page,
                        char=(start, end), label=label)


def load(path: str | Path) -> Document:
    p = Path(path)
    sha = sha_file(p)                       # hash tính lại mỗi lần, cache theo nội dung
    typed = _typed_file(sha)
    return _load(str(p), sha, typed.stat().st_mtime_ns if typed.is_file() else 0)


def retry_ocr() -> None:
    """Trang chưa đọc được lần trước có thể đọc được lần này, khi đã nối SmartReader."""
    if vnpt.ready("READER"):
        _load.cache_clear()


@lru_cache(maxsize=64)
def _load(path: str, sha: str, _typed_at: int = 0) -> Document:
    ext = Path(path).suffix.lower()
    note, scanned = "", set()
    if ext == ".pdf":
        pages, scanned = _pdf(path, sha)
    elif ext == ".docx":
        pages, note = _docx(path)
    elif ext in {".xlsx", ".xlsm"}:
        pages, note = _xlsx(path)
    elif ext == ".csv":
        pages = [_csv(path)]
    elif ext in {".txt", ".md"}:
        pages = _decode(Path(path).read_bytes()).split("\f")
    elif ext in IMAGES:
        scanned = set(range(_frames(path)))
        got = _ocr(path, sha, scanned)
        pages = [got.get(i) for i in sorted(scanned)]
    else:
        raise ValueError(SAVE_AS.get(ext) or f"Chưa hỗ trợ định dạng {ext or 'không rõ'}. Dùng PDF, Word, Excel, CSV, TXT hoặc ảnh.")
    typed = _read_typed(sha)
    out = []
    for i, t in enumerate(pages):
        by = "SmartReader" if i in scanned and t is not None else ""
        if (mine := typed.get(str(i + 1))) and i in scanned:
            t, by = mine["text"], mine["ai"]
        t_ = nfc(t or "").replace("\r\n", "\n")
        out.append(Page(i + 1, t_, unread=t is None, by=by, broken=ext == ".pdf" and not by and _garbled(t_)))
    return Document(path, sha, tuple(out), note)


# ---------- chữ do người dùng nhập cho trang ảnh ----------
def _typed_file(sha: str) -> Path:
    return CACHE.parent / "typed" / f"{sha}.json"


def _read_typed(sha: str) -> dict:
    f = _typed_file(sha)
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def save_typed(path: str | Path, page: int, text: str, who: str) -> None:
    """Lưu chữ người dùng nhập cho một trang ảnh. Chỉ nhận trang ảnh: trang có chữ thật thì không ai được ghi đè."""
    doc = load(path)
    if not 0 < page <= len(doc.pages) or not (doc.pages[page - 1].unread or doc.pages[page - 1].by):
        raise ValueError("Trang này đọc được chữ trực tiếp từ tệp nên không nhập tay")
    rows = _read_typed(doc.sha256)
    if text.strip():
        rows[str(page)] = {"text": nfc(text).replace("\r\n", "\n"), "ai": who, "luc": dt.datetime.now().isoformat(timespec="seconds")}
    else:
        rows.pop(str(page), None)
    f = _typed_file(doc.sha256)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    _load.cache_clear()


# ---------- từng định dạng ----------
def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1258"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def _unzip_ok(path: str) -> None:
    """DOCX và XLSX là tệp nén: chặn tệp nhỏ bung ra quá lớn."""
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist()) > 400 * 1024 * 1024:
                raise ValueError("Tệp bung ra quá lớn")
    except zipfile.BadZipFile:
        raise ValueError("Tệp hỏng hoặc đặt mật khẩu") from None


def _pdf(path: str, sha: str) -> tuple[list[str | None], set[int]]:
    import pymupdf
    with pymupdf.open(stream=Path(path).read_bytes(), filetype="pdf") as d:      # mở từ bộ nhớ: tệp hỏng không bị giữ lại trên Windows
        if d.needs_pass:
            raise ValueError("PDF đặt mật khẩu. Gỡ mật khẩu rồi tải lại")
        texts: list[str | None] = []
        for pg in d:
            t = pg.get_text()
            blank_scan = len(t.strip()) < 20 and bool(pg.get_images())
            texts.append(None if blank_scan else t)
    scanned = {i for i, t in enumerate(texts) if t is None}
    if vnpt.ready("READER"):            # trang phông lỗi: chữ trong tệp đã rụng ký tự nên đọc lại từ hình trang
        again = {i for i, t in enumerate(texts) if t and _garbled(t)}
        got = _ocr(path, sha, again)
        texts = [got.get(i, t) for i, t in enumerate(texts)]
        scanned |= set(got)
    if any(t is None for t in texts):
        got = _ocr(path, sha, {i for i, t in enumerate(texts) if t is None})
        texts = [got.get(i) if t is None else t for i, t in enumerate(texts)]
    return texts, scanned


def _garbled(text: str) -> bool:
    """Phông lỗi làm từ bị cắt vụn: nhiều dòng chỉ còn đúng một chữ cái có dấu, kiểu “ủ”, “ộ”, “ấ”."""
    bits = [x.strip() for x in text.split("\n") if len(x.strip()) == 1 and x.strip().isalpha() and not x.strip().isascii()]
    return len(bits) >= 4 and len(set(bits)) >= 3


def _frames(path: str) -> int:
    """Số trang của tệp ảnh. TIFF có thể nhiều trang; ảnh không mở được thì tệp hỏng."""
    import pymupdf
    if path.lower().endswith(".webp"):          # MuPDF không đọc WebP, trình duyệt thì có
        if Path(path).read_bytes()[8:12] != b"WEBP":
            raise ValueError("Ảnh hỏng")
        return 1
    with pymupdf.open(stream=Path(path).read_bytes(), filetype=Path(path).suffix[1:].lower()) as d:
        return len(d)


def _docx(path: str) -> tuple[list[str], str]:
    import docx
    from docx.table import Table
    _unzip_ok(path)
    d, out = docx.Document(path), []
    for block in d.iter_inner_content():
        if isinstance(block, Table):
            for r in block.rows:
                cells = []
                for c in r.cells:               # ô gộp được python-docx trả lặp lại
                    if not cells or c._tc is not cells[-1]._tc:
                        cells.append(c)
                out.append(" | ".join(c.text.strip() for c in cells))
        else:
            out.append(block.text)
    n = sum("image" in r.reltype for r in d.part.rels.values())
    return ["\n".join(out)], f"có {n} ảnh chèn trong tệp Word, chữ trong ảnh CHƯA được đọc" if n else ""


def _cell(c) -> str:
    v, f = c.value, c.number_format or ""
    if v is None:
        return ""
    if isinstance(v, dt.datetime):
        return f"{v:%d/%m/%Y}" if (v.hour, v.minute) == (0, 0) else f"{v:%H:%M %d/%m/%Y}"
    if isinstance(v, dt.date):
        return f"{v:%d/%m/%Y}"
    if isinstance(v, bool):
        return "có" if v else "không"
    if isinstance(v, (int, float)):
        if "%" in f:
            return f"{v * 100:g}%".replace(".", ",")
        s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.4f}".rstrip("0")
        s = s.replace(",", " ").replace(".", ",").replace(" ", ".")
        return s if "#,##" in f or not float(v).is_integer() else str(int(v))     # số không định dạng nhóm có thể là năm hay mã
    return " ".join(str(v).split())


def _xlsx(path: str) -> tuple[list[str], str]:
    """Mỗi trang tính là một trang. Đọc giá trị đã tính; ô công thức chưa có giá trị thì báo, không đoán."""
    import openpyxl
    from openpyxl.utils.exceptions import InvalidFileException
    _unzip_ok(path)
    try:
        vals = openpyxl.load_workbook(path, data_only=True, read_only=True)
        raw = openpyxl.load_workbook(path, read_only=True)
    except (InvalidFileException, KeyError) as e:
        raise ValueError(f"Tệp Excel hỏng: {e}") from None
    pages, empty = [], 0
    for ws, wr in zip(vals.worksheets, raw.worksheets):
        ws.reset_dimensions(), wr.reset_dimensions()       # kích thước ghi trong tệp có thể sai
        lines = [f"Trang tính: {ws.title}" + (" (đang ẩn)" if ws.sheet_state != "visible" else "")]
        for a, b in zip(ws.iter_rows(), wr.iter_rows()):
            empty += sum(x.value is None and isinstance(y.value, str) and y.value.startswith("=") for x, y in zip(a, b))
            cells = [_cell(c) for c in a]
            while cells and not cells[-1]:
                cells.pop()
            if any(cells):
                lines.append(" | ".join(cells))
        pages.append("\n".join(lines))
    vals.close(), raw.close()
    return pages, f"có {empty} ô công thức chưa lưu kết quả, mở bằng Excel rồi lưu lại để đọc đủ" if empty else ""


def _csv(path: str) -> str:
    text = _decode(Path(path).read_bytes())
    try:
        sep = csv.Sniffer().sniff(text[:4000], ",;\t|").delimiter
    except csv.Error:
        sep = ","
    return "\n".join(" | ".join(x.strip() for x in r) for r in csv.reader(io.StringIO(text), delimiter=sep) if any(r))


def _ocr(path: str, sha: str, want: set[int]) -> dict[int, str]:
    """SmartReader đọc từng trang ảnh cần đọc. Chưa nối hoặc lỗi thì trang đó vẫn là "chưa đọc", không bị coi là sạch."""
    f = CACHE / f"{sha}.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    done = {int(k): v for k, v in old.items()} if isinstance(old, dict) else {}
    todo = sorted(want - set(done))
    if todo and vnpt.ready("READER"):
        with ThreadPoolExecutor(4) as ex:
            for i, t in zip(todo, ex.map(lambda i: _ocr_page(path, i), todo)):
                if t:
                    done[i] = t
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
    return {i: t for i, t in done.items() if i in want}


def _ocr_page(path: str, i: int) -> str:
    try:
        return vnpt.read_image(_picture(path, i))
    except (vnpt.VnptError, RuntimeError, ValueError):
        return ""


def _picture(path: str, i: int) -> bytes:
    """Ảnh PNG của trang thứ i, đủ nét để nhận dạng."""
    import pymupdf
    with pymupdf.open(stream=Path(path).read_bytes(), filetype=Path(path).suffix[1:].lower()) as d:
        pg = d[i]
        k = 200 / 72 if path.lower().endswith(".pdf") else min(1.0, 3000 / max(pg.rect.width, pg.rect.height))
        return pg.get_pixmap(matrix=pymupdf.Matrix(k, k)).tobytes("png")


def read_span(path: str, page: int, char: tuple[int, int]) -> str:
    """Hàm đọc lại độc lập mà cổng dùng."""
    d = load(path)
    return d.pages[page - 1].text[char[0]:char[1]] if 0 < page <= len(d.pages) else ""


# ---------- tách điều khoản ----------
@dc.dataclass(frozen=True)
class Clause:
    label: str
    chapter: str
    page: int
    start: int
    end: int
    text: str
    src: Document | None = None      # một gói gồm nhiều tệp nên điều khoản phải nhớ nó thuộc tệp nào
    role: str = ""                   # cdnt | bdl | tcdg | bieu_mau | ky_thuat | hop_dong | muc_luc | "" (chưa rõ)
    note: bool = False               # nằm trong phần "Ghi chú" hướng dẫn cách lập HSMT, không phải yêu cầu

    def span(self, main: Document, a: int = 0, b: int | None = None) -> Evidence:
        where = "HSMT" if self.src is main else f"HSMT, tệp {self.src.name}"
        return self.src.span(self.page, self.start + a, self.end if b is None else self.start + b, f"{where}, {self.chapter}, {self.label}")


_CHAPTER = re.compile(r"^[ \t]*((?:chương|phần)\s+(?:[IVXLC]+|\d+)\b[^\n]*)", re.I | re.M)
_HEAD = re.compile(
    r"^[ \t]*(?P<label>(?:chương|phần)\s+(?:[IVXLC]+|\d+)\b|(?:mục|điều)\s+\d+(?:\.\d+)*|\d+(?:\.\d+)+\.?(?=\s)"
    r"|(?-i:(?:E-)?(?:CDNT|ĐKCT|ĐKC))\s+\d+(?:\.\d+)*(?:[ \t]?\([a-zđ]\))?(?=\s)"          # bảng dữ liệu và điều kiện cụ thể đánh số theo mục gốc
    r"|\d{1,2}[.)](?=\s)|[a-zđ]\)(?=\s)|ghi chú(?=\s*:|\s*\n)|bảng (?:số )?\d{1,2}(?=\s*[:.])|bảng số [a-z](?=\s*\n))", re.I | re.M)


_TITLES = ("chỉ dẫn", "bảng dữ liệu", "tiêu chuẩn đánh giá", "biểu mẫu", "yêu cầu", "điều kiện", "điều khoản", "thủ tục",
           "phạm vi", "mẫu", "dự thảo", "hồ sơ")
# Vai của chương quyết định cách đọc: biểu mẫu là chỗ nhà thầu điền, không phải yêu cầu của chủ đầu tư.
_ROLES = (("chỉ dẫn", "cdnt"), ("bảng dữ liệu", "bdl"), ("tiêu chuẩn đánh giá", "tcdg"), ("biểu mẫu hợp đồng", "hop_dong"),
          ("biểu mẫu", "bieu_mau"), ("điều kiện", "hop_dong"), ("dự thảo hợp đồng", "hop_dong"), ("yêu cầu", "ky_thuat"), ("phạm vi", "ky_thuat"))
_NOTE_ENDS = re.compile(r"(?:mục|bảng)\s|\d+\.\d+|[a-zđ]\)\s*[^\n]{0,40}(?:nhân sự|thiết bị|kỹ thuật|tài chính)", re.I)
_DANGLING = re.compile(r"(?:mục(?:\s+[\d.]+)?|tại|theo|trong|và|hoặc|của|thuộc|sang)\s*$", re.I)


def _chapter_title(t: str, at: int) -> str:
    """Tên chương nếu dòng này đúng là tiêu đề. Câu viện dẫn bị ngắt dòng ngay trước "Chương IV" thì không phải."""
    m = _CHAPTER.match(t, at)
    if not m or _DANGLING.search(t[max(0, at - 40):at]):
        return ""
    line = " ".join(m[1].split())
    name = re.sub(r"^\S+\s+\w+\s*[.:\-–]?\s*", "", line)
    if not name:                                    # tên chương nằm ở dòng dưới
        name = " ".join(t[m.end():].lstrip().split("\n", 1)[0].split())
        line = f"{line} {name}"
    return line if name[:1].isupper() and name.lower().startswith(_TITLES) else ""


def _shout(title: str) -> bool:
    name = re.sub(r"^\S+\s+\w+\s*[.:\-–]?\s*", "", title)
    return name[:24].isupper()


def _role(chapter: str) -> str:
    low = chapter.lower()
    return next((r for w, r in _ROLES if w in low), "")


def clauses(doc: Document) -> list[Clause]:
    """Tách điều khoản, kèm vai của chương. HSMT có tiêu đề chương viết hoa thì tiêu đề viết thường chỉ là lời nhắc tới chương đó."""
    out: list[Clause] = []
    names = [x for pg in doc.pages for m in _CHAPTER.finditer(pg.text) if (x := _chapter_title(pg.text, m.start()))]
    strict = len({n[:14] for n in names if _shout(n)}) >= 3
    chapter, role, note = "Phần đầu", "", False
    for pg in doc.pages:
        t = pg.text
        heads = [h for h in _HEAD.finditer(t) if not ("CDNT" in h["label"] or "ĐKC" in h["label"]) or not _DANGLING.search(t[max(0, h.start() - 40):h.start()])]
        toc = sum(bool(_chapter_title(t, h.start())) for h in heads) >= 4        # mục lục hoặc trang mô tả tóm tắt
        cuts = ([0] if not heads or heads[0].start() > 0 else []) + [h.start() for h in heads] + [len(t)]
        labels = ([""] if not heads or heads[0].start() > 0 else []) + [" ".join(h["label"].split()) for h in heads]
        for label, a, b in zip(labels, cuts, cuts[1:]):
            body = t[a:b]
            if (title := _chapter_title(t, a)) and strict and not _shout(title):
                title = ""
            if title:
                chapter = title
                role = _role(title) or (role if title.lower().startswith("phần") else "")
            if label.lower().startswith("ghi chú"):
                note = True
            elif note and (title or _NOTE_ENDS.match(body.lstrip())):
                note = False
            a += len(body) - len(body.lstrip())
            b = a + len(body.strip())
            if b > a:
                out.append(Clause(label or "đoạn đầu trang", chapter, pg.no, a, b, t[a:b], doc, "muc_luc" if toc else role, note))
    return out
