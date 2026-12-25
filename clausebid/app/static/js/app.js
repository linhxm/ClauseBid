// Điểm vào: định tuyến theo hash, thanh điều hướng, và chuyển sự kiện cho màn hình đang mở.
import { api } from "./api.js";
import { $, $$, busy, can, esc, icon, me, setToday, toast } from "./ui.js";
import overview from "./views/overview.js";
import find from "./views/find.js";
import packages from "./views/packages.js";
import workspace from "./views/workspace.js";
import plan from "./views/plan.js";
import market from "./views/market.js";
import profile from "./views/profile.js";
import laws from "./views/laws.js";
import rules from "./views/rules.js";
import guide from "./views/guide.js";
import users from "./views/users.js";
import account from "./views/account.js";
import signin from "./views/signin.js";

const NAV = [["", "home", "Việc cần làm"], ["find", "search", "Tìm gói"], ["packages", "list", "Gói thầu"], ["plan", "cal", "Kế hoạch"], ["market", "chart", "Thị trường"], ["profile", "building", "Hồ sơ năng lực"], null,
  ["laws", "law", "Văn bản pháp luật"], ["rules", "rules", "Luật kiểm"], ["users", "user", "Người dùng", "user.manage"], ["guide", "help", "Hướng dẫn"]];
const VIEWS = { "": overview, find, packages, plan, market, profile, laws, rules, guide, users, account };
const main = $("#main");
let view = null, ticket = 0, count = 0;

function parse() {
  const [section = "", id, tab] = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  return { section, id, tab };
}
export const go = (path) => { const h = "#/" + path; if (location.hash === h) render(); else location.hash = h; };

function nav(section) {
  $("#nav").innerHTML = NAV.filter((x) => !x?.[3] || can(x[3])).map((x) => (x ? `<a href="#/${x[0]}" ${x[0] === section ? 'aria-current="page"' : ""}>${icon(x[1])}<span>${x[2]}</span>${x[0] === "packages" ? `<span class="count" id="n-packages">${count || ""}</span>` : ""}</a>` : "<hr>")).join("");
  $("#who").innerHTML = !me.dang_nhap ? "" : `<a href="#/account" ${section === "account" ? 'aria-current="page"' : ""}><b>${esc(me.ten)}</b>${esc(me.vai_tro_ten)}</a>`;
  api.reports().then((rows) => { count = rows.length; const n = $("#n-packages"); if (n) n.textContent = count || ""; }).catch(() => {});
}

/** Vẽ lại màn hình theo địa chỉ. keep=true thì giữ vị trí cuộn, dùng sau khi lưu. */
export async function render(keep = false) {
  const mine = ++ticket, r = parse(), y = scrollY;
  const out = !(me.username && !me.phai_doi);
  const make = out ? signin : r.section === "packages" && r.id ? workspace : (r.section !== "account" || me.dang_nhap) && VIEWS[r.section] || overview;
  document.body.classList.toggle("bare", out);          // out phải là true hay false: toggle nhận undefined sẽ tự lật
  if (!out) nav(r.section);
  if (!keep) main.innerHTML = '<p class="load">Đang tải…</p>';
  try {
    const next = await make({ ...r, go, start, refresh: () => render(true) });
    if (mine !== ticket) return;                    // người dùng đã sang màn hình khác
    view = next; main.innerHTML = next.html; main.className = next.wide ? "wide" : ""; document.title = `${next.title} - ClauseBid`;
    next.mount?.(main);
    scrollTo(0, keep ? y : 0);
    if (!keep) main.focus({ preventScroll: true });
  } catch (e) {
    if (mine !== ticket || e.status === 401) return;
    view = null;
    main.innerHTML = `<div class="card empty"><h1>${e.status === 404 ? "Không tìm thấy" : "Không tải được màn hình"}</h1><p>${esc(e.message)}</p><a class="btn" href="#/">Về trang Việc cần làm</a></div>`;
  }
}

main.addEventListener("click", (ev) => {
  const el = ev.target.closest("[data-act]");
  if (el && main.contains(el)) {
    if (el.dataset.act === "pick") return $("#" + el.dataset.for).click();
    const fn = view?.on?.[el.dataset.act];
    return fn && busy(el.matches("button") ? el : null, () => fn(el, ev));
  }
  const row = ev.target.closest("tr[data-href]");       // cả hàng bấm được, trừ khi bấm vào nút hay liên kết
  if (row && !ev.target.closest("a,button,input,select") && !String(getSelection())) location.hash = row.dataset.href;
});
main.addEventListener("submit", (ev) => {
  const f = ev.target.closest("form[data-submit]"); if (!f) return;
  ev.preventDefault(); busy($("[type=submit]", f), () => view?.on?.[f.dataset.submit]?.(f, ev));
});
const changed = (ev) => {
  const el = ev.target.closest("[data-change]"); if (!el || (el.type === "file" && !el.files.length)) return;
  const btn = el.type === "file" ? $(`[data-for="${el.id}"]`) : null;
  busy(btn, async () => { await view?.on?.[el.dataset.change]?.(el, el.type === "file" ? [...el.files] : ev); if (el.type === "file") el.value = ""; });
};
main.addEventListener("change", changed);
main.addEventListener("input", (ev) => { const el = ev.target.closest("[data-input]"); if (el) view?.on?.[el.dataset.input]?.(el, ev); });

for (const type of ["dragover", "dragleave", "drop"]) {
  document.addEventListener(type, (ev) => {
    if (type !== "dragleave") ev.preventDefault();      // thả trượt ra ngoài thì trình duyệt không được mở tệp
    $$(".drop.over").forEach((x) => x.classList.remove("over"));
    const zone = ev.target.closest?.("[data-drop]"); if (!zone) return;
    if (type === "dragover") zone.classList.add("over");
    if (type === "drop" && ev.dataTransfer.files.length) busy($(`[data-for="${zone.dataset.drop}"]`), () => view?.on?.[zone.dataset.drop]?.(zone, [...ev.dataTransfer.files]));
  });
}
$("#menu").addEventListener("click", () => $("#menu").setAttribute("aria-expanded", $("#side").classList.toggle("open")));
addEventListener("hashchange", () => { $("#side").classList.remove("open"); $("#menu").setAttribute("aria-expanded", "false"); render(); });

async function start() {
  for (const k of Object.keys(me)) delete me[k];
  const s = await api.session();
  Object.assign(me, s.nguoi || {}, { chua_co_ai: s.chua_co_ai, dang_nhap: s.dang_nhap });
  if (me.username && !me.phai_doi) {
    const st = await api.status(); setToday(st.hom_nay);
    $("#mode").innerHTML = st.co_mo_hinh ? "<b>Đang dùng mô hình VNPT</b>Chữ gửi đi đã che họ tên, số định danh, điện thoại. Ảnh trang quét thì chưa che được." : "<b>Chế độ ngoại tuyến</b>Chưa gọi mô hình VNPT. Không dữ liệu nào rời máy này.";
  }
  await render();
}
addEventListener("signed-out", () => { if (me.username) { toast("Phiên đăng nhập đã hết", true); start(); } });
start().catch((e) => { main.innerHTML = `<p class="load">${esc(e.message)}</p>`; });
