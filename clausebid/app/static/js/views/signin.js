// Ba màn hình trước khi vào ứng dụng: tạo quản trị đầu tiên, đăng nhập, đổi mật khẩu tạm.
import { api } from "../api.js";
import { $, field, me } from "../ui.js";

const PW = 'required minlength="10" maxlength="200"';
const form = (title, text, body, button) => `<div class="gate"><p class="brand"><img src="/static/logo.svg" alt=""><span>ClauseBid</span></p><h1>${title}</h1>${text ? `<p class="mut">${text}</p>` : ""}
  <form data-submit="go">${body}<p class="err" id="err" role="alert" hidden></p><button class="btn pri" type="submit">${button}</button></form></div>`;

export default async function ({ start }) {
  const run = (fn) => ({ on: { async go(f) {
    const d = Object.fromEntries(new FormData(f)), err = $("#err");
    try { err.hidden = true; if ("again" in d && d.again !== d.password) throw Error("Hai lần nhập mật khẩu không giống nhau"); await fn(d); } catch (e) { err.textContent = e.message; err.hidden = false; return; }
    await start();
  } }, mount: (root) => $("input", root)?.focus() });
  if (me.phai_doi) return { title: "Đổi mật khẩu", ...run((d) => api.password(d.cu, d.password)),
    html: form("Đặt mật khẩu của bạn", "Mật khẩu hiện tại do quản trị đặt tạm. Đặt mật khẩu riêng để tiếp tục.", field("cu", "Mật khẩu tạm", "", { type: "password", attrs: 'required autocomplete="current-password"' }) + field("password", "Mật khẩu mới", "", { type: "password", attrs: PW + ' autocomplete="new-password"', hint: "Ít nhất 10 ký tự" }) + field("again", "Nhập lại mật khẩu mới", "", { type: "password", attrs: PW + ' autocomplete="new-password"' }), "Đổi mật khẩu") };
  if (me.chua_co_ai) return { title: "Tạo tài khoản quản trị", ...run((d) => api.setup(d)),
    html: form("Tạo tài khoản quản trị", "Đây là lần đầu mở ClauseBid trên máy này. Người quản trị sẽ thêm tài khoản cho những người còn lại.", field("ten", "Họ tên", "", { attrs: 'required maxlength="80" autocomplete="name"' }) + field("username", "Tên đăng nhập", "", { attrs: 'required autocomplete="username" autocapitalize="none"', hint: "Chữ không dấu, số, dấu chấm hoặc gạch ngang" }) + field("password", "Mật khẩu", "", { type: "password", attrs: PW + ' autocomplete="new-password"', hint: "Ít nhất 10 ký tự" }) + field("again", "Nhập lại mật khẩu", "", { type: "password", attrs: PW + ' autocomplete="new-password"' }), "Tạo tài khoản") };
  return { title: "Đăng nhập", ...run((d) => api.login(d)),
    html: form("Đăng nhập", "", field("username", "Tên đăng nhập", "", { attrs: 'required autocomplete="username" autocapitalize="none"' }) + field("password", "Mật khẩu", "", { type: "password", attrs: 'required autocomplete="current-password"' }), "Đăng nhập") + '<p class="gate mut">Quên mật khẩu thì nhờ người quản trị đặt lại.</p>' };
}
