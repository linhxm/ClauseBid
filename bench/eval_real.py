"""Đo trên dữ liệu thật: 7 bộ HSMT công bố và các lỗi do Báo Đấu thầu chỉ ra. Chạy: python bench/eval_real.py [--chi-tiet]"""
import datetime as dt
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bench")]
from clausebid.core.budget import Budget  # noqa: E402
from clausebid.core.gate import Gate  # noqa: E402
from clausebid.core.textvi import fold  # noqa: E402
from clausebid.tender import checks, extract, ingest, laws, rules  # noqa: E402

MONEY = ("bao_dam_gia_tri", "doanh_thu", "nguon_luc", "hop_dong_tt", "hsdt_ngay", "bao_dam_ngay")
ISSUE_DAY = dt.date(2026, 12, 1)


def one(name: str) -> dict:
    """Mỗi hồ sơ: số trường đúng, sót, sai và các phát hiện."""
    gold = yaml.safe_load((ROOT / "bench/real/labels.yaml").read_text(encoding="utf-8"))[name]
    p = extract.parse(ingest.load(ROOT / f"data/public/{name}.pdf"))
    ok, miss, wrong = [], [], []
    for k in ("ten_goi", "chu_dau_tu", "loai", "phat_hanh", "dong_thau"):
        got, want = getattr(p, k), gold.get(k)
        got = None if got in ("", "khac") else got
        if want:
            good = got and (got == want if k not in ("ten_goi", "chu_dau_tu") else fold(want) in fold(got))
            (ok if good else wrong if got else miss).append(k)
        elif got:
            wrong.append(f"{k}={got}")
    for k in MONEY:
        got, want = {r.value for r in p.reqs if r.kind == k}, set(gold.get(k, []))
        ok += [k] * len(got & want)
        miss += [f"{k}={v}" for v in want - got]
        wrong += [f"{k}={v}" for v in got - want]
    for k in ("nhan_su", "thiet_bi"):
        n, want = len({r.value for r in p.reqs if r.kind == k}), gold.get(k, 0)
        ok += [k] * min(n, want)
        miss += [k] * max(0, want - n)
        wrong += [k] * max(0, n - want)
    gate = Gate(None, ingest.read_span, Budget(60, 5))
    table = laws.LawTable.load()
    found = checks.run_checks(p, table, gate) + rules.run_rules(p, rules.load_rules(), table, gate)[0]
    want = set(gold.get("phat_hien", []))
    got = [c.checks["rule"] for c in found]
    return {"ten": name, "trang": len(p.doc.pages), "ok": ok, "miss": miss, "wrong": wrong, "bat": sorted(want & set(got)), "sot": sorted(want - set(got)),
            "nham": [x for x in got if x not in want]}


def news(f: Path) -> dict[str, list]:
    """Mỗi mục báo nêu là một HSMT thu nhỏ: chỉ có câu bị nêu, giá gói và lĩnh vực suy từ tên gói."""
    out: dict[str, list] = {}
    table, rs = laws.LawTable.load(), rules.load_rules()
    want = {"hop_dong_tt": "D5-HDTT-QUYMO", "nguon_luc": "D6-NGUONLUC"}
    with tempfile.TemporaryDirectory() as d:
        for i, x in enumerate(yaml.safe_load(f.read_text(encoding="utf-8"))):
            money = lambda v: f"{v:,}".replace(",", ".")        # noqa: E731
            body = x.get("cau") or (f"Nhà thầu đã hoàn thành tối thiểu 01 hợp đồng tương tự, có quy mô (giá trị) tối thiểu: {money(x['yeu_cau'])} VND." if x["loai"] == "hop_dong_tt"
                                    else f"Yêu cầu về nguồn lực tài chính cho gói thầu: giá trị tối thiểu: {money(x['yeu_cau'])} VND.")
            path = Path(d) / f"{i}.txt"
            path.write_text(f"Tên gói thầu: {x['goi']}\nNgày phát hành HSMT: {ISSUE_DAY:%d/%m/%Y}\n" + (f"Giá gói thầu: {money(x['gia'])} đồng\n" if x.get("gia") else "")
                            + "Chương III. TIÊU CHUẨN ĐÁNH GIÁ\n" + body + "\n", encoding="utf-8")
            p, gate = extract.parse(ingest.load(path)), Gate(None, ingest.read_span, Budget(60, 5))
            got = {c.checks["rule"] for c in checks.run_checks(p, table, gate) + rules.run_rules(p, rs, table, gate)[0]}
            out.setdefault(x["loai"], []).append((want.get(x["loai"], x["loai"]) in got, x, p.loai))
    return out


def qa(name: str) -> list[tuple[bool, bool, str]]:
    """(trả lời được không, đúng không, câu hỏi). Câu không có trong hồ sơ thì đúng nghĩa là từ chối."""
    from clausebid.tender import ask, fit
    from clausebid.tender.pipeline import Service
    qs = yaml.safe_load((ROOT / "bench/real/questions.yaml").read_text(encoding="utf-8"))
    s = Service(tempfile.mkdtemp())
    s.llm = None
    rid = s.review(ROOT / f"data/public/{name}.pdf", fit.load_profile(ROOT / "data/profiles/sample-company.json"))["id"]
    out = []
    for x in qs["ho_so"].get(name, []):
        a = s.ask(rid, x["hoi"])
        text = " ".join(" ".join([t["cau"] for t in a["tra_loi"]] + [d["text"] for d in a["doan"][:3]]).split()).lower()
        out.append((True, x["co"].lower() in text, x["hoi"]))
    for q in qs["khong_co"]:
        a = s.ask(rid, q)
        out.append((False, not a["tra_loi"] and not a["doan"], q))
    return out


def main() -> None:
    from eval_rules import wilson
    show = "--chi-tiet" in sys.argv
    names = list(yaml.safe_load((ROOT / "bench/real/labels.yaml").read_text(encoding="utf-8")))
    with ProcessPoolExecutor(4) as ex:
        rows, sets = ex.map(one, names), {f.stem: ex.submit(news, f) for f in sorted((ROOT / "bench/real").glob("news*.yaml"))}
        asked = [x for r in ex.map(qa, names) for x in r]
        rows = list(rows)
        sets = {k: v.result() for k, v in sets.items()}
    print("A. 7 bộ hồ sơ thật, tổng", sum(r["trang"] for r in rows), "trang")
    for r in rows:
        print(f"  {r['ten']:<15} đúng {len(r['ok']):>2}, sót {len(r['miss'])}, sai {len(r['wrong'])}; vấn đề bắt đúng {len(r['bat'])}, sót {len(r['sot'])}, báo nhầm {len(r['nham'])}")
        if show and (r["miss"] or r["wrong"] or r["sot"] or r["nham"]):
            print("     ", r["miss"], r["wrong"], r["sot"], r["nham"])
    ok, miss, bad = (sum(len(r[k]) for r in rows) for k in ("ok", "miss", "wrong"))
    print("  Trích đúng trên số đã trích:", wilson(ok, ok + bad), "\n  Trích đủ trên số phải trích:", wilson(ok, ok + miss))
    print("  Báo nhầm:", sum(len(r["nham"]) for r in rows), "trên", sum(r["trang"] for r in rows), "trang")
    for name, got in sets.items():
        print(f"\nB. Lỗi thật do Báo Đấu thầu chỉ ra, tệp {name}.yaml")
        for k, v in sorted(got.items()):
            print(f"  {k:<22} bắt được", wilson(sum(a for a, *_ in v), len(v)))
            if show:
                for a, x, loai in v:
                    if not a:
                        print("     sót:", loai, "|", x["goi"][:70], "|", x.get("cau", f"{x.get('yeu_cau', 0) / x.get('gia', 1):.1%}")[:200])


    yes, no = [x for x in asked if x[0]], [x for x in asked if not x[0]]
    print("\nC. Hỏi hồ sơ, chạy ngoại tuyến\n  Câu có trong hồ sơ, trả lời đúng ở 3 đoạn đầu:", wilson(sum(x[1] for x in yes), len(yes)),
          "\n  Câu không có trong hồ sơ, từ chối đúng:     ", wilson(sum(x[1] for x in no), len(no)))
    if show:
        print("\n".join(f"     sai: {x[2]}" for x in asked if not x[1]))


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8")
    main()
