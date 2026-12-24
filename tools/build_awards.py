"""Dựng bảng kết quả đấu thầu từ các bài công khai kết quả của Báo Đấu thầu.

    python -I -X utf8 tools/build_awards.py <thư mục .htm> data/awards/awards.csv

Chỉ giữ dữ kiện (gói, bên mua, nhà thầu, giá, ngày) và liên kết tới bài gốc, không chép nội dung bài.
Bài nào thiếu giá gói, giá trúng hay tên nhà thầu trúng thì bỏ, không đoán.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import unicodedata
from pathlib import Path

COLS = ["ma_goi", "ngay", "chu_dau_tu", "dia_phuong", "ten_goi", "linh_vuc", "gia_goi", "so_nha_thau", "nha_thau", "gia_du_thau", "ket_qua", "ly_do", "nguon"]
MONEY = r"(\d[\d.]*(?:,\d+)?)\s*(tỷ|triệu)(?:\s*đồng)?"
FIRM = r"(?:Tổng [Cc]ông ty|Công ty|Doanh nghiệp|DNTN|Hợp tác xã|HTX|Tập đoàn|Viện|Trung tâm|Hộ kinh doanh|Binh đoàn|Chi nhánh)"
BUYER = r"(?:Ban|Sở|Ủy ban|UBND|Trường|Bệnh viện|Trung tâm|Tổng công ty|Công ty|Phòng|Cục|Chi cục|Văn phòng|Bộ|Kho bạc|Bảo hiểm|Công an|Đại học|Viện|Quân chủng|Chi nhánh|Tập đoàn)"
UP = "A-ZĐÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ"
JV = rf"((?:Liên danh )?{FIRM} (?:(?!\b(?:trúng|thầu|vừa được|được|giá|bị|tham dự|cũng|từng|góp mặt|tiếp tục|xếp hạng|có|đã|là|chào)\b|, với)[^;:]){{4,700}}?)"
# 34 tỉnh, thành phố sau sắp xếp năm 2025
PLACES = ("Hà Nội|Huế|Lai Châu|Điện Biên|Sơn La|Lạng Sơn|Quảng Ninh|Thanh Hóa|Nghệ An|Hà Tĩnh|Cao Bằng|Tuyên Quang|Lào Cai|Thái Nguyên|Phú Thọ|Bắc Ninh|Hưng Yên|Hải Phòng|"
          "Ninh Bình|Quảng Trị|Đà Nẵng|Quảng Ngãi|Gia Lai|Khánh Hòa|Lâm Đồng|Đắk Lắk|TP HCM|Hồ Chí Minh|Đồng Nai|Tây Ninh|Cần Thơ|Vĩnh Long|Đồng Tháp|Cà Mau|An Giang")


def num(v: str, unit: str) -> int:
    return round(float(v.replace(".", "").replace(",", ".")) * (10**9 if unit == "tỷ" else 10**6))


def article(t: str) -> tuple[str, str]:
    t = re.sub(r"<(script|style).*?</\1>", "", t, flags=re.S)
    t = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "\n", t)))
    i = t.find("(BĐT)")
    j = t.find("Từ khoá", i)
    d = re.search(r"(\d\d)/(\d\d)/(20\d\d) \d\d:\d\d", t[max(0, i - 300):i]) if i > 0 else None
    return (f"{d[3]}-{d[2]}-{d[1]}" if d else ""), " ".join(t[i + 5:j].split()).lstrip("- ") if i > 0 else ""


def field(name: str) -> str:
    s = name.lower()
    if re.search(r"tư vấn (?:giám sát|thiết kế|lập|quản lý|khảo sát)|giám sát thi công|lập (?:báo cáo|quy hoạch)", s):
        return "tu_van"
    if re.search(r"thi công|xây lắp|xây dựng|nạo vét|đắp |hạng mục|sửa chữa|cải tạo|nâng cấp", s):
        return "xay_lap"
    if re.search(r"^ms-?\d|cung cấp|mua sắm|mua |thiết bị|vật tư|thuốc|hàng hóa|trang bị", s):
        return "hang_hoa"
    if re.search(r"dịch vụ|vận chuyển|bảo hiểm|vệ sinh|chăm sóc|duy trì|bảo vệ|thuê", s):
        return "phi_tu_van"
    return ""


def firms(s: str) -> str:
    """“Liên danh Công ty A - Công ty B” thành “Công ty A; Công ty B”."""
    return "; ".join(re.sub(r"^Liên danh\s+|\s*\((?:địa chỉ|gọi tắt)[^)]*\)?|\)$", "", x).strip(" ,.-") for x in re.split(rf"(?:\s+[-–]\s+|\s*,\s*|\s+và\s+)(?={FIRM})", s))


def parse(t: str) -> dict | None:
    day, b = article(t)
    if not day or not re.search(r"trúng thầu|lựa chọn thực hiện", b):
        return None
    # Chỉ đọc phần nói về gói chính; đoạn sau thường kể các gói khác của cùng nhà thầu
    cut = re.search(r"(?:Ngoài gói thầu|Trước (?:đó|gói thầu)|Với tư cách|Được biết|Trong năm|Từ đầu năm|Đó là|Theo thống kê|Có thể kể|Cùng (?:ngày|thời)|Gần đây|Theo tìm hiểu|Đây là|Trên địa bàn|Tại Ban)", b, re.I)
    a = b[:cut.start()] if cut and cut.start() > 250 else b
    a = re.sub(r"\bTP\.\s*", "TP ", a)
    a = re.sub(r"Ảnh minh họa\s*(?:-\s*[Ảả]nh\s*\w+)?|-?\s*[Ảả]nh AI", "", a)
    a = re.sub(r"(Liên danh)[^().;]{0,90}\((?:gồm|bao gồm):? ([^)]{20,600})\)", r"\1 \2", a)         # “Liên danh Gói thầu số 10 (gồm A, B)”
    a = re.sub(r"\((?!TP|tỉnh|giá|dự toán)[^()]{14,200}\)", "", re.sub(r"\b(hai|ba|bốn|năm)(?= (?:nhà thầu|liên danh nhà thầu) )", lambda m: str("hai ba bốn năm".split().index(m[1]) + 2), a))
    a = re.sub(r" {2,}", " ", a)
    first = lambda pats, text=a, flags=0: next((m for p in pats if (m := re.search(p, text, flags))), None)       # noqa: E731
    lines = re.split(rf"(?<=[\w)%”])\.\s+(?=[{UP}])", a)
    win = re.search(rf"(?:giá trúng thầu (?:là )?|trúng thầu với giá |trúng (?:gói )?thầu[^.;]{{0,60}}? với giá ){MONEY}", a, re.I)
    est = first((rf"[Gg]iá gói thầu (?:là |được duyệt là )?{MONEY}", rf"giá dự toán (?:là )?{MONEY}", rf"[Gg]ói thầu (?:này |trên )?(?:có giá|trị giá|có dự toán) {MONEY}",
                 rf"(?:có giá|trị giá|(?<!tổng )dự toán(?: gói thầu)?) \(?{MONEY}"))
    who = next((m for x in lines if (m := first((rf"{JV},? (?:là nhà thầu |đã )?(?:vừa )?(?:được (?:công bố |lựa chọn |phê duyệt )*(?:là nhà thầu )?)?trúng (?:gói )?thầu", rf"trúng thầu là {JV}(?:,? với giá|,? có giá|$|, giá)"), x))), None)
    who = who or first((rf"^{JV}(?: \([^)]*\))? vừa được",))
    name = re.search(rf"([Gg]ói thầu (?:số |MS|XL|[A-Z]{{1,4}}[-\d]|\d+(?![\d.,])|[{UP}]).{{3,260}}?)(?= (?:thuộc|của|trị giá|có giá|có dự toán|với giá|do|vừa)\b|[.;(])", a)
    if not (win and est and who and name):
        return None
    won, price = num(*win.groups()), num(*est.groups())
    if not 0.4 <= won / price <= 1.0:               # đọc nhầm số của dự án hay của gói khác
        return None
    buyer = first((rf"(?:do|vừa được|đã được) ({BUYER}[^.;]{{3,160}}?) (?:làm [Cc]hủ đầu tư|lựa chọn|công bố|công khai|phê duyệt)", rf"^(?!Liên danh)({BUYER} [^.;]{{3,160}}?) (?:vừa|đã) (?!được)", rf"(?:khi |, |^|\. |Tại gói thầu này, )({BUYER} [^.;,]{{3,160}}?)(?<!được) (?:công bố|công khai|phê duyệt|hoàn|lựa chọn (?=Liên danh|Công ty|Tổng))"))
    n = 1 if re.search(r"duy nhất|một mình|chỉ có (?:0?1|một) nhà thầu", a) else int(m[1]) if (m := re.search(r"\b(\d{1,2}) (?:nhà thầu|liên danh nhà thầu) (?:cùng )?(?:tham (?:dự|gia)|nộp|dự thầu)", a)) else ""
    org = re.sub(r"\s*\([^)]*\)", "", buyer[1]).strip() if buyer else ""
    place = re.search(rf"(?<!Đường )(?<!đường )(?:{PLACES})", a)
    out = {"ngay": day, "chu_dau_tu": org, "dia_phuong": place[0].replace("TP HCM", "Hồ Chí Minh") if place else "", "ten_goi": re.sub(r"^[Gg]ói thầu ", "", name[1]).strip(" :,"),
           "gia_goi": price, "so_nha_thau": n, "win": (firms(who[1]), won), "lose": []}
    out["linh_vuc"] = field(out["ten_goi"])
    for m in re.finditer(rf"{JV},? (?:với |có |dự thầu với )?giá (?:dự thầu )?(?:là )?{MONEY}", " ; ".join(re.split(r"gồm:? |do |là (?=Công|Liên|Tổng)|; | và (?=Liên danh|Công ty)|(?<=[)%])\\.? ", a[who.end():]))):           # nhà thầu trượt có nêu giá
        f, v = firms(m[1]), num(m[2], m[3])
        if f != out["win"][0] and 0.4 <= v / price <= 1.3 and n != 1:
            why = "năng lực, kinh nghiệm" if re.search(r"không đáp ứng[^.;]*năng lực", a) else "kỹ thuật" if re.search(r"không đáp ứng[^.;]*kỹ thuật", a) else ""
            out["lose"].append((f, v, why))
    return out


def main(src: Path, dst: Path) -> None:
    rows, seen, n, skip = [], set(), 0, 0
    for f in sorted(src.glob("*.htm"), key=lambda x: int(x.stem)):
        t = f.read_text(encoding="utf-8")
        url = re.search(r"https://baodauthau\.vn/[a-z0-9-]+-post" + f.stem + r"\.html", t)
        n += 1
        d = parse(t)
        if not d or not url:
            skip += 1
            continue
        key = (d["win"], d["gia_goi"])
        if key in seen:                             # hai bài cùng đưa một kết quả
            continue
        seen.add(key)
        base = {"ma_goi": f"BDT-{f.stem}", **{k: d[k] for k in ("ngay", "chu_dau_tu", "dia_phuong", "ten_goi", "linh_vuc", "gia_goi", "so_nha_thau")}, "nguon": url[0]}
        rows.append(base | {"nha_thau": d["win"][0], "gia_du_thau": d["win"][1], "ket_qua": "Trúng", "ly_do": ""})
        rows += [base | {"nha_thau": a, "gia_du_thau": v, "ket_qua": "Trượt", "ly_do": w} for a, v, w in d["lose"]]
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8-sig", newline="") as h:
        w = csv.DictWriter(h, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{n} bài, bỏ {skip} bài không đủ dữ kiện, {len(seen)} gói, {len(rows)} dòng nhà thầu")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
