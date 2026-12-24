"""Xuất biên bản rà soát và văn bản đề nghị làm rõ."""
from __future__ import annotations

import io
import re

from ..core.textvi import fmt_money, number_to_words
from .laws import guarantee_form

PAPER = {"bao_lanh": "Thư bảo lãnh dự thầu", "don": "Đơn dự thầu", "lien_danh": "Thỏa thuận liên danh", "bang_gia": "Bảng giá dự thầu"}
NHAN = {"CONFIRMED": "Đã xác định", "REVIEW": "Đáng hỏi", "UNCERTAIN": "Chưa chắc"}


def _date(s: str | None) -> str:
    return "/".join(reversed(s.split("-"))) if s else "chưa rõ"


def _law(id_: str) -> str:
    kind = "Luật" if "/QH" in id_ else "Nghị định" if "/NĐ" in id_ else "Thông tư" if "/TT" in id_ else ""
    return f"{kind} {id_}".strip()


def _basis(c: dict) -> str:
    b = c.get("can_cu") or {}
    ref = ", ".join(x for x in (f"khoản {b['khoan']}" if b.get("khoan") else "", f"Điều {b['dieu']}" if b.get("dieu") else "",
                                _law(b.get("van_ban_id", ""))) if x)
    return ref + (f": “{b['trich']}”" if b.get("trich") and ref else b.get("trich", ""))


def _quote(e: dict) -> str:
    q = re.sub(r"(?<=\d/) (?=[A-ZĐ])", "", " ".join(e["value"].split()))     # số hiệu bị ngắt dòng giữa chừng
    return q if len(q) <= 420 else q[:420] + "…"


def review_md(r: dict) -> str:
    g, out = r["goi"], []
    out += [f"# Biên bản rà soát hồ sơ mời thầu", "", f"**Gói thầu:** {g['ten_goi'] or 'chưa rõ'}  ",
            f"**Chủ đầu tư:** {g['chu_dau_tu'] or 'chưa rõ'}  ",
            f"**Phát hành:** {_date(g['phat_hanh'])}  ",
            f"**Đóng thầu:** {_date(g['dong_thau'])}  ",
            f"**Hạn gửi đề nghị làm rõ:** {_date(r['han'].get('han_lam_ro'))}  ",
            f"**Tệp:** {r['tep']} (SHA-256 {r['sha256'][:16]}…)  ", f"**Chế độ kiểm:** {r['che_do']}", ""]
    if not r["phat_hien"]:
        out += ["Không có phát hiện nào từ bộ luật hiện có. Điều này không có nghĩa HSMT không còn vấn đề.", ""]
    for i, c in enumerate(r["phat_hien"], 1):
        k = c["checks"]
        out += [f"## {i}. {k['ten']} ({NHAN[c['verdict']]})", "", c["condition"], ""]
        out += [f"> {_quote(e)}  \n> *{e['label']}, trang {e['page']}*\n" for e in c["evidence"]]
        out += [f"- **Căn cứ:** {_basis(k)}", f"- **Gợi ý sửa:** {k['goi_y']}",
                f"- **Người duyệt:** {c.get('duyet') or 'chưa duyệt'}", ""]
    out += ["---", "Công cụ chỉ nêu điểm cần xem kèm bằng chứng. “Đã xác định” nghĩa là mâu thuẫn với căn cứ đã kiểm "
            "bằng quy tắc tất định, không phải kết luận vi phạm pháp luật. Người có chuyên môn quyết định cuối cùng.", ""]
    return "\n".join(out)


def picked(r: dict) -> list[dict]:
    """Chỉ đưa vào văn bản những mục người dùng đã chấp nhận."""
    return [c for c in r["phat_hien"] if c.get("duyet") == "chấp nhận"]


def clarify_lines(r: dict) -> list[str]:
    g = r["goi"]
    out = [f"Kính gửi: {g['chu_dau_tu'] or '[tên chủ đầu tư]'}", "",
           f"Nhà thầu nghiên cứu hồ sơ mời thầu gói thầu “{g['ten_goi'] or '[tên gói thầu]'}” và đề nghị Quý chủ đầu tư "
           "làm rõ các nội dung sau:", ""]
    for i, c in enumerate(picked(r), 1):
        out += [f"{i}. {c['checks']['ten']}"]
        out += [f"Nội dung tại {e['label'].removeprefix('HSMT, ')}, trang {e['page']}: “{_quote(e)}”" for e in c["evidence"]]
        if (c["checks"].get("can_cu") or {}).get("van_ban_id"):
            out.append(f"Căn cứ: {_basis(c['checks'])}")
        out += [f"Đề nghị: {c['checks']['cau_hoi']}", ""]
    return out + ["Trân trọng cảm ơn Quý chủ đầu tư.", "", "[Đại diện hợp pháp của nhà thầu ký tên, đóng dấu]"]


def bank_faults(r: dict) -> list[dict]:
    """Lỗi ở thư bảo lãnh, và câu có thể là điều kiện bất lợi: đều phải nhờ ngân hàng sửa."""
    return [i for d in (r["hsdt"] or {}).get("tai_lieu", []) if d["loai"] == "bao_lanh" for i in d["muc"]
            if i["status"] == "LOI" or (i["status"] == "CAN_XEM" and i["id"] in ("BL-DIEUKIEN", "BL-CAMKET") and i["claim"])]


def _you(fix: str) -> str:
    """“Yêu cầu ngân hàng ghi rõ…” là lời nhắc nhà thầu; trong thư gửi ngân hàng thì đổi thành “ghi rõ…”."""
    s = fix.removeprefix("Yêu cầu ngân hàng ")
    return s[:1].lower() + s[1:]


def bank_lines(r: dict, p, company: str) -> list[str]:
    """Văn bản gửi ngân hàng: đề nghị phát hành lại khi thư có lỗi, hoặc đề nghị phát hành khi chưa có thư."""
    g, bad, money, days = r["goi"], bank_faults(r), p.one("bao_dam_gia_tri"), p.find("bao_dam_ngay")
    law, need = guarantee_form(p.phat_hanh)[0] if p.phat_hanh else "", max((x.value for x in days), default=None)
    out = ["Kính gửi: [tên ngân hàng]", "", f"{company or '[tên nhà thầu]'} đề nghị Quý ngân hàng {'phát hành lại' if bad else 'phát hành'} thư bảo lãnh dự thầu cho gói thầu “{g['ten_goi'] or '[tên gói thầu]'}”.", ""]
    if bad:
        out += ["Các điểm cần sửa ở thư đã phát hành:"]
        for i, x in enumerate(bad, 1):
            out += [f"{i}. {x['ten']}", x["detail"], f"Đề nghị: {_you(x['fix'])}"]
        out += [""]
    out += ["Nội dung thư phải có:", f"Bên thụ hưởng: {g['chu_dau_tu'] or '[tên chủ đầu tư]'}"]
    if money and isinstance(money.value, int):
        out.append(f"Số tiền: {fmt_money(money.value)} (bằng chữ: {number_to_words(money.value)} đồng)")
    if need:
        out.append(f"Thời gian hiệu lực: tối thiểu {need:g} ngày, kể từ ngày {_date(g['dong_thau'])}")
    out += [f"Ngày phát hành thư: từ ngày {_date(g['phat_hanh'])} trở đi", f"Mẫu: Mẫu số 04A hoặc 04B nếu liên danh{f', theo {_law(law)}' if law else ''}, giữ nguyên từng chữ của các nội dung cam kết",
            "Câu cuối bắt buộc: “Chúng tôi cam kết thanh toán vô điều kiện, không hủy ngang cho Chủ đầu tư bất cứ khoản tiền nào trong giới hạn số tiền bảo lãnh nêu trên khi có yêu cầu bồi thường của Chủ đầu tư.”", "",
            "Theo ghi chú của mẫu, thư thiếu một phần nội dung cam kết bị coi là không hợp lệ và nhà thầu bị loại. Đề nghị Quý ngân hàng gửi bản nháp để nhà thầu kiểm trước khi ký.", "", "Trân trọng cảm ơn.", "", "[Đại diện hợp pháp của nhà thầu ký tên, đóng dấu]"]
    return out


def clarify_docx(r: dict) -> bytes:
    return _letter("ĐỀ NGHỊ LÀM RÕ HỒ SƠ MỜI THẦU", clarify_lines(r))


def bank_docx(r: dict, p, company: str) -> bytes:
    return _letter(f"ĐỀ NGHỊ PHÁT HÀNH {'LẠI ' if bank_faults(r) else ''}THƯ BẢO LÃNH DỰ THẦU", bank_lines(r, p, company))


def _letter(title: str, lines: list[str]) -> bytes:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt
    d = docx.Document()
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = "Times New Roman", Pt(13)
    t = d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.add_run(title).bold = True
    for line in lines:
        para = d.add_paragraph()
        run = para.add_run(line)
        run.bold = line[:2].rstrip(".").isdigit()
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
