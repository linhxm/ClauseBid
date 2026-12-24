"""Lấy nguyên văn Mẫu số 04A, 04B và giấy ủy quyền từ bộ mẫu Word của Thông tư 79/2025/TT-BTC, rồi dựng bản sửa bởi Thông tư 168/2026/TT-BTC.

    python -I -X utf8 tools/build_drafts.py <tệp Mẫu 3A .docx> data/templates/drafts.json
    python -I -X utf8 tools/build_drafts.py - data/templates/drafts.json          (chỉ dựng lại bản 168 từ tệp có sẵn)

Thông tư 168/2026 chỉ công bố bản PDF quét. Phần sửa dưới đây chép từ Phụ lục I của bản đó và đã đọc đối chiếu bằng mắt ngày 24/12/2026.

Mỗi mẫu có hai bản. Bản thường dùng cho Mẫu hồ sơ 3A, 4A, 5A, 11A, 12A. Bản đuôi “-TT” có thêm cam kết về thương thảo hợp đồng, dùng cho
các mẫu 3B, 4B, 5B, 7A đến 10B, 11B, 12B (Phụ lục II của Thông tư 168). Câu này đối chiếu với tệp Word Mẫu 3B, 10A của Thông tư 79 ngày 25/12/2026.
Mẫu mới dùng chung cho bảo lãnh và chứng nhận bảo hiểm bảo lãnh; theo ghi chú (1) của mẫu, thư bảo lãnh bỏ cụm từ “Chứng nhận bảo hiểm bảo lãnh”.
"""
import json
import sys
import unicodedata

FRAME = ", thỏa thuận khung"
TT168 = (("Ngày phát hành bảo lãnh:", "Ngày phát hành:"), ("hoàn thiện hợp đồng trong thời hạn", f"hoàn thiện hợp đồng{FRAME} trong thời hạn"),
         ("ký kết hợp đồng trong thời hạn", f"ký kết hợp đồng{FRAME} trong thời hạn"), ("kể từ ngày hoàn thiện hợp đồng, trừ", f"kể từ ngày hoàn thiện hợp đồng{FRAME}, trừ"),
         ("Điều 34 của Nghị định", "Điều 34 Nghị định"), ("điểm b khoản 18.5", "Mục 18.5"), ("hoặc trong vòng 30 ngày", "hoặc 30 ngày"),
         ("Bảo lãnh này có hiệu lực", "Bảo lãnh dự thầu này có hiệu lực"), ("bảo lãnh này sẽ hết", "Bảo lãnh dự thầu này sẽ hết"), ("theo bảo lãnh này đều", "theo Bảo lãnh dự thầu này đều"),
         ("Đại diện hợp pháp của ngân hàng", "Đại diện hợp pháp của bên bảo lãnh"))


NEGOTIATE = ("5. Nhà thầu không tiến hành hoặc từ chối thương thảo hợp đồng (nếu có) trong thời hạn 05 ngày làm việc kể từ ngày nhận được thông báo mời thương thảo hợp đồng "
             "hoặc đã thương thảo hợp đồng nhưng từ chối hoặc không ký biên bản thương thảo hợp đồng, trừ trường hợp bất khả kháng;")


def negotiated(lines: list[str]) -> list[str]:
    """Chèn cam kết thứ năm rồi đánh lại số các cam kết sau."""
    out = []
    for x in lines:
        if x.startswith("5. "):
            out.append(NEGOTIATE)
        out.append(f"{int(x[0]) + 1}{x[1:]}" if x[:3] in ("5. ", "6. ", "7. ") else x)
    return out


def read(path: str) -> dict:
    import docx
    t = [unicodedata.normalize("NFC", p.text).strip() for p in docx.Document(path).paragraphs]
    at = lambda s: next(i for i, x in enumerate(t) if x.startswith(s))        # noqa: E731
    out = {}
    for key, start, stop in (("04A", "Mẫu số 04A", "Ghi chú"), ("04B", "Mẫu số 04B", "Ghi chú"), ("UQ", "Mẫu số 17", "Ghi chú")):
        a = at(start)
        b = next(i for i in range(a, len(t)) if t[i].startswith(stop))
        c = next(i for i in range(b, len(t)) if not t[i] or (i > b and t[i].startswith("Mẫu số")))
        out[key] = {"mau": t[a].split("(")[0].strip(), "dong": [x for x in t[a + 1:b] if x], "ghi_chu": [x for x in t[b + 1:c] if x]}
    return out


def amended(lines: list[str]) -> list[str]:
    out = []
    for x in lines:
        for a, b in TT168:
            x = x.replace(a, b)
        out.append(x)
    return out


if __name__ == "__main__":
    src, dest = sys.argv[1:]
    data = json.load(open(dest, encoding="utf-8")) if src == "-" else read(src)
    for k in ("04A", "04B"):
        data[f"{k}-168"] = {"mau": f"{data[k]['mau']}, Thông tư 168/2026/TT-BTC", "dong": amended(data[k]["dong"]), "ghi_chu": data[k]["ghi_chu"]}
    for k in ("04A", "04B", "04A-168", "04B-168"):
        data[f"{k}-TT"] = data[k] | {"dong": negotiated(data[k]["dong"])}
    json.dump(data, open(dest, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print({k: (len(v["dong"]), len(v["ghi_chu"])) for k, v in data.items()})
