import { api } from "../api.js";
import { $, $$, FIELD, can, check, chip, confirmBox, date, esc, facts, field, head, icon, lawName, list, note, section, task, tasks, toast } from "../ui.js";

const back = '<a href="#/rules">Luật kiểm</a>', ref = (c) => `${c.khoan ? `Khoản ${esc(c.khoan)} ` : ""}Điều ${esc(c.dieu)}, ${esc(lawName(c.van_ban_id))}`;
const state = (x) => (x.tat ? chip("Đang tắt") : x.khoa ? chip("Đang khóa", "bad", "lock") : chip("Đang chạy", "ok", "check"));
const lines = (s) => s.split("\n").map((x) => x.trim()).filter(Boolean);
const unlock = async (id) => { const r = await api.unlock(id); toast(r.loi.length ? `Chưa mở được: ${r.loi[0]}` : "Luật đã qua bộ tự kiểm và chạy lại", !!r.loi.length); };
async function flip(x) {
  if (!x.tat && !(await confirmBox("Tắt luật kiểm này?", "Các gói soát từ giờ sẽ không còn kiểm điểm này.", "Tắt luật"))) return false;
  await api.switchRule(x.id, !!x.tat); toast(x.tat ? "Đã bật lại" : "Đã tắt luật"); return true;
}
const problems = (a) => note("bad", `<b>Chưa đủ điều kiện để chạy</b>${list(a)}`);
let work = null;          // biểu mẫu đang soạn, giữ lại qua lần chạy thử

const group = (kind, g = { mo_ta: "", cum: [] }) => `<div class="group" data-g="${kind}"><label class="f">Tên nhóm<input data-k="mo_ta" value="${esc(g.mo_ta)}"></label><label class="f">Các cụm từ, mỗi dòng một cụm<textarea data-k="cum" spellcheck="false">${esc(g.cum.join("\n"))}</textarea></label><button type="button" class="icon" data-act="del" aria-label="Xóa nhóm">${icon("trash")}</button></div>`;
const EMPTY = { ten: "", van_ban_id: "", dieu: "", khoan: "", trich: "", pham_vi: Object.keys(FIELD), dieu_kien: "", goi_y: "", cau_hoi: "", bang_chung: [{ mo_ta: "", cum: [] }], ngoai_le: [], phai_bat: [], khong_bat: [], tu: null, den: null };

function read(f) {
  const x = new FormData(f), get = (k) => (x.get(k) || "").trim();
  const groups = (k) => $$(`[data-g=${k}]`, f).map((g) => ({ mo_ta: $("[data-k=mo_ta]", g).value.trim(), cum: lines($("[data-k=cum]", g).value) }));
  return { id: work.id, ten: get("ten"), van_ban_id: get("van_ban_id"), dieu: get("dieu"), khoan: get("khoan"), trich: get("trich"), pham_vi: x.getAll("pham_vi"), tu: get("tu") || null, den: get("den") || null, dieu_kien: get("dieu_kien"), goi_y: get("goi_y"), cau_hoi: get("cau_hoi"),
    bang_chung: groups("bang_chung"), ngoai_le: groups("ngoai_le"), phai_bat: lines(get("phai_bat")), khong_bat: lines(get("khong_bat")) };
}
function result(t) {
  return `${t.loi.length ? problems(t.loi) : note("ok", "<b>Đạt bộ tự kiểm.</b> Lưu bản nháp, xem lại rồi duyệt để cho chạy.")}
    <p>${t.so_goi ? `Chạy thử trên ${t.so_goi} gói đang có: báo ${t.so_trung} chỗ.` : "Chưa có gói nào thuộc phạm vi của luật này để chạy thử."}${t.co_toan_van ? "" : " Văn bản căn cứ chưa nạp toàn văn nên đoạn trích chưa được đối chiếu tự động."}</p>
    ${t.trung.length ? `<ul class="hits">${t.trung.map((h) => `<li><b>${esc(h.goi)}</b>, trang ${h.trang}<br><span class="mut">${esc(h.doan)}</span></li>`).join("")}</ul>` : ""}`;
}

function editor(s, go) {
  const d = work, area = (k, label, hint, v = d[k]) => field(k, label, Array.isArray(v) ? v.join("\n") : v, { type: "area", hint, attrs: "required" });
  return {
    title: d.id ? "Sửa luật kiểm" : "Soạn luật kiểm",
    on: {
      add(el) { el.closest("section").querySelector(".groups").insertAdjacentHTML("beforeend", group(el.dataset.k)); }, del(el) { el.closest(".group").remove(); },
      async article() {
        const f = $("form"), id = f.van_ban_id.value, dieu = f.dieu.value.trim(), box = $("#article");
        if (!id || !dieu) throw Error("Chọn văn bản và điền số điều trước");
        const a = await api.article(id, dieu); box.hidden = false;
        box.innerHTML = a.noi_dung ? `<h3>Nguyên văn Điều ${esc(dieu)}</h3><p>${esc(a.noi_dung)}</p>` : `<p class="mut">${a.co_toan_van ? `Toàn văn đã nạp không có Điều ${esc(dieu)}.` : "Văn bản này chưa nạp toàn văn. Nạp ở trang Văn bản pháp luật để đối chiếu được đoạn trích."}</p>`;
      },
      async attempt() { const out = $("#out"), t = await api.tryRule(read($("form"))); out.innerHTML = result(t); out.scrollIntoView({ behavior: "smooth", block: "nearest" }); },
      async save(f) { const r = await api.draftRule(read(f)); work = null; toast("Đã lưu bản nháp"); go(`rules/${r.id}/draft`); },
    },
    html: `<form class="stack col" data-submit="save">${head(d.id ? `Sửa: ${d.ten}` : "Soạn luật kiểm", "Luật kiểm tìm một kiểu câu trong hồ sơ mời thầu rồi soạn sẵn câu hỏi. Bản nháp chỉ chạy sau khi được duyệt.", "", back)}
      <div class="narrow">${field("ten", "Tên luật", d.ten, { attrs: "required" })}${area("dieu_kien", "Điều gì bị coi là có vấn đề", "Một câu, ví dụ: Nhà thầu phải có trụ sở tại địa phương nơi có gói thầu")}</div>
      ${section("Căn cứ pháp lý", `<div class="pad narrow"><label class="f">Văn bản<select name="van_ban_id" required><option value="">Chọn văn bản</option>${s.van_ban.map((x) => `<option value="${esc(x.id)}" ${x.id === d.van_ban_id ? "selected" : ""}>${esc(x.id)}, ${esc(x.ten)}</option>`).join("")}</select></label>
        <div class="two">${field("dieu", "Điều", d.dieu, { attrs: 'required inputmode="numeric"' })}${field("khoan", "Khoản", d.khoan)}</div>${area("trich", "Trích nguyên văn", "Chép đúng từng chữ. Công cụ đối chiếu với toàn văn nếu đã nạp.")}<div><button type="button" class="btn" data-act="article">Xem nguyên văn điều này</button></div><div id="article" class="quoted" hidden></div></div>`)}
      ${section("Câu chữ cần tìm", `<p class="mut after">Một điều khoản bị báo khi có đủ mọi nhóm. Trong một nhóm chỉ cần trúng một cụm từ. Viết “trụ sở ... tại” nếu ở giữa có thể xen vài chữ.</p><div class="groups">${d.bang_chung.map((g) => group("bang_chung", g)).join("")}</div>`, `<button type="button" class="btn" data-act="add" data-k="bang_chung">${icon("plus")}Thêm nhóm</button>`)}
      ${section("Trường hợp bỏ qua", `<p class="mut after">Trúng một nhóm ở đây thì không báo.</p><div class="groups">${d.ngoai_le.map((g) => group("ngoai_le", g)).join("")}</div>`, `<button type="button" class="btn" data-act="add" data-k="ngoai_le">${icon("plus")}Thêm nhóm</button>`)}
      ${section("Ví dụ để tự kiểm", `<div class="pad two">${area("phai_bat", "Câu phải bắt", "Mỗi dòng một câu")}${area("khong_bat", "Câu không được bắt", "Mỗi dòng một câu")}</div>`)}
      ${section("Khi phát hiện", `<div class="pad narrow">${area("cau_hoi", "Câu hỏi gửi chủ đầu tư", "")}${area("goi_y", "Gợi ý sửa", "")}</div>`)}
      ${section("Phạm vi", `<div class="pad narrow"><div class="checks">${Object.entries(FIELD).map(([k, t]) => check("pham_vi", t, d.pham_vi.includes(k), k)).join("")}</div><div class="two">${field("tu", "Hồ sơ phát hành từ", d.tu || "", { type: "date", hint: "Trống: theo ngày văn bản có hiệu lực" })}${field("den", "Tới hết ngày", d.den || "", { type: "date" })}</div></div>`)}
      <div id="out" class="stack" aria-live="polite"></div>
      <div class="savebar"><a href="#/rules">Hủy</a><div class="row"><button type="button" class="btn" data-act="attempt">Chạy thử</button><button class="btn pri" type="submit">Lưu bản nháp</button></div></div></form>`,
  };
}

export default async function ({ id, tab, go, refresh }) {
  const s = await api.status(), ok = can("rule.approve"), write = can("rule.draft"), x = (tab === "draft" ? s.nhap : s.luat).find((y) => y.id === id), draft = s.nhap.find((y) => y.id === id);
  if (write && (id === "new" || tab === "edit")) {
    const src = id === "new" ? EMPTY : (draft || x)?.bieu_mau;
    if (src) { work = structuredClone(src); return editor(s, go); }
  }
  if (id && !x) throw Object.assign(Error("Không có luật kiểm này."), { status: 404 });
  if (x) {
    const d = tab === "draft", acts = d
      ? `${write ? `<a class="btn" href="#/rules/${x.id}/edit">Sửa bản nháp</a><button class="btn danger" data-act="discard">Bỏ bản nháp</button>` : ""}${ok ? `<button class="btn pri" data-act="approve" ${x.loi.length ? "disabled" : ""}>Duyệt và cho chạy</button>` : ""}`
      : `${write ? `<a class="btn" href="#/rules/${x.id}/edit">Sửa</a>` : ""}${ok ? `<button class="btn" data-act="toggle">${x.tat ? "Bật lại" : "Tắt luật"}</button>` : ""}`;
    return {
      title: x.ten,
      on: {
        async unlock() { await unlock(x.id); await refresh(); },
        async toggle() { if (await flip(x)) await refresh(); },
        async discard() { if (!(await confirmBox("Bỏ bản nháp này?", "Bản đang chạy, nếu có, không bị ảnh hưởng.", "Bỏ bản nháp"))) return; await api.dropDraft(x.id); toast("Đã bỏ bản nháp"); go("rules"); },
        async approve() { const r = await api.approveRule(x.id); if (r.loi.length) { toast(r.loi[0], true); return refresh(); } toast("Luật đã chạy. Các gói đang mở cần soát lại."); go(`rules/${x.id}`); },
      },
      html: `<div class="stack col">${head(x.ten, `${ref(x.can_cu)}`, acts, back)}
        ${d ? (x.loi.length ? problems(x.loi) : note("info", ok ? "Bản nháp đã qua bộ tự kiểm. Đọc kỹ căn cứ và ví dụ rồi duyệt." : "Bản nháp đã qua bộ tự kiểm, đang chờ người duyệt.")) : draft ? note("info", `Có một bản nháp đang chờ duyệt. <a href="#/rules/${x.id}/draft">Xem bản nháp</a>`) : ""}
        ${x.khoa && !d ? note("warn", `Đang khóa: ${esc(x.khoa.ly_do)}. ${ok ? '<button class="link" data-act="unlock">Đã rà lại, mở khóa</button>' : "Chờ người duyệt rà lại."}`) : ""}
        <div><h3>Bị coi là có vấn đề khi</h3><p>${esc(x.dieu_kien)}</p></div><div><h3>Trích căn cứ</h3><p>“${esc(x.can_cu.trich)}”</p></div><div><h3>Câu hỏi gửi chủ đầu tư</h3><p>${esc(x.cau_hoi)}</p></div>
        ${section("Cách luật tìm", facts([["Phải có đủ", list(x.bang_chung)], ["Bỏ qua khi", x.ngoai_le.length ? list(x.ngoai_le) : ""], ["Câu phải bắt", list(x.phai_bat)], ["Câu không được bắt", list(x.khong_bat)]]))}
        ${section("Thông tin", facts([["Lĩnh vực", x.pham_vi.map((k) => FIELD[k]).join(", ")], ["Hồ sơ phát hành", `Từ ${date(x.hieu_luc.tu)}${x.hieu_luc.den ? ` đến ${date(x.hieu_luc.den)}` : ""}`], ["Mã và phiên bản", `${esc(x.id)}, bản ${x.version}`], ["Người soạn", esc(x.soan_boi)], ["Người duyệt", esc(x.duyet_boi)]]))}</div>`,
    };
  }
  const off = s.luat.filter((y) => y.khoa || y.tat).length, one = (el) => s.luat.find((y) => y.id === el.dataset.id);
  return {
    title: "Luật kiểm",
    on: { async unlock(el) { await unlock(el.dataset.id); await refresh(); }, async toggle(el) { if (await flip(one(el))) await refresh(); } },
    html: `<div class="stack">${head("Luật kiểm", `Mỗi luật tìm một kiểu câu nên hỏi trong hồ sơ mời thầu, có điều kiện, ngoại lệ và ví dụ tự kiểm. Đang chạy ${s.luat.length - off} trên ${s.luat.length} luật. Bộ luật có sẵn chưa có chuyên gia đấu thầu duyệt.`, write ? `<a class="btn pri" href="#/rules/new">${icon("plus")}Soạn luật kiểm</a>` : "")}
      ${s.nhap.length ? section("Bản nháp chờ duyệt", tasks(s.nhap.map((y) => task(`#/rules/${y.id}/draft`, esc(y.ten), y.soan_boi ? esc(y.soan_boi) : ref(y.can_cu), y.loi.length ? chip("Chưa qua tự kiểm", "bad", "cross") : chip("Sẵn sàng duyệt", "info", "info"))))) : ""}
      <section class="card">${s.luat.map((y) => `<details class="rule"><summary><span><b>${esc(y.ten)}</b><br><span class="mut">${ref(y.can_cu)}</span></span>${state(y)}</summary>
        <div class="body">${y.khoa ? note("warn", `Đang khóa: ${esc(y.khoa.ly_do)}. ${ok ? `<button class="link" data-act="unlock" data-id="${esc(y.id)}">Đã rà, mở lại</button>` : "Chờ người duyệt rà lại."}`) : ""}
        <dl class="facts"><div><dt>Mã luật</dt><dd>${esc(y.id)}, bản ${y.version}</dd></div><div><dt>Áp dụng cho hồ sơ phát hành từ</dt><dd>${date(y.hieu_luc.tu)}</dd></div><div><dt>Lĩnh vực</dt><dd>${y.pham_vi.map((k) => FIELD[k]).join(", ")}</dd></div></dl>
        <div><h3>Điều kiện bị coi là có vấn đề</h3><p>${esc(y.dieu_kien)}</p></div><div><h3>Bằng chứng bắt buộc</h3>${list(y.bang_chung)}</div>${y.ngoai_le.length ? `<div><h3>Ngoại lệ</h3>${list(y.ngoai_le)}</div>` : ""}
        <div class="split even"><div><h3>Ví dụ phải bắt</h3>${list(y.phai_bat)}</div><div><h3>Ví dụ không được bắt</h3>${list(y.khong_bat)}</div></div><div><h3>Câu hỏi soạn sẵn</h3><p>${esc(y.cau_hoi)}</p></div>
        ${write || ok ? `<div class="row">${write ? `<a class="btn" href="#/rules/${esc(y.id)}/edit">Sửa luật</a>` : ""}${ok ? `<button class="btn" data-act="toggle" data-id="${esc(y.id)}">${y.tat ? "Bật lại" : "Tắt luật"}</button>` : ""}</div>` : ""}</div></details>`).join("")}</section></div>`,
  };
}
