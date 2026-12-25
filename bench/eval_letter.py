"""Đo bộ kiểm thư bảo lãnh: bỏ lần lượt từng chữ của phần cam kết, bỏ chữ và bỏ dấu ở tên riêng, và viết lại vô hại. Chạy: python bench/eval_letter.py

Mẫu gốc là Mẫu số 04A, 04B theo Thông tư 79/2025 và 168/2026, mỗi mẫu hai bản (có và không có cam kết về thương thảo hợp đồng).
Tên bên thụ hưởng, gói thầu, nhà thầu lấy từ gói thầu thật. Đây là lỗi tạo có hệ thống, không phải thư của ngân hàng thật.
"""
import datetime as dt
import itertools
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clausebid.core.gate import Gate  # noqa: E402
from clausebid.core.budget import Budget  # noqa: E402
from clausebid.tender import bid, draft, extract, ingest, market, pledge  # noqa: E402
from clausebid.tender.draft import wording  # noqa: E402

DAYS = {"79/2025": dt.date(2026, 9, 1), "168/2026": dt.date(2026, 12, 1)}
KEY = {"hoặc", "không", "từ", "chối", "phải"}           # chữ mà thiếu là đổi phạm vi cam kết
SAFE = {"viết đủ chữ hồ sơ dự thầu": lambda t: t.replace("E-HSDT", "hồ sơ dự thầu").replace("E-HSMT", "hồ sơ mời thầu"), "kiểu dấu huỷ, thoả": lambda t: t.replace("hủy", "huỷ").replace("thỏa", "thoả"),
        "bỏ thỏa thuận khung": lambda t: t.replace(", thỏa thuận khung", ""), "số 5 thay 05": lambda t: t.replace("05 ngày", "5 ngày"), "đánh số 1)": lambda t: re.sub(r"(?m)^(\d)\. ", r"\1) ", t),
        "gạch đầu dòng": lambda t: re.sub(r"(?m)^\d\. ", "- ", t), "ngắt dòng giữa câu": lambda t: t.replace(" hợp đồng", "\nhợp đồng"), "viết hoa toàn bộ chữ Nhà thầu": lambda t: t.replace("Nhà thầu", "NHÀ THẦU"),
        "bên được bảo lãnh": lambda t: t.replace("Nhà thầu", "Bên được bảo lãnh"), "bên thụ hưởng": lambda t: t.replace("Chủ đầu tư", "Bên thụ hưởng"), "hai khoảng trắng": lambda t: t.replace(" ", "  ")}


def look(text: str, form: str, day: dt.date, talk: bool, tmp: Path) -> str:
    """LOI: thiếu chữ hoặc thiếu cả cam kết; XEM: khác chữ; GHI: thiếu chữ phụ, vẫn đạt nhưng ghi ra; YEN: không báo gì."""
    tmp.write_text("BẢO LÃNH DỰ THẦU\nvề vi phạm của nhà thầu trong các trường hợp sau đây:\n" + text + "\nTrường hợp Nhà thầu trúng thầu, bảo lãnh hết hiệu lực.", encoding="utf-8")
    lines, score, gaps, _ = pledge.compare(ingest.load(tmp), form, day, talk)
    return "LOI" if len(score) < len(lines) or any(g.kind == "THIEU_CHU" for g in gaps) else "XEM" if any(g.kind == "KHAC_CHU" for g in gaps) else "GHI" if gaps else "YEN"


def one(job: tuple[str, str, bool]) -> dict:
    form, tt, talk = job
    lines = [re.sub(r"_+ ?\[[^\]]*\]", "TÊN", x) for x in wording(form, DAYS[tt], talk) if re.match(r"\d\. ", x)]        # tên liên danh được đo riêng ở named()
    out = {"ten": f"Mẫu {form}, TT {tt}{', có thương thảo' * talk}", "bo_chu": {}, "bo_chu_chinh": {}, "vo_hai": {}, "yen": [], "phu": []}
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.txt"
        for i, line in enumerate(lines):
            w = line.split(" ")
            for j in range(1, len(w)):
                if w[j] == "TÊN":
                    continue
                got = look("\n".join([*lines[:i], " ".join(w[:j] + w[j + 1:]), *lines[i + 1:]]), form, DAYS[tt], talk, f)
                out["bo_chu"][got] = out["bo_chu"].get(got, 0) + 1
                if w[j].strip(",;.").lower() in KEY:
                    out["bo_chu_chinh"][got] = out["bo_chu_chinh"].get(got, 0) + 1
                if got in ("YEN", "GHI"):
                    out["yen" if got == "YEN" else "phu"].append(w[j].strip(",;."))
        for name, change in {"nguyên văn": lambda t: t, **SAFE}.items():
            got = look(change("\n".join(lines)), form, DAYS[tt], talk, f)
            out["vo_hai"][name] = got
    return out


NAMED = {"BL-THUHUONG": "đơn vị thụ hưởng", "BL-TENGOI": "gói thầu", "BL-NHATHAU": "nhà thầu"}


def bare(w: str) -> str:
    """Bỏ dấu của một chữ: “dựng” thành “dung”."""
    return "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).replace("đ", "d").replace("Đ", "D")


def named(row: tuple[str, str, list[str]]) -> dict:
    """Một thư điền đủ theo mẫu, tên lấy từ gói thầu thật. Bỏ từng chữ, bỏ dấu từng chữ của từng tên, tại mọi chỗ nhắc."""
    goi, mua, team = row
    jv, thau = len(team) > 1, " + ".join(team)
    d = Path(tempfile.mkdtemp())
    g, count = d / "ld.txt", itertools.count()
    g.write_text("THỎA THUẬN LIÊN DANH\n" + "\n".join(f"Thành viên {i}: {x}, tỷ lệ {100 // len(team)} %" for i, x in enumerate(team, 1)), encoding="utf-8")
    p = extract.Package(ingest.load(ROOT / "data/samples/01-road-a.pdf"), [], ten_goi=goi, chu_dau_tu=mua, loai="xay_lap", tui=1, phat_hanh=DAYS["168/2026"])
    text = "\n".join("".join(t for t, _ in runs) for runs in draft.fill("04B" if jv else "04A", {"nha_thau": thau, "goi": goi, "chu_dau_tu": mua}, p.phat_hanh))
    text = text.replace(mua, f"{mua}, địa chỉ: số 1 đường Mẫu", 1) + f"\nBảo lãnh này phát hành theo đề nghị của {thau} để nộp cho {mua}."
    ld = [ingest.load(g)] if jv else []

    def ask(t: str) -> dict:
        f = d / f"{next(count)}.txt"             # mỗi thư một tệp, để phần đọc lại bằng chứng không lấy nhầm bản trước
        f.write_text(t, encoding="utf-8")
        got = {x.id: x.status for x in bid.check_guarantee(p, ingest.load(f), Gate(None, ingest.read_span, Budget(60, 5)), ld, team[0]) if x.id in NAMED}
        f.unlink()
        return got
    out = {"dung": ask(text), "bo": Counter(), "dau": Counter(), "yen": [], "ten": (goi, mua, thau)}
    for id_, name in [("BL-THUHUONG", mua), ("BL-TENGOI", goi), *(("BL-NHATHAU", x) for x in team)]:
        w = name.split(" ")
        for at in [m.start() for m in re.finditer(re.escape(name), text)]:
            for j in range(len(w)):
                if not re.search(r"\w", w[j]):
                    continue
                for kind, bad in (("bo", " ".join(w[:j] + w[j + 1:])), ("dau", " ".join([*w[:j], bare(w[j]), *w[j + 1:]]))):
                    if bad == name:
                        continue
                    got = ask(text[:at] + bad + text[at + len(name):])[id_]
                    out[kind][got] += 1
                    if got == "DAT":
                        out["yen"].append((NAMED[id_], kind, w[j], name))
    return out


def rows(n: int) -> list[tuple[str, str, list[str]]]:
    """Lấy cách đều trong các gói thật có đủ ba tên, gồm cả liên danh."""
    got = [(a.name, re.sub(r"\s*\([^)]*\)$", "", a.buyer), a.winner.firms) for a in market.seed() if a.name and a.buyer and a.winner and a.winner.firms and '"' not in a.name]
    return got[::max(1, len(got) // n)][:n]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(4) as ex:
        a = ex.map(one, [(x, b, c) for x in ("04A", "04B") for b in DAYS for c in (False, True)])
        names_ = list(ex.map(named, rows(16)))
        rows_ = list(a)
    add = lambda k, v: sum(r[k].get(v, 0) for r in rows_)        # noqa: E731
    print(f"Phần cam kết, {len(rows_)} bản mẫu")
    for k, ten in (("bo_chu", "Bỏ một chữ bất kỳ"), ("bo_chu_chinh", "Bỏ một chữ hoặc, không, từ chối, phải")):
        n = sum(sum(r[k].values()) for r in rows_)
        print(f"  {ten}: {n} thư, báo lỗi {add(k, 'LOI')}, chuyển người xem {add(k, 'XEM')}, ghi chú chữ phụ {add(k, 'GHI')}, không báo {add(k, 'YEN')}")
    print("  Chữ phụ:", sorted({w.lower() for r in rows_ for w in r["phu"]}), "không báo:", sorted({w.lower() for r in rows_ for w in r["yen"]}))
    bad = [(r["ten"], k, v) for r in rows_ for k, v in r["vo_hai"].items() if v != "YEN"]
    print(f"  Viết lại vô hại: {sum(len(r['vo_hai']) for r in rows_)} thư, báo nhầm {len(bad)}", *bad, sep="\n    ")
    print(f"Tên riêng, {len(names_)} gói thật, {sum('+' in r['ten'][2] for r in names_)} gói liên danh")
    for k, ten in (("bo", "Bỏ một chữ"), ("dau", "Bỏ dấu một chữ")):
        c = sum((r[k] for r in names_), Counter())
        print(f"  {ten}: {sum(c.values())} thư, báo lỗi {c['LOI']}, chuyển người xem {c['CAN_XEM']}, không báo {c['DAT']}")
    miss = [x for r in names_ for x in r["yen"]]
    print("  Không báo:", *miss[:12], sep="\n    ")
    wrong = [(r["ten"], r["dung"]) for r in names_ if set(r["dung"].values()) != {"DAT"}]
    print(f"  Thư ghi đúng tên: {len(names_)} thư, báo nhầm {len(wrong)}", *wrong, sep="\n    ")
