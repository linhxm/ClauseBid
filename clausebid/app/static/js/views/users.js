import { api } from "../api.js";
import { chip, confirmBox, date, esc, field, head, list, me, note, section, toast } from "../ui.js";

const EV = { tao_quan_tri: "Tạo tài khoản quản trị", dang_nhap: "Đăng nhập", dang_nhap_hong: "Đăng nhập không thành công", doi_mat_khau: "Đổi mật khẩu", them_nguoi: "Thêm người dùng", sua_nguoi: "Sửa người dùng",
  sua_nang_luc: "Sửa hồ sơ năng lực", xoa_goi: "Xóa gói thầu", luu_van_ban: "Lưu văn bản pháp luật", bo_van_ban: "Bỏ văn bản pháp luật", quy_dinh_doi: "Khóa luật kiểm vì quy định thay đổi", mo_khoa_luat: "Mở khóa luật kiểm",
  soan_luat: "Soạn bản nháp luật kiểm", bo_ban_nhap: "Bỏ bản nháp luật kiểm", duyet_luat: "Duyệt luật kiểm", bat_luat: "Bật luật kiểm", tat_luat: "Tắt luật kiểm" };
const DESC = { admin: "Làm được mọi việc, gồm cả quản lý người dùng.", approver: "Chọn điều cần hỏi, bổ sung văn bản, duyệt luật kiểm, xóa gói, và mọi việc của nhân viên.", staff: "Thêm gói, nhập thông tin, kiểm hồ sơ dự thầu, sửa hồ sơ năng lực, soạn nháp luật kiểm.", viewer: "Xem mọi gói thầu, không sửa được gì." };
const when = (s) => (s ? `${date(s)} ${s.slice(11, 16)}` : "Chưa lần nào");
const roles = (r, cur) => `<fieldset class="pick"><legend>Vai trò</legend>${r.map((x) => `<label class="c"><input type="radio" name="vai_tro" value="${x.id}" ${x.id === cur ? "checked" : ""}><span><b>${x.ten}</b><br><span class="mut">${DESC[x.id]}</span></span></label>`).join("")}</fieldset>`;
const back = '<a href="#/users">Người dùng</a>';

export default async function ({ id, go, refresh }) {
  const d = await api.users(), u = d.nguoi.find((x) => x.username === id);
  if (id === "log") return { title: "Nhật ký hệ thống", html: `<div class="stack col">${head("Nhật ký hệ thống", d.nhat_ky.nguyen_ven ? "200 dòng gần nhất. Chuỗi hash khớp, không thấy dòng nào bị sửa ở giữa." : "", "", back)}${d.nhat_ky.nguyen_ven ? "" : note("bad", "Chuỗi hash không khớp. Có dòng đã bị sửa hoặc xóa.")}
    <ol class="log">${d.nhat_ky.dong.map((x) => `<li><span class="mut">${when(x.at)}</span><div><b>${EV[x.event] || esc(x.event)}</b> <span class="mut">${esc(x.tai_khoan || x.ten || x.id || x.luat || x.van_ban || "")}</span>${x.nguoi ? `<br><span class="mut">${esc(x.nguoi)}</span>` : ""}</div></li>`).join("")}</ol></div>` };
  if (id === "new") return {
    title: "Thêm người dùng",
    on: { async save(f) { const x = await api.addUser(Object.fromEntries(new FormData(f))); toast(`Đã thêm ${x.ten}`); go("users"); } },
    html: `<form class="stack col" data-submit="save">${head("Thêm người dùng", "Người mới dùng mật khẩu tạm để vào lần đầu, rồi phải đặt mật khẩu riêng.", "", back)}
      <div class="narrow">${field("ten", "Họ tên", "", { attrs: 'required maxlength="80"' })}${field("username", "Tên đăng nhập", "", { attrs: 'required autocapitalize="none" autocomplete="off"', hint: "Chữ không dấu, số, dấu chấm hoặc gạch ngang" })}${field("password", "Mật khẩu tạm", "", { attrs: 'required minlength="10" autocomplete="off"', hint: "Ít nhất 10 ký tự. Gửi riêng cho người dùng." })}</div>
      ${roles(d.vai_tro, "staff")}<div class="row"><button class="btn pri" type="submit">Thêm người dùng</button><a class="btn" href="#/users">Hủy</a></div></form>` };
  if (id && !u) throw Object.assign(Error("Không có người dùng này."), { status: 404 });
  if (u) return {
    title: u.ten,
    on: {
      async save(f) { const x = Object.fromEntries(new FormData(f)); await api.editUser(u.username, { ten: x.ten, vai_tro: x.vai_tro }); toast("Đã lưu"); go("users"); },
      async reset(f) { await api.editUser(u.username, { password: new FormData(f).get("password") }); toast(`Đã đặt lại mật khẩu của ${u.ten}`); await refresh(); },
      async lock() {
        if (!u.khoa && !(await confirmBox(`Khóa tài khoản ${u.ten}?`, "Người này bị đăng xuất ngay và không vào lại được cho tới khi bạn mở khóa. Những gì họ đã làm vẫn được giữ.", "Khóa tài khoản"))) return;
        await api.editUser(u.username, { khoa: !u.khoa }); toast(u.khoa ? "Đã mở khóa" : "Đã khóa tài khoản"); await refresh();
      },
    },
    html: `<div class="stack col">${head(u.ten, `Tên đăng nhập ${esc(u.username)}. Đăng nhập gần nhất: ${when(u.lan_cuoi).toLowerCase()}.`, "", back)}${u.khoa ? note("warn", "Tài khoản này đang bị khóa.") : ""}
      <form class="stack" data-submit="save"><div class="narrow">${field("ten", "Họ tên", u.ten, { attrs: 'required maxlength="80"' })}</div>${roles(d.vai_tro, u.vai_tro)}<div><button class="btn pri" type="submit">Lưu thay đổi</button></div></form>
      ${u.username === me.username ? "" : section("Mật khẩu và truy cập", `<form class="pad narrow" data-submit="reset">${field("password", "Mật khẩu tạm mới", "", { attrs: 'required minlength="10" autocomplete="off"', hint: "Người dùng phải đổi ở lần đăng nhập tới" })}<div class="row"><button class="btn" type="submit">Đặt lại mật khẩu</button><button type="button" class="btn ${u.khoa ? "" : "danger"}" data-act="lock">${u.khoa ? "Mở khóa tài khoản" : "Khóa tài khoản"}</button></div></form>`)}</div>` };
  return {
    title: "Người dùng",
    html: `<div class="stack">${head("Người dùng", "Mỗi người một tài khoản, để mọi lựa chọn trong gói thầu đều ghi rõ ai làm.", '<a class="btn" href="#/users/log">Nhật ký hệ thống</a><a class="btn pri" href="#/users/new">Thêm người dùng</a>')}
      <div class="scroll"><table><thead><tr><th>Họ tên</th><th>Vai trò</th><th>Đăng nhập gần nhất</th><th>Trạng thái</th></tr></thead><tbody>${d.nguoi.map((x) => `<tr class="go" data-href="#/users/${x.username}"><td><a class="title" href="#/users/${x.username}">${esc(x.ten)}</a><div class="mut">${esc(x.username)}</div></td><td>${x.vai_tro_ten}</td><td class="nowrap">${when(x.lan_cuoi)}</td><td>${x.khoa ? chip("Đã khóa", "bad", "lock") : x.phai_doi ? chip("Chờ đổi mật khẩu", "gray", "dash") : chip("Đang dùng", "ok", "check")}</td></tr>`).join("")}</tbody></table></div></div>`,
  };
}
