import { api } from "../api.js";
import { title } from "./find.js";
import { can, chip, date, daysTo, drop, due, esc, lawName, note, tag } from "../ui.js";

/** Việc kế tiếp của một gói, và hạn của việc đó. */
export function nextStep(x) {
  const open = Object.values(x.dem).reduce((a, b) => a + b, 0) - x.so_duyet, q = x.nang_luc?.quyet_dinh, ask = daysTo(x.han.han_lam_ro);
  if (x.can_chay_lai) return ["Soát lại vì quy định hoặc luật kiểm đã đổi", x.goi.dong_thau, ""];
  if (x.chua_doc) return [`Đọc ${x.chua_doc} trang ảnh chưa được kiểm`, x.goi.dong_thau, "images"];
  if (x.thieu.length) return ["Bổ sung thông tin còn thiếu của gói thầu", x.goi.dong_thau, ""];
  if (q === "KHONG_NEN") return ["Cân nhắc bỏ qua gói này", x.goi.dong_thau, "capability"];
  if (open > 0 && ask !== null && ask >= 0) return [`Duyệt ${open} phát hiện để kịp gửi đề nghị làm rõ`, x.han.han_lam_ro, "review"];
  if (!x.hsdt) return ["Kiểm hồ sơ dự thầu trước khi nộp", x.goi.dong_thau, "bid"];
  if (x.hsdt === "CHUA_NEN_NOP") return ["Sửa lỗi trong hồ sơ dự thầu", x.goi.dong_thau, "bid"];
  return ["Xem lại lần cuối rồi nộp", x.goi.dong_thau, "bid"];
}
export const uploadHandlers = (go) => ({
  async hsmt(_, files) {
    const r = await api.upload(files); go(`packages/${r.id}`);
  },
  async samples() { await api.samples(); go("packages"); },
  async real() { await api.samples("public"); go("packages"); },
});
export const hsmtDrop = (withSamples) => (!can("package.write") ? "" : drop("hsmt", "Thêm hồ sơ mời thầu", "Kéo tệp vào đây hoặc chọn tệp, mỗi lần một gói thầu. Có hồ sơ dự thầu thì thả cùng, Trợ lý tự tách và kiểm luôn. Nhận PDF, Word, Excel, CSV và ảnh, kể cả chữ viết tay. Tối đa 30 MB mỗi tệp.",
  { extra: withSamples ? '<button class="btn" data-act="samples">Nạp 5 gói mẫu</button><button class="btn" data-act="real">Nạp 7 hồ sơ thật</button>' : "" }));

export default async function ({ go }) {
  const [rows, s, tim] = await Promise.all([api.reports(), api.status(), api.find()]);
  const fresh = tim.goi.filter((x) => x.muc === "NEN_XEM").slice(0, 3);
  const news = !fresh.length ? "" : `<section class="card"><header><h2>Gói đang mời thầu hợp với công ty bạn</h2><a href="#/find">Xem mọi gói</a></header><ul class="tasks">${fresh.map((x) => `<li><a href="#/find"><span><b>${esc(title(x)[0])}</b><br><span class="mut">${esc(x.chu_dau_tu || x.noi)}</span></span><span class="right">${esc(x.ly_do.filter((r) => r.ok).at(-1)?.chu || "")}<br><span class="mut">${x.dong ? `${date(x.dong)}, ${due(x.dong).toLowerCase()}` : "Chưa rõ ngày đóng thầu"}</span></span></a></li>`).join("")}</ul></section>`;
  const law = s.sap_co_hieu_luc.map((x) => note("info", `<b>${esc(lawName(x.id))}</b> có hiệu lực từ ${date(x.tu)}, còn ${x.con_ngay} ngày. Có ${x.luat_anh_huong.length} luật kiểm cần rà lại trước mốc này. <a href="#/laws">Xem văn bản</a>`)).join("");
  const on = uploadHandlers(go);
  if (!rows.length) return { title: "Việc cần làm", on, html: `<div class="stack"><div class="head"><div><h1>Bắt đầu với một hồ sơ mời thầu</h1><p class="measure">ClauseBid tìm gói hợp với công ty, đọc hồ sơ, so với năng lực công ty, chỉ ra điều khoản cần hỏi và kiểm thư bảo lãnh trước khi bạn nộp.</p></div></div>${hsmtDrop(true)}
    <div class="card pad"><h2>Công cụ giúp bạn ba việc</h2><ol class="steps"><li><b>Chọn gói đáng làm:</b> xếp các gói đang mời thầu theo việc công ty đã làm, rồi đối chiếu doanh thu, hợp đồng, nhân sự và thiết bị với yêu cầu của hồ sơ.</li><li><b>Hỏi khi còn kịp hỏi:</b> mỗi phát hiện mở thẳng tới đoạn trích trong trang gốc.</li><li><b>Nộp không sai giấy tờ:</b> so số tiền bằng số và bằng chữ, ngày hiệu lực, bên thụ hưởng, mẫu biểu.</li></ol></div>${news}${law}</div>` };
  const live = rows.filter((x) => !x.da_dong), soon = live.filter((x) => { const n = daysTo(x.han.han_lam_ro); return n !== null && n >= 0 && n <= 7; });
  const work = live.map((x) => ({ x, s: nextStep(x) })).sort((a, b) => (a.x.nang_luc?.quyet_dinh === "KHONG_NEN") - (b.x.nang_luc?.quyet_dinh === "KHONG_NEN") || (a.s[1] || "9").localeCompare(b.s[1] || "9"));
  const stale = rows.filter((x) => x.can_chay_lai).length, bad = live.filter((x) => x.hsdt === "CHUA_NEN_NOP").length;
  const dates = live.flatMap((x) => [["Hạn gửi đề nghị làm rõ", x.han.han_lam_ro, x], ["Đóng thầu", x.goi.dong_thau, x]]).filter((d) => d[1] && daysTo(d[1]) >= 0).sort((a, b) => a[1].localeCompare(b[1])).slice(0, 5);
  return {
    title: "Việc cần làm", on,
    html: `<div class="stack"><div class="head"><div><h1>Việc cần làm</h1><p>Hôm nay ${date(s.hom_nay)}. Việc có hạn gần nhất đứng trước.</p></div><a class="btn" href="#/packages">Xem mọi gói thầu</a></div>${law}
    <div class="stats"><a href="#/packages"><b>${live.length}</b><span>gói đang mở</span></a><div class="${soon.length ? "alert" : ""}"><b>${soon.length}</b><span>gói hết hạn hỏi trong 7 ngày</span></div><div class="${bad ? "alert" : ""}"><b>${bad}</b><span>hồ sơ dự thầu còn lỗi</span></div><div class="${stale ? "alert" : ""}"><b>${stale}</b><span>gói cần chạy lại</span></div></div>
    <div class="split"><section class="card"><header><h2>Bước tiếp theo của từng gói</h2></header>${work.length ? `<ul class="tasks">${work.map(({ x, s: [text, d, tab] }) => `<li><a href="#/packages/${x.id}${tab ? "/" + tab : ""}"><span><b>${esc(text)}</b><br><span class="mut">${esc(x.goi.ten_goi || x.tep)}</span></span><span class="right">${x.nang_luc ? tag("fit", x.nang_luc.quyet_dinh) : chip("Chưa đánh giá")}<br><span class="mut">${d ? `${date(d)}, ${due(d).toLowerCase()}` : "Chưa rõ hạn"}</span></span></a></li>`).join("")}</ul>` : '<p class="pad mut">Mọi gói đã đóng thầu.</p>'}</section>
    <section class="card"><header><h2>Các mốc sắp tới</h2></header>${dates.length ? `<ul class="tasks">${dates.map(([k, d, x]) => `<li><a href="#/packages/${x.id}"><span><b>${k}</b><br><span class="mut">${esc(x.goi.ten_goi || x.tep)}</span></span><span class="right">${date(d)}<br><span class="mut">${due(d)}</span></span></a></li>`).join("")}</ul>` : '<p class="pad mut">Chưa có mốc nào. Điền ngày đóng thầu trong từng gói để công cụ tính hạn.</p>'}</section></div>
    ${news}
    ${hsmtDrop(false)}</div>`,
  };
}
