// Tìm gói: danh sách gói đang mời thầu, gói hợp với công ty nhất đứng trước, mỗi gói nói rõ vì sao.
import { api } from "../api.js";
import { $, DOCS, FIELD, T, can, confirmBox, date, drop, dueCell, esc, feedBar, field, head, icon, note, section, shortMoney, tag, toast } from "../ui.js";

const f = { q: "", loai: "", muc: "", all: false };
const FIRST = 15;
const plain = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();
const opts = (map, cur, all) => `<option value="">${all}</option>` + Object.entries(map).map(([k, v]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${Array.isArray(v) ? v[0] : v}</option>`).join("");
/** Tên gói thật hay chỉ ghi "Xây lắp": khi đó lấy tên dự án làm tên chính. */
export const title = (x) => (x.du_an && x.ten.length < 60 ? [x.du_an, x.ten] : [x.ten, x.du_an === x.ten ? "" : x.du_an]);
const rival = (c) => (!c ? '<span class="mut">Chưa có dữ liệu</span>' : `${c.mot} trên ${c.so_goi} gói<div class="mut">chỉ một nhà thầu dự</div>`);

function body(rows, w) {
  const hit = rows.filter((x) => (!f.q || plain(`${x.ten} ${x.du_an} ${x.chu_dau_tu} ${x.noi}`).includes(plain(f.q))) && (!f.loai || x.linh_vuc === f.loai) && (!f.muc || x.muc === f.muc));
  if (!hit.length) return '<tr><td colspan="6" class="mut">Không có gói nào khớp bộ lọc. <button class="link" data-act="clear">Bỏ bộ lọc</button></td></tr>';
  const show = f.all ? hit : hit.slice(0, FIRST);
  return show.map((x) => { const [a, b] = title(x); return `<tr><td><b>${esc(a)}</b>${b ? `<div>${esc(b)}</div>` : ""}<div class="mut">${esc(x.chu_dau_tu || "Chưa rõ chủ đầu tư")}${x.noi && !x.chu_dau_tu.includes(x.noi) ? `, ${esc(x.noi)}` : ""}</div></td>
    <td>${tag("find", x.muc)}${x.ly_do.map((r) => `<div class="${r.ok ? "" : "mut"}">${esc(r.chu)}</div>`).join("")}${x.chua_ro.length ? `<div class="mut">Chưa rõ ${esc(x.chua_ro.join(", "))}</div>` : ""}</td>
    <td class="num">${shortMoney(x.gia)}</td><td class="nowrap">${dueCell(x.dong)}</td><td>${rival(x.canh_tranh)}</td>
    <td class="act">${w ? `<button class="btn sm" data-act="follow" data-id="${esc(x.id)}">Tải hồ sơ</button>` : ""}${x.nguon ? `<div><a href="${esc(x.nguon)}" target="_blank" rel="noopener noreferrer">Nguồn</a></div>` : ""}</td></tr>`; }).join("")
    + (hit.length > show.length ? `<tr><td colspan="6"><button class="link" data-act="all">Xem thêm ${hit.length - show.length} gói</button></td></tr>` : "");
}

export default async function ({ go, refresh }) {
  const [d, auto] = await Promise.all([api.find(), api.feed()]), w = can("package.write"), top = d.goi.filter((x) => x.muc === "NEN_XEM").length, soon = d.goi.filter((x) => x.gap && x.muc !== "KHAC_LINH_VUC").length;
  let pick = "";
  const draw = () => { $("#rows").innerHTML = body(d.goi, w); };
  const added = async (r) => { toast(`Đã thêm ${r.so_goi} gói${r.so_bo_qua ? `, bỏ ${r.so_bo_qua} dòng: ${r.bo_qua[0]}` : ""}`); await refresh(); };
  const on = {
    q(el) { f.q = el.value; draw(); }, loai(el) { f.loai = el.value; draw(); }, muc(el) { f.muc = el.value; draw(); }, all() { f.all = true; draw(); },
    clear() { Object.assign(f, { q: "", loai: "", muc: "" }); return refresh(); },
    follow(el) { pick = el.dataset.id; $("#hsmtgoi").click(); },
    async hsmtgoi(_, files) { toast("Đang đọc hồ sơ mời thầu…"); const r = await api.upload(files, pick); go(`packages/${r.id}`); },
    async pull() { toast("Đang đọc tin mời thầu mới, khoảng nửa phút…"); const r = await api.runFeed(); toast(r.goi.loi ? `Chưa đọc được: ${r.goi.loi}` : r.goi.moi ? `Có thêm ${r.goi.moi} gói` : "Chưa có gói mới", !!r.goi.loi); await refresh(); },
    async auto(el) { await api.autoFeed(el.checked); toast(el.checked ? "Đã bật tự cập nhật mỗi ngày" : "Đã tắt tự cập nhật"); },
    async ds(_, files) { await added(await api.addNotices(files[0])); },
    async dan(form) { await added(await api.pasteNotices($("[name=chu]", form).value)); },
    async bo(el) { if (!(await confirmBox("Bỏ danh sách này?", `Các gói trong “${el.dataset.name}” sẽ không còn hiện ở đây.`, "Bỏ danh sách"))) return; await api.dropNotices(el.dataset.name); await refresh(); },
    async thu() { const r = await api.findAccuracy(), c = r.cach; $("#thu").innerHTML = !r.so_lan ? note("info", "Chưa đủ kết quả đấu thầu để kiểm.") : `<table><thead><tr><th>Cách xếp</th><th class="num">Gói đúng nằm trong ${r.k} gói đầu</th></tr></thead><tbody>${[["Chọn ngẫu nhiên", r.chon_bua], ["Chỉ so từ", c.so_tu?.trong_k], ["Chỉ so nghĩa bằng AI", c.so_nghia?.trong_k], ["Địa phương và quy mô", c.dia_phuong_quy_mo?.trong_k], ["Ghép tất cả, đang dùng", c.ket_hop?.trong_k]].filter((x) => x[1] !== undefined).map(([k, v]) => `<tr><td>${k}</td><td class="num">${v} trên ${r.so_lan}</td></tr>`).join("")}</tbody></table><p class="mut" style="margin-top:10px">Mỗi lần chỉ dùng các gói nhà thầu đã dự trước đó, rồi xếp ${r.danh_sach} gói gần thời điểm ấy.</p>`; },
  };
  return {
    title: "Tìm gói", on,
    html: `<div class="stack">${head("Tìm gói", "Các gói đang mời thầu, gói hợp với công ty bạn đứng trước. Dựa trên việc đã làm, địa phương đã làm và quy mô trong hồ sơ năng lực.")}
    ${d.thieu_ho_so ? note("warn", 'Hồ sơ năng lực chưa có hợp đồng nào nên chưa xếp được gói hợp. <a href="#/profile">Điền hợp đồng đã làm</a>') : ""}
    <div class="stats"><div><b>${d.goi.length}</b><span>gói trong danh sách</span></div><div><b>${top}</b><span>gói nên xem trước</span></div><div class="${soon ? "alert" : ""}"><b>${soon}</b><span>gói cùng lĩnh vực sắp đóng thầu</span></div></div>
    ${feedBar(auto, auto.goi, "Báo Đấu thầu", `${auto.goi?.co} gói lấy tự động còn hạn, lượt này thêm ${auto.goi?.moi}.`, w)}
    <section class="card"><div class="filters"><input class="grow" type="search" data-input="q" value="${esc(f.q)}" placeholder="Tìm theo tên gói, chủ đầu tư hoặc tỉnh" aria-label="Tìm trong gói đang mời thầu"><select data-change="muc" aria-label="Lọc theo mức hợp">${opts(T.find, f.muc, "Mọi mức hợp")}</select><select data-change="loai" aria-label="Lọc theo lĩnh vực">${opts(FIELD, f.loai, "Mọi lĩnh vực")}</select></div>
    <div class="scroll"><table class="find"><thead><tr><th>Gói thầu</th><th>Vì sao</th><th class="num">Giá gói</th><th>Đóng thầu</th><th>Mức cạnh tranh</th><th><span class="skip">Việc tiếp theo</span></th></tr></thead><tbody id="rows">${body(d.goi, w)}</tbody></table></div></section>
    <input type="file" id="hsmtgoi" data-change="hsmtgoi" hidden multiple accept="${DOCS}" aria-label="Hồ sơ mời thầu của gói đã chọn">
    ${note("info", `Gói thầu lấy từ mục đọc hồ sơ mời thầu và tin mời thầu của Báo Đấu thầu, chỉ là một phần thị trường. Bài báo không ghi giá hoặc ngày đóng thầu thì để là chưa rõ. Kiểm lại ngày đóng thầu trên Hệ thống mạng đấu thầu quốc gia trước khi quyết định. ${d.nguon_ai ? `So nghĩa bằng ${esc(d.nguon_ai)}${d.nguon_ai.startsWith("VNPT") ? "" : ", chạy ngay trên máy này"}.` : "Chưa có mô hình so nghĩa nên đang so theo từ."}`)}
    ${w ? `${drop("ds", "Thêm danh sách gói đang mời thầu", 'Excel hoặc CSV, mỗi dòng một gói. Chỉ bắt buộc có tên gói. <a href="/api/find/template.csv">Tải bảng trống</a>', { multiple: false, accept: ".xlsx,.xlsm,.csv" })}
    ${section("Hoặc dán thông báo mời thầu", `<form class="pad form" data-submit="dan">${field("chu", "Nội dung chép từ trang thông báo", "", { type: "area", attrs: 'required rows="5" placeholder="Tên gói thầu: …&#10;Chủ đầu tư: …&#10;Thời điểm đóng thầu: …"', hint: "Dán được nhiều gói một lần, mỗi gói bắt đầu bằng dòng Tên gói thầu." })}<div class="row"><button class="btn" type="submit">Thêm vào danh sách</button></div></form>`)}` : ""}
    ${d.tep.length ? `<ul class="files">${d.tep.map((x) => `<li><span>${esc(x)}</span>${w ? `<button class="icon" data-act="bo" data-name="${esc(x)}" aria-label="Bỏ ${esc(x)}">${icon("trash")}</button>` : ""}</li>`).join("")}</ul>` : ""}
    ${section("Cách xếp này đúng tới đâu", '<div class="pad" id="thu"><p class="mut">Thử lại trên các gói đã có kết quả: nhà thầu quay lại dự thầu thì gói họ chọn có nằm đầu danh sách không.</p><button class="btn" data-act="thu">Chạy thử</button></div>')}</div>`,
  };
}
