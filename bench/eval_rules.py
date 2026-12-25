"""Đo precision/recall của bộ luật trên một tệp nhãn. Chạy: python bench/eval_rules.py [tệp nhãn .yaml]
Không có gateway thì đo riêng phần mẫu câu; có VNPT_GATEWAY_URL trong môi trường thì đo cả phần mô hình."""
import math
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clausebid.core.budget import Budget  # noqa: E402
from clausebid.core.gate import Gate  # noqa: E402
from clausebid.core.llm import Gateway  # noqa: E402
from clausebid.tender import extract, ingest, laws, rules  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")        # cửa sổ lệnh Windows mặc định không in được tiếng Việt


def wilson(k: int, n: int) -> str:
    """Khoảng tin cậy 95%; mẫu nhỏ thì khoảng rộng, phải in kèm để không đọc quá con số."""
    if not n:
        return "không tính được"
    z, p = 1.96, k / n
    c, h = p + z * z / 2 / n, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return f"{p:.0%} ({k}/{n}; KTC 95%: {max(0, (c - h) / (1 + z * z / n)):.0%} đến {min(1, (c + h) / (1 + z * z / n)):.0%})"


def main() -> None:
    f = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("labels.yaml"))
    gold = yaml.safe_load(f.read_text(encoding="utf-8"))
    llm, table, rs = Gateway.from_env(), laws.LawTable.load(), rules.load_rules()
    print(f"Bộ nhãn: {f.name} | chế độ: {'có mô hình' if llm else 'ngoại tuyến, chỉ mẫu câu'}\n")
    tp = fp = fn = 0
    miss, wrong, by = [], [], {r.id: r for r in rs}
    with tempfile.TemporaryDirectory() as d:
        for i, (rid, text, bad) in enumerate((r, t, b) for r, g in gold.items() for b, k in ((True, "vi_pham"), (False, "hop_le")) for t in g[k]):
            p = Path(d) / f"{i}.txt"
            p.write_text(text, encoding="utf-8")
            pkg = extract.parse(ingest.load(p))
            got = {c.checks["rule"] for c in rules.run_rules(pkg, rs, table, Gate(llm, ingest.read_span, Budget(60, 5)), llm)[0]}
            want = {rid} if bad else set()
            got -= {r for r, g in gold.items() if text in g['vi_pham']} - want      # một câu có thể phạm hai luật
            tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
            miss += [(x, text) for x in want - got]
            wrong += [(x, text) for x in got - want]
    print("Precision:", wilson(tp, tp + fp))
    print("Recall:   ", wilson(tp, tp + fn))
    pos = [(by[r], t) for r, g in gold.items() for t in g["vi_pham"]]
    print("Bộ lọc từ khóa giữ lại:", wilson(sum(r.triggered(t) for r, t in pos), len(pos)),
          "câu vi phạm. Đây sẽ là trần recall nếu mô hình không được tự đề cử điều khoản.")
    for name, rows in (("Bắt hụt", miss), ("Báo nhầm", wrong)):
        print(f"\n{name}: {len(rows)}")
        for rid, t in rows:
            print(f"  {rid}: {t}")


if __name__ == "__main__":
    main()
