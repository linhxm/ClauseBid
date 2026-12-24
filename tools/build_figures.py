"""Vẽ các hình SVG của bản đề xuất: python tools/build_figures.py

Ảnh màn hình (screen-*.png) chụp từ ứng dụng đang chạy, không tạo ở đây.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "figures"
NAVY, RED, GOLD, GREY, INK, MUT = "#1f3864", "#b3261e", "#ffe37a", "#cfd6df", "#1f2328", "#57606a"
CSS = f"""text{{font-family:'Segoe UI',Arial,sans-serif;fill:{INK}}}.h{{font-size:19px;font-weight:700;fill:{NAVY}}}.t{{font-size:16.5px}}
.s{{font-size:15px;fill:{MUT}}}.b{{font-weight:700}}.m{{text-anchor:middle}}.e{{text-anchor:end}}.w{{fill:#fff}}"""
# Trang có nội dung riêng của bộ hồ sơ 171 trang, lấy từ thẻ Đọc nhanh.
OWN = {1, 2, 10, 25, 36, 37, 38, 40, 41, 43, 44, 45, 46, 47, 48, 50, 51, 60, 61, 62, 63, 64, 65, 66, 130, 131, 132, 133, 149, 152, 158, 159, 169, 170}


def tx(x, y, s, c="t", extra=""):
    return f'<text class="{c}" x="{x}" y="{y}" {extra}>{s}</text>'


def rc(x, y, w, h, fill, stroke="none", r=3, sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def ln(x1, y1, x2, y2, c=MUT, w=1.6, extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" {extra}/>'


def save(name, w, h, label, body):
    defs = f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 10 5 0 10z" fill="{MUT}"/></marker></defs>'
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><style>{CSS}</style>{defs}{"".join(body)}</svg>', encoding="utf-8")


def highlights():
    def mismatch(x, y):
        return [rc(x, y + 8, 272, 38, "#fff", GREY), tx(x + 136, y + 33, "2.500.000.000 đồng", "t b m"),
                rc(x, y + 70, 272, 38, "#fff", RED, 3, 1.6), tx(x + 136, y + 95, "“hai tỷ, năm triệu đồng”", "t b m"),
                f'<circle cx="{x + 136}" cy="{y + 58}" r="13" fill="{RED}"/>', tx(x + 136, y + 64, "≠", "t b m w")]

    def pages(x, y):
        out = []
        for i in range(171):
            c, r = i % 25, i // 25
            out.append(rc(x + c * 11, y + 5 + r * 15, 8, 12, NAVY if i + 1 in OWN else "#dfe4ea", r=1))
        return out

    def laws(x, y):
        return [rc(x, y + 22, 176, 30, NAVY), tx(x + 88, y + 43, "Luật 22/2023", "s b m w"), rc(x + 180, y + 22, 92, 30, "#8fa3bf"), tx(x + 226, y + 43, "60/2026", "s b m w"),
                tx(x + 178, y + 14, "01/03/2027", "s m"), ln(x + 132, y + 58, x + 132, y + 84, RED, 2), f'<circle cx="{x + 132}" cy="{y + 57}" r="5" fill="{RED}"/>',
                tx(x + 132, y + 102, "Gói phát hành 14/12/2026", "s b m")]

    def proof(x, y):
        out = [rc(x, y + 6, 150, 44, "#fff", GREY), tx(x + 10, y + 33, "Kết luận", "t b"), ln(x + 150, y + 28, x + 180, y + 55, MUT, 1.8, 'marker-end="url(#a)"'), rc(x + 184, y + 2, 88, 108, "#fff", GREY)]
        for i in range(7):
            out.append(rc(x + 194, y + 14 + i * 13, 68 if i % 3 else 50, 5, "#dfe4ea", r=1))
        return out + [rc(x + 190, y + 47, 76, 19, GOLD), rc(x + 194, y + 53, 68, 5, INK, r=1), tx(x, y + 82, "đúng trang,", "s"), tx(x, y + 102, "đúng dòng", "s")]

    def price(x, y):
        out = []
        for i, (t, n) in enumerate((("0,5%", 3), ("1%", 5), ("2%", 17), ("5%", 20), ("10%", 26))):
            out += [tx(x + 42, y + 17 + i * 22, t, "s e"), rc(x + 50, y + 5 + i * 22, n / 28 * 160, 14, NAVY, r=2), tx(x + 272, y + 17 + i * 22, f"{n}/28", "s e")]
        return out

    def clash(x, y):
        return [rc(x, y + 6, 190, 24, NAVY), tx(x + 10, y + 24, "Gói A", "s b w"), rc(x + 72, y + 40, 190, 24, "#8fa3bf"), tx(x + 82, y + 58, "Gói B", "s b w"),
                rc(x + 72, y + 2, 118, 66, "none", RED, 3, 2), tx(x + 272, y + 90, "cần 3 máy đào", "s b e", f'style="fill:{RED}"'), tx(x + 272, y + 109, "công ty có 2", "s e")]
    tiles = [("Bắt lỗi làm mất gói thầu", ("Đọc số tiền bằng chữ thành số rồi", "so. Kiểm cả bảng giá, đơn dự thầu."), mismatch),
             ("Đọc 34 trang thay vì 171", ("Gạt chữ của mẫu ban hành, chỉ giữ", "phần chủ đầu tư tự viết thêm."), pages),
             ("Luật đúng ngày của từng gói", ("Văn bản đổi thì luật kiểm liên quan", "tự khóa, chờ người rà lại."), laws),
             ("Bằng chứng mở được ngay", ("Bấm vào là tới đúng dòng trên trang", "gốc. Trích không khớp thì bị loại."), proof),
             ("Đối thủ và giá, có nguồn", ("Giảm bao nhiêu thì thấp hơn giá trúng", "của các gói tương tự có cạnh tranh."), price),
             ("Nên theo những gói nào cùng lúc", ("Tìm gói dùng trùng người, trùng máy,", "rồi chọn nhóm gói có giá trị lớn nhất."), clash)]
    body = []
    for i, (h, t, pic) in enumerate(tiles):
        x, y = (i % 3) * 318, (i // 3) * 226
        body += [rc(x + 1, y + 1, 302, 212, "#f6f8fb", GREY, 6), *pic(x + 16, y + 12), tx(x + 16, y + 154, f"{h}", "h", 'style="font-size:17.5px"'), tx(x + 16, y + 178, t[0], "s"), tx(x + 16, y + 199, t[1], "s")]
    save("highlights.svg", 940, 440, "Sáu điểm nổi bật của BidProof", body)


def feature_map():
    cols = [("1. Chọn gói", [("Hồ sơ năng lực", "khai một lần, báo nên dự hay không"), ("Đối thủ và giá", "ai có thể dự, mức giảm thường gặp"), ("Kế hoạch nhiều gói", "trùng người, máy; nên theo gói nào"), ("Thị trường", "nhà thầu nào hay trúng, ở đâu"), ("Lịch và mốc", "tính lùi từ ngày đóng thầu")]),
            ("2. Đọc và hỏi lại", [("Đọc nhanh", "chỉ phần riêng của gói"), ("Bảng đáp ứng", "từng yêu cầu: đạt, thiếu, chưa làm"), ("Hỏi hồ sơ", "gõ hoặc nói, trả lời kèm số trang"), ("Soát điều khoản", "tìm điều cần hỏi, soạn văn bản Word"), ("So bản sửa đổi", "câu nào, con số nào đã đổi")]),
            ("3. Lập và nộp hồ sơ", [("Soạn giấy tờ", "thư bảo lãnh, giấy ủy quyền"), ("Kiểm thư bảo lãnh", "số tiền, hiệu lực, tên, cam kết"), ("Kiểm bảng giá Excel", "nhân, cộng, thiếu hạng mục"), ("Kiểm đơn, liên danh", "hiệu lực, tỷ lệ công việc"), ("Soi chỗ sót", "tên đơn vị khác, chỗ chưa điền")])]
    body, H = [], 60 + 5 * 58
    for i, (h, items) in enumerate(cols):
        x = i * 318
        tip = 16 if i < 2 else 0
        body += [f'<path d="M{x} 2H{x + 304 - tip}L{x + 304} 24 {x + 304 - tip} 46H{x}z" fill="{NAVY}"/>', tx(x + 16, 31, h, "h w", 'style="fill:#fff"')]
        for k, (a, b) in enumerate(items):
            y = 60 + k * 58
            body += [rc(x + 1, y, 302, 50, "#fff", GREY), tx(x + 14, y + 21, a, "t b"), tx(x + 14, y + 40, b, "s", 'style="font-size:14.5px"')]
    y = H + 8
    body += [rc(1, y, 938, 66, "#eaf0f7", NAVY, 4), tx(16, y + 27, "Nền chung", "t b", f'style="fill:{NAVY}"')]
    for x, a, b in ((130, "Nhận nhiều loại tệp", "PDF, Word, Excel, ảnh"), (338, "Bằng chứng mở được", "đúng trang, đúng dòng"), (546, "Luật đúng ngày", "5 văn bản có toàn văn"), (740, "Lặp lại y hệt", "cùng hồ sơ, cùng kết quả")):
        body += [tx(x, y + 27, a, "t b"), tx(x, y + 48, b, "s", 'style="font-size:14.5px"')]
    save("feature-map.svg", 940, y + 68, "Bản đồ tính năng theo ba giai đoạn của một gói thầu", body)


def workflow():
    cols = [("Đầu vào", None, ["Hồ sơ mời thầu", "Hồ sơ năng lực", "Hồ sơ dự thầu", "Câu hỏi, giọng nói"], 0),
            ("1. Đọc", ("SmartReader", "SmartVoice"), ["Trang quét, ảnh, bảng", "Lời nói thành chữ", "PDF, Word, Excel"], 1),
            ("2. Hiểu", ("LLM, SmartBot", "Embedding"), ["Đề cử điều khoản", "Tìm đoạn theo nghĩa", "Luật đúng ngày"], 1),
            ("3. Kiểm chứng", None, ["Đọc lại đúng dòng", "Tính lại bằng mã", "Không khớp thì loại"], 2),
            ("Kết quả", None, ["Phát hiện kèm trang", "Văn bản Word, Excel", "Lịch, đối thủ, giá", "Bản đọc thành tiếng"], 0)]
    body = []
    for i, (h, api, items, kind) in enumerate(cols):
        x = i * 192
        body += [rc(x + 1, 2, 170, 236, "#eaf0f7" if kind == 2 else "#fff", NAVY if kind else GREY, 5, 2 if kind == 2 else 1.2), tx(x + 86, 28, h, "h m")]
        y = 58
        for a in api or ():
            body += [rc(x + 14, y - 18, 144, 28, NAVY, r=4), tx(x + 86, y + 1, a, "s b m w")]
            y += 34
        y = 136 if api else 74
        step = 34 if api else (38 if len(items) == 4 else 44)
        for t in items:
            body.append(tx(x + 86, y, t, "s m", f'style="fill:{INK};font-size:14.5px"'))
            y += step
        if i < 4:
            body.append(ln(x + 172, 120, x + 190, 120, MUT, 1.8, 'marker-end="url(#a)"'))
    save("workflow.svg", 940, 240, "Quy trình xử lý và dịch vụ VNPT AI", body)


def results():
    rows = [("Trích đủ yêu cầu từ 7 hồ sơ thật", 24 / 71, "24/71", 70 / 71, "70/71"), ("Bắt lỗi thật do báo nêu (tập giữ riêng)", 0, "0/74", 64 / 74, "64/74")]
    body = [rc(330, 4, 16, 14, "#b7c2d0", r=2), tx(352, 17, "Bản đầu", "s"), rc(450, 4, 16, 14, NAVY, r=2), tx(472, 17, "Bản hiện tại", "s")]
    for i, (n, a, ta, b, tb) in enumerate(rows):
        y = 40 + i * 64
        body += [tx(0, y + 27, n, "t"), rc(330, y, max(a * 520, 3), 18, "#b7c2d0", r=2), tx(330 + max(a * 520, 3) + 10, y + 15, ta, "s"), rc(330, y + 22, b * 520, 18, NAVY, r=2), tx(330 + b * 520 + 10, y + 37, tb, "t b")]
    save("results.svg", 940, 152, "Kết quả trước và sau khi nâng cấp", body)


for f in (highlights, feature_map, workflow, results):
    f()
