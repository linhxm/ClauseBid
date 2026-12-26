"""Đo phép tự thử trên thư lập cho 16 gói thật: cài từng lỗi, đếm số lỗi bộ kiểm nêu ra. Chạy: python bench/eval_selftest.py

Tên gói, chủ đầu tư, nhà thầu lấy từ kết quả đấu thầu đã công bố. Thư điền theo Mẫu số 04A, 04B, không phải thư của ngân hàng thật.
"""
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bench")]
from eval_letter import DAYS, rows  # noqa: E402

from clausebid.core.budget import Budget  # noqa: E402
from clausebid.core.gate import Gate  # noqa: E402
from clausebid.core.textvi import fmt_money, number_to_words  # noqa: E402
from clausebid.tender import draft, extract, ingest, mutate  # noqa: E402


def one(row: tuple[str, str, list[str]]) -> dict:
    goi, mua, team = row
    d = Path(tempfile.mkdtemp())
    (g := d / "ld.txt").write_text("THỎA THUẬN LIÊN DANH\n" + "\n".join(f"Thành viên {i}: {x}, tỷ lệ {100 // len(team)} %" for i, x in enumerate(team, 1)), encoding="utf-8")
    base = extract.parse(ingest.load(ROOT / "data/samples/01-road-a.pdf"))
    p = extract.Package(base.doc, base.clauses, ten_goi=goi, chu_dau_tu=mua, loai="xay_lap", tui=1, phat_hanh=DAYS["168/2026"], dong_thau=base.dong_thau, reqs=base.reqs)
    v = p.one("bao_dam_gia_tri").value
    text = "\n".join("".join(t for t, _ in r) for r in draft.fill("04B" if len(team) > 1 else "04A", {"nha_thau": " + ".join(team), "goi": goi, "chu_dau_tu": mua, "tien": f"{fmt_money(v)} (bằng chữ: {number_to_words(v).capitalize()} đồng)", "ngay": "150", "d": "08", "m": "01", "y": "2027"}, p.phat_hanh))
    (f := d / "thu.txt").write_text(text, encoding="utf-8")
    return mutate.run(p, ingest.load(f), Gate(None, ingest.read_span, Budget(180, 10)), [ingest.load(g)] if len(team) > 1 else [], team[0]) | {"goi": goi}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(4) as ex:
        got = list(ex.map(one, rows(16)))
    c = Counter()
    for r in got:
        c.update({k: r[k] for k in ("cai", "bat", "loi", "vo_hai")} | {"nham": len(r["bao_nham"])})
    print(f"{len(got)} thư: cài {c['cai']} lỗi, nêu ra {c['bat']} (báo lỗi {c['loi']}, chuyển người xem {c['bat'] - c['loi']}), không nhận ra {c['cai'] - c['bat']}")
    print(f"Cách viết vô hại: {c['vo_hai']}, báo nhầm {c['nham']}", *[r["bao_nham"] for r in got if r["bao_nham"]])
    n = Counter()
    for r in got:
        for g in r["nhom"]:
            n[g["nhom"], "cai"] += g["cai"]
            n[g["nhom"], "bat"] += g["loi"] + g["xem"]
    for k in dict.fromkeys(a for a, _ in n):
        print(f"  {k}: {n[k, 'bat']} trên {n[k, 'cai']}")
    print("Không nhận ra:", *[f"{x} | {r['goi'][:50]}" for r in got for x in r["sot"]][:25], sep="\n  ")
