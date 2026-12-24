// Trợ lý của một gói: việc cần người quyết đứng trước, việc máy đã làm và cách tự kiểm nằm sau.
import { api } from "../api.js";
import { can, chip, clip, date, due, esc, note, toast } from "../ui.js";

const LEVEL = [["Phải xong mới nộp", "bad", "cross"], ["Có hạn", "warn", "warn"], ["Nên xem", "gray", "dash"]], mem = {};
const where = (id, x) => `#/packages/${id}${x.tab ? "/" + x.tab : ""}`;

const row = (id, x, i, w) => `<li><div><span><b>${esc(x.ten)}</b><br><span class="mut">${esc(x.vi_sao)}</span><span class="row acts">${x.nhan?.length && w && can("package.decide") ? `<button class="btn sm pri" data-act="accept" data-i="${i}">${esc(x.chu)}</button>` : ""}${x.tai ? `<a class="btn sm pri" href="${esc(x.tai)}">Tải văn bản</a>` : ""}${x.tab ? `<a class="btn sm" href="${where(id, x)}">Mở</a>` : ""}</span></span><span class="right">${chip(...LEVEL[x.muc])}${x.han ? `<br><span class="mut">${date(x.han)}, ${due(x.han).toLowerCase()}</span>` : ""}</span></div></li>`;

const reply = (id, a) => (a.khong_co ? note("info", "Hồ sơ không ghi điều này. Hãy hỏi chủ đầu tư, hoặc hỏi lại bằng từ dùng trong hồ sơ.")
  : `<div class="pad"><p class="mut sm">${esc(a.hoi)}</p>${a.tra_loi.map((t) => `<p class="say">${esc(t.cau)}</p>`).join("") || a.doan.slice(0, 2).map((d) => `<p class="say">${esc(clip(d.cau, 320))} <span class="mut">Trang ${d.evidence.page}.</span></p>`).join("")}<p class="sm"><a href="#/packages/${id}/ask">Mở trang gốc ở thẻ Hỏi hồ sơ</a></p></div>`);

/** Khối trợ lý ở thẻ Tổng quan. */
export default async function (id, refresh) {
  const w = can("package.write"), all = await api.agent(id, w), m = mem[id], o = m && m.dau === all.dau ? m.o : all;
  const failed = o.buoc.filter((b) => !b.dat).length;
  return {
    on: {
      async order(f) { const q = new FormData(f).get("q").trim(), r = await api.agentDo(id, q); if (q) mem[id] = { dau: all.dau, o: r }; else delete mem[id]; toast(r.tom_tat); await refresh(); },
      async whole() { delete mem[id]; await refresh(); },
      async accept(el) { const ids = o.viec[el.dataset.i].nhan; for (const x of ids) await api.decide(id, x, "chấp nhận"); delete mem[id]; toast(`Đã đưa ${ids.length} câu vào văn bản làm rõ`); await refresh(); },
    },
    html: `<section class="card agent"><header><h2>Trợ lý</h2>${o === all ? "" : '<button class="link" data-act="whole">Về trọn gói</button>'}</header>
      <p class="mut lead">${esc(o.tom_tat)}</p>
      ${o.tra_loi ? reply(id, o.tra_loi) : ""}
      ${o.viec.length ? `<ul class="tasks">${o.viec.map((x, i) => row(id, x, i, w)).join("")}</ul>` : o.tra_loi ? "" : note("ok", "Không còn việc nào cần bạn quyết trong phạm vi trợ lý kiểm được.")}
      ${o.tep.length ? `<details class="rule"><summary><span>${o.tep.length} tệp trợ lý đã soạn</span></summary><ul class="files">${o.tep.map((x) => `<li><a href="${esc(x.url)}">${esc(x.ten)}</a><span class="mut">${esc(x.ghi)}</span></li>`).join("")}</ul></details>` : ""}
      <details class="rule"><summary><span>Trợ lý đã làm ${o.buoc.length} bước trong ${o.giay.toLocaleString("vi-VN")} giây${failed ? `, ${failed} bước phải làm lại` : ""}</span></summary><ol class="steps log2">${o.buoc.map((b) => `<li><b>${esc(b.ten)}.</b> ${esc(b.ket_qua)}${b.kiem ? ` <span class="mut">Tự kiểm: ${esc(b.kiem)}</span>` : ""}${b.vi_sao ? ` <span class="mut">Lý do: ${esc(b.vi_sao)}</span>` : ""}</li>`).join("")}</ol>
        <p class="sm mut">Kế hoạch do ${esc(o.nguoi_lap)} lập. Trợ lý không nộp thầu, không gửi thư, không duyệt thay bạn.</p></details>
      ${w ? `<form class="row askbar" data-submit="order"><input name="q" maxlength="400" placeholder="Giao việc hoặc hỏi, ví dụ: soạn thư gửi ngân hàng" aria-label="Giao việc cho trợ lý" autocomplete="off"><button class="btn pri" type="submit">Giao việc</button></form>` : ""}</section>`,
  };
}
