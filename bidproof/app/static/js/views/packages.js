import { api } from "../api.js";
import { $, FIELD, T, can, chip, confirmBox, dueCell, esc, icon, shortMoney, tag, toast } from "../ui.js";
import { hsmtDrop, uploadHandlers } from "./overview.js";

const f = { q: "", fit: "", loai: "", open: "", sort: "" };       // giữ bộ lọc khi quay lại màn hình này
const SORT = { ten: (x) => x.goi.ten_goi || x.tep, gia: (x) => x.goi.gia || 0, dat: (x) => -(x.nang_luc?.diem ?? -1), han: (x) => x.han.han_lam_ro || "9", dong: (x) => x.goi.dong_thau || "9" };
const plain = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();

function findings(x) {
  const got = Object.entries(x.dem).filter(([, n]) => n);
  if (!got.length) return x.chua_doc || x.canh_bao.length ? chip("Chưa kiểm đủ") : '<span class="mut">Không có</span>';
  return `<div class="row">${got.map(([k, n]) => chip(`${n} ${T.verdict[k][0].toLowerCase()}`, T.verdict[k][1], T.verdict[k][2])).join("")}</div>`;
}
function body(rows) {
  let a = rows.filter((x) => (!f.q || plain(`${x.goi.ten_goi} ${x.goi.chu_dau_tu} ${x.tep}`).includes(plain(f.q))) && (!f.fit || x.nang_luc?.quyet_dinh === f.fit) && (!f.loai || x.goi.loai === f.loai) && (!f.open || !x.da_dong));
  if (f.sort) { const k = SORT[f.sort]; a = [...a].sort((p, q) => (k(p) > k(q)) - (k(p) < k(q))); }
  if (!a.length) return '<tr><td colspan="9" class="mut">Không có gói nào khớp bộ lọc. <button class="link" data-act="clear">Bỏ bộ lọc</button></td></tr>';
  return a.map((x) => { const n = x.nang_luc; return `<tr class="go" data-href="#/packages/${x.id}"><td><a class="title" href="#/packages/${x.id}">${esc(x.goi.ten_goi || x.tep)}</a><div class="mut">${esc(x.goi.chu_dau_tu || "Chưa rõ chủ đầu tư")}</div>${x.can_chay_lai ? chip("Cần soát lại", "bad", "warn") : ""}</td>
    <td class="nowrap">${esc(FIELD[x.goi.loai] || "Chưa rõ")}</td><td class="num">${shortMoney(x.goi.gia)}</td><td>${x.da_dong ? chip("Đã đóng thầu") : n ? tag("fit", n.quyet_dinh) : chip("Chưa đánh giá")}</td>
    <td class="nowrap">${n ? `Đạt ${n.dat}/${n.tong}` : '<span class="mut">Chưa rõ</span>'}</td><td>${findings(x)}</td><td class="nowrap">${dueCell(x.han.han_lam_ro)}</td><td class="nowrap">${dueCell(x.goi.dong_thau)}</td><td class="act">${can("package.delete") ? `<button class="icon" data-act="remove" data-id="${x.id}" data-name="${esc(x.goi.ten_goi || x.tep)}" aria-label="Xóa gói ${esc(x.goi.ten_goi || x.tep)}" title="Xóa gói">${icon("trash")}</button>` : ""}</td></tr>`; }).join("");
}
const opts = (map, cur, all) => `<option value="">${all}</option>` + Object.entries(map).map(([k, v]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${Array.isArray(v) ? v[0] : v}</option>`).join("");
const sort = (k, t) => `<th${k === "gia" ? ' class="num"' : ""} aria-sort="${f.sort === k ? "ascending" : "none"}"><button data-act="sort" data-k="${k}">${t}${f.sort === k ? " ↓" : ""}</button></th>`;

export default async function ({ go, refresh }) {
  const rows = await api.reports(), on = uploadHandlers(go);
  const draw = () => { $("#rows").innerHTML = body(rows); };
  Object.assign(on, {
    q(el) { f.q = el.value; draw(); }, fit(el) { f.fit = el.value; draw(); }, loai(el) { f.loai = el.value; draw(); }, open(el) { f.open = el.checked ? "1" : ""; draw(); },
    clear() { Object.assign(f, { q: "", fit: "", loai: "", open: "" }); return refresh(); },
    sort(el) { f.sort = f.sort === el.dataset.k ? "" : el.dataset.k; return refresh(); },
    async remove(el) {
      if (!(await confirmBox("Xóa gói thầu này?", `“${el.dataset.name}” cùng kết quả soát, lựa chọn duyệt và tệp đã tải lên sẽ bị xóa khỏi máy này. Không khôi phục được.`, "Xóa gói"))) return;
      await api.remove(el.dataset.id); toast("Đã xóa gói thầu"); await refresh();
    },
  });
  if (!rows.length) return { title: "Gói thầu", on, html: `<div class="stack"><h1>Gói thầu</h1><div class="card empty"><h2>Chưa có gói thầu nào</h2><p>Thêm hồ sơ mời thầu bạn đang quan tâm, hoặc nạp bộ mẫu để xem công cụ làm việc.</p></div>${hsmtDrop(true)}</div>` };
  return {
    title: "Gói thầu", on,
    html: `<div class="stack"><div class="head"><div><h1>Gói thầu</h1><p>Xếp theo mức đáp ứng năng lực của công ty bạn. Bấm tên cột để xếp lại.</p></div></div>
    <section class="card"><div class="filters"><input class="grow" type="search" data-input="q" value="${esc(f.q)}" placeholder="Tìm theo tên gói hoặc chủ đầu tư" aria-label="Tìm gói thầu"><select data-change="fit" aria-label="Lọc theo khuyến nghị">${opts(T.fit, f.fit, "Mọi khuyến nghị")}</select><select data-change="loai" aria-label="Lọc theo lĩnh vực">${opts(FIELD, f.loai, "Mọi lĩnh vực")}</select><label class="row"><input type="checkbox" data-change="open" ${f.open ? "checked" : ""}>Chỉ gói đang mở</label></div>
    <div class="scroll"><table><thead><tr>${sort("ten", "Gói thầu")}<th>Lĩnh vực</th>${sort("gia", "Giá gói")}<th>Khuyến nghị</th>${sort("dat", "Năng lực")}<th>Phát hiện</th>${sort("han", "Hạn đề nghị làm rõ")}${sort("dong", "Đóng thầu")}<th><span class="skip">Xóa</span></th></tr></thead><tbody id="rows">${body(rows)}</tbody></table></div></section>${hsmtDrop(true)}</div>`,
  };
}
