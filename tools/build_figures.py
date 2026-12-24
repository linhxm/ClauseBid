"""Vẽ các hình SVG của bản đề xuất: python tools/build_figures.py

Ảnh màn hình (screen-*.png) chụp từ ứng dụng đang chạy, không tạo ở đây.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "figures"
# Hình chỉ dùng đen, trắng, xám; nhấn bằng nét đậm. Màu chỉ có trong ảnh chụp giao diện.
DARK, LINE, RULE, FILL, PALE, INK, MUT = "#333", "#8c8c8c", "#d6d6d6", "#e4e4e4", "#f3f3f3", "#111", "#555"
# Trang có nội dung riêng của bộ hồ sơ 171 trang, lấy từ thẻ Đọc nhanh.
OWN = {1, 2, 10, 25, 36, 37, 38, 40, 41, 43, 44, 45, 46, 47, 48, 50, 51, 60, 61, 62, 63, 64, 65, 66, 130, 131, 132, 133, 149, 152, 158, 159, 169, 170}
CSS = f"""svg text{{font-family:'Segoe UI',Arial,sans-serif;fill:{INK};font-size:16.5px}}svg .h{{font-size:18px;font-weight:600}}svg .s{{font-size:15px;fill:{MUT}}}
svg .b{{font-weight:600}}svg .m{{text-anchor:middle}}svg .e{{text-anchor:end}}svg .w{{fill:#fff}}"""


def tx(x, y, s, c="", size=0):
    return f'<text class="{c}" x="{x}" y="{y}"{f" style=&quot;font-size:{size}px&quot;".replace("&quot;", chr(34)) if size else ""}>{s}</text>'


def rc(x, y, w, h, fill="#fff", stroke="none", sw=1.2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def ln(x1, y1, x2, y2, c=LINE, w=1.2, arrow=False):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{" marker-end=" + chr(34) + "url(#a)" + chr(34) if arrow else ""}/>'


def save(name, h, label, body, w=940):
    defs = f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 10 5 0 10z" fill="{DARK}"/></marker></defs>'
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><style>{CSS}</style>{defs}{"".join(body)}</svg>', encoding="utf-8")


def highlights():
    def mismatch(x, y):
        return [rc(x, y + 8, 272, 38, "#fff", LINE), tx(x + 136, y + 33, "2.500.000.000 đồng", "m"),
                rc(x, y + 70, 272, 38, "#fff", INK, 1.6), tx(x + 136, y + 95, "“hai tỷ, năm triệu đồng”", "m"),
                f'<circle cx="{x + 136}" cy="{y + 58}" r="13" fill="{DARK}"/>', tx(x + 136, y + 64, "≠", "m w")]

    def pages(x, y):
        out = []
        for i in range(171):
            c, r = i % 25, i // 25
            out.append(rc(x + c * 11, y + 5 + r * 15, 8, 12, DARK if i + 1 in OWN else RULE))
        return out

    def laws(x, y):
        return [rc(x, y + 22, 176, 30, DARK), tx(x + 88, y + 43, "Luật 22/2023", "s m w"), rc(x + 180, y + 22, 92, 30, "#8a8a8a"), tx(x + 226, y + 43, "60/2026", "s m w"),
                tx(x + 178, y + 14, "01/03/2027", "s m"), ln(x + 132, y + 58, x + 132, y + 84, INK, 2), f'<circle cx="{x + 132}" cy="{y + 57}" r="5" fill="{DARK}"/>',
                tx(x + 132, y + 102, "Gói phát hành 14/12/2026", "s m")]

    def proof(x, y):
        out = [rc(x, y + 6, 150, 44, "#fff", LINE), tx(x + 10, y + 33, "Kết luận", ""), ln(x + 150, y + 28, x + 180, y + 55, DARK, 1.8, True), rc(x + 184, y + 2, 88, 108, "#fff", LINE)]
        for i in range(7):
            out.append(rc(x + 194, y + 14 + i * 13, 68 if i % 3 else 50, 5, RULE))
        return out + [rc(x + 190, y + 47, 76, 19, "#cfcfcf"), rc(x + 194, y + 53, 68, 5, INK), tx(x, y + 82, "đúng trang,", "s"), tx(x, y + 102, "đúng dòng", "s")]

    def price(x, y):
        out = []
        for i, (t, n) in enumerate((("0,5%", 3), ("1%", 5), ("2%", 17), ("5%", 20), ("10%", 26))):
            out += [tx(x + 42, y + 17 + i * 22, t, "s e"), rc(x + 50, y + 5 + i * 22, n / 28 * 160, 14, DARK), tx(x + 272, y + 17 + i * 22, f"{n}/28", "s e")]
        return out

    def clash(x, y):
        return [rc(x, y + 6, 190, 24, DARK), tx(x + 10, y + 24, "Gói A", "s w"), rc(x + 72, y + 40, 190, 24, "#8a8a8a"), tx(x + 82, y + 58, "Gói B", "s w"),
                rc(x + 72, y + 2, 118, 66, "none", INK, 2.2), tx(x + 272, y + 90, "cần 3 máy đào", "s e"), tx(x + 272, y + 109, "công ty có 2", "s e")]
    tiles = [("Phát hiện lỗi khiến bị loại", ("Đối chiếu số tiền bằng số và bằng", "chữ, bảng giá và đơn dự thầu."), mismatch),
             ("Đọc 34 trang thay vì 171", ("Ẩn nội dung theo mẫu ban hành, giữ", "phần chủ đầu tư viết riêng."), pages),
             ("Luật đúng ngày của từng gói", ("Văn bản đổi thì luật kiểm liên quan", "tự khóa, chờ người rà lại."), laws),
             ("Bằng chứng mở được ngay", ("Bấm vào là tới đúng dòng trên trang", "gốc. Trích không khớp thì bị loại."), proof),
             ("Đối thủ và giá, có nguồn", ("Giảm bao nhiêu thì thấp hơn giá trúng", "của các gói tương tự có cạnh tranh."), price),
             ("Chọn nhóm gói nên tham dự", ("Tìm gói trùng nhân sự, thiết bị,", "rồi chọn nhóm gói có giá trị lớn nhất."), clash)]
    body = []
    for i, (h, t, pic) in enumerate(tiles):
        x, y = (i % 3) * 318, (i // 3) * 226
        body += [rc(x + 1, y + 1, 302, 212, "#fff", LINE), *pic(x + 16, y + 12), tx(x + 16, y + 154, h, "h", 17), tx(x + 16, y + 178, t[0], "s"), tx(x + 16, y + 199, t[1], "s")]
    save("highlights.svg", 440, "Sáu tính năng chính của BidProof", body)


def feature_map():
    cols = [("1", "Chọn gói", [("Hồ sơ năng lực", "khai một lần, đánh giá mức phù hợp"), ("Đối thủ và giá", "ai có thể dự, mức giảm thường gặp"), ("Kế hoạch nhiều gói", "trùng nhân sự, thiết bị giữa các gói"), ("Thị trường", "nhà thầu thường trúng, địa bàn"), ("Lịch và mốc", "tính lùi từ ngày đóng thầu")]),
            ("2", "Đọc và hỏi lại", [("Đọc nhanh", "chỉ phần riêng của gói"), ("Bảng đáp ứng", "từng yêu cầu: đạt, thiếu, chưa làm"), ("Hỏi hồ sơ", "gõ hoặc nói, trả lời kèm số trang"), ("Soát điều khoản", "tìm điều cần hỏi, soạn văn bản Word"), ("So bản sửa đổi", "câu nào, con số nào đã đổi")]),
            ("3", "Lập và nộp hồ sơ", [("Soạn giấy tờ", "thư bảo lãnh, giấy ủy quyền"), ("Kiểm thư bảo lãnh", "số tiền, hiệu lực, tên, cam kết"), ("Kiểm bảng giá Excel", "nhân, cộng, thiếu hạng mục"), ("Kiểm đơn, liên danh", "hiệu lực, tỷ lệ công việc"), ("Rà soát thiếu sót", "sai tên đơn vị, mục chưa điền")])]
    b = []
    for i, (n, h, items) in enumerate(cols):
        x, tip = i * 316, 14 if i < 2 else 0
        b += [f'<path d="M{x + .6} .6H{x + 307 - tip}L{x + 307} 22 {x + 307 - tip} 44H{x + .6}z" fill="{FILL}" stroke="{LINE}" stroke-width="1.2"/>', tx(x + 16, 29, f"{n}. {h}", "h"), rc(x + .6, 44, 307 - (0 if i == 2 else 13), 5 * 54 + 8, "#fff", LINE)]
        for k, (a, d) in enumerate(items):
            y = 52 + k * 54
            b += [tx(x + 16, y + 21, a), tx(x + 16, y + 41, d, "s"), ln(x + 16, y + 52, x + 278, y + 52, RULE) if k < 4 else ""]
    save("feature-map.svg", 324, "Tính năng theo ba bước của một gói thầu", b)


def architecture():
    rows = [("Giao diện", "web, xuất Word, Excel, lịch", PALE, ["Chọn gói", "Đọc và hỏi", "Lập hồ sơ", "Kiểm trước khi nộp"]),
            ("Kiểm chứng", "phần riêng của BidProof", FILL, ["Đối chiếu trích dẫn", "Kiểm tra số liệu", "Luật theo ngày", "Người dùng duyệt"]),
            ("AI của VNPT", "hiểu chữ, ảnh và giọng nói", PALE, ["Mô hình ngôn ngữ", "Embedding", "SmartReader", "SmartVoice", "SmartBot"]),
            ("Dữ liệu", "có sẵn, cập nhật được", PALE, ["14 văn bản luật", "8 luật kiểm", "38 mẫu hồ sơ", "292 gói có kết quả"])]
    b = []
    for i, (h, sub, fill, cells) in enumerate(rows):
        y = i * 78
        b += [rc(1.5, y + 1, 937, 62, "#fff", INK if i == 1 else LINE, 2.8 if i == 1 else 1.2), ln(237, y + 1, 237, y + 63),
              tx(16, y + 28, h, "h"), tx(16, y + 50, sub, "s", 14.5)]
        w = (938 - 236 - 10 * (len(cells) + 1)) / len(cells)
        for k, c in enumerate(cells):
            x = 237 + 10 + k * (w + 10)
            b += [rc(x, y + 12, w, 40, fill, LINE), tx(x + w / 2, y + 38, c, "m", 15 if len(cells) < 5 else 13.6)]
        if i:
            b.append(ln(588, y - 1, 588, y - 13, DARK, 2.2, True))
    save("architecture.svg", 298, "Bốn lớp công nghệ của BidProof", b)


def gate():
    b = [rc(1, 58, 150, 74, "#fff", LINE), tx(76, 90, "Điểm nghi vấn", "m"), tx(76, 113, "kèm đoạn trích", "m s")]
    steps = [("Tầng 1", "Trích dẫn có thật?", "đối chiếu đúng trang, đúng dòng"), ("Tầng 2", "Đủ căn cứ kết luận?", "mô hình chỉ thấy đoạn trích"), ("Tầng 3", "Mô hình đồng thuận?", "cần ít nhất hai phiếu")]
    for i, (a, q, d) in enumerate(steps):
        x = 180 + i * 206
        b += [ln(x - 26, 95, x - 4, 95, DARK, 2.2, True) if i == 0 else ln(x - 22, 95, x - 4, 95, DARK, 2.2, True), rc(x, 40, 182, 110, PALE, DARK, 1.6), tx(x + 12, 64, a, "s", 14.5), tx(x + 12, 92, q, "b", 14.6), tx(x + 12, 114, d.split(",")[0] + ("," if "," in d else "") if i == 0 else d, "s", 12.6 if i else 13)]
        if i == 0:
            b.append(tx(x + 12, 133, "đúng dòng", "s", 13))
    b += [ln(774, 95, 792, 95, DARK, 2.2, True), ln(271, 150, 271, 178, INK, 2), ln(477, 150, 477, 178, INK, 2), tx(374, 198, "Không đạt: loại bỏ, không hiện cho người dùng", "m", 15), ln(271, 178, 477, 178, INK, 2)]
    for i, (t, d) in enumerate((("Đã xác định", "theo quy tắc"), ("Đáng hỏi", "bằng chứng đủ"), ("Chưa chắc", "cần đọc kỹ"))):
        b += [rc(796, 14 + i * 56, 143, 48, "#fff", DARK, 1.6), tx(808, 34 + i * 56, t, "", 15), tx(808, 53 + i * 56, d, "s", 13)]
    save("gate.svg", 206, "Cổng kiểm chứng ba tầng", b)


def results():
    rows = [("Đọc đúng yêu cầu", "7 bộ hồ sơ thật, 845 trang", 24 / 71, "24/71", 70 / 71, "70/71"), ("Phát hiện lỗi thật", "từ báo chí, tập giữ riêng", 0, "0/74", 64 / 74, "64/74")]
    b = [rc(330, 2, 14, 14, LINE), tx(352, 15, "Bản đầu", "s"), rc(440, 2, 14, 14, DARK), tx(462, 15, "Bản hiện tại", "s")]
    for i, (n, d, a, ta, c, tc) in enumerate(rows):
        y = 34 + i * 60
        b += [tx(0, y + 18, n, "b"), tx(0, y + 39, d, "s"), rc(330, y, max(a * 520, 2), 18, LINE), tx(340 + max(a * 520, 2), y + 15, ta, "s"), rc(330, y + 22, c * 520, 18, DARK), tx(340 + c * 520, y + 37, tc, "b")]
    save("results.svg", 140, "Kết quả trước và sau khi cải tiến", b)


def plan():
    X, W = 330, 92
    rows = [("Nối và chạy thật dịch vụ VNPT AI", 0, 1, "Trọn quy trình với dịch vụ thật"), ("Gắn nhãn 120 điều khoản từ 5 hồ sơ mới", 0, 2, "Nhãn được chuyên gia rà"), ("Đo, chỉnh; thử bản quét, chữ viết tay", 1, 3, "Đạt mức ở bảng mục tiêu"),
            ("Dùng thử với 3 đến 5 người làm thầu", 2, 4, "Có số giờ trước và sau"), ("Hoàn thiện, dự phòng 3 ngày", 3, 4, "Bản nộp cuối")]
    b = [rc(0, 0, 940, 34, FILL), tx(12, 23, "Việc chính", "b"), tx(X + 4 * W + 22, 23, "Nghiệm thu", "b")] + [tx(X + k * W + W / 2, 23, f"Tuần {k + 1}", "b m", 15) for k in range(4)]
    for i, (n, a, z, d) in enumerate(rows):
        y = 34 + i * 38
        b += [tx(12, y + 25, n, "", 15), ln(0, y + 38, 940, y + 38, RULE), rc(X + a * W + 3, y + 11, (z - a) * W - 6, 16, DARK), tx(X + 4 * W + 22, y + 25, d, "s")]
    b += [ln(X + k * W, 34, X + k * W, 224, RULE) for k in range(5)]
    mx = X + 2 * W
    b += [ln(mx, 34, mx, 236, INK, 2.2), f'<path d="M{mx} 228l9 9-9 9-9-9z" fill="{INK}"/>', tx(mx + 18, 243, "Cuối tuần 2: quyết định đi tiếp hay đổi hướng", "", 15)]
    save("plan.svg", 252, "Kế hoạch bốn tuần", b)


for f in (highlights, feature_map, architecture, gate, results, plan):
    f()
