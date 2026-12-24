"""Xuất biên bản rà soát và văn bản đề nghị làm rõ."""
from __future__ import annotations

import io
import re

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


def clarify_docx(r: dict) -> bytes:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt
    d = docx.Document()
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = "Times New Roman", Pt(13)
    t = d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.add_run("ĐỀ NGHỊ LÀM RÕ HỒ SƠ MỜI THẦU").bold = True
    for line in clarify_lines(r):
        para = d.add_paragraph()
        run = para.add_run(line)
        run.bold = line[:2].rstrip(".").isdigit()
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
