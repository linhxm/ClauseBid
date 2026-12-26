// Một gói thầu: phần đầu và thẻ chuyển, nội dung từng thẻ nằm ở tệp riêng.
import { api } from "../api.js";
import { can, confirmBox, date, due, esc, note, tag, toast } from "../ui.js";
import summary from "./summary.js";
import own from "./own.js";
import ask from "./ask.js";
import images from "./images.js";
import review from "./review.js";
import capability from "./capability.js";
import clarification from "./clarification.js";
import bid from "./bid.js";
import panel from "./panel.js";
import rivals from "./rivals.js";
import changes from "./changes.js";
import history from "./history.js";

const TABS = [["", "Tổng quan", summary], ["own", "Đọc nhanh", own], ["ask", "Hỏi hồ sơ", ask], ["changes", "Bản sửa đổi", changes], ["images", "Trang ảnh", images], ["review", "Soát HSMT", review], ["capability", "Bảng đáp ứng", capability],
  ["rivals", "Đối thủ và giá", rivals], ["clarification", "Đề nghị làm rõ", clarification], ["bid", "Hồ sơ dự thầu", bid], ["panel", "Chấm thử", panel], ["history", "Nhật ký", history]];

export default async function (ctx) {
  const r = await api.report(ctx.id), g = r.goi, cur = TABS.find((t) => t[0] === (ctx.tab || "") && (t[0] !== "changes" || r.sua_doi)) || TABS[0];
  const inner = await cur[2]({ ...ctx, r });
  const photo = r.chua_doc || cur[0] === "images" || r.canh_bao.some((x) => x.includes("lấy từ ảnh"));       // chỉ hiện thẻ khi gói có trang ảnh
  const tabs = TABS.filter((t) => (t[0] !== "images" || photo) && (t[0] !== "changes" || r.sua_doi));
  const n = { images: r.chua_doc, review: r.phat_hien.length, clarification: r.phat_hien.filter((c) => c.duyet === "chấp nhận").length, bid: r.hsdt?.dem.LOI || 0 };
  const title = g.ten_goi || r.tep;
  return {
    title, mount: inner.mount, wide: inner.wide,
    on: {
      async rerun() { await api.rerun(r.id); toast("Đã soát lại gói thầu"); await ctx.refresh(); },
      async remove() {
        if (!(await confirmBox("Xóa gói thầu này?", `“${title}” cùng kết quả soát, lựa chọn duyệt và tệp đã tải lên sẽ bị xóa khỏi máy này. Không khôi phục được.`, "Xóa gói"))) return;
        await api.remove(r.id); toast("Đã xóa gói thầu"); ctx.go("packages");
      },
      ...inner.on,
    },
    html: `<div class="stack"><div><p class="crumb"><a href="#/packages">Gói thầu</a></p><div class="head"><div><h1>${esc(title)}</h1><p>${esc(g.chu_dau_tu || "Chưa rõ chủ đầu tư")}. Đóng thầu: ${date(g.dong_thau)}${g.dong_thau ? ` (${due(g.dong_thau).toLowerCase()})` : ""}.</p></div><div class="row">${r.nang_luc ? tag("fit", r.nang_luc.quyet_dinh) : ""}</div></div></div>
    ${r.can_chay_lai ? note("bad", `Kết quả này đã cũ: ${esc(r.can_chay_lai)}. ${can("package.write") ? '<button class="link" data-act="rerun">Soát lại</button>' : ""}`) : ""}
    <nav class="tabs" aria-label="Các phần của gói thầu">${tabs.map(([k, t]) => `<a href="#/packages/${r.id}${k ? "/" + k : ""}" ${k === cur[0] ? 'aria-current="page"' : ""}>${t}${n[k] ? `<small>${n[k]}</small>` : ""}</a>`).join("")}</nav>
    ${inner.html}</div>`,
  };
}
