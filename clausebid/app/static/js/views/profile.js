import { api } from "../api.js";
import { $, $$, FIELD, can, digits, esc, group, icon, toast } from "../ui.js";

// Mỗi bảng: khóa dữ liệu, tiêu đề, gợi ý, các cột [khóa, nhãn, kiểu, giá trị khi thêm dòng].
const TABLES = [
  ["hop_dong", "Hợp đồng đã thực hiện", "Dùng để so với yêu cầu hợp đồng tương tự. Chỉ hợp đồng đã hoàn thành và cùng lĩnh vực mới được tính.", [["ten", "Tên hợp đồng", "text", ""], ["loai", "Lĩnh vực", "field", "xay_lap"], ["dia_phuong", "Tỉnh, thành phố", "opt", ""], ["gia_tri", "Giá trị (đồng)", "money", null], ["hoan_thanh", "Đã hoàn thành", "bool", true]]],
  ["nhan_su", "Nhân sự chủ chốt", "Ghi theo chức danh mà hồ sơ mời thầu thường yêu cầu.", [["ten", "Chức danh", "text", ""], ["so_luong", "Số người", "int", 1]]],
  ["thiet_bi", "Thiết bị", "Thiết bị công ty sở hữu hoặc huy động được ngay.", [["ten", "Loại thiết bị", "text", ""], ["so_luong", "Số lượng", "int", 1]]],
  ["chung_chi", "Chứng chỉ", "Chứng chỉ hết hạn trước ngày đóng thầu sẽ không được tính.", [["ten", "Tên chứng chỉ", "text", ""], ["het_han", "Hết hạn", "date", ""]]],
];
const cell = ([k, label, type], v) => {
  const a = `data-k="${k}" data-t="${type}" aria-label="${label}"`;
  if (type === "bool") return `<input type="checkbox" ${a} ${v ? "checked" : ""}>`;
  if (type === "field") return `<select ${a}>${Object.entries(FIELD).map(([x, t]) => `<option value="${x}" ${x === v ? "selected" : ""}>${t}</option>`).join("")}</select>`;
  if (type === "money") return `<input ${a} required inputmode="numeric" data-input="money" value="${v ? group(v) : ""}">`;
  if (type === "opt") return `<input ${a} type="text" value="${esc(v ?? "")}">`;
  return `<input ${a} required type="${type === "int" ? "number" : type}" ${type === "int" ? 'min="0" step="1"' : ""} value="${esc(v ?? "")}">`;
};
const line = (cols, row) => `<tr>${cols.map((c) => `<td>${cell(c, row[c[0]])}</td>`).join("")}<td><button type="button" class="icon" data-act="del" aria-label="Xóa dòng" title="Xóa dòng">${icon("trash")}</button></td></tr>`;
const read = (el) => ({ bool: () => el.checked, money: () => digits(el.value), int: () => Number(el.value) }[el.dataset.t] || (() => el.value.trim()))();

export default async function ({ refresh }) {
  const p = await api.profile();
  return {
    title: "Hồ sơ năng lực",
    mount(root) { if (!can("profile.write")) $$("input,select,button", root).forEach((x) => { x.disabled = true; }); },
    on: {
      money(el) { const v = digits(el.value); el.value = v === null ? "" : group(v); },
      add(el) { const cols = TABLES.find((t) => t[0] === el.dataset.k)[3], b = $(`[data-table="${el.dataset.k}"]`); b.insertAdjacentHTML("beforeend", line(cols, Object.fromEntries(cols.map((c) => [c[0], c[3]])))); setTimeout(() => $("tr:last-child input", b).focus()); },
      del(el) { el.closest("tr").remove(); },
      async save(form) {
        const out = { ...p, ten: $("[name=ten]", form).value.trim(), doanh_thu_binh_quan: digits($("[name=dt]", form).value) };
        for (const [k] of TABLES) out[k] = $$(`[data-table="${k}"] tr`, form).map((tr) => Object.fromEntries($$("[data-k]", tr).map((el) => [el.dataset.k, read(el)])));
        await api.saveProfile(out);
        const live = (await api.reports()).filter((x) => !x.da_dong); for (const x of live) await api.rerun(x.id);
        toast(live.length ? `Đã lưu và tính lại ${live.length} gói đang mở` : "Đã lưu hồ sơ năng lực"); await refresh();
      },
    },
    html: `<form class="stack" data-submit="save"><div class="head"><div><h1>Hồ sơ năng lực</h1><p class="measure">Công cụ so từng yêu cầu của hồ sơ mời thầu với dữ liệu ở đây. Dữ liệu được lưu trên máy này.</p></div></div>
      <section class="card pad form"><label class="f">Tên công ty<input name="ten" required value="${esc(p.ten)}"></label><label class="f">Doanh thu bình quân 3 năm gần nhất<input name="dt" inputmode="numeric" data-input="money" value="${p.doanh_thu_binh_quan ? group(p.doanh_thu_binh_quan) : ""}"><small>Đơn vị: đồng mỗi năm. Để trống nếu chưa có, công cụ sẽ ghi là chưa rõ.</small></label></section>
      ${TABLES.map(([k, title, hint, cols]) => `<section class="card"><header><div><h2>${title}</h2><p class="sm mut">${hint}</p></div><button type="button" class="btn sm" data-act="add" data-k="${k}">${icon("plus")}Thêm dòng</button></header><div class="scroll"><table class="edit"><thead><tr>${cols.map((c) => `<th>${c[1]}</th>`).join("")}<th></th></tr></thead><tbody data-table="${k}">${(p[k] || []).map((x) => line(cols, x)).join("")}</tbody></table></div></section>`).join("")}
      <div class="savebar"><span class="mut">Lưu xong, công cụ tính lại mọi gói đang mở.</span><button class="btn pri" type="submit">Lưu hồ sơ năng lực</button></div></form>`,
  };
}
