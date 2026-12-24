// Thị trường: kết quả đấu thầu đã công bố, mỗi dòng mở được bài gốc. Người dùng thêm được bảng kết quả riêng.
import { api } from "../api.js";
import { $, FIELD, bars, can, confirmBox, date, drop, esc, group, head, icon, note, section, shortMoney, toast } from "../ui.js";

const f = { q: "", loai: "" };
export const pct = (n) => `${Number(n).toLocaleString("vi-VN", { maximumFractionDigits: 2 })}%`;
export const bidders = (g) => g.du.map((b) => `<div>${b.nha_thau.map(esc).join(", ")}<span class="mut">, ${shortMoney(b.gia)}, giảm ${pct(b.giam)}${b.trung ? "" : `, trượt${b.ly_do ? ` vì ${esc(b.ly_do)}` : ""}`}</span></div>`).join("");
export const source = (g) => (g.nguon.startsWith("https://") ? `<a href="${esc(g.nguon)}" target="_blank" rel="noopener noreferrer">Nguồn</a>` : `<span class="mut">${g.nguoi_dung_nhap ? "Bạn nhập" : ""}</span>`);
const BIN = (b) => (b.den >= 100 ? `Từ ${pct(b.tu)}` : b.tu ? `${pct(b.tu)} đến ${pct(b.den)}` : `Dưới ${pct(b.den)}`);

export default async function ({ refresh }) {
  const d = await api.market(f), s = d.thong_ke, w = can("package.write");
  let wait;
  const on = {
    q(el) { clearTimeout(wait); wait = setTimeout(async () => { f.q = el.value; await refresh(); const i = $("#mq"); i?.focus(); i?.setSelectionRange(i.value.length, i.value.length); }, 350); },
    async loai(el) { f.loai = el.value; await refresh(); },
    async bang(_, files) { const r = await api.addMarket(files[0]); toast(`Đã thêm ${r.so_goi} gói${r.so_bo_qua ? `, bỏ ${r.so_bo_qua} dòng: ${r.bo_qua[0]}` : ""}`); await refresh(); },
    async bo(el) { if (!(await confirmBox("Bỏ bảng này?", `Các gói trong “${el.dataset.name}” sẽ không còn được tính.`, "Bỏ bảng"))) return; await api.dropMarket(el.dataset.name); await refresh(); },
  };
  const hist = (k, title, n, mid) => `<div><h3>${title}</h3><p class="mut">${n} gói, thường giảm ${mid === null ? "chưa rõ" : pct(mid)}</p>${bars(s.phan_bo.map((b) => [BIN(b), b[k], `${b[k]} trên ${n} gói`]))}</div>`;
  const filters = `<div class="filters"><input id="mq" class="grow" type="search" data-input="q" value="${esc(f.q)}" placeholder="Tìm nhà thầu, chủ đầu tư hoặc tên gói" aria-label="Tìm trong kết quả đấu thầu"><select data-change="loai" aria-label="Lọc theo lĩnh vực"><option value="">Mọi lĩnh vực</option>${Object.entries(FIELD).map(([k, v]) => `<option value="${k}" ${f.loai === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>`;
  return {
    title: "Thị trường", on,
    html: `<div class="stack">${head("Thị trường", "Ai đang trúng thầu, trúng với giá nào, và chủ đầu tư nào thường chỉ có một nhà thầu dự.")}
    ${!s.so_goi ? `${filters}<div class="card empty"><h2>Chưa có kết quả nào</h2><p>Chọn lĩnh vực khác, hoặc thêm bảng kết quả của bạn.</p></div>` : `
    <div class="stats"><div><b>${s.so_goi}</b><span>gói đã có kết quả</span></div><div><b>${shortMoney(s.gia_tri)}</b><span>tổng giá gói thầu</span></div><div><b>${s.mot_nha_thau} trên ${s.biet_so_nha_thau}</b><span>gói chỉ có một nhà thầu dự</span></div><div><b>${pct(s.giam_giua)}</b><span>mức giảm thường gặp</span></div></div>
    ${section("Giá trúng thấp hơn giá gói bao nhiêu", `<div class="split even" style="padding-top:14px">${hist("mot", "Chỉ có một nhà thầu", s.mot_nha_thau, s.giam_mot)}${hist("nhieu", "Từ hai nhà thầu trở lên", s.so_nhieu, s.giam_nhieu)}</div>`)}
    ${filters}
    <div class="split even"><section class="card"><header><h2>Nhà thầu trúng nhiều</h2></header><div class="scroll"><table><thead><tr><th>Nhà thầu</th><th class="num">Trúng</th><th class="num">Thường giảm</th></tr></thead><tbody>${d.nha_thau.slice(0, 10).map((x) => `<tr><td>${esc(x.ten)}<div class="mut">${esc(x.noi.join(", "))}</div></td><td class="num">${x.trung} trên ${x.du} lần dự</td><td class="num">${pct(x.giam)}</td></tr>`).join("") || '<tr><td colspan="3" class="mut">Không có nhà thầu nào khớp.</td></tr>'}</tbody></table></div></section>
    <section class="card"><header><h2>Chủ đầu tư có nhiều gói</h2></header><div class="scroll"><table><thead><tr><th>Chủ đầu tư</th><th class="num">Một nhà thầu</th><th class="num">Thường giảm</th></tr></thead><tbody>${s.ben_mua.slice(0, 10).map((x) => `<tr><td>${esc(x.ten)}</td><td class="num">${x.mot} trên ${x.so_goi} gói</td><td class="num">${pct(x.giam)}</td></tr>`).join("")}</tbody></table></div></section></div>
    ${section(f.q ? `${d.so_khop} gói khớp` : "Kết quả mới nhất", `<div class="scroll"><table><thead><tr><th>Gói thầu</th><th class="num">Giá gói</th><th>Nhà thầu và giá</th><th>Ngày đăng</th><th></th></tr></thead><tbody>${d.goi.slice(0, 20).map((g) => `<tr><td>${esc(g.ten_goi)}<div class="mut">${esc(g.chu_dau_tu || "Chưa rõ chủ đầu tư")}${g.noi ? `, ${esc(g.noi)}` : ""}</div></td><td class="num">${shortMoney(g.gia_goi)}</td><td>${bidders(g)}<div class="mut">${g.so_nha_thau ? `${g.so_nha_thau} nhà thầu dự` : "Không rõ số nhà thầu"}</div></td><td class="nowrap">${date(g.ngay)}</td><td>${source(g)}</td></tr>`).join("") || '<tr><td colspan="5" class="mut">Không có gói nào khớp.</td></tr>'}</tbody></table></div>`)}
    ${note("info", `Dữ liệu có sẵn lấy từ bài công bố kết quả của Báo Đấu thầu, từ ${date(s.tu)} đến ${date(s.den)}. Báo chọn gói để đăng nên đây không phải toàn bộ thị trường. Liên danh được tính cho từng thành viên. Gói chỉ có một nhà thầu là dữ kiện, không phải dấu hiệu sai phạm.`)}`}
    ${w ? drop("bang", "Thêm bảng kết quả của bạn", 'Excel hoặc CSV, mỗi dòng một nhà thầu của một gói: tên gói, giá gói, nhà thầu, giá dự thầu, kết quả. <a href="/api/market/template.csv">Tải bảng trống</a>', { multiple: false, accept: ".xlsx,.xlsm,.csv" }) : ""}
    ${d.tep.length ? `<ul class="files">${d.tep.map((x) => `<li><span>${esc(x)}</span>${w ? `<button class="icon" data-act="bo" data-name="${esc(x)}" aria-label="Bỏ ${esc(x)}">${icon("trash")}</button>` : ""}</li>`).join("")}</ul>` : ""}</div>`,
  };
}
