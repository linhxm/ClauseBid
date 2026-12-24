// Trang ảnh và chữ viết tay: ảnh gốc bên phải, người dùng chép hoặc sửa chữ bên trái, mỗi lần một trang.
import { api } from "../api.js";
import { can, esc, note, stepper, toast } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const at = {};
export default async function ({ id, refresh }) {
  const all = await api.images(id);
  if (!all.length) return { html: '<div class="col"><h2>Gói này không có trang ảnh</h2><p class="mut">Mọi trang đều đọc được chữ trực tiếp từ tệp.</p></div>' };
  const first = all.findIndex((x) => x.chua_doc), i = Math.min(at[id] ?? Math.max(0, first), all.length - 1), p = all[i], w = can("package.write");
  return {
    wide: true,
    on: {
      async step(el) { at[id] = i + +el.dataset.d; await refresh(); },
      async save(form) {
        const text = new FormData(form).get("text"), rest = all.findIndex((x, k) => k !== i && x.chua_doc);
        await api.typePage(id, p.path, p.page, text); if (text.trim() && rest >= 0) at[id] = rest;
        toast(text.trim() ? "Đã lưu và soát lại gói thầu" : "Đã xóa phần chữ của trang này"); await refresh();
      },
    },
    mount: () => openViewer(id, [{ path: p.path, page: p.page, char: [0, 0], value: "" }]),
    html: `<div class="work"><form class="pane" data-submit="save">${stepper(i, all.length, "Trang ảnh")}
      <div><h2>${p.chua_doc ? "Trang này chưa đọc được chữ" : `Chữ do ${esc(p.nguoi)} đọc`}</h2><p class="mut">${p.chua_doc ? "Chép phần chữ quan trọng: số tiền, ngày, tên, điều khoản. Giữ mỗi điều khoản một dòng." : "So lại với ảnh, sửa chỗ sai rồi lưu."}</p></div>
      <textarea name="text" class="tall" aria-label="Chữ trên trang" spellcheck="false" ${w ? "" : "readonly"}>${esc(p.text)}</textarea>
      ${w ? '<div><button class="btn pri" type="submit">Lưu và soát lại</button></div>' : note("info", "Tài khoản của bạn chỉ xem được.")}
      <p class="mut">Kết luận dựa trên chữ chép tay luôn được ghi rõ nguồn và không bao giờ ở mức “Đã xác định”.</p></form>${viewerBox}</div>`,
  };
}
