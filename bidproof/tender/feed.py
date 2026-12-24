"""Tự lấy gói đang mời thầu và văn bản pháp luật mới từ nguồn công khai.

Chỉ đọc trang cho phép đọc tự động (robots.txt), mỗi lần vài chục trang, có nghỉ giữa hai lần gọi. Không gửi dữ liệu nào của
người dùng đi. Hệ thống mạng đấu thầu quốc gia dùng captcha cho phần tra cứu nên không lấy tự động ở đó.

Gói thầu vào thẳng danh sách kèm liên kết nguồn, thiếu dữ kiện nào thì để trống. Văn bản luật chỉ được đề xuất: người dùng
đọc, xác nhận rồi mới thành căn cứ soát.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx

from ..core.textvi import nfc
from . import find, market
from .laws import CITE, LawTable, norm_id

NEWS, LAW, GOV = "baodauthau.vn", "congbao.chinhphu.vn", "vanban.chinhphu.vn"          # Công báo có tệp Word nhưng đăng chậm, Cổng Chính phủ đăng trong ngày
FILES = ("congbaocdn.chinhphu.vn", "g7.cdnchinhphu.vn", "datafiles.chinhphu.vn")
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; tender-reader)"}
BIG, PAUSE, OLD = 30 * 1024 * 1024, .4, 45
AGENCIES = (("bo-tai-chinh-c10", 5), ("chinh-phu-c1", 3), ("quoc-hoi-c31", 1))          # cơ quan ban hành quy định đấu thầu và số trang đọc mỗi lần
KINDS = ((3, "Luật"), (4, "Nghị định"), (6, "Thông tư"))          # nhóm văn bản trên Cổng Chính phủ, mỗi nhóm một trang 50 văn bản mới nhất
TOPIC = re.compile(r"đấu thầu|lựa chọn nhà thầu|nhà thầu|bảo lãnh|mua sắm công", re.I)
CSV = ("ma_goi", "ngay_dang", "dong_thau", "chu_dau_tu", "dia_phuong", "ten_goi", "du_an", "linh_vuc", "gia_goi", "nguon")


class FeedError(RuntimeError):
    pass


def _host_ok(url: str, hosts: tuple[str, ...]) -> bool:
    u = urlsplit(url)
    return u.scheme == "https" and u.hostname in hosts and u.port in (None, 443)


def get(c: httpx.Client, url: str, hosts: tuple[str, ...] = (NEWS, LAW, GOV)) -> bytes:
    """Chỉ gọi tới nguồn đã duyệt, kể cả khi trang chuyển hướng. Tệp quá lớn thì bỏ."""
    for _ in range(4):
        if not _host_ok(url, hosts):
            raise FeedError("địa chỉ không thuộc nguồn đã duyệt")
        try:
            with c.stream("GET", url) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers.get("location", ""))
                    continue
                if r.status_code != 200:
                    raise FeedError(f"{urlsplit(url).hostname} trả lỗi {r.status_code}")
                buf = bytearray()
                for part in r.iter_bytes():
                    buf += part
                    if len(buf) > BIG:
                        raise FeedError("tệp lớn hơn 30 MB")
                return bytes(buf)
        except httpx.HTTPError as e:
            raise FeedError(f"không kết nối được {urlsplit(url).hostname}: {type(e).__name__}") from None
    raise FeedError("chuyển hướng quá nhiều lần")


def client() -> httpx.Client:
    return httpx.Client(headers=AGENT, timeout=30, follow_redirects=False)


def lines(raw: str) -> list[str]:
    """Chữ của trang, mỗi đoạn một dòng. Thẻ trong cùng một đoạn không tách dòng."""
    raw = re.sub(r"(?is)<(script|style|figure|figcaption)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)</?(?:p|div|li|tr|h\d|br|td|table|ul|ol)\b[^>]*>", "\n", raw)
    return [x for x in (" ".join(nfc(html.unescape(re.sub(r"<[^>]+>", " ", y))).split()) for y in raw.splitlines()) if x]


# ---------- gói đang mời thầu ----------
@dataclass
class Post:
    id: str
    title: str
    day: str
    url: str
    text: list[str]


_LINK = re.compile(r"https://baodauthau\.vn/[a-z0-9-]+-post(\d+)\.html")
_SKIP = re.compile(r"trúng (?:gói )?thầu|trúng thầu|về tay|hủy thầu|bị loại|chỉ định|được chọn|đấu giá", re.I)
_WANT = re.compile(r"cùng đọc hồ sơ mời thầu|mời (?:thầu|chào giá|sơ tuyển|quan tâm)|chào giá cạnh tranh|tỷ đồng mua|gia hạn đóng thầu", re.I)
_DAY = r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})"
_LONG = r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})"
_MONEY = r"(\d[\d.,]*)\s*(tỷ|triệu)?\s*đồng"


def article(raw: str, url: str) -> Post | None:
    t = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", raw)
    day = re.search(r"(?:datePublished|article:published_time)\"[^0-9]{0,20}(\d{4}-\d\d-\d\d)", raw)
    parts = [m[1] for c in ("article__sapo", "article__body") if (m := re.search(rf'(?s)<div[^>]+class="[^"]*{c}[^"]*"[^>]*>(.*?)(?:Từ khoá|<div[^>]+class="[^"]*article__tag|</div>\s*<div[^>]+class="[^"]*article__body)', raw))]
    if not t or not parts:
        return None
    return Post(_LINK.match(url)[1], " ".join(lines(t[1])), day[1] if day else "", url, [x for p in parts for x in lines(p)])


def _iso(m: re.Match | None) -> str:
    try:
        return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat() if m else ""
    except ValueError:
        return ""


def closing(text: str, extended: bool = False) -> str:
    """Ngày đóng thầu hoặc mở thầu. Bài gia hạn có cả ngày cũ và ngày mới nên lấy ngày muộn nhất."""
    text = re.sub(_LONG, lambda m: f"ngày {m[1]}/{m[2]}/{m[3]}", text)
    if extended:
        return max((_iso(m) for m in re.finditer(_DAY, text)), default="")
    for pat in (rf"sang (?:ngày )?{_DAY}", rf"(?:đóng thầu|hạn chót tiếp nhận HSDT|nộp hồ sơ)[^.]{{0,80}}?{_DAY}", rf"đến trước[^.]{{0,40}}?{_DAY}",
                rf"(?:mở thầu)[^.]{{0,40}}?{_DAY}", rf"ngày {_DAY}, (?:các )?gói thầu (?:sẽ )?(?:được )?mở"):
        if (d := _iso(re.search(pat, text, re.I))):
            return d
    return ""


def _labelled(p: Post) -> list[dict]:
    """Bài có nhãn “Tên gói thầu:”. Dòng “Dự án …”, “Dự toán …” không có dấu hai chấm nên thêm vào cho bộ đọc chung hiểu."""
    joined, out = [], []
    for x in p.text:
        if joined and re.search(r"(?:thầu|sắm|tư|án|số|hàng)\s*(?:\([^)]*\))?\s*:$", joined[-1]):          # nhãn một dòng, giá trị dòng sau
            joined[-1] += " " + x
        else:
            joined.append(re.sub(r"^(\d+\.\s*)?Tên gói mua sắm\s*:", "Tên gói thầu:", re.sub(r"^(Dự án|Dự toán)\s+(?!:)(?=[A-ZĐÀ-Ỹ])", r"\1: ", re.sub(r"^\d{1,2}\s*[.)]\s*", "", x.lstrip("-+* ")))))
    for n in find.paste("\n".join(joined)):
        out.append({"ten_goi": n.name.strip(" “”\""), "du_an": n.project, "chu_dau_tu": n.buyer, "gia_goi": n.price or "", "dong_thau": n.close})
    full = " ".join(joined)
    if len(out) == 1:
        out[0]["dong_thau"] = closing(full, "gia hạn" in p.title.lower()) or out[0]["dong_thau"]
        out[0]["chu_dau_tu"] = out[0]["chu_dau_tu"] or (m[1] if (m := re.match(r"(.{6,160}?)\s+(?:thông báo|mời)\b", p.title)) else "")
        if not out[0]["gia_goi"] and (m := re.search(rf"(?:giá gói (?:thầu|mua sắm)|dự toán gói thầu)[^:.]{{0,30}}:\s*{_MONEY}", full, re.I)):
            out[0]["gia_goi"] = market.money(m[0].split(":")[-1]) or ""
    return out


_NAMED = re.compile(rf"[Gg]ói thầu ((?:(?!gói thầu|Gói thầu|có giá|có dự toán|[;]|\. ).){{6,260}}?),? có (?:giá|dự toán)(?: gói thầu)?(?: là| khoảng)? {_MONEY}")


def _prose(p: Post) -> list[dict]:
    """Bài viết thành câu: “Gói thầu X có giá Y tỷ đồng”. Không đủ khuôn câu này thì bỏ, không đoán."""
    body, out = " ".join(p.text), []
    lead = re.sub(r"^\(BĐT\)\s*-\s*", "", p.text[0]) if p.text else ""
    buyer = re.match(r"((?:Ban|Bệnh viện|Trung tâm|Sở|UBND|Ủy ban|Trường|Công ty|Tổng công ty|Tập đoàn|Cục|Chi cục|Viện|Văn phòng|Phòng)\b.{3,160}?)(?= (?:đang|vừa|đã|tổ chức|mời|phát hành|thông báo)\b)", lead)
    project = re.search(r"thuộc ((?:Dự án|Kế hoạch|Dự toán)\b[^.;]{10,220}?)(?= (?:do|thuộc|\(|với)\b|[.;,(]|$)", body)
    for m in _NAMED.finditer(body):
        name = re.sub(r"\s*\((?:trong|thuộc)[^)]*\)$", "", m[1]).strip(" ,:“”\"")
        if re.search(r"nhà thầu|trúng|nêu trên|này|trên$", name):
            continue
        out.append({"ten_goi": f"Gói thầu {name}", "du_an": project[1].strip() if project else "", "chu_dau_tu": re.sub(r"\s*\([^)]*\)$", "", buyer[1]) if buyer else "",
                    "gia_goi": market.money(f"{m[2]} {m[3] or ''} đồng") or "", "dong_thau": closing(body, "gia hạn" in p.title.lower())})
    return out


def notices(p: Post) -> list[dict]:
    rows = _labelled(p) or _prose(p)
    seen, out = set(), []
    for i, r in enumerate(rows, 1):
        key = market.plain(f"{r['ten_goi']}|{r['du_an']}|{r['chu_dau_tu']}")
        if key not in seen and len(r["ten_goi"]) > 4:
            seen.add(key)
            where = market.place_of(r["chu_dau_tu"], r["du_an"], r["ten_goi"], p.title, p.text[0] if len(rows) == 1 or r["dong_thau"] else "")
            out.append(r | {"ma_goi": f"BDT-{p.id}-{i}", "ngay_dang": p.day, "dia_phuong": where or "", "linh_vuc": find.kind_of(f"{r['ten_goi']}. {r['du_an']}"), "nguon": p.url})
    return out


def pull_notices(known: set[str], c: httpx.Client | None = None, limit: int = 40, pause: float = PAUSE) -> tuple[list[dict], list[str]]:
    """Đọc tin mới của mục đấu thầu và mục thông báo mời thầu. `known`: bài đã đọc, không đọc lại."""
    c, todo, out, seen = c or client(), {}, [], []
    feed = get(c, f"https://{NEWS}/rss/dau-thau-2.rss").decode("utf-8", "replace")
    for item in re.findall(r"(?s)<item>(.*?)</item>", feed):
        t, u = re.search(r"(?s)<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", item), _LINK.search(item)
        if t and u and _WANT.search(nfc(t[1])) and not _SKIP.search(nfc(t[1])):
            todo.setdefault(u[1], u[0])
    page = get(c, f"https://{NEWS}/thong-bao-moi-thau/").decode("utf-8", "replace")
    for m in re.finditer(r'<a[^>]+href="(https://baodauthau\.vn/[a-z0-9-]+-post(\d+)\.html)"[^>]*title="([^"]+)"', page):
        if _WANT.search(nfc(html.unescape(m[3]))) and not _SKIP.search(nfc(m[3])):
            todo.setdefault(m[2], m[1])
    for id_, url in sorted(todo.items(), key=lambda x: -int(x[0])):
        if id_ in known or len(seen) >= limit:
            continue
        time.sleep(pause)
        try:
            p = article(get(c, url).decode("utf-8", "replace"), url)
        except FeedError:               # một bài hỏng không làm mất cả lượt; lần sau đọc lại
            continue
        seen.append(id_)
        out += notices(p) if p else []
    return out, seen


# ---------- văn bản pháp luật mới ----------
def listing(raw: str) -> list[dict]:
    """Danh sách văn bản trên một trang Công báo: số hiệu, tên, ngày ban hành, ngày hiệu lực, liên kết."""
    raw, out = nfc(html.unescape(raw)), {}
    cards = list(re.finditer(r'href="(/van-ban/[a-z0-9-]+\.htm)" title="([^"]+)" class="sapo"', raw))
    for m, end in zip(cards, [x.start() for x in cards[1:]] + [len(raw)]):
        title, tail = " ".join(m[2].split()), re.sub(r"<[^>]+>", " ", raw[m.end():end])
        cite = CITE.search(title)
        if not cite or norm_id(cite) in out or re.match(r"Văn bản hợp nhất", title):
            continue
        out[norm_id(cite)] = {"id": norm_id(cite), "ten": title, "ban_hanh": _iso(re.search(rf"Ban hành\s*:\s*{_DAY}", tail)), "tu": _iso(re.search(rf"Hiệu lực\s*:\s*{_DAY}", tail)), "nguon": f"https://{LAW}{m[1]}"}
    return list(out.values())


def portal(raw: str, kind: str) -> list[dict]:
    """Danh sách văn bản trên Cổng Chính phủ. Trang này không ghi ngày hiệu lực, phải mở từng văn bản."""
    out = []
    for m in re.finditer(r"(?s)<a href='/\?pageid=(\d+)&(?:amp;)?docid=(\d+)[^']*'>\s*<span class=\"code\">([^<]*)</span>(.*?)</tr>", nfc(html.unescape(raw))):
        cite, name = CITE.search(m[3]), re.search(r'(?s)substract">(.*?)</span>', m[4])
        if cite and name:
            out.append({"id": norm_id(cite), "ten": f"{kind} số {norm_id(cite)}: {' '.join(name[1].split())}", "ban_hanh": _iso(re.search(_DAY, m[4])), "tu": "", "nguon": f"https://{GOV}/?pageid={m[1]}&docid={m[2]}&classid=1"})
    return out


def about_bids(title: str) -> bool:
    """Quy định cho nhà thầu. Văn bản chỉ nói về chọn nhà đầu tư thì bỏ."""
    return bool(TOPIC.search(re.sub(r"đấu thầu(?: lựa chọn)? nhà đầu tư|mạng đấu thầu quốc gia", "", title) if "nhà đầu tư" in title and "nhà thầu" not in title else title))


def touches(title: str, table: LawTable) -> list[str]:
    """Văn bản đang theo dõi được nhắc trong tên văn bản mới."""
    return [i for i in dict.fromkeys(norm_id(m) for m in CITE.finditer(title)) if table.get(i)]


def pull_laws(table: LawTable, c: httpx.Client | None = None, pause: float = PAUSE, deep: int = 1) -> tuple[list[dict], int]:
    """Văn bản về đấu thầu trên Cổng Chính phủ và Công báo mà bảng hiệu lực chưa có. Trả thêm số văn bản đã đọc tên. `deep`: đọc lùi sâu gấp mấy lần."""
    c, got = c or client(), {}
    for n, kind in KINDS:
        time.sleep(pause)
        for x in portal(get(c, f"https://{GOV}/he-thong-van-ban?classid=1&mode=1&typegroupid={n}").decode("utf-8", "replace"), kind):
            got[x["id"]] = x
    for who, pages in AGENCIES:
        for n in range(1, pages * deep + 1):
            time.sleep(pause)
            for x in listing(get(c, f"https://{LAW}/van-ban-dang-cong-bao/{who}{f'/trang-{n}' if n > 1 else ''}.htm").decode("utf-8", "replace")):
                got[x["id"]] = x            # bản trên Công báo có ngày hiệu lực và tệp Word nên dùng thay
    new = [x | {"lien_quan": hit} for x in got.values() if not table.get(x["id"]) and ((hit := [i for i in touches(x["ten"], table) if i != x["id"]]) or about_bids(x["ten"]))]
    for x in new:
        if not x["tu"]:
            time.sleep(pause)
            m = re.search(r"Ngày có hiệu lực\s*(\d\d)-(\d\d)-(\d{4})", " ".join(lines(get(c, x["nguon"]).decode("utf-8", "replace"))))
            x["tu"] = _iso(m)
    return sorted(new, key=lambda x: x["ban_hanh"], reverse=True), len(got)


def full_text(url: str, c: httpx.Client | None = None) -> tuple[str, bytes]:
    """Tải toàn văn từ trang của văn bản: ưu tiên bản Word vì có chữ, không có thì bản PDF."""
    if not re.fullmatch(rf"https://{re.escape(LAW)}/van-ban/[a-z0-9-]+\.htm|https://{re.escape(GOV)}/\?pageid=\d+&docid=\d+&classid=1", url):
        raise FeedError("chỉ tải được văn bản trên Công báo và Cổng Chính phủ")
    c = c or client()
    raw = html.unescape(get(c, url).decode("utf-8", "replace"))
    links = list(dict.fromkeys(re.findall(r'https://(?:congbaocdn\.chinhphu\.vn|g7\.cdnchinhphu\.vn|datafiles\.chinhphu\.vn)/[^"\'<> ]+', raw)))
    for ext, magic in ((".docx", b"PK\x03\x04"), (".pdf", b"%PDF")):
        for u in [x for x in links if x.lower().split("?")[0].endswith(ext) or x.lower().endswith(ext)]:
            data = get(c, u, FILES)
            if data.startswith(magic):
                return f"{re.sub(r'[^a-z0-9]+', '-', url.rsplit('/', 1)[-1].removesuffix('.htm')).strip('-')}{ext}", data
    raise FeedError("trang này không kèm toàn văn, hãy tải tay từ nguồn")


# ---------- lưu ----------
class Feed:
    """Kết quả lấy tự động, để riêng khỏi dữ liệu người dùng nhập."""

    def __init__(self, var: Path):
        self.dir, self.lock, self.busy = var / "tu-dong", threading.Lock(), False

    def _read(self, name: str, empty):
        f = self.dir / name
        try:
            return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else empty
        except (OSError, ValueError):
            return empty

    def _write(self, name: str, text: str) -> None:
        self.dir.mkdir(exist_ok=True)
        tmp = self.dir / f"{name}.tmp"
        tmp.write_text(text, encoding="utf-8", newline="")
        tmp.replace(self.dir / name)

    @property
    def state(self) -> dict:
        return {"tu_dong": True, "goi": None, "luat": None} | self._read("trang-thai.json", {})

    def _save(self, **k) -> dict:
        s = self.state | k
        self._write("trang-thai.json", json.dumps(s, ensure_ascii=False, indent=1))
        return s

    def switch(self, on: bool) -> dict:
        return self._save(tu_dong=on)

    def notices(self) -> list[find.Notice]:
        f = self.dir / "goi-thau.csv"
        return find.read(f, mine=False)[0] if f.is_file() else []

    def laws(self, table: LawTable) -> list[dict]:
        """Văn bản chờ xem. Đã thêm vào bảng hiệu lực hoặc đã bỏ qua thì không nhắc nữa."""
        skip = set(self._read("luat-bo-qua.json", []))
        return [x for x in self._read("luat-moi.json", []) if x["id"] not in skip and not table.get(x["id"])]

    def dismiss(self, id_: str) -> None:
        self._write("luat-bo-qua.json", json.dumps(sorted({*self._read("luat-bo-qua.json", []), id_}), ensure_ascii=False))

    def due(self, hours: int = 20) -> bool:
        s, now = self.state, dt.datetime.now()
        return s["tu_dong"] and any(not s[k] or now - dt.datetime.fromisoformat(s[k]["luc"]) > dt.timedelta(hours=1 if s[k]["loi"] else hours) for k in ("goi", "luat"))

    def update(self, table: LawTable, c: httpx.Client | None = None, pause: float = PAUSE) -> dict:
        """Một lượt cập nhật. Nguồn nào lỗi thì giữ dữ liệu cũ của nguồn đó và ghi lại lý do."""
        if not self.lock.acquire(blocking=False):
            raise FeedError("đang cập nhật, chờ lượt này xong")
        self.busy = True
        try:
            now, c = dt.datetime.now().isoformat(timespec="seconds"), c or client()
            try:
                f, read = self.dir / "goi-thau.csv", self._read("bai-da-doc.json", [])
                rows, seen = pull_notices(set(read), c, pause=pause)
                old = list(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8")))) if f.is_file() else []
                today, buf = dt.date.today().isoformat(), io.StringIO()
                keep = {r["ma_goi"]: r for r in [*old, *rows]}
                live = [r for r in keep.values() if (r["dong_thau"] or "9") >= today and (r["ngay_dang"] or "9") >= (dt.date.today() - dt.timedelta(days=OLD)).isoformat()]
                w = csv.DictWriter(buf, CSV)
                w.writeheader()
                w.writerows({k: r.get(k, "") for k in CSV} for r in live)
                self._write("goi-thau.csv", buf.getvalue())
                self._write("bai-da-doc.json", json.dumps([*read, *seen][-600:]))
                self._save(goi={"luc": now, "moi": len(rows), "co": len(live), "bai": len(seen), "loi": ""})
            except (FeedError, OSError, ValueError) as e:
                self._save(goi=(self.state["goi"] or {"moi": 0, "co": 0, "bai": 0}) | {"luc": now, "loi": str(e)})
            try:
                last = self.state["luat"]           # lần đầu hoặc lâu không chạy thì đọc lùi sâu hơn để không sót
                fresh = last and not last["loi"] and dt.datetime.now() - dt.datetime.fromisoformat(last["luc"]) < dt.timedelta(days=14)
                new, n = pull_laws(table, c, pause, 1 if fresh else 3)
                old = {x["id"]: x for x in self._read("luat-moi.json", [])}
                self._write("luat-moi.json", json.dumps(list((old | {x["id"]: x for x in new}).values()), ensure_ascii=False, indent=1))
                self._save(luat={"luc": now, "moi": len(new), "da_doc": n, "loi": ""})
            except (FeedError, OSError, ValueError) as e:
                self._save(luat=(self.state["luat"] or {"moi": 0, "da_doc": 0}) | {"luc": now, "loi": str(e)})
            return self.state
        finally:
            self.busy = False
            self.lock.release()
