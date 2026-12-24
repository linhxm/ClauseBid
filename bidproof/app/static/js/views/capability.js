// Bảng đáp ứng: giấy tờ phải nộp, năng lực đã so với công ty, và yêu cầu riêng của gói. Đánh dấu được từng dòng.
import { api } from "../api.js";
import { $, can, chip, esc, note, tag, toast } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const tone = { NEN_DU: "ok", HOI_TRUOC: "info", CAN_BO_SUNG: "warn", KHONG_NEN: "bad", CHUA_DU_DU_LIEU: "warn" }, mem = {};
export default async function ({ r, id, refresh }) {
  const n = r.nang_luc, { nhom, dong, da_danh_dau: done } = await api.matrix(id), m = (mem[id] ??= { g: "", sel: null });
  const order = { THIEU: 0, CHUA_RO: 1, DAT: 2 }, ok = (x) => done[x.id]?.xong || (x.trang_thai === "DAT" && x.nhom !== "yeu_cau");
  const rows = Object.keys(nhom).filter((g) => !m.g || g === m.g).flatMap((g) => { const a = dong.filter((x) => x.nhom === g); return g === "nang_luc" ? a.sort((p, q) => order[p.trang_thai] - order[q.trang_thai]) : a; }), left = dong.filter((x) => !ok(x)).length, w = can("package.write");
  if (!dong.length) return { html: `<div class="card empty"><h2>Chưa đọc được yêu cầu nào</h2><p>${esc(n?.ly_do || "Chưa có hồ sơ năng lực của công ty.")}</p><a class="btn" href="#/profile">Mở hồ sơ năng lực</a></div>` };
  if (!rows.some((x) => x.id === m.sel)) m.sel = rows[0].id;
  const state = (x) => done[x.id]?.xong ? chip("Đã xong", "ok", "check") : x.nhom === "nang_luc" ? tag("item", x.trang_thai) : x.trang_thai === "DAT" ? chip("Đã kiểm", "ok", "check") : x.dieu_kien ? chip("Nếu áp dụng") : chip("Chưa làm");
  const block = (g) => { const a = rows.filter((x) => x.nhom === g); return !a.length ? "" : `<section class="card"><header><h2>${esc(nhom[g])}</h2><span class="mut">Xong ${a.filter(ok).length} trên ${a.length}</span></header><ul class="need">${a.map((x) => `<li class="${x.id === m.sel ? "sel" : ""}"><input type="checkbox" data-change="mark" data-id="${x.id}" ${done[x.id]?.xong ? "checked" : ""} ${w ? "" : "disabled"} aria-label="Đánh dấu xong: ${esc(x.yeu_cau.slice(0, 80))}"><button data-act="see" data-id="${x.id}"><span>${esc(x.yeu_cau)}</span>${x.ghi ? `<span class="mut">${esc(x.ghi)}</span>` : ""}${x.bi_loai ? chip("Không đáp ứng thì bị loại", "bad", "warn") : ""}</button><span class="right">${state(x)}<br><span class="mut">trang ${x.evidence.page}</span></span></li>`).join("")}</ul></section>`; };
  const pick = (k, t) => { const c = dong.filter((x) => !k || x.nhom === k).length; return c ? `<button class="btn sm" data-act="group" data-k="${k}" aria-pressed="${m.g === k}">${t} (${c})</button>` : ""; };
  return {
    on: {
      see(el) { m.sel = el.dataset.id; document.querySelectorAll(".need .sel").forEach((x) => x.classList.remove("sel")); el.closest("li").classList.add("sel"); openViewer(id, [dong.find((x) => x.id === m.sel).evidence]); },
      async group(el) { m.g = el.dataset.k; await refresh(); },
      async mark(el) { await api.mark(id, el.dataset.id, el.checked); toast(el.checked ? "Đã đánh dấu xong" : "Đã bỏ đánh dấu"); await refresh(); },
    },
    mount: () => openViewer(id, [dong.find((x) => x.id === m.sel).evidence]),
    html: `${n?.dong.length ? note(tone[n.quyet_dinh], `<b>${esc(n.ly_do)}</b> Đạt ${n.dat} trên ${n.tong} yêu cầu năng lực đọc được.`) : ""}
      <div class="head"><div class="row" role="group" aria-label="Lọc bảng đáp ứng">${pick("", "Tất cả")}${Object.entries(nhom).map(([k, t]) => pick(k, t)).join("")}</div><div class="row"><span class="mut">Còn ${left} dòng chưa xong</span>${can("profile.write") ? '<a class="btn" href="#/profile">Sửa hồ sơ năng lực</a>' : ""}<a class="btn pri" href="${api.matrixFile(id)}">Tải Excel để chia việc</a></div></div>
      <div class="review"><div class="stack">${Object.keys(nhom).map(block).join("")}<p class="sm mut">Bảng chỉ gồm yêu cầu công cụ đọc được. Người phụ trách vẫn cần đọc Chương III của hồ sơ mời thầu.</p></div>${viewerBox}</div>`,
  };
}
