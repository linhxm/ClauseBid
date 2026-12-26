"""Vẽ các hình SVG của bản đề xuất, tiếng Việt và tiếng Anh: python tools/build_figures.py

Ảnh màn hình (screen-*.png) chụp từ ứng dụng đang chạy, không tạo ở đây.
"""
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "figures"
# Hình chỉ dùng đen, trắng, xám; nhấn bằng nét đậm. Màu chỉ có ở trang bìa và ảnh chụp giao diện.
DARK, LINE, RULE, FILL, PALE, INK, MUT = "#333", "#8c8c8c", "#d6d6d6", "#e4e4e4", "#f3f3f3", "#111", "#555"
# Trang có nội dung riêng của bộ hồ sơ 171 trang, lấy từ thẻ Đọc nhanh.
OWN = {1, 2, 10, 25, 36, 37, 38, 40, 41, 43, 44, 45, 46, 47, 48, 50, 51, 60, 61, 62, 63, 64, 65, 66, 130, 131, 132, 133, 149, 152, 158, 159, 169, 170}
CSS = f"""svg text{{font-family:'Segoe UI',Arial,sans-serif;fill:{INK};font-size:16.5px}}svg .h{{font-size:18px;font-weight:600}}svg .s{{font-size:15px;fill:{MUT}}}
svg .b{{font-weight:600}}svg .m{{text-anchor:middle}}svg .e{{text-anchor:end}}svg .w{{fill:#fff}}"""


EN = {
    "Tìm gói hợp với công ty": "Find tenders that fit", "Xếp gói đang mời thầu theo việc đã": "Ranks open tenders by past work,", "làm, địa phương và quy mô.": "location and contract size.",
    "Đường nội buôn": "Village road", "Trường 12 phòng": "12-room school", "Kênh thủy lợi": "Irrigation canal", "Mua xe ô tô": "Car purchase",
    "Đọc 34 trang thay vì 171": "Read 34 pages, not 171", "Ẩn nội dung theo mẫu ban hành, giữ": "Hides standard-form text and keeps", "phần chủ đầu tư viết riêng.": "what the buyer actually wrote.",
    "Phát hiện lỗi khiến bị loại": "Catch disqualifying errors", "So từng chữ thư bảo lãnh với mẫu;": "Bid bonds matched word by word;", "kiểm số tiền, bảng giá, đơn dự thầu.": "amounts, prices, bid forms checked.",
    "2.500.000.000 đồng": "VND 2,500,000,000", "“hai tỷ, năm triệu đồng”": "“two billion, five million”",
    "Giao việc": "Assign", "tệp hoặc một câu": "files or a request", "Lập kế hoạch": "Plan", "chọn việc, thứ tự": "tasks and order", "Thực hiện": "Act", "12 công cụ có sẵn": "12 built-in tools", "Tự kiểm": "Self-check", "đọc lại bằng chứng": "re-reads evidence", "Người quyết định": "Human decision", "duyệt, tải, nộp": "approve, export, file",
    "Chưa đạt hoặc hồ sơ thay đổi: lập lại kế hoạch": "Failed check or changed file: plan again", "Vòng làm việc của Trợ lý": "The Assistant's working loop",
    "Trợ lý": "Assistant", "tự làm, tự kiểm, biết dừng": "acts, checks, knows its limits", "Gọi công cụ": "Use tools", "Chuyển người": "Hand over",
    "Sáu tính năng chính của ClauseBid": "Six key features of ClauseBid",
    "Giao diện": "Interface", "web, xuất Word, Excel, lịch": "web, Word, Excel, calendar", "Tìm và chọn gói": "Find and choose", "Đọc và hỏi": "Read and ask", "Lập hồ sơ": "Prepare the bid", "Kiểm và chấm thử": "Check, evaluate",
    "Kiểm chứng": "Verification", "phần riêng của ClauseBid": "built by ClauseBid", "Đối chiếu trích dẫn": "Quote matching", "Kiểm tra số liệu": "Figure checks", "Luật theo ngày": "Law by date", "Người dùng duyệt": "Human approval",
    "AI đọc hiểu": "AI reading", "VNPT AI, dự phòng tại máy": "VNPT AI, local fallback", "Mô hình ngôn ngữ": "Language model", "Embedding": "Embedding", "SmartReader": "SmartReader", "SmartVoice": "SmartVoice", "SmartBot": "SmartBot",
    "Dữ liệu": "Data", "có sẵn, cập nhật được": "built in, updatable", "Gói đang mời thầu": "Open tenders", "16 văn bản luật": "16 legal texts", "8 luật kiểm": "8 check rules", "38 mẫu hồ sơ": "38 forms", "292 gói kết quả": "292 awards",
    "Năm lớp công nghệ của ClauseBid": "The five technology layers of ClauseBid",
    "Điểm nghi vấn": "Suspected issue", "kèm đoạn trích": "with its quote", "Tầng 1": "Stage 1", "Tầng 2": "Stage 2", "Tầng 3": "Stage 3", "Trích dẫn có thật?": "Is the quote real?", "Đủ căn cứ kết luận?": "Does it prove it?", "Mô hình đồng thuận?": "Do models agree?",
    "đối chiếu đúng trang,": "matched to the exact page", "đúng dòng trong tài liệu": "and line of the file", "mô hình chỉ thấy đoạn trích": "model sees the quote only", "cần ít nhất hai phiếu": "at least two votes", "Trích dẫn sai: loại bỏ. AI trái ý nhau: ghi Chưa chắc": "False quote: dropped. AI steps disagree: Uncertain",
    "Đã xác định": "Confirmed", "theo quy tắc": "by rule", "Đáng hỏi": "Worth asking", "bằng chứng đủ": "well supported", "Chưa chắc": "Uncertain", "cần đọc kỹ": "read carefully", "Cổng kiểm chứng ba tầng": "Three-stage verification gate",
    "Việc chính": "Main work", "Kết quả cần có": "Expected output", "Gắn nhãn 60 điều khoản từ hồ sơ thật": "Label 60 clauses from real documents", "Bộ câu kiểm mới": "New test set",
    "Nối dịch vụ VNPT AI thật, chạy trọn luồng": "Connect live VNPT AI, run the full flow", "Luồng chính chạy thật": "Main flow live", "Đo có và không có mô hình, chỉnh câu lệnh": "Measure with and without the model", "Bảng số so sánh": "Comparison table",
    "Dùng thử với người làm thầu, ghi thời gian": "Trial with bid staff, record time", "Giờ trước và sau": "Hours before, after", "Đưa lên máy chủ, tài liệu, nộp": "Deploy, document, submit", "Đường dẫn chạy được": "Working link",
    "Tối 30/12: quyết định cách dùng mô hình": "Evening of 30/12: decide how the model is used", "Kế hoạch làm MVP từ 27/12/2026 đến 02/01/2027": "MVP plan, 27/12/2026 to 02/01/2027",
}
EN |= {
    "Thiếu 2 chữ so với mẫu": "2 words missing",
    "Gợi ý đơn vị liên danh": "Suggest joint-venture partners", "Thiếu năng lực thì tìm đơn vị từng": "Short on capacity? Finds firms that", "trúng gói đủ cỡ, kèm nguồn.": "won tenders of that size, with links.",
    "Cần 2 hợp đồng từ 55 tỷ đồng": "Needs 2 contracts, VND 55 bn+", "Đã có 1": "Has 1", "Còn thiếu 1": "1 missing", "5 đơn vị để hỏi": "5 firms to ask",
    "Chấm thử như tổ chuyên gia": "Mock evaluation, round by round", "Báo hồ sơ dừng ở vòng nào, lỗi nào": "Shows the round where the bid stops", "hết cách sửa sau khi đóng thầu.": "and what cannot be fixed later.",
    "Hợp lệ": "Validity", "Năng lực": "Capacity", "Kỹ thuật": "Technical", "Tài chính": "Financial", "Dừng ở đây": "Stops here", "Thiếu 1 hợp đồng": "1 contract short", "Cần người xem": "Needs a person", "Còn sửa được": "Can be fixed",
    "Tự thử trên hồ sơ của bạn": "Self-test on your own bid", "Cài lỗi vào bản sao của chính thư đó": "Plants errors in copies of your bond", "để đo bộ kiểm có nhận ra không.": "to measure what the check catches.",
    "lỗi cài vào": "planted errors", "được nêu ra": "reported", "5 cách viết vô hại: 0 cảnh báo sai": "5 harmless edits: 0 false alarms",
}
LANG, USED = "vi", set()


def say(s):
    """Chữ trong hình theo ngôn ngữ đang vẽ. Thiếu bản dịch thì báo lỗi, không để lọt tiếng Việt vào bản tiếng Anh."""
    if LANG == "vi" or not re.search(r"[^\W\d_]{2}", s):
        return s
    USED.add(s)
    return EN[s]


def tx(x, y, s, c="", size=0):
    s = say(s)
    return f'<text class="{c}" x="{x}" y="{y}"{f" style=&quot;font-size:{size}px&quot;".replace("&quot;", chr(34)) if size else ""}>{s}</text>'


def rc(x, y, w, h, fill="#fff", stroke="none", sw=1.2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def ln(x1, y1, x2, y2, c=LINE, w=1.2, arrow=False):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{" marker-end=" + chr(34) + "url(#a)" + chr(34) if arrow else ""}/>'


def save(name, h, label, body, w=940):
    defs = f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 10 5 0 10z" fill="{DARK}"/></marker></defs>'
    name = name if LANG == "vi" else name.replace(".svg", "-en.svg")
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{say(label)}"><style>{CSS}</style>{defs}{"".join(body)}</svg>', encoding="utf-8")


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

    def find(x, y):
        out = []
        for i, (t, n) in enumerate((("Đường nội buôn", 232), ("Trường 12 phòng", 170), ("Kênh thủy lợi", 104), ("Mua xe ô tô", 34))):
            out += [tx(x, y + 18 + i * 29, t, "s"), rc(x + 128, y + 5 + i * 29, 144, 16, "#fff", LINE), rc(x + 128, y + 5 + i * 29, n * 144 / 250, 16, DARK if i < 2 else "#8a8a8a" if i < 3 else RULE)]
        return out

    def allies(x, y):
        out = [tx(x, y + 18, "Cần 2 hợp đồng từ 55 tỷ đồng", "s"), rc(x, y + 28, 130, 30, DARK), tx(x + 65, y + 49, "Đã có 1", "s m w"),
               f'<rect x="{x + 142}" y="{y + 28}" width="130" height="30" fill="#fff" stroke="{INK}" stroke-width="1.6" stroke-dasharray="6 4"/>', tx(x + 207, y + 49, "Còn thiếu 1", "s m"),
               ln(x + 207, y + 80, x + 207, y + 62, DARK, 1.8, True)]
        return out + [rc(x + 142 + k * 27, y + 84, 22, 22, "#8a8a8a") for k in range(5)] + [tx(x, y + 101, "5 đơn vị để hỏi", "s")]

    def rounds(x, y):
        out = []
        for i, (t, v) in enumerate((("Hợp lệ", "Dừng ở đây"), ("Năng lực", "Thiếu 1 hợp đồng"), ("Kỹ thuật", "Cần người xem"), ("Tài chính", "Còn sửa được"))):
            yy = y + 3 + i * 28
            out += [rc(x, yy, 104, 23, DARK if i == 0 else FILL), tx(x + 10, yy + 17, t, "s w" if i == 0 else "s", 14.5), tx(x + 116, yy + 17, v, "b" if i == 0 else "s", 14.5)]
        return out

    def trial(x, y):
        out = [rc(x + (i % 18) * 9.6, y + 6 + (i // 18) * 14, 7, 11, DARK) for i in range(71)]
        return out + [tx(x + 186, y + 32, "71/71", "b", 27), tx(x + 186, y + 53, "lỗi cài vào", "s", 14), tx(x + 186, y + 70, "được nêu ra", "s", 14),
                      rc(x, y + 78, 272, 28, "#fff", LINE), tx(x + 136, y + 98, "5 cách viết vô hại: 0 cảnh báo sai", "s m")]
    tiles = [("Tìm gói hợp với công ty", ("Xếp gói đang mời thầu theo việc đã", "làm, địa phương và quy mô."), find),
             ("Đọc 34 trang thay vì 171", ("Ẩn nội dung theo mẫu ban hành, giữ", "phần chủ đầu tư viết riêng."), pages),
             ("Gợi ý đơn vị liên danh", ("Thiếu năng lực thì tìm đơn vị từng", "trúng gói đủ cỡ, kèm nguồn."), allies),
             ("Phát hiện lỗi khiến bị loại", ("So từng chữ thư bảo lãnh với mẫu;", "kiểm số tiền, bảng giá, đơn dự thầu."), mismatch),
             ("Chấm thử như tổ chuyên gia", ("Báo hồ sơ dừng ở vòng nào, lỗi nào", "hết cách sửa sau khi đóng thầu."), rounds),
             ("Tự thử trên hồ sơ của bạn", ("Cài lỗi vào bản sao của chính thư đó", "để đo bộ kiểm có nhận ra không."), trial)]
    body = []
    for i, (h, t, pic) in enumerate(tiles):
        x, y = (i % 3) * 318, (i // 3) * 226
        body += [rc(x + 1, y + 1, 302, 212, "#fff", LINE), *pic(x + 16, y + 12), tx(x + 16, y + 154, h, "h", 17), tx(x + 16, y + 178, t[0], "s"), tx(x + 16, y + 199, t[1], "s")]
    save("highlights.svg", 440, "Sáu tính năng chính của ClauseBid", body)


def architecture():
    rows = [("Giao diện", "web, xuất Word, Excel, lịch", PALE, ["Tìm và chọn gói", "Đọc và hỏi", "Lập hồ sơ", "Kiểm và chấm thử"]),
            ("Trợ lý", "tự làm, tự kiểm, biết dừng", PALE, ["Lập kế hoạch", "Gọi công cụ", "Tự kiểm", "Chuyển người"]),
            ("Kiểm chứng", "phần riêng của ClauseBid", FILL, ["Đối chiếu trích dẫn", "Kiểm tra số liệu", "Luật theo ngày", "Người dùng duyệt"]),
            ("AI đọc hiểu", "VNPT AI, dự phòng tại máy", PALE, ["Mô hình ngôn ngữ", "Embedding", "SmartReader", "SmartVoice", "SmartBot"]),
            ("Dữ liệu", "có sẵn, cập nhật được", PALE, ["Gói đang mời thầu", "16 văn bản luật", "8 luật kiểm", "38 mẫu hồ sơ", "292 gói kết quả"])]
    b = []
    for i, (h, sub, fill, cells) in enumerate(rows):
        y = i * 78
        b += [rc(1.5, y + 1, 937, 62, "#fff", INK if i == 2 else LINE, 2.8 if i == 2 else 1.2), ln(237, y + 1, 237, y + 63),
              tx(16, y + 28, h, "h"), tx(16, y + 50, sub, "s", 14.5)]
        w = (938 - 236 - 10 * (len(cells) + 1)) / len(cells)
        for k, c in enumerate(cells):
            x = 237 + 10 + k * (w + 10)
            b += [rc(x, y + 12, w, 40, fill, LINE), tx(x + w / 2, y + 38, c, "m", 15 if len(cells) < 5 else 13.6)]
        if i:
            b.append(ln(588, y - 1, 588, y - 13, DARK, 2.2, True))
    save("architecture.svg", 376, "Năm lớp công nghệ của ClauseBid", b)


def loop():
    steps = [("Giao việc", "tệp hoặc một câu"), ("Lập kế hoạch", "chọn việc, thứ tự"), ("Thực hiện", "12 công cụ có sẵn"), ("Tự kiểm", "đọc lại bằng chứng"), ("Người quyết định", "duyệt, tải, nộp")]
    b = []
    for i, (h, d) in enumerate(steps):
        x, mid = i * 193, 0 < i < 4
        b += [rc(x + 1.5, 2, 164, 66, PALE if mid else "#fff", DARK if mid else LINE, 1.8 if mid else 1.2), tx(x + 83, 31, h, "m b"), tx(x + 83, 53, d, "m s", 14)]
        if i:
            b.append(ln(x - 26, 35, x - 2, 35, DARK, 2.2, True))
    b += [f'<path d="M662 69V98H276V72" fill="none" stroke="{DARK}" stroke-width="2.2" marker-end="url(#a)"/>', tx(469, 119, "Chưa đạt hoặc hồ sơ thay đổi: lập lại kế hoạch", "m", 15)]
    save("agent-loop.svg", 126, "Vòng làm việc của Trợ lý", b)


def gate():
    b = [rc(1, 58, 150, 74, "#fff", LINE), tx(76, 90, "Điểm nghi vấn", "m"), tx(76, 113, "kèm đoạn trích", "m s")]
    steps = [("Tầng 1", "Trích dẫn có thật?", ("đối chiếu đúng trang,", "đúng dòng trong tài liệu")), ("Tầng 2", "Đủ căn cứ kết luận?", ("mô hình chỉ thấy đoạn trích",)), ("Tầng 3", "Mô hình đồng thuận?", ("cần ít nhất hai phiếu",))]
    for i, (a, q, d) in enumerate(steps):
        x = 180 + i * 206
        b += [ln(x - 26, 95, x - 4, 95, DARK, 2.2, True) if i == 0 else ln(x - 22, 95, x - 4, 95, DARK, 2.2, True), rc(x, 40, 182, 110, PALE, DARK, 1.6), tx(x + 12, 64, a, "s", 14.5), tx(x + 12, 92, q, "b", 14.6), *(tx(x + 12, 114 + k * 19, t, "s", 12.6) for k, t in enumerate(d))]
    b += [ln(774, 95, 792, 95, DARK, 2.2, True), ln(271, 150, 271, 178, INK, 2), ln(477, 150, 477, 178, INK, 2), tx(374, 198, "Trích dẫn sai: loại bỏ. AI trái ý nhau: ghi Chưa chắc", "m", 15), ln(271, 178, 477, 178, INK, 2)]
    for i, (t, d) in enumerate((("Đã xác định", "theo quy tắc"), ("Đáng hỏi", "bằng chứng đủ"), ("Chưa chắc", "cần đọc kỹ"))):
        b += [rc(796, 14 + i * 56, 143, 48, "#fff", DARK, 1.6), tx(808, 34 + i * 56, t, "", 15), tx(808, 53 + i * 56, d, "s", 13)]
    save("gate.svg", 206, "Cổng kiểm chứng ba tầng", b)


def plan():
    days = ["27/12", "28/12", "29/12", "30/12", "31/12", "01/01", "02/01"]
    X, W = 330, 58
    rows = [("Gắn nhãn 60 điều khoản từ hồ sơ thật", 0, 3, "Bộ câu kiểm mới"), ("Nối dịch vụ VNPT AI thật, chạy trọn luồng", 2, 4, "Luồng chính chạy thật"), ("Đo có và không có mô hình, chỉnh câu lệnh", 3, 5, "Bảng số so sánh"),
            ("Dùng thử với người làm thầu, ghi thời gian", 4, 6, "Giờ trước và sau"), ("Đưa lên máy chủ, tài liệu, nộp", 5, 7, "Đường dẫn chạy được")]
    end = X + 7 * W
    b = [rc(0, 0, 940, 34, FILL), tx(12, 23, "Việc chính", "b"), tx(end + 16, 23, "Kết quả cần có", "b")] + [tx(X + k * W + W / 2, 22, d, "m", 14) for k, d in enumerate(days)]
    for i, (n, a, z, d) in enumerate(rows):
        y = 34 + i * 38
        b += [tx(12, y + 25, n, "", 14.6), ln(0, y + 38, 940, y + 38, RULE), rc(X + a * W + 3, y + 11, (z - a) * W - 6, 16, DARK), tx(end + 16, y + 25, d, "s")]
    b += [ln(X + k * W, 34, X + k * W, 224, RULE) for k in range(8)]
    mx = X + 4 * W
    b += [ln(mx, 34, mx, 236, INK, 2.2), f'<path d="M{mx} 228l9 9-9 9-9-9z" fill="{INK}"/>', tx(mx + 18, 243, "Tối 30/12: quyết định cách dùng mô hình", "", 15)]
    save("plan.svg", 252, "Kế hoạch làm MVP từ 27/12/2026 đến 02/01/2027", b)


def cover():
    """Nền trang bìa khổ A4, cùng kiểu với bìa của bản trình chiếu. Chữ của bìa do Word đặt lên trên."""
    navy, orange, deep, paper, bar, tint = "#1C2E4A", "#E07B2E", "#B9571A", "#F3F5F8", "#CBD3DD", "#E5EAF0"
    x, y = 372, 420
    r = lambda dx, dy, w, h, c, more="": f'<rect x="{x + dx}" y="{y + dy}" width="{w}" height="{h}" fill="{c}" {more}/>'
    b = [f'<rect width="794" height="1123" fill="{navy}"/>', r(0, 0, 346, 488, paper, 'rx="5"'), r(40, 40, 152, 16, navy)]
    b += [r(40, dy, w, 9, bar) for dy, w in ((84, 266), (109, 249), (134, 266), (159, 195), (210, 84), (248, 116), (273, 96), (298, 116), (323, 72))] + [r(224, 210, 82, 9, bar)]
    b += [r(134, 198, 80, 32, "none", f'rx="4" stroke="{orange}" stroke-width="2.6" stroke-dasharray="9 6"'), r(173, 230, 2, 143, orange),
          r(40, 373, 266, 67, tint, f'rx="4" stroke="{orange}" stroke-width="1.4"'),
          f'<circle cx="{x + 66}" cy="{y + 403}" r="8.5" fill="none" stroke="{deep}" stroke-width="4"/><path d="M{x + 72.5} {y + 409.5}l8 8" stroke="{deep}" stroke-width="5" stroke-linecap="round"/>',
          f'<text x="{x + 94}" y="{y + 413}" style="font-size:16.5px;font-weight:600;fill:{navy}">{say("Thiếu 2 chữ so với mẫu")}</text>']
    (OUT / ("cover.svg" if LANG == "vi" else "cover-en.svg")).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 794 1123" role="img"><style>{CSS}</style>{"".join(b)}</svg>', encoding="utf-8")


for LANG in ("vi", "en"):
    for f in (cover, highlights, architecture, loop, gate, plan):
        f()
if (left := set(EN) - USED):
    print("Bản dịch không dùng tới:", left)
