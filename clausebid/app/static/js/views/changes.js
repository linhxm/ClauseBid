// Bản sửa đổi: so bản hồ sơ mời thầu mới với bản cũ, câu nào đổi thì mở thẳng tới trang của bản mới.
import { api } from "../api.js";
import { $, chip, date, esc, section } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const K = { sua: "Sửa", them: "Thêm", bo: "Bỏ" }, mem = {};
const paint = (s, spans) => { let out = "", at = 0; for (const [a, b] of spans) { out += esc(s.slice(at, a)) + `<b>${esc(s.slice(a, b))}</b>`; at = b; } return out + esc(s.slice(at)); };
export default async function ({ r, id, refresh }) {
  const d = r.sua_doi, m = (mem[id] ??= { all: false, sel: 0 }), rows = d.doan.filter((x) => m.all || x.quan_trong), open = () => { const x = rows[m.sel]; if (x?.evidence) openViewer(id, [x.evidence]); else $("#viewer").innerHTML = '<p class="pad mut">Câu này không còn trong bản mới.</p>'; };
  return {
    on: { see(el) { m.sel = +el.dataset.i; document.querySelectorAll(".own .sel").forEach((x) => x.classList.remove("sel")); el.closest("li").classList.add("sel"); open(); }, async all(el) { m.all = el.dataset.k === "1"; m.sel = 0; await refresh(); } },
    mount: () => rows.length && open(),
    html: `<p class="mut">So ${esc(d.tep_moi)} với ${esc(d.tep_cu)}, nạp ngày ${date(d.luc)}. ${d.dem.sua} câu sửa, ${d.dem.them} câu thêm, ${d.dem.bo} câu bỏ.</p>
    ${d.thong_tin.length + d.yeu_cau.length ? section("Con số và mốc đã đổi", `<table><thead><tr><th>Mục</th><th>Bản cũ</th><th>Bản mới</th></tr></thead><tbody>${[...d.thong_tin, ...d.yeu_cau].map((x) => `<tr><td>${esc(x.ten)}</td><td class="mut">${esc(x.cu)}</td><td><b>${esc(x.moi)}</b></td></tr>`).join("")}</tbody></table>`) : ""}
    ${!d.doan.length ? '<div class="card empty"><h2>Hai bản có nội dung giống nhau</h2></div>' : `<div class="row" role="group" aria-label="Lọc câu"><button class="btn sm" data-act="all" data-k="0" aria-pressed="${!m.all}">Câu có số hoặc bắt buộc (${d.doan.filter((x) => x.quan_trong).length})</button><button class="btn sm" data-act="all" data-k="1" aria-pressed="${m.all}">Mọi thay đổi (${d.doan.length})</button></div>
    <div class="review"><div class="list own"><ul>${rows.map((x, i) => `<li class="${i === m.sel ? "sel" : ""}"><button data-act="see" data-i="${i}">${chip(`${K[x.kieu]}, trang ${x.trang}`, x.kieu === "bo" ? "warn" : "info", x.kieu === "bo" ? "cross" : x.kieu === "them" ? "plus" : "info")}<br>${x.cu ? `<span class="mut">Cũ: ${paint(x.cu, x.to_cu)}</span><br>` : ""}${x.moi ? `Mới: ${paint(x.moi, x.to_moi)}` : ""}</button></li>`).join("") || '<li class="mut">Không có câu nào trong nhóm này.</li>'}</ul></div>${viewerBox}</div>`}`,
  };
}
