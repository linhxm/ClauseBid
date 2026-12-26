// Hàm dựng giao diện dùng chung: thoát ký tự, ngày, tiền, nhãn trạng thái, thông báo, hộp thoại.
export const $ = (s, root = document) => root.querySelector(s);
export const $$ = (s, root = document) => [...root.querySelectorAll(s)];
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const P = {
  home: '<path d="M4 11 12 4l8 7v9h-5v-6H9v6H4z"/>', list: '<path d="M5 3h10l4 4v14H5zM8 11h8M8 15h8M8 7h4"/>',
  building: '<path d="M4 21V6l8-3v18M12 9l8 2v10M3 21h18M7 9h2M7 13h2M7 17h2M15 14h2M15 18h2"/>', law: '<path d="M12 4v16M7 20h10M5 7h14M5 7l-3 7h6zM19 7l-3 7h6z"/>',
  cal: '<path d="M4 6h16v15H4zM4 10h16M8 3v4M16 3v4"/>', chart: '<path d="M4 20h16M7 20v-6M12 20V6M17 20v-9"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7"/>', rules: '<path d="M10 6h10M10 12h10M10 18h10M3.5 6l1.5 1.5L7.5 5M3.5 12l1.5 1.5L7.5 11M3.5 18l1.5 1.5L7.5 17"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.7.4-1.1.9-1.1 1.8M12 17v.01"/>',
  cross: '<path d="M6 6l12 12M18 6 6 18"/>', warn: '<path d="M12 4 2.5 20h19zM12 10v4M12 17v.01"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
  dash: '<path d="M6 12h12"/>', ask: '<path d="M9 9a3 3 0 1 1 4.3 2.7c-.9.5-1.3 1-1.3 2.1M12 18v.01"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>', down: '<path d="M12 4v12M7 11l5 5 5-5M4 20h16"/>', trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>', left: '<path d="m15 5-7 7 7 7"/>', right: '<path d="m9 5 7 7-7 7"/>', lock: '<path d="M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3"/>',
};
export const icon = (n) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]}</svg>`;

// Trạng thái luôn có ký hiệu và chữ, không chỉ dựa vào màu. Mỗi mục: [chữ, sắc thái, ký hiệu].
export const T = {
  verdict: { CONFIRMED: ["Đã xác định", "bad", "cross"], REVIEW: ["Đáng hỏi", "warn", "ask"], UNCERTAIN: ["Chưa chắc", "gray", "dash"] },
  fit: { NEN_DU: ["Nên dự", "ok", "check"], HOI_TRUOC: ["Hỏi trước", "info", "ask"], CAN_BO_SUNG: ["Cần bổ sung", "warn", "warn"], KHONG_NEN: ["Không nên dự", "bad", "cross"], CHUA_DU_DU_LIEU: ["Chưa đủ dữ liệu", "gray", "dash"] },
  find: { NEN_XEM: ["Nên xem trước", "ok", "check"], DANG_XEM: ["Đáng xem", "info", "info"], IT_KHOP: ["Ít khớp", "gray", "dash"], KHAC_LINH_VUC: ["Khác lĩnh vực", "gray", "dash"] },
  item: { DAT: ["Đạt", "ok", "check"], LOI: ["Lỗi", "bad", "cross"], THIEU: ["Thiếu", "bad", "cross"], CAN_XEM: ["Cần người xem", "warn", "ask"], CHUA_RO: ["Chưa rõ", "gray", "dash"] },
  round: { DUNG: ["Có điểm bị loại", "bad", "cross"], DE_DUNG: ["Dễ bị dừng", "warn", "warn"], CON_CUU: ["Còn sửa được", "info", "info"], CAN_XEM: ["Cần người xem", "warn", "ask"], CHUA_CHAM: ["Chưa chấm", "gray", "dash"], QUA: ["Không thấy điểm trừ", "ok", "check"] },
  point: { DUNG: ["Bị loại", "bad", "cross"], DE_DUNG: ["Có thể bị loại", "warn", "warn"], CON_CUU: ["Còn sửa được", "info", "info"], CAN_XEM: ["Cần người xem", "gray", "ask"] },
  quote: { DAT: ["Đạt mức lãi", "ok", "check"], DUOI_SAN: ["Dưới giá sàn", "warn", "warn"], LO: ["Lỗ", "bad", "cross"] },
  law: { IN_FORCE: ["Còn hiệu lực", "ok", "check"], AMENDED: ["Đã sửa đổi", "warn", "warn"], REPLACED: ["Hết hiệu lực", "bad", "cross"], ENACTED_NOT_EFFECTIVE: ["Chưa có hiệu lực", "info", "info"], UNKNOWN: ["Chưa rõ", "gray", "dash"] },
};
export const chip = (text, tone = "gray", ic = "dash") => `<span class="tag ${tone}">${icon(ic)}${esc(text)}</span>`;
export const tag = (map, k) => chip(...(T[map][k] || [k, "gray", "dash"]));
export const note = (tone, html) => `<div class="note ${tone}">${icon({ bad: "cross", warn: "warn", ok: "check", info: "info" }[tone])}<div>${html}</div></div>`;
export const FIELD = { hang_hoa: "Hàng hóa", xay_lap: "Xây lắp", phi_tu_van: "Phi tư vấn", tu_van: "Tư vấn" };

/** Số hiệu kèm loại văn bản: "214/2025/NĐ-CP" thành "Nghị định 214/2025/NĐ-CP". */
export const lawName = (id) => (!id ? "" : `${/\/QH/.test(id) ? "Luật" : /\/NĐ/.test(id) ? "Nghị định" : /\/TT/.test(id) ? "Thông tư" : ""} ${id}`.trim());

/** Người đang đăng nhập. Nút chỉ được ẩn cho gọn; máy chủ mới là nơi kiểm quyền. */
export const me = {};
export const can = (perm) => !!me.quyen?.includes(perm);

let today = "";
export const setToday = (d) => { today = d; };
export const date = (s) => (s ? s.slice(0, 10).split("-").reverse().join("/") : "Chưa rõ");
export const daysTo = (s) => (s ? Math.round((new Date(s) - new Date(today)) / 864e5) : null);
export const due = (s) => { const n = daysTo(s); return n === null ? "" : n < 0 ? "Đã qua hạn" : n === 0 ? "Hôm nay" : `Còn ${n} ngày`; };
export const dueCell = (s) => (s ? `${date(s)}<div class="${daysTo(s) >= 0 && daysTo(s) <= 5 ? "" : "mut"}">${due(s)}</div>` : '<span class="mut">Chưa rõ</span>');
export const group = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");
export const money = (n) => (n || n === 0 ? group(n) + " đồng" : "Chưa rõ");
export const digits = (s) => (/\d/.test(s) ? Number(String(s).replace(/\D/g, "")) : null);
export const shortMoney = (n) => (!n ? "Chưa rõ" : n >= 1e9 ? `${(n / 1e9).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tỷ` : `${(n / 1e6).toLocaleString("vi-VN", { maximumFractionDigits: 0 })} triệu`);
export const clip = (s, n = 160) => { const t = String(s ?? "").replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n) + "…" : t; };

let timer;
export function toast(text, bad = false) {
  const el = $("#toast"); el.setAttribute("role", bad ? "alert" : "status"); el.textContent = text; el.className = bad ? "bad" : ""; el.hidden = false;
  clearTimeout(timer); timer = setTimeout(() => { el.hidden = true; }, bad ? 8000 : 4500);
}
export function confirmBox(title, text, okText) {
  const d = $("#dialog");
  d.innerHTML = `<form method="dialog"><h2>${esc(title)}</h2><p>${esc(text)}</p><div class="row"><button class="btn" value="">Hủy</button><button class="btn pri" value="ok">${esc(okText)}</button></div></form>`;
  d.returnValue = ""; d.showModal();
  return new Promise((done) => d.addEventListener("close", () => done(d.returnValue === "ok"), { once: true }));
}
/** Khóa nút trong lúc chạy, luôn mở lại, và báo lỗi bằng chữ. */
export async function busy(btn, fn) {
  const old = btn?.innerHTML;
  if (btn) { btn.disabled = true; btn.setAttribute("aria-busy", "true"); if (btn.classList.contains("btn")) btn.textContent = "Đang xử lý…"; }
  try { return await fn(); } catch (e) { toast(e.message, true); } finally { if (btn?.isConnected) { btn.disabled = false; btn.removeAttribute("aria-busy"); btn.innerHTML = old; } }
}
/** Vùng thả tệp. Nút mở hộp chọn tệp, kéo thả cũng được. */
export const DOCS = ".pdf,.docx,.xlsx,.xlsm,.csv,.txt,.md,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff";
export const drop = (id, title, hint, { accept = DOCS, multiple = true, extra = "" } = {}) => `<div class="drop" data-drop="${id}"><div><h3>${title}</h3><p class="mut">${hint}</p></div>
  <div class="row"><button type="button" class="btn pri" data-act="pick" data-for="${id}">${icon("upload")}Chọn tệp</button>${extra}<input type="file" id="${id}" data-change="${id}" hidden ${multiple ? "multiple" : ""} accept="${accept}" aria-label="${title}"></div></div>`;

// ---------- khung trang, dùng chung để mọi màn hình cùng một nhịp ----------
export const head = (title, sub = "", actions = "", crumb = "") => `<div>${crumb ? `<p class="crumb">${crumb}</p>` : ""}<div class="head"><div><h1>${esc(title)}</h1>${sub ? `<p class="measure">${sub}</p>` : ""}</div>${actions ? `<div class="row">${actions}</div>` : ""}</div></div>`;
export const section = (title, body, action = "") => `<section class="card"><header><h2>${title}</h2>${action}</header>${body}</section>`;
/** Mỗi dòng một việc, một trạng thái. */
export const task = (href, text, sub, status) => `<li><a href="${href}"><span><b>${text}</b>${sub ? `<br><span class="mut">${sub}</span>` : ""}</span><span class="right">${status}</span></a></li>`;
export const tasks = (rows) => `<ul class="tasks">${rows.join("")}</ul>`;
/** Danh sách thông tin: tên bên trái, giá trị bên phải. Dòng không có giá trị thì bỏ. */
export const facts = (rows) => `<dl class="sum">${rows.filter((r) => r && r[1]).map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl>`;
export const list = (a) => `<ul class="ex">${a.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
/** Biểu đồ thanh ngang một màu. Mỗi dòng: [nhãn, giá trị, chú thích khi rê chuột]. Số luôn ghi cạnh thanh. */
export const bars = (rows, max = Math.max(1, ...rows.map((r) => r[1])), text = String) => `<ul class="bars">${rows.map(([k, v, t]) => `<li title="${esc(t || "")}"><span>${esc(k)}</span><span class="track"><i style="width:${(100 * v) / max}%"></i></span><span class="num">${text(v)}</span></li>`).join("")}</ul>`;
/** Dòng trạng thái tự cập nhật, dùng ở Tìm gói và Văn bản pháp luật. `r`: lượt gần nhất của nguồn, `what`: câu kết quả. */
export const feedBar = (d, r, source, what, edit) => `<section class="card"><div class="pad row" style="justify-content:space-between"><div>${!r ? `<b>Chưa cập nhật lần nào</b>` : `<b>Cập nhật lúc ${r.luc.slice(11, 16)} ngày ${date(r.luc)}</b>`}<div class="mut">${r?.loi ? `Lượt gần nhất không đọc được ${source}: ${esc(r.loi)}. Đang dùng dữ liệu của lượt trước.` : r ? what : `Đọc từ ${source}, không gửi dữ liệu của công ty đi.`}</div></div>
  ${edit ? `<div class="row">${`<label class="c"><input type="checkbox" data-change="auto" ${d.tu_dong ? "checked" : ""}><span>Tự cập nhật mỗi ngày</span></label>`}<button class="btn" data-act="pull" ${d.dang_chay ? "disabled" : ""}>${d.dang_chay ? "Đang cập nhật…" : "Cập nhật ngay"}</button></div>` : ""}</div></section>`;
/** Thanh Trước và Sau cho các màn hình xem từng mục. */
export const stepper = (i, n, what) => `<div class="step"><button class="btn" data-act="step" data-d="-1" ${i <= 0 ? "disabled" : ""}>${icon("left")}Trước</button><span><b>${what} ${i + 1}</b> trên ${n}</span><button class="btn" data-act="step" data-d="1" ${i >= n - 1 ? "disabled" : ""}>Sau${icon("right")}</button></div>`;
export const field = (name, label, value = "", { hint = "", type = "text", attrs = "" } = {}) => `<label class="f">${label}${type === "area" ? `<textarea name="${name}" ${attrs}>${esc(value)}</textarea>` : `<input name="${name}" type="${type}" value="${esc(value)}" ${attrs}>`}${hint ? `<small>${hint}</small>` : ""}</label>`;
export const check = (name, label, on, value = "1") => `<label class="c"><input type="checkbox" name="${name}" value="${value}" ${on ? "checked" : ""}><span>${label}</span></label>`;
