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
    "Luật đúng ngày của từng gói": "The right law for each date", "Văn bản đổi thì luật kiểm liên quan": "When a law changes, affected rules", "tự khóa, chờ người rà lại.": "lock until a person reviews them.",
    "Luật 22/2023": "Law 22/2023", "Gói phát hành 14/12/2026": "Tender issued 14/12/2026",
    "Bằng chứng mở được ngay": "Evidence one click away", "Bấm vào là tới đúng dòng trên trang": "Opens the exact line on the source", "gốc. Trích không khớp thì bị loại.": "page. Unmatched quotes are dropped.",
    "Kết luận": "Finding", "đúng trang,": "right page,", "đúng dòng": "right line",
    "Trợ lý tự làm phần việc tay": "An agent does the legwork", "Tự đọc, kiểm, soạn văn bản; chỉ": "Reads, checks and drafts, and stops", "dừng lại khi cần người quyết định.": "only when a person must decide.",
    "3 tệp thả vào": "3 files in", "8 bước, tự đọc lại bằng chứng": "8 steps, evidence re-read", "văn bản": "documents", "soạn sẵn": "drafted", "việc cần": "decisions", "người quyết": "for you",
    "Giao việc": "Assign", "tệp hoặc một câu": "files or a request", "Lập kế hoạch": "Plan", "chọn việc, thứ tự": "tasks and order", "Thực hiện": "Act", "9 công cụ có sẵn": "9 built-in tools", "Tự kiểm": "Self-check", "đọc lại bằng chứng": "re-reads evidence", "Người quyết định": "Human decision", "duyệt, tải, nộp": "approve, export, file",
    "Chưa đạt hoặc hồ sơ thay đổi: lập lại kế hoạch": "Failed check or changed file: plan again", "Vòng làm việc của Trợ lý": "The Assistant's working loop",
    "Trợ lý": "Assistant", "tự làm, tự kiểm, biết dừng": "acts, checks, knows its limits", "Gọi công cụ": "Use tools", "Chuyển người": "Hand over",
    "Trợ lý: thả tệp vào, ClauseBid tự đi qua các bước trên và chỉ dừng khi cần người quyết định": "Assistant: drop in the files; ClauseBid runs these steps and stops only when a person must decide",
    "Sáu tính năng chính của ClauseBid": "Six key features of ClauseBid",
    "1. Tìm và chọn gói": "1. Find and choose", "2. Đọc và hỏi lại": "2. Read and clarify", "3. Lập và nộp hồ sơ": "3. Prepare and submit",
    "Tìm gói": "Tender finder", "tự lấy mỗi ngày, hợp nhất đứng trước": "collected daily, best match first", "Hồ sơ năng lực": "Company profile", "khai một lần, đánh giá mức phù hợp": "entered once, used to assess fit",
    "Kế hoạch nhiều gói": "Multi-tender plan", "trùng nhân sự, thiết bị giữa các gói": "clashes in staff and equipment", "Lịch sử thị trường": "Market history", "mức giảm giá, nhà thầu từng gặp": "past discounts and bidders",
    "Lịch và mốc": "Calendar", "tính lùi từ ngày đóng thầu": "counted back from bid closing", "Đọc nhanh": "Quick read", "chỉ phần riêng của gói": "only what is specific to the tender",
    "Bảng đáp ứng": "Compliance matrix", "từng yêu cầu: đạt, thiếu, chưa làm": "each item: met, missing, to do", "Hỏi hồ sơ": "Ask the document", "gõ hoặc nói, trả lời kèm số trang": "type or speak, answers cite pages",
    "Soát điều khoản": "Clause review", "tìm điều cần hỏi, soạn văn bản Word": "what to query, drafted in Word", "So bản sửa đổi": "Amendment diff", "câu nào, con số nào đã đổi": "which sentences and numbers changed",
    "Soạn giấy tờ": "Draft papers", "thư bảo lãnh, giấy ủy quyền": "bid bond, power of attorney", "Kiểm thư bảo lãnh": "Bid bond check", "số tiền, hiệu lực, tên, cam kết": "amount, validity, names, terms",
    "Kiểm bảng giá Excel": "Price table check", "nhân, cộng, thiếu hạng mục": "products, sums, missing items", "Kiểm đơn, liên danh": "Bid form, joint venture", "hiệu lực, tỷ lệ công việc": "validity, share of work",
    "Rà soát thiếu sót": "Final sweep", "sai tên đơn vị, mục chưa điền": "wrong names, blanks left", "Tính năng theo ba bước của một gói thầu": "Features across the three steps of a tender",
    "Giao diện": "Interface", "web, xuất Word, Excel, lịch": "web, Word, Excel, calendar", "Tìm và chọn gói": "Find and choose", "Đọc và hỏi": "Read and ask", "Lập hồ sơ": "Prepare the bid", "Kiểm trước khi nộp": "Check before filing",
    "Kiểm chứng": "Verification", "phần riêng của ClauseBid": "built by ClauseBid", "Đối chiếu trích dẫn": "Quote matching", "Kiểm tra số liệu": "Figure checks", "Luật theo ngày": "Law by date", "Người dùng duyệt": "Human approval",
    "AI đọc hiểu": "AI reading", "VNPT AI, dự phòng tại máy": "VNPT AI, local fallback", "Mô hình ngôn ngữ": "Language model", "Embedding": "Embedding", "SmartReader": "SmartReader", "SmartVoice": "SmartVoice", "SmartBot": "SmartBot",
    "Dữ liệu": "Data", "có sẵn, cập nhật được": "built in, updatable", "Gói đang mời thầu": "Open tenders", "16 văn bản luật": "16 legal texts", "8 luật kiểm": "8 check rules", "38 mẫu hồ sơ": "38 forms", "292 gói kết quả": "292 awards",
    "Năm lớp công nghệ của ClauseBid": "The five technology layers of ClauseBid",
    "Điểm nghi vấn": "Suspected issue", "kèm đoạn trích": "with its quote", "Tầng 1": "Stage 1", "Tầng 2": "Stage 2", "Tầng 3": "Stage 3", "Trích dẫn có thật?": "Is the quote real?", "Đủ căn cứ kết luận?": "Does it prove it?", "Mô hình đồng thuận?": "Do models agree?",
    "đối chiếu đúng trang,": "matched to the exact page", "đúng dòng trong tài liệu": "and line of the file", "mô hình chỉ thấy đoạn trích": "model sees the quote only", "cần ít nhất hai phiếu": "at least two votes", "Trích dẫn sai: loại bỏ. AI trái ý nhau: ghi Chưa chắc": "False quote: dropped. AI steps disagree: Uncertain",
    "Đã xác định": "Confirmed", "theo quy tắc": "by rule", "Đáng hỏi": "Worth asking", "bằng chứng đủ": "well supported", "Chưa chắc": "Uncertain", "cần đọc kỹ": "read carefully", "Cổng kiểm chứng ba tầng": "Three-stage verification gate",
    "Đọc đúng yêu cầu": "Requirements read correctly", "7 bộ hồ sơ thật, 845 trang": "7 real documents, 845 pages", "Phát hiện lỗi thật": "Real errors detected", "trong hồ sơ mời thầu, báo đã nêu": "in bidding documents, from the press", "Bản đầu": "First version", "Bản hiện tại": "Current version",
    "Kết quả trước và sau khi cải tiến": "Results before and after improvement",
    "Việc chính": "Main work", "Kết quả cần có": "Expected output", "Gắn nhãn 60 điều khoản từ hồ sơ thật": "Label 60 clauses from real documents", "Bộ câu kiểm mới": "New test set",
    "Nối dịch vụ VNPT AI thật, chạy trọn luồng": "Connect live VNPT AI, run the full flow", "Luồng chính chạy thật": "Main flow live", "Đo có và không có mô hình, chỉnh câu lệnh": "Measure with and without the model", "Bảng số so sánh": "Comparison table",
    "Dùng thử với người làm thầu, ghi thời gian": "Trial with bid staff, record time", "Giờ trước và sau": "Hours before, after", "Đưa lên máy chủ, tài liệu, nộp": "Deploy, document, submit", "Đường dẫn chạy được": "Working link",
    "Tối 30/12: quyết định cách dùng mô hình": "Evening of 30/12: decide how the model is used", "Kế hoạch làm MVP từ 27/12/2026 đến 02/01/2027": "MVP plan, 27/12/2026 to 02/01/2027",
}
EN["Thiếu 2 chữ so với mẫu"] = "2 words missing"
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

    def laws(x, y):
        return [rc(x, y + 22, 176, 30, DARK), tx(x + 88, y + 43, "Luật 22/2023", "s m w"), rc(x + 180, y + 22, 92, 30, "#8a8a8a"), tx(x + 226, y + 43, "60/2026", "s m w"),
                tx(x + 178, y + 14, "01/03/2027", "s m"), ln(x + 132, y + 58, x + 132, y + 84, INK, 2), f'<circle cx="{x + 132}" cy="{y + 57}" r="5" fill="{DARK}"/>',
                tx(x + 132, y + 102, "Gói phát hành 14/12/2026", "s m")]

    def proof(x, y):
        out = [rc(x, y + 6, 150, 44, "#fff", LINE), tx(x + 10, y + 33, "Kết luận", ""), ln(x + 150, y + 28, x + 180, y + 55, DARK, 1.8, True), rc(x + 184, y + 2, 88, 108, "#fff", LINE)]
        for i in range(7):
            out.append(rc(x + 194, y + 14 + i * 13, 68 if i % 3 else 50, 5, RULE))
        return out + [rc(x + 190, y + 47, 76, 19, "#cfcfcf"), rc(x + 194, y + 53, 68, 5, INK), tx(x, y + 82, "đúng trang,", "s"), tx(x, y + 102, "đúng dòng", "s")]

    def find(x, y):
        out = []
        for i, (t, n) in enumerate((("Đường nội buôn", 232), ("Trường 12 phòng", 170), ("Kênh thủy lợi", 104), ("Mua xe ô tô", 34))):
            out += [tx(x, y + 18 + i * 29, t, "s"), rc(x + 128, y + 5 + i * 29, 144, 16, "#fff", LINE), rc(x + 128, y + 5 + i * 29, n * 144 / 250, 16, DARK if i < 2 else "#8a8a8a" if i < 3 else RULE)]
        return out

    def agent(x, y):
        out = [rc(x, y + 6, 272, 28, "#fff", LINE), tx(x + 136, y + 26, "3 tệp thả vào", "s m"), ln(x + 136, y + 35, x + 136, y + 47, DARK, 1.8, True),
               rc(x, y + 49, 272, 28, DARK), tx(x + 136, y + 69, "8 bước, tự đọc lại bằng chứng", "s m w")]
        for k, (n, t1, t2) in enumerate((("5", "văn bản", "soạn sẵn"), ("7", "việc cần", "người quyết"))):
            out += [tx(x + 4 + k * 138, y + 108, n, "b", 27), tx(x + 28 + k * 138, y + 96, t1, "s", 14), tx(x + 28 + k * 138, y + 112, t2, "s", 14)]
        return out
    tiles = [("Tìm gói hợp với công ty", ("Xếp gói đang mời thầu theo việc đã", "làm, địa phương và quy mô."), find),
             ("Đọc 34 trang thay vì 171", ("Ẩn nội dung theo mẫu ban hành, giữ", "phần chủ đầu tư viết riêng."), pages),
             ("Phát hiện lỗi khiến bị loại", ("So từng chữ thư bảo lãnh với mẫu;", "kiểm số tiền, bảng giá, đơn dự thầu."), mismatch),
             ("Trợ lý tự làm phần việc tay", ("Tự đọc, kiểm, soạn văn bản; chỉ", "dừng lại khi cần người quyết định."), agent),
             ("Luật đúng ngày của từng gói", ("Văn bản đổi thì luật kiểm liên quan", "tự khóa, chờ người rà lại."), laws),
             ("Bằng chứng mở được ngay", ("Bấm vào là tới đúng dòng trên trang", "gốc. Trích không khớp thì bị loại."), proof)]
    body = []
    for i, (h, t, pic) in enumerate(tiles):
        x, y = (i % 3) * 318, (i // 3) * 226
        body += [rc(x + 1, y + 1, 302, 212, "#fff", LINE), *pic(x + 16, y + 12), tx(x + 16, y + 154, h, "h", 17), tx(x + 16, y + 178, t[0], "s"), tx(x + 16, y + 199, t[1], "s")]
    save("highlights.svg", 440, "Sáu tính năng chính của ClauseBid", body)


MAIN = {"Tìm gói", "Hồ sơ năng lực", "Bảng đáp ứng", "Soát điều khoản", "Kiểm thư bảo lãnh"}


def feature_map():
    cols = [("1", "Tìm và chọn gói", [("Tìm gói", "tự lấy mỗi ngày, hợp nhất đứng trước"), ("Hồ sơ năng lực", "khai một lần, đánh giá mức phù hợp"), ("Kế hoạch nhiều gói", "trùng nhân sự, thiết bị giữa các gói"), ("Lịch sử thị trường", "mức giảm giá, nhà thầu từng gặp"), ("Lịch và mốc", "tính lùi từ ngày đóng thầu")]),
            ("2", "Đọc và hỏi lại", [("Đọc nhanh", "chỉ phần riêng của gói"), ("Bảng đáp ứng", "từng yêu cầu: đạt, thiếu, chưa làm"), ("Hỏi hồ sơ", "gõ hoặc nói, trả lời kèm số trang"), ("Soát điều khoản", "tìm điều cần hỏi, soạn văn bản Word"), ("So bản sửa đổi", "câu nào, con số nào đã đổi")]),
            ("3", "Lập và nộp hồ sơ", [("Soạn giấy tờ", "thư bảo lãnh, giấy ủy quyền"), ("Kiểm thư bảo lãnh", "số tiền, hiệu lực, tên, cam kết"), ("Kiểm bảng giá Excel", "nhân, cộng, thiếu hạng mục"), ("Kiểm đơn, liên danh", "hiệu lực, tỷ lệ công việc"), ("Rà soát thiếu sót", "sai tên đơn vị, mục chưa điền")])]
    b = []
    for i, (n, h, items) in enumerate(cols):
        x, tip = i * 316, 14 if i < 2 else 0
        b += [f'<path d="M{x + .6} .6H{x + 307 - tip}L{x + 307} 22 {x + 307 - tip} 44H{x + .6}z" fill="{FILL}" stroke="{LINE}" stroke-width="1.2"/>', tx(x + 16, 29, f"{n}. {h}", "h"), rc(x + .6, 44, 307 - (0 if i == 2 else 13), 5 * 54 + 8, "#fff", LINE)]
        for k, (a, d) in enumerate(items):
            y = 52 + k * 54
            if a in MAIN:           # luồng chính của MVP: nền xám và vạch đậm bên trái
                b += [rc(x + 1.2, y - 1, 306 - (0 if i == 2 else 13) - .6, 53, PALE), rc(x + 1.2, y - 1, 5, 53, DARK)]
            b += [tx(x + 16, y + 21, a), tx(x + 16, y + 41, d, "s"), ln(x + 16, y + 52, x + 278, y + 52, RULE) if k < 4 else ""]
    b += [rc(1, 336, 938, 40, DARK), tx(470, 362, "Trợ lý: thả tệp vào, ClauseBid tự đi qua các bước trên và chỉ dừng khi cần người quyết định", "m w", 16)]
    save("feature-map.svg", 377, "Tính năng theo ba bước của một gói thầu", b)


def architecture():
    rows = [("Giao diện", "web, xuất Word, Excel, lịch", PALE, ["Tìm và chọn gói", "Đọc và hỏi", "Lập hồ sơ", "Kiểm trước khi nộp"]),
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
    steps = [("Giao việc", "tệp hoặc một câu"), ("Lập kế hoạch", "chọn việc, thứ tự"), ("Thực hiện", "9 công cụ có sẵn"), ("Tự kiểm", "đọc lại bằng chứng"), ("Người quyết định", "duyệt, tải, nộp")]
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


def results():
    rows = [("Đọc đúng yêu cầu", "7 bộ hồ sơ thật, 845 trang", 24 / 71, "24/71", 70 / 71, "70/71"), ("Phát hiện lỗi thật", "trong hồ sơ mời thầu, báo đã nêu", 0, "0/74", 64 / 74, "64/74")]
    b = [rc(330, 2, 14, 14, LINE), tx(352, 15, "Bản đầu", "s"), rc(440, 2, 14, 14, DARK), tx(462, 15, "Bản hiện tại", "s")]
    for i, (n, d, a, ta, c, tc) in enumerate(rows):
        y = 34 + i * 60
        b += [tx(0, y + 18, n, "b"), tx(0, y + 39, d, "s"), rc(330, y, max(a * 520, 2), 18, LINE), tx(340 + max(a * 520, 2), y + 15, ta, "s"), rc(330, y + 22, c * 520, 18, DARK), tx(340 + c * 520, y + 37, tc, "b")]
    save("results.svg", 140, "Kết quả trước và sau khi cải tiến", b)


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
    for f in (cover, highlights, feature_map, architecture, loop, gate, results, plan):
        f()
if (left := set(EN) - USED):
    print("Bản dịch không dùng tới:", left)
