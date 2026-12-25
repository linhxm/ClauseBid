// Đối thủ và giá: nhà thầu có thể gặp ở gói này và mức giảm giá thường thấy, đếm từ các gói đã có kết quả.
import { api } from "../api.js";
import { bars, date, esc, field, money, note, section, shortMoney, tag } from "../ui.js";
import { bidders, pct, source } from "./market.js";

const mem = {};         // giá vốn chỉ nằm trong phiên này của trình duyệt, máy chủ tính xong là bỏ
const signed = (n) => (n < 0 ? `lỗ ${shortMoney(-n)}` : n ? shortMoney(n) : "0");

function plan(m, price) {
  const q = m.q, row = (x, name) => `<tr${name ? ' class="on"' : ""}><td><b>${name || `Giảm ${pct(x.giam)}`}</b>${name ? ` <span class="mut">(giảm ${pct(x.giam)})</span>` : ""}</td><td class="num">${money(x.gia)}</td><td class="num">${signed(x.lai)}${x.lai > 0 ? ` <span class="mut">(${pct(x.ty_le)})</span>` : ""}</td><td class="num">${q.so_canh_tranh ? `${x.canh_tranh} trên ${q.so_canh_tranh}` : "Chưa đủ gói"}</td><td>${tag("quote", x.muc)}</td></tr>`;
  const rows = q && [...q.bac.map((x) => [x]), ...(q.vuot_gia_goi ? [] : [[q.san, "Giá sàn"]])].sort((a, b) => a[0].giam - b[0].giam);
  return section("Phương án giá chào", `<form class="offer" data-submit="quote">${field("gia_von", "Giá vốn thực hiện gói", m.gia_von || "", { hint: price ? `Cùng cách tính thuế với giá gói ${shortMoney(price)}` : "", attrs: 'required maxlength="40" placeholder="Ví dụ: 105 tỷ" autocomplete="off"' })}${field("lai", "Lãi tối thiểu, % giá chào", m.lai ?? 5, { type: "number", attrs: 'required min="0" max="99" step="0.1"' })}<button class="btn pri" type="submit">Tính giá chào</button></form>
    ${!q ? '<p class="sm mut">Giá vốn không được lưu lại và không gửi ra ngoài.</p>' : `${q.vuot_gia_goi ? note("bad", `<b>Không đạt mức lãi này dù chào bằng giá gói.</b> Giá sàn là ${money(q.san.gia)}, cao hơn giá gói ${money(q.gia_goi)}.`) : note("info", `<b>Giá sàn ${money(q.san.gia)}, tức giảm tối đa ${pct(q.san.giam)}.</b>${q.so_canh_tranh ? ` Ở mức đó, giá chào thấp hơn giá trúng của ${q.san.canh_tranh} trên ${q.so_canh_tranh} gói tương tự có cạnh tranh.` : ""}`)}
    <div class="scroll"><table><thead><tr><th>Mức giảm</th><th class="num">Giá chào</th><th class="num">Lãi còn lại</th><th class="num">Thấp hơn giá trúng</th><th>So với mức lãi</th></tr></thead><tbody>${rows.map((r) => row(...r)).join("")}</tbody></table></div>
    <p class="sm mut">Số gói là phép đếm trên kết quả đã công bố, không phải xác suất trúng thầu. Giá vốn không được lưu lại và không gửi ra ngoài.</p>`}`);
}

export default async function ({ id, r, refresh }) {
  const [d, t] = await Promise.all([api.forecast(id), api.accuracy()]);
  const c = d.canh_tranh, a = d.chung, one = d.biet_so_nha_thau ? Math.round((100 * d.mot_nha_thau) / d.biet_so_nha_thau) : null;
  const why = (x) => [x.ben_mua && `${x.ben_mua} lần dự với chủ đầu tư này`, x.noi && `${x.noi} lần dự ở ${d.noi}`, x.co && `${x.co} gói cùng cỡ`].filter(Boolean).join(", ");
  const m = (mem[id] ??= {});
  return {
    on: { async quote(f) { const d = new FormData(f); m.gia_von = d.get("gia_von").trim(); m.lai = Number(d.get("lai")); m.q = await api.quote(id, m.gia_von, m.lai); await refresh(); } },
    html: `${d.thieu.length ? note("warn", `Gói này chưa có ${esc(d.thieu.join(", "))}, nên dự báo kém sát. <a href="#/packages/${id}">Bổ sung thông tin</a>`) : ""}
    ${!d.so_goi ? `<div class="card empty"><h2>Chưa đủ gói tương tự để nói về giá</h2><p>Cần ít nhất 15 gói cùng lĩnh vực đã có kết quả. Bạn có thể thêm bảng kết quả của mình.</p><a class="btn" href="#/market">Thêm bảng kết quả</a></div>` : `
    <div class="stats"><div><b>${d.so_goi}</b><span>gói tương tự đã có kết quả</span></div><div><b>${one}%</b><span>trong đó chỉ có một nhà thầu dự</span></div><div><b>${pct(a.thap)} đến ${pct(a.cao)}</b><span>mức giảm của nửa số gói ở giữa</span></div><div><b>${c ? `${pct(c.thap)} đến ${pct(c.cao)}` : "Chưa đủ gói"}</b><span>mức giảm khi có cạnh tranh</span></div></div>
    ${m.q ? "" : `<div style="--lab:190px">${section("Nếu có đối thủ, giảm bao nhiêu thì thấp hơn giá trúng", `${bars(d.bac.map((x) => [`Giảm ${pct(x.giam)}${x.gia ? `, còn ${shortMoney(x.gia)}` : ""}`, x.canh_tranh, x.gia ? money(x.gia) : ""]), d.so_canh_tranh || 1, (v) => `${v} trên ${d.so_canh_tranh} gói`)}<p class="sm mut" style="margin-top:10px">Ví dụ: giảm 2% thấp hơn giá trúng của ${d.bac.find((x) => x.giam === 2).canh_tranh} trên ${d.so_canh_tranh} gói có cạnh tranh. Giá thấp hơn không chắc thắng, vì còn phải đạt năng lực và kỹ thuật.</p>`)}</div>`}`}
    ${r.goi.gia ? plan(m, r.goi.gia) : ""}
    ${section("Nhà thầu có thể gặp", d.doi_thu.length ? `<div class="scroll"><table><thead><tr><th>Nhà thầu</th><th>Vì sao</th><th class="num">Thường giảm</th><th>Gói gần đây</th></tr></thead><tbody>${d.doi_thu.map((x) => `<tr><td><b>${esc(x.ten)}</b><div class="mut">Trúng ${x.trung} trên ${x.so_goi} gói</div></td><td>${esc(why(x))}</td><td class="num">${pct(x.giam)}</td><td>${x.goi.slice(0, 2).map((g) => `<div>${date(g.ngay)} ${source(g)}</div>`).join("")}</td></tr>`).join("")}</tbody></table></div>` : '<p class="mut" style="padding:12px 0">Chưa có nhà thầu nào từng dự với chủ đầu tư này, ở địa phương này hay gói cùng cỡ.</p>')}
    ${d.ben_mua.length ? section("Kết quả trước đây của chủ đầu tư này", `<div class="scroll"><table><tbody>${d.ben_mua.map((g) => `<tr><td>${esc(g.ten_goi)}<div class="mut">${date(g.ngay)}, ${g.so_nha_thau || "không rõ số"} nhà thầu dự</div></td><td>${bidders(g)}</td><td>${source(g)}</td></tr>`).join("")}</tbody></table></div>`) : ""}
    ${t.so_goi ? note("info", `<b>Dự báo này đúng tới đâu?</b> Thử lại trên ${t.so_goi} gói, mỗi gói chỉ dùng kết quả công bố trước đó: ${t.k} cái tên được nêu có nhà thầu trúng ở ${t.trung_doi_thu} gói. Ở ${t.so_goi - t.tung_gap} gói, nhà thầu trúng chưa từng xuất hiện nên không thể đoán. Giá trúng nằm trong khoảng dự báo rộng ở ${t.trong_khoang_80} trên ${t.khoang} gói. Thêm bảng kết quả của bạn thì danh sách sẽ sát hơn.`) : ""}`,
  };
}
