"""Có và không có mô hình ngôn ngữ khi soát điều khoản, chạy đúng luồng của sản phẩm (đề cử, hỏi từng luật, cổng kiểm chứng):
    python bench/eval_llm.py <tên mô hình> [địa chỉ] [số giây tối đa] [--hoi: chỉ đo khâu hỏi, nhanh hơn nhiều]

Mô hình mở chạy tại máy chỉ THAY THẾ TẠM cho mô hình của VNPT, để biết phần AI có đáng làm không. Cần tự tải:
  llama.cpp bản b13695 và unsloth/Qwen3.5-4B-GGUF, tệp Q4_K_M (sha256 00fe7986ff5f6b46…), khoảng 2,6 GB
  llama-server -m Qwen3.5-4B-Q4_K_M.gguf --port 8099 -c 4096 -np 1 --reasoning-budget 0
Kết quả từng câu giữ ở var/eval-llm, chạy lại thì làm tiếp phần còn thiếu. Câu mà quy tắc đã phát hiện không cần hỏi:
mô hình không được xóa phát hiện của quy tắc.

Mới:   32 câu soạn sau khi đã chốt cách hỏi (labels-fresh.yaml).   Báo:  câu trích từ hồ sơ thật do báo nêu (real/quotes.yaml).
Cũ:    64 câu đã dùng khi chỉnh cách hỏi (labels.yaml).           Thật: điều khoản lấy ngẫu nhiên từ 7 hồ sơ, không có vi phạm đã biết.
"""
import json
import random
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from eval_rules import wilson  # noqa: E402

from clausebid.core.budget import Budget  # noqa: E402
from clausebid.core.gate import Gate  # noqa: E402
from clausebid.core.llm import Gateway  # noqa: E402
from clausebid.tender import extract, ingest, laws, rules  # noqa: E402

R = {r.id: r for r in rules.load_rules()}


def real_clauses(each: int = 8) -> list[tuple[str, str]]:
    """Đoạn có từ khóa của luật nhưng quy tắc không báo, chọn ngẫu nhiên với hạt giống cố định."""
    pool: dict[str, list] = {k: [] for k in R}
    for name in yaml.safe_load((ROOT / "bench/real/labels.yaml").read_text(encoding="utf-8")):
        for c in extract.parse(ingest.load(ROOT / f"data/public/{name}.pdf")).clauses:
            t = " ".join(c.text.split())
            for k, r in R.items():
                if 40 < len(t) <= 700 and r.triggered(c.text) and not rules._skip(r, c) and not rules.fires(r, c.text):
                    pool[k].append((k, t))
    rnd = random.Random(20261225)
    return [x for v in pool.values() for x in rnd.sample(v, min(each, len(v)))]


def sentences() -> dict[str, list[tuple[str, bool, str]]]:
    def two(f: str) -> list[tuple[str, bool, str]]:
        return [(k, bad, x) for k, g in yaml.safe_load((ROOT / "bench" / f).read_text(encoding="utf-8")).items()
                for bad, n in ((True, "vi_pham"), (False, "hop_le")) for x in g[n]]
    news = yaml.safe_load((ROOT / "bench/real/quotes.yaml").read_text(encoding="utf-8"))
    return {"Mới": two("labels-fresh.yaml"), "Báo": [(x["luat"], True, x["cau"]) for x in news],
            "Cũ": two("labels.yaml"), "Thật": [(k, False, t) for k, t in real_clauses()]}


def main() -> None:
    name, url = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8099"
    limit, t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9, time.time()
    f = ROOT / "var/eval-llm" / f"{name}-flow.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    seen = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    llm, table, sets = Gateway(url + "/v1", "", ["local"], timeout=300), laws.LawTable.load(), sentences()
    with tempfile.TemporaryDirectory() as d:
        for i, (rid, _, text) in enumerate(x for rows in sets.values() for x in rows):
            if text in seen or "--hoi" in sys.argv or rules.fires(R[rid], text) or time.time() - t0 > limit:
                continue
            p = Path(d) / f"{i}.txt"
            p.write_text(text, encoding="utf-8")
            s = time.time()
            got, st = rules.run_rules(extract.parse(ingest.load(p)), list(R.values()), table, Gate(llm, ingest.read_span, Budget(300, 5)), llm)
            seen[text] = {"bao": {c.checks["rule"]: c.verdict for c in got}, "de_cu": st["mo_hinh_de_cu"], "hong": st["lo_loi"], "giay": round(time.time() - s, 1)}
            f.write_text(json.dumps(seen, ensure_ascii=False, indent=0), encoding="utf-8")
    asked = f.with_name(f"{name}-ask.json")
    say = json.loads(asked.read_text(encoding="utf-8")) if asked.is_file() else {}
    for rid, _, text in (x for k in ("Mới", "Thật", "Báo", "Cũ") for x in sets[k]):          # riêng khâu hỏi, chưa qua cổng kiểm chứng
        if f"{rid}|{text}" not in say and not rules.fires(R[rid], text) and time.time() - t0 < limit:
            say[f"{rid}|{text}"] = rules._ask(llm, R[rid], SimpleNamespace(text=text))
            asked.write_text(json.dumps(say, ensure_ascii=False, indent=0), encoding="utf-8")
    for label, rows in sets.items():
        near = [(b, rules.fires(R[k], t) or say[f"{k}|{t}"][1] == "YES" and not R[k].exception(t)) for k, b, t in rows if rules.fires(R[k], t) or f"{k}|{t}" in say]
        print(f"\n{label}, tính cả đoạn AI gợi ý đọc lại ({len(near)}/{len(rows)} câu):")
        for bad, word in ((True, "phát hiện"), (False, "báo nhầm")):
            if got := [y for b, y in near if b == bad]:
                print(f"  {word}: {wilson(sum(got), len(got))}")
    for label, rows in sets.items():
        done = [(k, b, t, rules.fires(R[k], t), seen.get(t, {}).get("bao", {})) for k, b, t in rows if t in seen or rules.fires(R[k], t)]
        bad, ok = [x for x in done if x[1]], [x for x in done if not x[1]]
        print(f"\n{label}: đo {len(done)}/{len(rows)} câu")
        if bad:
            print(f"  phát hiện, chỉ quy tắc: {wilson(sum(x[3] for x in bad), len(bad))}\n  phát hiện, thêm mô hình: {wilson(sum(x[3] or x[0] in x[4] for x in bad), len(bad))}")
        if ok:
            print(f"  báo nhầm, chỉ quy tắc: {wilson(sum(x[3] for x in ok), len(ok))}\n  báo nhầm, thêm mô hình: {wilson(sum(x[3] or bool(x[4]) for x in ok), len(ok))}")
        for k, b, t, fired, got in done:
            if b and not fired:
                print(f"    {'AI bắt' if k in got else 'vẫn sót'} {k}: {t[:140]}")
            elif not b and got:
                print(f"    nhầm {got}: {t[:140]}")
    n = [x["giay"] for x in seen.values()]
    print(f"\nTrung bình {sum(n) / max(1, len(n)):.0f} giây một câu; lô đề cử hỏng: {sum(x['hong'] for x in seen.values())}")


if __name__ == "__main__":
    main()
