"""Đo bộ so cam kết trên thư bảo lãnh: bỏ lần lượt từng chữ của mẫu, và viết lại vô hại. Chạy: python bench/eval_letter.py

Mẫu gốc là Mẫu số 04A, 04B theo Thông tư 79/2025 và 168/2026. Đây là lỗi tạo có hệ thống, không phải thư của ngân hàng thật.
"""
import datetime as dt
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bidproof.tender import ingest, pledge  # noqa: E402
from bidproof.tender.draft import wording  # noqa: E402

DAYS = {"79/2025": dt.date(2026, 9, 1), "168/2026": dt.date(2026, 12, 1)}
KEY = {"hoặc", "không", "từ", "chối", "phải"}           # chữ mà thiếu là đổi phạm vi cam kết
SAFE = {"viết đủ chữ hồ sơ dự thầu": lambda t: t.replace("E-HSDT", "hồ sơ dự thầu").replace("E-HSMT", "hồ sơ mời thầu"), "kiểu dấu huỷ, thoả": lambda t: t.replace("hủy", "huỷ").replace("thỏa", "thoả"),
        "bỏ thỏa thuận khung": lambda t: t.replace(", thỏa thuận khung", ""), "số 5 thay 05": lambda t: t.replace("05 ngày", "5 ngày"), "đánh số 1)": lambda t: re.sub(r"(?m)^(\d)\. ", r"\1) ", t),
        "gạch đầu dòng": lambda t: re.sub(r"(?m)^\d\. ", "- ", t), "ngắt dòng giữa câu": lambda t: t.replace(" hợp đồng", "\nhợp đồng"), "viết hoa toàn bộ chữ Nhà thầu": lambda t: t.replace("Nhà thầu", "NHÀ THẦU"),
        "bên được bảo lãnh": lambda t: t.replace("Nhà thầu", "Bên được bảo lãnh"), "bên thụ hưởng": lambda t: t.replace("Chủ đầu tư", "Bên thụ hưởng"), "hai khoảng trắng": lambda t: t.replace(" ", "  ")}


def look(text: str, form: str, day: dt.date, tmp: Path) -> str:
    """LOI: thiếu chữ hoặc thiếu cả cam kết; XEM: khác chữ; YEN: không báo gì."""
    tmp.write_text("BẢO LÃNH DỰ THẦU\nvề vi phạm của nhà thầu trong các trường hợp sau đây:\n" + text + "\nTrường hợp Nhà thầu trúng thầu, bảo lãnh hết hiệu lực.", encoding="utf-8")
    lines, score, gaps, _ = pledge.compare(ingest.load(tmp), form, day)
    return "LOI" if len(score) < len(lines) or any(g.kind == "THIEU_CHU" for g in gaps) else "XEM" if gaps else "YEN"


def one(job: tuple[str, str]) -> dict:
    form, tt = job
    lines = [re.sub(r"_+ ?\[[^\]]*\]", "Công ty A và Công ty B", x) for x in wording(form, DAYS[tt]) if re.match(r"\d\. ", x)]
    out = {"ten": f"Mẫu {form}, TT {tt}", "bo_chu": {}, "bo_chu_chinh": {}, "vo_hai": {}, "yen": []}
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.txt"
        for i, line in enumerate(lines):
            w = line.split(" ")
            for j in range(1, len(w)):
                got = look("\n".join([*lines[:i], " ".join(w[:j] + w[j + 1:]), *lines[i + 1:]]), form, DAYS[tt], f)
                out["bo_chu"][got] = out["bo_chu"].get(got, 0) + 1
                if w[j].strip(",;.").lower() in KEY:
                    out["bo_chu_chinh"][got] = out["bo_chu_chinh"].get(got, 0) + 1
                if got == "YEN":
                    out["yen"].append(w[j].strip(",;."))
        for name, change in {"nguyên văn": lambda t: t, **SAFE}.items():
            got = look(change("\n".join(lines)), form, DAYS[tt], f)
            out["vo_hai"][name] = got
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(2) as ex:
        rows = list(ex.map(one, [(a, b) for a in ("04A", "04B") for b in DAYS]))
    add = lambda k, v: sum(r[k].get(v, 0) for r in rows)        # noqa: E731
    for k, ten in (("bo_chu", "Bỏ một chữ bất kỳ"), ("bo_chu_chinh", "Bỏ một chữ hoặc, không, từ chối, phải")):
        n = sum(sum(r[k].values()) for r in rows)
        print(f"{ten}: {n} thư, báo lỗi {add(k, 'LOI')}, chuyển người xem {add(k, 'XEM')}, không báo {add(k, 'YEN')}")
    print("Chữ bỏ đi mà không báo:", sorted({w.lower() for r in rows for w in r["yen"]}))
    bad = [(r["ten"], k, v) for r in rows for k, v in r["vo_hai"].items() if v != "YEN"]
    print(f"Viết lại vô hại: {sum(len(r['vo_hai']) for r in rows)} thư, báo nhầm {len(bad)}", *bad, sep="\n  ")
