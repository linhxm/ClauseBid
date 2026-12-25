"""Đo phần dùng mô hình chạy tại máy: python bench/eval_ai.py [thư mục mô hình suy diễn, tùy chọn]

A. Tìm gói: kiểm ngược trên các gói đã có kết quả.
B. Điều khoản: mô hình nhỏ có tự phân biệt được câu vi phạm với câu hợp lệ không, so với luật kiểm và với đoán ngẫu nhiên.
   Phần suy diễn cần tải riêng Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 (model_quantized.onnx, tokenizer.json).
"""
import sys
import time
from pathlib import Path

import yaml

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]
from eval_rules import wilson  # noqa: E402

from clausebid.core import embed  # noqa: E402
from clausebid.tender import find, market, rules  # noqa: E402


def auc(pos: list[float], neg: list[float]) -> float:
    return sum((p > n) + .5 * (p == n) for p in pos for n in neg) / len(pos) / len(neg)


def entail(home: Path, pairs: list[tuple[str, str]]) -> list[float]:
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    o = ort.SessionOptions()
    o.intra_op_num_threads, o.log_severity_level = 4, 3
    s, t = ort.InferenceSession(str(home / "model_quantized.onnx"), o, providers=["CPUExecutionProvider"]), Tokenizer.from_file(str(home / "tokenizer.json"))
    t.enable_padding(pad_id=0, pad_token="[PAD]")
    names, out = {i.name for i in s.get_inputs()}, []
    for i in range(0, len(pairs), 8):
        e = t.encode_batch(pairs[i:i + 8])
        feed = {"input_ids": [x.ids for x in e], "attention_mask": [x.attention_mask for x in e], "token_type_ids": [x.type_ids for x in e]}
        z = s.run(None, {k: np.array(v, dtype=np.int64) for k, v in feed.items() if k in names})[0]
        p = np.exp(z - z.max(1, keepdims=True))
        out += (p[:, 0] / p.sum(1)).tolist()
    return out


def main() -> None:
    print(f"Mô hình so nghĩa: {embed.ready() or 'chưa có, chạy tools/get_model.py'}\n")
    t = time.time()
    b = find.backtest(list(market.seed()))
    n = b["so_lan"]
    print(f"A. Tìm gói: {n} lần một nhà thầu quay lại dự thầu, mỗi lần xếp {b['danh_sach']} gói, {time.time() - t:.0f} giây")
    print(f"  {'chọn bừa':18} trong {b['k']} gói đầu {b['chon_bua'] / n:.0%}, tính theo xác suất")
    for k, v in b["cach"].items():
        print(f"  {k:18} trong {b['k']} gói đầu {wilson(v['trong_k'], n)}; trong 5 gói đầu {v['trong_5']}; hạng nghịch đảo {v['mrr']}")
    rs = {r.id: r for r in rules.load_rules()}
    gold = yaml.safe_load(Path(__file__).with_name("labels.yaml").read_text(encoding="utf-8"))
    rows = [(rid, bad, x) for rid, g in gold.items() for bad, k in ((True, "vi_pham"), (False, "hop_le")) for x in g[k]]
    pos, neg = sum(b for _, b, _ in rows), sum(not b for _, b, _ in rows)
    print(f"\nB. Phân biệt {pos} câu vi phạm với {neg} câu hợp lệ. 50% là đoán ngẫu nhiên, 100% là tách hẳn.")

    def show(name: str, score: list[float], bar: float | None = None) -> None:
        a, z = [s for s, r in zip(score, rows) if r[1]], [s for s, r in zip(score, rows) if not r[1]]
        print(f"  {name:22} xếp đúng thứ tự {auc(a, z):.0%}" + (f"; ngưỡng {bar}: bắt {sum(s >= bar for s in a)}/{pos}, nhầm {sum(s >= bar for s in z)}/{neg}" if bar else ""))

    if embed.ready():
        ex = {r.id: embed.vectors(list(r.vi_du_phai_bat)) for r in rs.values()}
        show("so nghĩa với ví dụ", [max(embed.near(v, e) for e in ex[r[0]]) for r, v in zip(rows, embed.vectors([x for *_, x in rows]))])
    if len(sys.argv) > 1:
        show("suy diễn mDeBERTa", entail(Path(sys.argv[1]), [(x, rs[r].dieu_kien) for r, _, x in rows]), .5)
    show("luật kiểm mẫu câu", [float(rules.fires(rs[r], x) and not rs[r].exception(x)) for r, _, x in rows], .5)


if __name__ == "__main__":
    main()
