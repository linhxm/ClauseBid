// Hỏi hồ sơ: câu trả lời bên trái, trang gốc bên phải. Mỗi câu đều có nút mở đúng đoạn được trích.
import { api } from "../api.js";
import { $, busy, can, clip, esc, icon, lawName, note, toast } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";
import { record } from "../voice.js";

const mem = {};         // các câu đã hỏi, giữ theo gói trong phiên này
const law = (x) => `${x.khoan ? `khoản ${x.khoan} ` : ""}Điều ${x.dieu} ${lawName(x.van_ban_id)}`;

function block(a, k) {
  const see = (e, path) => `<button class="link" data-act="see" data-at="${path}">trang ${e.page}</button>`;
  const said = a.tra_loi.map((t, i) => {
    const src = t.nguon.filter((s) => s.evidence), pages = src.map((s, j) => [s, j]).filter(([s, j]) => src.findIndex((y) => y.evidence.page === s.evidence.page) === j).slice(0, 6);
    return `<p class="say">${esc(t.cau)} <span class="mut">${pages.length ? `Nguồn: ${pages.map(([s, j]) => see(s.evidence, `${k}.t.${i}.${j}`)).join(", ")}.` : t.nguon[0]?.van_ban_id ? `Nguồn: ${esc(law(t.nguon[0]))}.` : ""}${t.tab ? ` <a href="${location.hash.replace(/\/ask$/, "/" + t.tab)}">Xem chi tiết</a>` : ""}</span></p>`;
  }).join("");
  const seen = new Set(a.tra_loi.flatMap((t) => t.nguon.map((s) => s.trich).filter(Boolean)));
  const quotes = a.doan.map((d, i) => [d, i]).filter(([d]) => ![...seen].some((s) => d.cau.includes(s))).slice(0, a.tra_loi.length ? 2 : 3);
  return `<article class="qa"><h3>${esc(a.hoi)}</h3>
    ${a.khong_co ? '<p class="say">Không tìm thấy nội dung này trong hồ sơ hay trong các văn bản luật đã nạp. Thử hỏi bằng từ dùng trong hồ sơ, hoặc hỏi chủ đầu tư.</p>' : said}
    ${quotes.length ? `<p class="sm mut">${said ? "Đoạn liên quan trong hồ sơ" : "Hồ sơ ghi"}</p><ul class="hits">${quotes.map(([d, i]) => `<li>${esc(clip(d.cau, 420))} <span class="mut">${see(d.evidence, `${k}.d.${i}`)}</span></li>`).join("")}</ul>` : ""}
    ${a.luat.length ? `<p class="sm mut">Quy định liên quan</p>${a.luat.map((x) => `<details class="rule"><summary><span>${esc(law(x))}</span></summary><div class="body"><p class="mut">${esc(x.tieu_de)}</p><div class="quoted">${esc(x.text).replace(/\n/g, "<br>")}</div></div></details>`).join("")}` : ""}
    <p class="sm mut">${a.may === "ngoại tuyến" ? "Trả lời bằng số liệu đã trích và tìm trong nguyên văn, không gọi mô hình." : `Câu chữ do ${esc(a.may)} viết, từng trích dẫn đã so lại với nguyên văn.`}${a.bo ? ` Đã bỏ ${a.bo} câu vì trích dẫn không khớp.` : ""}${a.luu_y ? ` ${esc(a.luu_y)}` : ""}</p></article>`;
}

export default async function ({ r, id, refresh }) {
  const m = (mem[id] ??= { luc: r.luc, qa: [], tips: null });
  if (m.luc !== r.luc) Object.assign(m, { luc: r.luc, tips: null });
  m.tips ??= await api.suggest(id);
  const voice = (await api.status()).dich_vu.find((x) => x.id === "VOICE").da_noi && can("package.write");
  const put = async (q) => {
    if (!q.trim()) return;
    const a = await api.ask(id, q); m.qa.unshift(a); m.open = a.tra_loi.flatMap((t) => t.nguon).find((s) => s.evidence)?.evidence || a.doan[0]?.evidence || null;
    await refresh();
  };
  const find = (path) => { const [k, kind, i, j] = path.split("."); return kind === "t" ? m.qa[k].tra_loi[i].nguon.filter((s) => s.evidence)[j].evidence : m.qa[k].doan[i].evidence; };
  return {
    on: {
      ask: (f) => put(new FormData(f).get("q")), tip: (el) => put(el.textContent),
      see(el) { openViewer(id, [m.open = find(el.dataset.at)]); $("#viewer").scrollIntoView({ block: "nearest", behavior: "smooth" }); },
      async mic(el) { const wav = await record(el, 12); const { text } = await api.voice(wav); toast(`Đã nghe: ${text}`); await put(text); },
    },
    mount: (root) => { if (m.qa.length) { if (m.open) openViewer(id, [m.open]); else $("#viewer").innerHTML = '<div class="none mut">Bấm số trang bên trái để mở trang gốc.</div>'; } $("input[name=q]", root)?.focus({ preventScroll: true }); },
    html: `<form class="row askbar" data-submit="ask"><input name="q" maxlength="400" placeholder="Hỏi về hồ sơ này, gõ có dấu hoặc không dấu đều được" aria-label="Câu hỏi" autocomplete="off" required>${voice ? '<button type="button" class="btn" data-act="mic">Hỏi bằng giọng nói</button>' : ""}<button class="btn pri" type="submit">Hỏi</button></form>
      <div class="row">${m.tips.map((t) => `<button class="btn sm" data-act="tip">${esc(t)}</button>`).join("")}</div>
      ${m.qa.length ? `<div class="review"><div class="list">${m.qa.map(block).join("")}</div>${viewerBox}</div>` : note("info", "Mỗi câu trả lời đều kèm số trang để bạn mở lại đúng chỗ. Điều gì hồ sơ không ghi, công cụ sẽ nói là không có chứ không đoán.")}`,
  };
}
