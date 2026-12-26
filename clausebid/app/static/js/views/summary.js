import { api } from "../api.js";
import { play } from "../voice.js";
import agent from "./agent.js";
import { DOCS, FIELD, can, chip, confirmBox, date, digits, due, esc, group, icon, lawName, money, note, toast } from "../ui.js";

const input = (k, label, v, hint = "", type = "text") => `<label class="f">${label}<input name="${k}" type="${type}" value="${esc(v ?? "")}" ${hint === "đồng" ? 'inputmode="numeric" data-input="money"' : ""}>${hint ? `<small>${hint === "đồng" ? "Đơn vị: đồng" : hint}</small>` : ""}</label>`;

export default async function ({ r, id, refresh }) {
  const g = r.goi, n = r.nang_luc, c = r.phat_hien, done = c.filter((x) => x.duyet).length, ok = c.filter((x) => x.duyet === "chấp nhận").length, gaps = n ? n.dong.filter((x) => x.status !== "DAT").length : 0;
  const task = (tab, name, hint, status) => `<li><a href="#/packages/${id}/${tab}"><span><b>${name}</b><br><span class="mut">${hint}</span></span><span class="right">${status}</span></a></li>`;
  const w = can("package.write"), [people, bot] = await Promise.all([api.people(), agent(id, refresh)]), others = r.canh_bao.filter((x) => !x.includes("CHƯA được kiểm."));
  const bid = r.hsdt, late = r.han.han_lam_ro && due(r.han.han_lam_ro) === "Đã qua hạn";
  return {
    on: {
      ...bot.on,
      money(el) { const v = digits(el.value); el.value = v === null ? "" : group(v); },
      async assign(el) { await api.assign(id, el.value); toast("Đã đổi người phụ trách"); },
      async more(_, files) { await api.addFiles(id, files); toast(`Đã thêm ${files.length} tệp và soát lại`); await refresh(); },
      async revise(_, files) { await api.revise(id, files[0]); toast("Đã so hai bản và soát lại theo bản mới"); location.hash = `#/packages/${id}/changes`; },
      async listen() { toast(await play(id, await api.brief(id))); },
      async drop(el) { if (!(await confirmBox("Bỏ tệp này khỏi gói?", `“${el.dataset.name}” sẽ bị xóa và gói thầu được soát lại.`, "Bỏ tệp"))) return; await api.removeFile(id, el.dataset.path); toast("Đã bỏ tệp"); await refresh(); },
      async save(form) {
        const d = Object.fromEntries(new FormData(form));
        for (const k of ["phat_hanh", "dong_thau"]) d[k] ||= null;
        for (const k of ["gia", "bao_dam"]) d[k] = digits(d[k]);
        await api.notice(id, d); await refresh(); toast("Đã lưu và soát lại gói thầu");
      },
    },
    html: `${others.map((x) => note("warn", esc(x))).join("")}
    <div class="split"><div class="stack">${bot.html}<section class="card"><header><h2>Từng phần của gói</h2></header><ul class="tasks">
      ${r.chua_doc ? task("images", "Đọc trang ảnh", "Các trang này chưa được kiểm", chip(`${r.chua_doc} trang`, "warn", "warn")) : ""}
      ${r.sua_doi ? task("changes", "Xem bản sửa đổi của chủ đầu tư", `${r.sua_doi.dem.sua} câu sửa, ${r.sua_doi.dem.them} câu thêm, ${r.sua_doi.dem.bo} câu bỏ`, chip(`${r.sua_doi.thong_tin.length + r.sua_doi.yeu_cau.length} con số đổi`, "info", "info")) : ""}
      ${task("review", "Duyệt phát hiện trong hồ sơ mời thầu", c.length ? `Đã duyệt ${done} trên ${c.length} phát hiện` : "Bộ luật hiện có không thấy điểm cần hỏi", !c.length ? chip("Không có phát hiện") : done === c.length ? chip("Đã duyệt xong", "ok", "check") : chip("Chưa duyệt xong", "warn", "warn"))}
      ${r.mau?.trang_rieng ? task("own", "Đọc nhanh phần riêng của gói", `${Math.round((100 * r.mau.chu_mau) / r.mau.tong_chu)}% là chữ của mẫu ban hành, chỉ cần đọc phần còn lại`, chip(`${r.mau.trang_rieng} trên ${r.mau.trang} trang`, "info", "info")) : ""}
      ${task("capability", "Chuẩn bị theo bảng đáp ứng", n ? esc(n.ly_do) : "Chưa có hồ sơ năng lực", gaps ? chip(`${gaps} yêu cầu chưa đạt`, "warn", "warn") : n?.tong ? chip("Đủ năng lực", "ok", "check") : chip("Chưa rõ"))}
      ${task("clarification", "Gửi đề nghị làm rõ", r.han.han_lam_ro ? `Hạn gửi ${date(r.han.han_lam_ro)}, trước đóng thầu ${r.han.so_ngay_lam_viec} ngày làm việc` : "Cần ngày đóng thầu để tính hạn", late ? chip("Đã qua hạn") : ok ? chip(`${ok} mục đã chọn`, "info", "info") : chip("Chưa chọn mục nào"))}
      ${task("bid", "Kiểm hồ sơ dự thầu trước khi nộp", bid ? `${bid.dem.LOI} lỗi, ${bid.dem.CAN_XEM} mục cần người xem, ${bid.dem.DAT} mục không thấy lỗi` : "Thư bảo lãnh, đơn dự thầu, thỏa thuận liên danh", !bid ? chip("Chưa kiểm") : bid.ket_luan === "CHUA_NEN_NOP" ? chip("Chưa nên nộp", "bad", "cross") : chip("Cần người xem", "warn", "ask"))}
      ${task("panel", "Chấm thử như tổ chuyên gia", "Đi qua bốn vòng, biết hồ sơ dừng ở đâu và lỗi nào hết cách sau khi đóng thầu", chip("Xem", "info", "info"))}
    </ul></section>
    <section class="card"><header><h2>Thông tin từ thông báo mời thầu</h2></header><form class="pad" data-submit="save"><p class="mut measure" style="margin-bottom:14px">Hồ sơ điện tử thật thường không ghi chủ đầu tư và các ngày trong tệp. Lấy chúng từ thông báo mời thầu trên Hệ thống, hoặc sửa ở đây nếu công cụ đọc sai.</p><fieldset ${w ? "" : "disabled"}>
      <div class="form"><div class="wide">${input("ten_goi", "Tên gói thầu", g.ten_goi)}</div><div class="wide">${input("chu_dau_tu", "Chủ đầu tư", g.chu_dau_tu)}</div>
      <label class="f">Lĩnh vực<select name="loai"><option value="">Chưa rõ</option>${Object.entries(FIELD).map(([k, v]) => `<option ${g.loai === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      ${input("gia", "Giá gói thầu", g.gia ? group(g.gia) : "", "đồng")}${input("phat_hanh", "Ngày phát hành", g.phat_hanh, "", "date")}${input("dong_thau", "Ngày đóng thầu", g.dong_thau, "", "date")}
      ${input("bao_dam", "Giá trị bảo đảm dự thầu", r.tbmt?.bao_dam ? group(digits(r.tbmt.bao_dam)) : "", "đồng")}${input("thoi_gian", "Thời gian thực hiện", r.tbmt?.thoi_gian, "Ví dụ: 90 ngày, 12 tháng")}
      <label class="f">Phương thức lựa chọn nhà thầu<select name="phuong_thuc"><option value="">${g.tui ? "Theo hồ sơ mời thầu" : "Chưa rõ"}</option>${["Một giai đoạn một túi hồ sơ", "Một giai đoạn hai túi hồ sơ"].map((v) => `<option ${r.tbmt?.phuong_thuc === v ? "selected" : ""}>${v}</option>`).join("")}</select><small>Quyết định thư bảo lãnh dùng bản mẫu nào</small></label></div>
      <div class="row" style="margin-top:16px"><button class="btn pri" type="submit">Lưu và soát lại</button></div></fieldset></form></section></div>
    <div class="stack"><section class="card pad"><h2>Thông tin gói</h2><dl class="facts line"><div><dt>Lĩnh vực</dt><dd>${esc(FIELD[g.loai] || "Chưa rõ")}</dd></div><div><dt>Giá gói thầu</dt><dd>${money(g.gia)}</dd></div><div><dt>Phát hành</dt><dd>${date(g.phat_hanh)}</dd></div><div><dt>Đóng thầu</dt><dd>${date(g.dong_thau)}</dd></div><div><dt>Phương thức</dt><dd>${g.tui ? `Một giai đoạn ${g.tui === 2 ? "hai" : "một"} túi hồ sơ${g.mau ? `, Mẫu ${esc(g.mau)}` : ""}` : "Chưa rõ"}</dd></div><div><dt>Địa điểm</dt><dd>${esc(g.dia_diem || "Chưa rõ")}</dd></div><div><dt>Luật áp dụng</dt><dd>${esc(lawName(r.luat_ap_dung) || "Chưa rõ")}</dd></div>${people.length ? `<div><dt>Phụ trách</dt><dd><select data-change="assign" aria-label="Người phụ trách" ${w ? "" : "disabled"}><option value="">Chưa giao</option>${people.map((x) => `<option value="${esc(x.username)}" ${x.username === r.phu_trach ? "selected" : ""}>${esc(x.ten)}</option>`).join("")}</select></dd></div>` : ""}</dl>${g.dong_thau ? `<p style="margin-top:12px"><a href="/api/reports/${id}/plan.ics">Đưa các mốc vào lịch</a></p>` : ""}${r.han.luu_y ? `<p class="mut" style="margin-top:10px">${esc(r.han.luu_y)}</p>` : ""}</section>
    <section class="card"><header><h2>Tệp của gói</h2>${w ? `<button class="link" data-act="pick" data-for="more">Thêm tệp</button><input type="file" id="more" data-change="more" hidden multiple accept="${DOCS}" aria-label="Thêm tệp">` : ""}</header><ul class="files"><li><span>${esc(r.tep)}</span><span class="mut">Tệp chính</span></li>${r.tep_kem.map((x) => `<li><span>${esc(x.tep)}</span>${w ? `<button class="icon" data-act="drop" data-path="${esc(x.path)}" data-name="${esc(x.tep)}" aria-label="Bỏ ${esc(x.tep)}">${icon("cross")}</button>` : ""}</li>`).join("")}</ul>${w ? `<p class="mut" style="margin-top:10px">Chủ đầu tư sửa hồ sơ? <button class="link" data-act="pick" data-for="revise">Nạp bản mới</button> để xem chỗ nào đổi.</p><input type="file" id="revise" data-change="revise" hidden accept="${DOCS}" aria-label="Nạp bản sửa đổi">` : ""}</section>
    <section class="card pad"><h2>Lần soát gần nhất</h2><dl class="facts line"><div><dt>Thời điểm</dt><dd>${date(r.luc)} ${r.luc.slice(11, 16)}</dd></div><div><dt>Đã đọc</dt><dd>${r.trang} trang, ${r.dieu_khoan} điều khoản</dd></div></dl><p class="mut" style="margin-top:10px">Chế độ ${esc(r.che_do)}.</p>${r.van_tay ? `<p class="mut" style="margin-top:4px">Dấu kết quả ${esc(r.van_tay)}${r.giong_truoc ? ", giống hệt lần soát trước" : ""}. Cùng tệp và cùng bộ luật thì dấu luôn như nhau.</p>` : ""}
      <div class="row" style="margin-top:14px">${w ? '<button class="btn" data-act="rerun">Soát lại</button>' : ""}<button class="btn" data-act="listen">Nghe tóm tắt</button><a class="btn" href="${api.reportFile(id)}">Tải biên bản</a>${can("package.delete") ? '<button class="btn danger" data-act="remove">Xóa gói</button>' : ""}</div></section></div></div>`,
  };
}
