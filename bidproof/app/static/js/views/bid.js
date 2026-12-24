import { api } from "../api.js";
import { can, chip, drop, esc, note, section, tag, toast } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const mem = {}, KIND = { bao_lanh: "Thư bảo lãnh dự thầu", don: "Đơn dự thầu", lien_danh: "Thỏa thuận liên danh", bang_gia: "Bảng giá dự thầu" }, ally = {};
export default async function ({ r, id, refresh }) {
  const [samples, papers] = await Promise.all([api.bidSamples(), api.drafts(id, ally[id] || "")]), h = r.hsdt, rank = { LOI: 0, CAN_XEM: 1, DAT: 2 };
  const all = h ? h.tai_lieu.flatMap((d, t) => d.muc.map((m, i) => ({ ...m, key: `${t}.${i}`, tep: d.tep, path: d.path, loai: d.loai }))).sort((a, b) => rank[a.status] - rank[b.status]) : [];
  if (!all.some((x) => x.key === mem[id])) mem[id] = (all.find((x) => x.claim) || all[0])?.key;
  const cur = all.find((x) => x.key === mem[id]), stop = h?.ket_luan === "CHUA_NEN_NOP";
  const done = async (msg) => { delete mem[id]; toast(msg); await refresh(); };
  const w = can("package.write");
  return {
    on: {
      async docs(_, files) { await api.bid(id, files); await done(`Đã kiểm ${files.length} tệp`); },
      async sample() { await api.bidSample(id, [document.querySelector("#sample").value]); await done("Đã kiểm hồ sơ mẫu"); },
      async ally(form) { ally[id] = new FormData(form).get("ld").trim(); await refresh(); },
      async select(el) { mem[id] = el.dataset.id; await refresh(); },
    },
    mount: () => h && cur && openViewer(id, cur.claim?.evidence || [{ path: cur.path, page: 1, char: [0, 0], value: "" }]),
    html: `${!w ? "" : `${drop("docs", "Kiểm hồ sơ dự thầu trước khi nộp", "Thư bảo lãnh, đơn dự thầu, bảng giá Excel, thỏa thuận liên danh và mọi tài liệu kèm theo. Chọn được nhiều tệp. Lần kiểm mới thay kết quả cũ.")}
      <div class="row"><label for="sample" class="mut">Chưa có tệp? Thử hồ sơ mẫu, lập cho gói đường xã Mẫu A:</label><select id="sample" style="width:auto;max-width:100%">${samples.map((x) => `<option value="${x.id}">${esc(x.ten)}</option>`).join("")}</select><button class="btn" data-act="sample">Kiểm mẫu này</button></div>`}
      ${!h ? note("info", "Sai sót ở bảo đảm dự thầu không được bổ sung sau thời điểm đóng thầu, nên cần kiểm trước khi nộp.") : `
      ${note(stop ? "bad" : "warn", `<b>${stop ? "Chưa nên nộp." : "Không thấy lỗi tự động, còn mục người phải xem."}</b> ${h.dem.LOI} lỗi, ${h.dem.CAN_XEM} mục cần người xem, ${h.dem.DAT} mục không thấy lỗi trong phạm vi kiểm.${h.thieu.length ? " " + h.thieu.map(esc).join(". ") + "." : ""}`)}
      <div class="review"><div class="list">${all.map((x) => { const s = x.key === mem[id]; return `<article class="item ${s ? "sel" : ""}"><button data-act="select" data-id="${x.key}" aria-expanded="${s}"><span class="row">${x.status === "DAT" ? chip("Không thấy lỗi", "ok", "check") : tag("item", x.status)}<span class="sm mut">${esc(KIND[x.loai] || "Tài liệu khác")}</span></span><h3>${esc(x.ten)}</h3><p>${esc(x.detail)}</p></button>${s && x.fix ? `<div class="detail"><dl class="kv"><div><dt>Cần làm</dt><dd>${esc(x.fix)}</dd></div>${x.id === "DOC" && w ? `<div><dd><a class="btn" href="#/packages/${id}/images">Đọc trang ảnh</a></dd></div>` : ""}<div><dt>Tệp</dt><dd>${esc(x.tep)}</dd></div></dl></div>` : ""}</article>`; }).join("")}</div>${viewerBox}</div>`}
      ${section("Soạn sẵn giấy tờ phải tự làm", `<p class="mut measure" style="padding-top:12px">Giữ nguyên chữ của Mẫu số 04A, 04B theo thông tư đang áp dụng vào ngày phát hành hồ sơ, và Mẫu số 17 của Thông tư 79/2025/TT-BTC. Những gì có trong hồ sơ đã điền sẵn. Chỗ chưa có dữ liệu được tô vàng. Hồ sơ mời thầu có mẫu riêng thì dùng mẫu đó.</p>
        <form class="row" data-submit="ally" style="padding:12px 0"><label class="f" style="flex:1 1 320px">Thành viên liên danh khác, cách nhau bằng dấu chấm phẩy<input name="ld" value="${esc(ally[id] || "")}" placeholder="Để trống nếu dự thầu độc lập"></label><button class="btn" type="submit" style="align-self:end">Cập nhật</button></form>
        <ul class="tasks">${papers.map((x) => `<li><a href="${esc(api.draftFile(id, x.loai, ally[id] || ""))}"><span><b>${esc(x.ten)}</b><br><span class="mut">Còn ${x.con_dien.length} chỗ phải tự điền</span></span><span class="right">Tải Word</span></a></li>`).join("")}</ul>`)}`,
  };
}
