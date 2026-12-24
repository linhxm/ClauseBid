import { api } from "../api.js";
import { esc, facts, field, head, me, section, toast } from "../ui.js";

export default async function ({ start, refresh }) {
  const s = await api.status(), pw = { type: "password", attrs: 'required minlength="10" autocomplete="new-password"' };
  return {
    title: "Tài khoản",
    on: {
      async out() { await api.logout(); location.hash = "#/"; await start(); },
      async save(f) {
        const d = Object.fromEntries(new FormData(f)); if (d.moi !== d.again) throw Error("Hai lần nhập mật khẩu không giống nhau");
        await api.password(d.cu, d.moi); toast("Đã đổi mật khẩu. Các máy khác đã bị đăng xuất."); await refresh();
      },
    },
    html: `<div class="stack col">${head(me.ten, "", '<button class="btn" data-act="out">Đăng xuất</button>')}
      ${facts([["Tên đăng nhập", esc(me.username)], ["Vai trò", esc(me.vai_tro_ten)], ["Chế độ đọc hồ sơ", s.co_mo_hinh ? "Dùng mô hình VNPT, nội dung điều khoản được gửi tới gateway" : "Ngoại tuyến, chưa gọi mô hình VNPT"]])}
      ${section("Đổi mật khẩu", `<form class="pad narrow" data-submit="save">${field("cu", "Mật khẩu hiện tại", "", { type: "password", attrs: 'required autocomplete="current-password"' })}${field("moi", "Mật khẩu mới", "", { ...pw, hint: "Ít nhất 10 ký tự" })}${field("again", "Nhập lại mật khẩu mới", "", pw)}<div><button class="btn pri" type="submit">Đổi mật khẩu</button></div></form>`)}</div>`,
  };
}
