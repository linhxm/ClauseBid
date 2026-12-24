import { api } from "../api.js";
import { $, can, check, chip, confirmBox, date, drop, esc, facts, feedBar, field, head, icon, lawName, note, section, tag, task, tasks, toast } from "../ui.js";

const back = '<a href="#/laws">Văn bản pháp luật</a>', link = (id) => `<a href="#/laws/${encodeURIComponent(id)}">${esc(id)}</a>`;
const span = (x) => `Từ ${date(x.tu)}${x.den ? ` đến ${date(x.den)}` : ""}`;
let found = { q: "", rows: null };        // lần tìm gần nhất trong toàn văn
let draft = null;         // nội dung đọc được từ tệp vừa tải, giữ tới khi lưu

/** Biểu mẫu thêm hoặc sửa. Tải toàn văn lên thì công cụ điền sẵn, người dùng xem lại rồi mới lưu. */
function form(s, old, go, refresh) {
  const d = draft?.de_xuat || {}, v = (k) => d[k] || old?.[k] || "", row = (x = { id: "", dieu: [] }) => `<tr><td><select data-k="id" aria-label="Văn bản bị sửa"><option value="">Chọn văn bản</option>${s.van_ban.map((y) => `<option ${y.id === x.id ? "selected" : ""}>${esc(y.id)}</option>`).join("")}</select></td><td><input data-k="dieu" aria-label="Các điều bị sửa" value="${esc(x.dieu.join(", "))}" placeholder="Ví dụ: 26, 30"></td><td><button type="button" class="icon" data-act="del" aria-label="Xóa dòng">${icon("trash")}</button></td></tr>`;
  const known = new Set(s.van_ban.map((x) => x.id)), sua = (d.sua || (old ? s.van_ban.filter((x) => x.sua_boi.includes(old.id)).map((x) => ({ id: x.id, dieu: [] })) : [])).filter((x) => known.has(x.id)), gone = new Set(d.thay_the || (old ? s.van_ban.filter((x) => x.thay_boi === old.id).map((x) => x.id) : []));
  return {
    title: old ? `Sửa ${old.id}` : "Thêm văn bản",
    on: {
      async full(_, files) {
        draft = await api.readLaw(files[0]);
        toast(draft.chua_doc ? `${draft.chua_doc} trang là ảnh, chưa đọc được chữ. Điền tay các thông tin bên dưới.` : draft.de_xuat.id ? "Đã điền sẵn từ toàn văn. Xem lại trước khi lưu." : "Không nhận ra số hiệu, hãy điền tay.", !!draft.chua_doc); await refresh();
      },
      add() { $("#sua").insertAdjacentHTML("beforeend", row()); }, del(el) { el.closest("tr").remove(); },
      async save(f) {
        const x = new FormData(f), get = (k) => (x.get(k) || "").trim();
        const out = await api.saveLaw({ id: old?.id || get("id"), ten: get("ten"), tu: get("tu"), den: get("den") || null, nguon: get("nguon"), ghi_chu: get("ghi_chu"), da_doi_chieu: !!x.get("kiem"), ma: draft?.ma || "", thay_the: x.getAll("thay_the"),
          sua: [...f.querySelectorAll("#sua tr")].map((tr) => ({ id: $("[data-k=id]", tr).value, dieu: $("[data-k=dieu]", tr).value.split(/[,;\s]+/).filter(Boolean) })).filter((y) => y.id) });
        const n = out.su_kien.reduce((a, e) => a + e.luat_khoa.length, 0); draft = null;
        toast(n ? `Đã lưu. ${n} luật kiểm bị khóa chờ rà lại.` : out.cho.length ? "Đã lưu. Luật kiểm liên quan sẽ tự khóa vào ngày văn bản có hiệu lực." : "Đã lưu văn bản"); go(`laws/${encodeURIComponent(out.id)}`);
      },
    },
    html: `<form class="stack col" data-submit="save">${head(old ? `Sửa ${old.id}` : "Thêm văn bản", "Tải toàn văn lên thì công cụ tự điền số hiệu, ngày hiệu lực và các điều bị sửa. Bạn xem lại rồi lưu.", "", back)}
      ${drop("full", draft ? `Đã đọc ${esc(draft.tep)}` : "Kéo toàn văn vào đây", draft ? `Nhận ra ${d.so_dieu} điều. Chọn tệp khác để thay.` : "PDF, Word hoặc TXT. Không có thì điền tay bên dưới.", { accept: ".pdf,.docx,.txt", multiple: false })}
      <div class="narrow">${field("id", "Số hiệu", v("id"), { attrs: `required ${old ? "disabled" : ""}`, hint: old ? "" : "Ví dụ: 214/2025/NĐ-CP" })}${field("ten", "Tên văn bản", v("ten"), { attrs: 'required maxlength="700"' })}
        <div class="two">${field("tu", "Có hiệu lực từ", v("tu"), { type: "date", attrs: "required" })}${field("den", "Ngày cuối còn hiệu lực", v("den"), { type: "date", hint: "Để trống nếu chưa hết" })}</div>
        ${field("nguon", "Địa chỉ nguồn chính thức", v("nguon"), { type: "url", hint: "Trang công bố của cơ quan nhà nước" })}${check("kiem", "Tôi đã đối chiếu các thông tin trên với nguồn này", !!old?.kiem)}
        <p class="mut">Chưa đối chiếu thì công cụ chỉ báo ở mức “Chưa chắc” và không cho văn bản này thay thế văn bản khác.</p></div>
      ${section("Sửa đổi văn bản nào", `<div class="scroll"><table class="edit"><thead><tr><th>Văn bản bị sửa</th><th>Các điều bị sửa</th><th></th></tr></thead><tbody id="sua">${sua.map(row).join("")}</tbody></table></div><p class="mut after">Luật kiểm dựa vào những điều này sẽ bị khóa để rà lại. Bỏ trống số điều nghĩa là cả văn bản.</p>`, `<button type="button" class="btn" data-act="add">${icon("plus")}Thêm dòng</button>`)}
      ${section("Thay thế văn bản nào", `<div class="pad checks">${s.van_ban.filter((x) => x.id !== old?.id && !x.thay_boi || gone.has(x.id)).map((x) => check("thay_the", esc(x.id), gone.has(x.id), x.id)).join("")}</div>`)}
      ${field("ghi_chu", "Ghi chú", v("ghi_chu"), { type: "area" })}<div class="row"><button class="btn pri" type="submit">Lưu văn bản</button><a class="btn" href="#/laws${old ? "/" + encodeURIComponent(old.id) : ""}">Hủy</a></div></form>`,
  };
}

export default async function ({ id, tab, go, refresh }) {
  const s = await api.status(), edit = can("rule.approve"), x = s.van_ban.find((y) => y.id === id);
  if (id === "new" && edit) return form(s, null, go, refresh);
  if (id && !x) throw Object.assign(Error("Không có văn bản này trong danh sách."), { status: 404 });
  if (x && tab === "edit" && edit) return form(s, x, go, refresh);
  draft = null;
  if (x) {
    const used = s.luat.filter((r) => r.can_cu.van_ban_id === x.id), wait = s.cho.filter((y) => y.boi === x.id);
    return {
      title: x.id,
      on: { async remove() { if (!(await confirmBox(`Bỏ ${x.id}?`, "Phần bạn đã thêm bị xóa, bảng hiệu lực trở về như trước. Luật kiểm đã khóa vẫn khóa cho tới khi được rà lại.", "Bỏ văn bản"))) return; await api.removeLaw(x.id); toast("Đã bỏ văn bản"); go("laws"); } },
      html: `<div class="stack col">${head(lawName(x.id), esc(x.ten), edit ? `<a class="btn" href="#/laws/${encodeURIComponent(x.id)}/edit">Sửa</a>${x.da_them ? '<button class="btn danger" data-act="remove">Bỏ văn bản</button>' : ""}` : "", back)}
        ${wait.length ? note("info", `Tới ${date(x.tu)}, luật kiểm dựa vào ${wait.map((y) => esc(y.van_ban)).join(", ")} sẽ tự khóa để rà lại.`) : ""}
        ${facts([["Trạng thái hôm nay", tag("law", x.trang_thai)], ["Hiệu lực", span(x)], ["Sửa đổi văn bản", s.van_ban.filter((y) => y.sua_boi.includes(x.id)).map((y) => link(y.id)).join(", ")], ["Thay thế văn bản", s.van_ban.filter((y) => y.thay_boi === x.id).map((y) => link(y.id)).join(", ")], ["Thay bởi", x.thay_boi ? link(x.thay_boi) : ""], ["Sửa đổi bởi", x.sua_boi.map((y) => (s.van_ban.some((z) => z.id === y) ? link(y) : esc(y))).join(", ")],
          ["Nguồn", x.nguon ? `<a href="${esc(x.nguon)}" target="_blank" rel="noopener noreferrer">Mở nguồn</a>` : "Chưa có"], ["Đối chiếu nguồn", x.kiem ? date(x.kiem) : "Chưa đối chiếu"], ["Toàn văn", x.co_toan_van ? "Đã nạp, dùng để đối chiếu trích dẫn" : "Chưa nạp"], ["Người thêm", esc(x.them_boi)], ["Ghi chú", esc(x.ghi_chu)]])}
        ${used.length ? section("Luật kiểm dựa vào văn bản này", tasks(used.map((r) => task(`#/rules/${r.id}`, esc(r.ten), `Khoản ${esc(r.can_cu.khoan)} Điều ${esc(r.can_cu.dieu)}`, "")))) : ""}</div>`,
    };
  }
  const locked = s.luat.filter((r) => r.khoa), auto = await api.feed();
  return {
    title: "Văn bản pháp luật",
    on: { async find(f) { const q = new FormData(f).get("q"); found = { q, rows: await api.searchLaw(q) }; await refresh(); },
      async pull() { toast("Đang đọc Cổng văn bản Chính phủ và Công báo, khoảng nửa phút…"); const r = await api.runFeed(); toast(r.luat.loi ? `Chưa đọc được: ${r.luat.loi}` : r.van_ban_moi.length ? `Có ${r.van_ban_moi.length} văn bản cần xem` : "Không có văn bản mới về đấu thầu", !!r.luat.loi); await refresh(); },
      async auto(el) { await api.autoFeed(el.checked); toast(el.checked ? "Đã bật tự cập nhật mỗi ngày" : "Đã tắt tự cập nhật"); },
      async take(el) { toast("Đang tải toàn văn…"); draft = await api.fetchLaw(el.dataset.id); toast(draft.chua_doc ? `${draft.chua_doc} trang là ảnh, chưa đọc được chữ. Mở nguồn để đọc và điền các điều bị sửa.` : "Đã điền sẵn từ toàn văn. Xem lại trước khi lưu.", !!draft.chua_doc); go("laws/new"); },
      async skip(el) { await api.skipLaw(el.dataset.id); toast(`Không nhắc lại ${el.dataset.id}`); await refresh(); },
      async law(_, files) { draft = await api.readLaw(files[0]); toast(draft.de_xuat.id ? "Đã điền sẵn từ toàn văn. Xem lại trước khi lưu." : "Không nhận ra số hiệu, hãy điền tay.", !draft.de_xuat.id); go("laws/new"); } },
    html: `<div class="stack">${head("Văn bản pháp luật", "Mỗi gói được soát theo văn bản có hiệu lực tại ngày phát hành hồ sơ mời thầu, không theo ngày bạn chạy công cụ.", edit ? `<a class="btn" href="#/laws/new">${icon("plus")}Thêm văn bản</a>` : "")}
      ${s.sap_co_hieu_luc.map((x) => note("info", `<b>${esc(lawName(x.id))}</b> có hiệu lực từ ${date(x.tu)}, còn ${x.con_ngay} ngày. Có ${x.luat_anh_huong.length} luật kiểm cần rà lại trước mốc này. Hồ sơ phát hành trước ngày đó vẫn theo luật cũ.`)).join("")}
      ${feedBar(auto, auto.luat, "Cổng văn bản Chính phủ và Công báo", `Đã đọc tên ${auto.luat?.da_doc} văn bản mới nhất trên Cổng văn bản Chính phủ và Công báo.`, edit)}
      ${auto.van_ban_moi.length ? section("Văn bản mới cần xem", `<div class="scroll"><table><thead><tr><th>Văn bản</th><th>Hiệu lực</th><th>Liên quan tới</th><th><span class="skip">Việc tiếp theo</span></th></tr></thead><tbody>${auto.van_ban_moi.map((x) => `<tr><td><b class="nowrap">${esc(x.id)}</b><div class="mut">${esc(x.ten)}</div><a href="${esc(x.nguon)}" target="_blank" rel="noopener noreferrer">Mở nguồn</a></td><td class="nowrap">${x.tu ? `Từ ${date(x.tu)}` : "Chưa rõ"}</td><td>${x.lien_quan.length ? x.lien_quan.map((y) => link(y)).join("<br>") : '<span class="mut">Tên có nói về đấu thầu</span>'}</td><td class="act nowrap">${edit ? `<button class="btn sm" data-act="take" data-id="${esc(x.id)}">Đọc và điền sẵn</button><div><button class="link" data-act="skip" data-id="${esc(x.id)}">Không liên quan</button></div>` : ""}</td></tr>`).join("")}</tbody></table></div><p class="mut after">Công cụ chỉ đề xuất. Văn bản chỉ thành căn cứ soát sau khi bạn đọc và lưu.</p>`) : ""}
      ${locked.length ? note("warn", `${locked.length} luật kiểm đang bị khóa vì quy định thay đổi. <a href="#/rules">Rà và mở lại</a>`) : ""}
      <section class="card"><header><h2>Tìm trong toàn văn</h2></header><div class="pad"><form class="row askbar" data-submit="find"><input name="q" type="search" maxlength="300" required value="${esc(found.q)}" placeholder="Ví dụ: sửa lỗi số học, mức bảo đảm dự thầu, thay nhân sự" aria-label="Tìm trong toàn văn các văn bản đã nạp"><button class="btn pri" type="submit">Tìm</button></form>
        ${!found.rows ? "" : !found.rows.length ? '<p class="mut after">Không thấy khoản nào khớp.</p>' : `<div class="after">${found.rows.map((x) => `<details class="rule"><summary><span><b>${x.khoan ? `Khoản ${x.khoan} ` : ""}Điều ${x.dieu}</b> ${esc(lawName(x.van_ban_id))}<br><span class="mut">${esc(x.tieu_de.replace(/^Điều \S+ /, ""))}</span></span></summary><div class="body"><div class="quoted">${esc(x.text).replace(/\n/g, "<br>")}</div></div></details>`).join("")}</div>`}</div></section>
      <section class="card"><header><h2>Bảng hiệu lực</h2></header><div class="scroll"><table><thead><tr><th>Văn bản</th><th>Trạng thái hôm nay</th><th>Hiệu lực</th><th>Sửa hoặc thay bởi</th><th>Đối chiếu nguồn</th></tr></thead><tbody>${s.van_ban.map((x) => { const by = [x.thay_boi, ...x.sua_boi].filter(Boolean); const u = `#/laws/${encodeURIComponent(x.id)}`; return `<tr class="go" data-href="${u}"><td><a class="title nowrap" href="${u}">${esc(x.id)}</a><div class="mut">${esc(x.ten)}</div></td><td>${tag("law", x.trang_thai)}</td><td class="nowrap">Từ ${date(x.tu)}${x.den ? `<br>Đến ${date(x.den)}` : ""}</td><td class="nowrap">${by.length ? by.map(esc).join("<br>") : '<span class="mut">Không có</span>'}</td><td>${x.kiem ? `<a href="${esc(x.nguon)}" target="_blank" rel="noopener noreferrer">Mở nguồn</a><div class="sm mut">Kiểm ngày ${date(x.kiem)}</div>` : chip("Chưa đối chiếu")}${x.ghi_chu ? `<div class="sm mut">${esc(x.ghi_chu)}</div>` : ""}</td></tr>`; }).join("")}</tbody></table></div></section>
      ${edit ? drop("law", "Có văn bản sửa đổi mới?", "Nạp toàn văn dạng PDF, Word hoặc TXT. Công cụ điền sẵn các điều bị sửa, bạn xem lại rồi lưu, luật kiểm liên quan sẽ bị khóa để rà.", { accept: ".pdf,.docx,.txt", multiple: false }) : ""}
      <section class="card"><header><h2>Thay đổi đã ghi nhận</h2></header>${s.su_kien.length ? `<ol class="log">${s.su_kien.map((x) => `<li><span class="sm mut">${date(x.luc)} ${x.luc.slice(11, 16)}</span><div><b>${esc(x.ly_do)}</b><br><span class="mut">Khóa ${x.luat_khoa.length} luật kiểm, ${x.bien_ban.length} gói cần soát lại</span></div></li>`).join("")}</ol>` : '<p class="pad mut">Chưa có thay đổi nào.</p>'}</section></div>`,
  };
}
