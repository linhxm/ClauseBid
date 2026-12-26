import { api } from "../api.js";
import { T, date, esc, note } from "../ui.js";

const TEXT = {
  doc: (x) => ["Đọc hồ sơ mời thầu", `${x.tep}: ${x.trang} trang, ${x.dieu_khoan} điều khoản, ${x.yeu_cau} yêu cầu. Mã SHA-256 của tệp: ${x.sha256.slice(0, 16)}…`],
  kiem_tat_dinh: (x) => ["Kiểm bằng quy tắc tất định", `${x.so} phát hiện`],
  luat_yaml: (x) => ["Chạy luật kiểm", `${x.so} phát hiện. Cổng loại ${x.bi_cong_loai}, trúng ngoại lệ ${x.trung_ngoai_le}, mô hình đề cử ${x.mo_hinh_de_cu}${x.luat_khoa.length ? `, bỏ qua ${x.luat_khoa.length} luật đang khóa` : ""}`],
  ket_luan: (x) => [`Kết luận: ${T.verdict[x.verdict]?.[0] || x.verdict}`, x.id],
  duyet: (x) => ["Chọn điều cần hỏi", `${x.id}: ${x.gia_tri || "bỏ lựa chọn"}`],
  phan_cong: (x) => ["Giao người phụ trách", x.cho || "chưa giao"],
  nhap_chu: (x) => ["Nhập chữ cho trang ảnh", `${x.tep}, trang ${x.trang}, ${x.so_ky_tu} ký tự`],
  van_tay: (x) => ["Ghi dấu kết quả", x.dau],
  tro_ly: (x) => [`Trợ lý, bước ${x.buoc}`, `${x.ket_qua}${x.kiem ? ` Tự kiểm: ${x.kiem}` : ""}`],
  tro_ly_xong: (x) => ["Trợ lý làm xong một lượt", `${x.so_buoc} bước, ${x.so_viec} việc cần người quyết, ${x.giay} giây`],
  tu_thu: (x) => ["Tự thử bộ kiểm", `${x.tep}: nêu ra ${x.bat} trên ${x.cai} lỗi cài vào, báo nhầm ${x.bao_nham}`],
  hoi: (x) => ["Hỏi hồ sơ", x.hoi],
  sua_doi_hsmt: (x) => ["Nạp bản sửa đổi của chủ đầu tư", `${x.tep_cu} thành ${x.tep_moi}`],
  kiem_hsdt: (x) => ["Kiểm hồ sơ dự thầu", `${x.tep.join(", ")}. ${x.LOI} lỗi, ${x.CAN_XEM} mục cần người xem, ${x.DAT} mục đạt`],
};
export default async function ({ id }) {
  const h = await api.history(id);
  return {
    html: `${h.nguyen_ven ? note("ok", "Chuỗi hash của nhật ký khớp: không thấy dòng nào bị sửa hay xóa ở giữa.") : note("bad", "Chuỗi hash của nhật ký không khớp. Có dòng đã bị sửa hoặc xóa, hãy soát lại gói thầu.")}
      <section class="card"><header><h2>Nhật ký kiểm chứng</h2><span class="mut sm">${h.dong.length} dòng, mới nhất ở trên</span></header><ol class="log">${h.dong.reverse().map((x) => { const [a, b] = (TEXT[x.event] || (() => [x.event, ""]))(x); return `<li><span class="sm mut">${date(x.at)} ${x.at.slice(11, 19)}</span><div><b>${esc(a)}</b><br><span class="mut" style="overflow-wrap:anywhere">${esc(b)}</span>${x.nguoi ? `<br><span class="mut">${esc(x.nguoi)}</span>` : ""}</div></li>`; }).join("")}</ol></section>`,
  };
}
