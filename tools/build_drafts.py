"""Lấy nguyên văn Mẫu số 04A, 04B và giấy ủy quyền từ bộ mẫu Word của Thông tư 79/2025/TT-BTC.

    python -I -X utf8 tools/build_drafts.py <tệp Mẫu 3A .docx> data/templates/drafts.json
"""
import json
import sys
import unicodedata

import docx

t = [unicodedata.normalize("NFC", p.text).strip() for p in docx.Document(sys.argv[1]).paragraphs]
at = lambda s: next(i for i, x in enumerate(t) if x.startswith(s))        # noqa: E731
out = {}
for key, start, stop in (("04A", "Mẫu số 04A", "Ghi chú"), ("04B", "Mẫu số 04B", "Ghi chú"), ("UQ", "Mẫu số 17", "Ghi chú")):
    a = at(start)
    b = next(i for i in range(a, len(t)) if t[i].startswith(stop))
    c = next(i for i in range(b, len(t)) if not t[i] or (i > b and t[i].startswith("Mẫu số")))
    out[key] = {"mau": t[a].split("(")[0].strip(), "dong": [x for x in t[a + 1:b] if x], "ghi_chu": [x for x in t[b + 1:c] if x]}
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k: (len(v["dong"]), len(v["ghi_chu"])) for k, v in out.items()})
