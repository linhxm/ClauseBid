import { api } from "../api.js";
import { date, due, esc, icon, note, toast } from "../ui.js";

export default async function ({ r, id }) {
  const d = await api.clarification(id), h = r.han.han_lam_ro;
  if (!d.so_muc) return { html: `<div class="card empty"><h2>Chưa chọn mục nào để hỏi</h2><p>Văn bản chỉ gồm những phát hiện bạn đã đồng ý đưa vào. Mở phần soát hồ sơ, đọc bằng chứng rồi chọn từng mục.</p><a class="btn pri" href="#/packages/${id}/review">Duyệt phát hiện</a></div>` };
  const past = h && due(h) === "Đã qua hạn";
  return {
    on: { async copy() { await navigator.clipboard.writeText(d.noi_dung); toast("Đã chép nội dung văn bản"); } },
    html: `${h ? note(past ? "bad" : "info", past ? `Hạn gửi đề nghị làm rõ là ${date(h)}, nay đã qua.` : `Gửi chậm nhất ngày <b>${date(h)}</b>, ${due(h).toLowerCase()}.`) : note("warn", "Chưa có ngày đóng thầu nên chưa tính được hạn gửi.")}
      <div class="head"><div><h2>Bản xem trước, ${d.so_muc} mục</h2><p>Phần trong ngoặc vuông cần bạn điền. Bản Word sửa được trước khi ký.</p></div><div class="row"><button class="btn" data-act="copy">Chép nội dung</button><a class="btn pri" href="${api.clarificationFile(id)}">${icon("down")}Tải bản Word</a></div></div>
      <article class="letter"><h2>ĐỀ NGHỊ LÀM RÕ HỒ SƠ MỜI THẦU</h2>${esc(d.noi_dung)}</article>`,
  };
}
