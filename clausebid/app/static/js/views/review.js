import { api } from "../api.js";
import { T, can, chip, clip, date, due, esc, lawName, tag, toast } from "../ui.js";
import { openViewer, viewerBox } from "./viewer.js";

const mem = {};         // mục đang chọn và bộ lọc, nhớ theo từng gói
const basis = (b = {}) => [b.khoan && `khoản ${b.khoan}`, b.dieu && `Điều ${b.dieu}`, lawName(b.van_ban_id)].filter(Boolean).join(" ");

function detail(c) {
  const k = c.checks, m = k.entailment_meta, ref = basis(k.can_cu), quote = k.can_cu?.trich;
  const src = k.tu_anh ? `Đoạn trích do ${k.tu_anh.join(", ")} đọc từ ảnh, cần đối chiếu bản gốc. ` : "Trích dẫn đọc lại khớp. ";
  const how = src + (m ? `Đoạn trích ${{ SUPPORTED: "chứng minh được", PARTIAL: "chỉ chứng minh được một phần" }[k.entailment] || "không chứng minh được"} kết luận, kiểm bằng ${m.method}.` : "Kết luận bằng quy tắc tất định, không dùng mô hình.");
  const vote = k.consensus ? (k.consensus.ran ? ` Đồng thuận ba mô hình: ${k.consensus.agree}.` : ` Chưa chạy đồng thuận: ${k.consensus.why}.`) : "";
  const d = (v, t) => `<button class="btn sm" data-act="decide" data-id="${esc(c.claim_id)}" data-v="${v}" aria-pressed="${c.duyet === v}">${t}</button>`;
  return `<div class="detail"><dl class="kv"><div><dt>Trích từ hồ sơ</dt>${c.evidence.map((e) => `<dd><span class="quote">${esc(clip(e.value, 300))}</span> <span class="sm mut">trang ${e.page}</span></dd>`).join("")}</div>
    <div><dt>Căn cứ</dt><dd>${esc(ref)}${ref && quote ? ": " : ""}${ref && quote ? `“${esc(quote)}”` : esc(quote || "")}</dd></div><div><dt>Câu hỏi gửi chủ đầu tư</dt><dd>${esc(k.cau_hoi)}</dd></div><div><dt>Gợi ý sửa</dt><dd>${esc(k.goi_y)}</dd></div><div><dt>Cách kiểm chứng</dt><dd>${esc(how + vote)}</dd></div>${c.duyet_boi ? `<div><dt>Người chọn</dt><dd>${esc(c.duyet_boi)}</dd></div>` : ""}</dl>
    ${can("package.decide") ? `<div class="decide">${d("chấp nhận", "Đưa vào đề nghị làm rõ")}${d("bác bỏ", "Bỏ qua")}</div>` : ""}</div>`;
}

export default async function ({ r, id, refresh }) {
  const m = (mem[id] ??= { sel: null, f: "" }), all = r.phat_hien;
  const pass = { "": () => true, CONFIRMED: (c) => c.verdict === "CONFIRMED", REVIEW: (c) => c.verdict === "REVIEW", UNCERTAIN: (c) => c.verdict === "UNCERTAIN", open: (c) => !c.duyet };
  const list = all.filter(pass[m.f]);
  if (!list.some((c) => c.claim_id === m.sel)) m.sel = list[0]?.claim_id ?? null;
  const picked = all.filter((c) => c.duyet === "chấp nhận").length, cur = list.find((c) => c.claim_id === m.sel);
  if (!all.length) return { html: `<div class="card empty"><h2>Không có phát hiện nào</h2><p>Đã đọc ${r.dieu_khoan} điều khoản trên ${r.trang} trang. Bộ luật hiện có không thấy điểm cần hỏi. Điều này không có nghĩa hồ sơ mời thầu không còn vấn đề.</p></div>` };
  const filter = (k, t) => { const n = all.filter(pass[k]).length; return n || !k ? `<button class="btn sm" data-act="filter" data-k="${k}" aria-pressed="${m.f === k}">${t} (${n})</button>` : ""; };
  return {
    on: {
      async filter(el) { m.f = el.dataset.k; await refresh(); },
      async select(el) { m.sel = m.sel === el.dataset.id ? m.sel : el.dataset.id; await refresh(); },
      async decide(el) {
        const c = all.find((x) => x.claim_id === el.dataset.id), v = c.duyet === el.dataset.v ? "" : el.dataset.v;
        await api.decide(id, c.claim_id, v);
        const next = v && all.slice(all.indexOf(c) + 1).find((x) => !x.duyet); if (next && pass[m.f](next)) m.sel = next.claim_id;     // duyệt xong thì sang mục chưa duyệt kế tiếp
        toast(v === "chấp nhận" ? "Đã đưa vào văn bản đề nghị làm rõ" : v ? "Đã bỏ qua phát hiện này" : "Đã bỏ lựa chọn"); await refresh();
      },
    },
    mount: () => cur && openViewer(id, cur.evidence),
    html: `<div class="head"><div class="row" role="group" aria-label="Lọc phát hiện">${filter("", "Tất cả")}${Object.keys(T.verdict).map((k) => filter(k, T.verdict[k][0])).join("")}${filter("open", "Chưa duyệt")}</div>
      <div class="row"><span class="mut">Hạn hỏi: ${date(r.han.han_lam_ro)}${r.han.han_lam_ro ? `, ${due(r.han.han_lam_ro).toLowerCase()}` : ""}</span><a class="btn ${picked ? "pri" : ""}" href="#/packages/${id}/clarification">Xem văn bản (${picked} mục)</a></div></div>
      <div class="review"><div class="list">${list.length ? list.map((c) => { const s = c.claim_id === m.sel; return `<article class="item ${s ? "sel" : ""}"><button data-act="select" data-id="${esc(c.claim_id)}" aria-expanded="${s}"><span class="row">${tag("verdict", c.verdict)}${c.duyet ? chip(c.duyet === "chấp nhận" ? "Đã đưa vào văn bản" : "Đã bỏ qua", c.duyet === "chấp nhận" ? "info" : "gray", c.duyet === "chấp nhận" ? "check" : "dash") : ""}</span><h3>${esc(c.checks.ten)}</h3><p>${esc(c.condition)}</p></button>${s ? detail(c) : ""}</article>`; }).join("") : '<div class="card pad mut">Không còn mục nào trong nhóm này.</div>'}
      <p class="sm mut">“Đã xác định” nghĩa là mâu thuẫn với căn cứ đã kiểm bằng quy tắc tất định, không phải kết luận vi phạm pháp luật.</p></div>${viewerBox}</div>`,
  };
}
