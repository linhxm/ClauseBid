// Đối thủ và giá: nhà thầu có thể gặp ở gói này và mức giảm giá thường thấy, đếm từ các gói đã có kết quả.
import { api } from "../api.js";
import { bars, date, esc, money, note, section, shortMoney } from "../ui.js";
import { bidders, pct, source } from "./market.js";

export default async function ({ id }) {
  const [d, t] = await Promise.all([api.forecast(id), api.accuracy()]);
  const c = d.canh_tranh, a = d.chung, one = d.biet_so_nha_thau ? Math.round((100 * d.mot_nha_thau) / d.biet_so_nha_thau) : null;
  const why = (x) => [x.ben_mua && `${x.ben_mua} lần dự với chủ đầu tư này`, x.noi && `${x.noi} lần dự ở ${d.noi}`, x.co && `${x.co} gói cùng cỡ`].filter(Boolean).join(", ");
  return {
    html: `${d.thieu.length ? note("warn", `Gói này chưa có ${esc(d.thieu.join(", "))}, nên dự báo kém sát. <a href="#/packages/${id}">Bổ sung thông tin</a>`) : ""}
    ${!d.so_goi ? `<div class="card empty"><h2>Chưa đủ gói tương tự để nói về giá</h2><p>Cần ít nhất 15 gói cùng lĩnh vực đã có kết quả. Bạn có thể thêm bảng kết quả của mình.</p><a class="btn" href="#/market">Thêm bảng kết quả</a></div>` : `
    <div class="stats"><div><b>${d.so_goi}</b><span>gói tương tự đã có kết quả</span></div><div><b>${one}%</b><span>trong đó chỉ có một nhà thầu dự</span></div><div><b>${pct(a.thap)} đến ${pct(a.cao)}</b><span>mức giảm của nửa số gói ở giữa</span></div><div><b>${c ? `${pct(c.thap)} đến ${pct(c.cao)}` : "Chưa đủ gói"}</b><span>mức giảm khi có cạnh tranh</span></div></div>
    <div style="--lab:190px">${section("Nếu có đối thủ, giảm bao nhiêu thì thấp hơn giá trúng", `${bars(d.bac.map((x) => [`Giảm ${pct(x.giam)}${x.gia ? `, còn ${shortMoney(x.gia)}` : ""}`, x.canh_tranh, x.gia ? money(x.gia) : ""]), d.so_canh_tranh || 1, (v) => `${v} trên ${d.so_canh_tranh} gói`)}<p class="sm mut" style="margin-top:10px">Ví dụ: giảm 2% thấp hơn giá trúng của ${d.bac.find((x) => x.giam === 2).canh_tranh} trên ${d.so_canh_tranh} gói có cạnh tranh. Giá thấp hơn không chắc thắng, vì còn phải đạt năng lực và kỹ thuật.</p>`)}</div>`}
    ${section("Nhà thầu có thể gặp", d.doi_thu.length ? `<div class="scroll"><table><thead><tr><th>Nhà thầu</th><th>Vì sao</th><th class="num">Thường giảm</th><th>Gói gần đây</th></tr></thead><tbody>${d.doi_thu.map((x) => `<tr><td><b>${esc(x.ten)}</b><div class="mut">Trúng ${x.trung} trên ${x.so_goi} gói</div></td><td>${esc(why(x))}</td><td class="num">${pct(x.giam)}</td><td>${x.goi.slice(0, 2).map((g) => `<div>${date(g.ngay)} ${source(g)}</div>`).join("")}</td></tr>`).join("")}</tbody></table></div>` : '<p class="mut" style="padding:12px 0">Chưa có nhà thầu nào từng dự với chủ đầu tư này, ở địa phương này hay gói cùng cỡ.</p>')}
    ${d.ben_mua.length ? section("Kết quả trước đây của chủ đầu tư này", `<div class="scroll"><table><tbody>${d.ben_mua.map((g) => `<tr><td>${esc(g.ten_goi)}<div class="mut">${date(g.ngay)}, ${g.so_nha_thau || "không rõ số"} nhà thầu dự</div></td><td>${bidders(g)}</td><td>${source(g)}</td></tr>`).join("")}</tbody></table></div>`) : ""}
    ${t.so_goi ? note("info", `<b>Dự báo này đúng tới đâu?</b> Thử lại trên ${t.so_goi} gói, mỗi gói chỉ dùng kết quả công bố trước đó: ${t.k} cái tên được nêu có nhà thầu trúng ở ${t.trung_doi_thu} gói. Ở ${t.so_goi - t.tung_gap} gói, nhà thầu trúng chưa từng xuất hiện nên không thể đoán. Giá trúng nằm trong khoảng dự báo rộng ở ${t.trong_khoang_80} trên ${t.khoang} gói. Thêm bảng kết quả của bạn thì danh sách sẽ sát hơn.`) : ""}`,
  };
}
