// Khung xem trang gốc, tô đúng đoạn được trích. Dùng chung cho mọi màn hình có bằng chứng.
import { api } from "../api.js";
import { $, clip, esc, icon } from "../ui.js";

export const viewerBox = '<section class="viewer" id="viewer" aria-label="Trang gốc"></section>';

export function openViewer(rid, evidence, root = $("#viewer")) {
  if (!root) return;
  if (!evidence?.length) { root.innerHTML = '<div class="none mut">Mục này không gắn với một trang cụ thể.</div>'; return; }
  let i = 0, page = evidence[0].page, run = 0;
  const draw = async () => {
    const mine = ++run, src = evidence[i], home = page === src.page, e = home ? src : { ...src, page, char: [0, 0] };
    let t; try { t = await api.page(rid, e); } catch (err) { if (mine === run) root.innerHTML = `<div class="none">${esc(err.message)}</div>`; return; }
    if (mine !== run || !root.isConnected) return;
    const n = evidence.length, photo = t.nguoi && home && src.value;
    root.innerHTML = `<header><div class="name"><b>${esc(e.path.split(/[\\/]/).pop())}</b>, trang ${page}/${t.so_trang}</div><div class="row">
      ${n > 1 ? evidence.map((_, k) => `<button type="button" class="btn" data-ev="${k}" aria-pressed="${k === i && home}">Đoạn ${k + 1}</button>`).join("") : home ? "" : '<button type="button" class="btn" data-ev="0">Về đoạn trích</button>'}
      <button type="button" class="icon" data-step="-1" aria-label="Trang trước" ${page <= 1 ? "disabled" : ""}>${icon("left")}</button><button type="button" class="icon" data-step="1" aria-label="Trang sau" ${page >= t.so_trang ? "disabled" : ""}>${icon("right")}</button></div></header>
      ${photo ? `<p class="strip">Chữ do ${esc(t.nguoi)} đọc từ ảnh: <span class="quote">${esc(clip(src.value, 260))}</span></p>` : ""}
      <div class="paper" tabindex="0">${t.co_anh ? `<img alt="Trang ${page}${home && src.value ? `, đoạn được tô: ${esc(src.value)}` : ""}" src="${esc(api.pageImage(rid, e))}">` : `<pre>${esc(t.truoc.slice(-3000))}<mark>${esc(t.doan)}</mark>${esc(t.sau.slice(0, 3000))}</pre>`}</div>`;
    const paper = $(".paper", root), img = $("img", root), mark = $("mark", root);
    const aim = () => { paper.scrollTop = home ? Math.max(0, (img ? img.offsetHeight * t.ty_le : mark.offsetTop - paper.offsetTop) - 160) : 0; };
    if (img && !img.complete) img.onload = aim; else aim();
  };
  root.onclick = (ev) => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.dataset.ev) { i = +b.dataset.ev; page = evidence[i].page; } else page += +b.dataset.step;
    draw();
  };
  draw();
}
