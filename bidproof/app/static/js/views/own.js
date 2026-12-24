// Đọc nhanh: chỉ phần chủ đầu tư viết riêng cho gói này, chữ của mẫu ban hành đã được gạt ra.
import { api } from "../api.js";
import { $, esc, group, note } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const PART = { bdl: "Bảng dữ liệu", tcdg: "Tiêu chuẩn đánh giá", ky_thuat: "Yêu cầu kỹ thuật", hop_dong: "Điều kiện hợp đồng", cdnt: "Chỉ dẫn nhà thầu", "": "Phần khác" };
const mem = {};         // phần đang xem của từng gói

/** Chữ khác mẫu để đậm, chữ của mẫu để nhạt, để mắt dừng đúng chỗ. */
function diff(d) {
  if (d.loai === "rieng") return esc(d.text);
  let out = "", at = 0;
  for (const [a, b] of d.to) { out += `<span class="mut">${esc(d.text.slice(at, a))}</span><b>${esc(d.text.slice(a, b))}</b>`; at = b; }
  return out + `<span class="mut">${esc(d.text.slice(at))}</span>`;
}

export default async function ({ r, id, refresh }) {
  const o = await api.own(id), m = (mem[id] ??= { part: null, only: "", sel: -1 });
  const has = Object.keys(PART).filter((k) => o.doan.some((d) => d.vai === k));
  if (!has.length) return { html: `<div class="card empty"><h2>Không tách được phần riêng</h2><p>Hồ sơ này không có đoạn nào khác với mẫu ban hành, hoặc các trang là ảnh chưa đọc được chữ.</p></div>` };
  if (!has.includes(m.part)) m.part = has[0];
  const pass = { "": () => true, phai: (d) => d.phai, loai: (d) => d.loai_bo }, all = o.doan.filter((d) => d.vai === m.part), list = all.filter(pass[m.only]);
  const pages = [...new Set(list.map((d) => `${d.evidence.path}|${d.trang}`))].map((k) => list.filter((d) => `${d.evidence.path}|${d.trang}` === k));
  if (!list[m.sel]) m.sel = 0;
  const pct = Math.round((100 * o.chu_mau) / o.tong_chu), only = (k, t) => { const n = all.filter(pass[k]).length; return n || !k ? `<button class="btn sm" data-act="only" data-k="${k}" aria-pressed="${m.only === k}">${t} (${n})</button>` : ""; };
  return {
    on: {
      async part(el) { m.part = el.dataset.k; m.only = ""; m.sel = 0; await refresh(); },
      async only(el) { m.only = el.dataset.k; m.sel = 0; await refresh(); },
      see(el) { m.sel = +el.dataset.i; document.querySelectorAll(".own .sel").forEach((x) => x.classList.remove("sel")); el.closest("li").classList.add("sel"); openViewer(id, [list[m.sel].evidence]); },
    },
    mount: () => list.length ? openViewer(id, [list[m.sel].evidence]) : ($("#viewer").innerHTML = ""),
    html: `<div class="stats"><div><b>${pct}%</b><span>là chữ của mẫu ban hành</span></div><div><b>${o.trang_rieng} trên ${o.trang}</b><span>trang có nội dung riêng</span></div><div><b>${group(o.chu_rieng)}</b><span>chữ cần đọc, trên ${group(o.tong_chu)}</span></div><div><b>${o.doan.filter((d) => d.loai_bo).length}</b><span>câu nói về việc bị loại</span></div></div>
      <div class="stack" style="gap:12px"><div class="row" role="group" aria-label="Chọn phần">${has.map((k) => `<button class="btn sm" data-act="part" data-k="${k}" aria-pressed="${m.part === k}">${PART[k]} (${o.doan.filter((d) => d.vai === k).length})</button>`).join("")}</div>
      <div class="row" role="group" aria-label="Lọc câu">${only("", "Mọi câu")}${only("phai", "Câu bắt buộc")}${only("loai", "Câu nói bị loại")}</div></div>
      <div class="review"><div class="list own">${pages.map((ds) => `<section><p class="sm mut">Trang ${ds[0].trang}${r.tep_kem.length ? `, ${esc(ds[0].evidence.path.split(/[\\/]/).pop())}` : ""}</p><ul>${ds.map((d) => { const i = list.indexOf(d); return `<li class="${i === m.sel ? "sel" : ""}"><button data-act="see" data-i="${i}">${diff(d)}</button></li>`; }).join("")}</ul></section>`).join("") || '<p class="mut">Không có câu nào trong nhóm này.</p>'}
      <p class="sm mut">Chữ đậm là chỗ khác mẫu, chữ nhạt là chữ của mẫu. So với 38 mẫu hồ sơ của Thông tư 79/2025/TT-BTC và 134/2026/TT-BTC. Biểu mẫu để nhà thầu điền không hiện ở đây.</p></div>${viewerBox}</div>`,
  };
}
