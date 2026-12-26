// Chấm thử: đi theo bốn vòng của tổ chuyên gia, cho biết hồ sơ dừng ở đâu, lỗi nào hết cách sau đóng thầu, và hỏi liên danh với ai.
import { api } from "../api.js";
import { can, chip, esc, note, section, shortMoney, tag, toast } from "../ui.js";
import { pct, source } from "./market.js";
import { openViewer, viewerBox } from "./viewer.js";

const mem = {};
export default async function ({ id, refresh }) {
  const d = await api.panel(id), w = can("package.write"), t = d.tu_thu, a = d.doi_tac;
  const all = d.vong.flatMap((v, i) => v.diem.map((p, j) => ({ ...p, key: `${i}.${j}` }))), hard = all.filter((p) => p.cuu === "TRUOC").length;
  if (!all.some((p) => p.key === mem[id])) mem[id] = all.find((p) => p.evidence.length)?.key;
  const at = d.vong.findIndex((v) => v.id === d.dung);
  const round = (v, i) => section(`Vòng ${i + 1}. ${v.ten}`, v.diem.length ? `<ul class="need">${v.diem.map((p, j) => { const k = `${i}.${j}`; return `<li class="${k === mem[id] ? "sel" : ""}"><span></span><button data-act="see" data-key="${k}"><span><b>${esc(p.ten)}</b></span><span>${esc(p.vi_sao)}</span>${p.cuu_chu ? `<span class="mut">${esc(p.cuu_chu)}. ${esc(p.can_cu)}</span>` : ""}${p.sua ? `<span class="mut">Cần làm: ${esc(p.sua)}</span>` : ""}</button><span class="right">${tag("point", p.muc)}${p.evidence[0] ? `<br><span class="mut">trang ${p.evidence[0].page}</span>` : ""}</span></li>`; }).join("")}</ul>` : `<p class="mut" style="padding:12px 0">${esc(v.thieu || "Không thấy điểm trừ trong phạm vi kiểm.")}</p>`, tag("round", v.ket));
  const why = (x) => [x.mot_minh && `Trúng một mình ${x.mot_minh} gói đủ cỡ`, x.lien_danh && `${x.lien_danh} gói trong liên danh`, x.noi && `từng làm ở ${a.noi}`].filter(Boolean).join(", ");
  return {
    on: {
      see(el) { mem[id] = el.dataset.key; document.querySelectorAll(".need .sel").forEach((x) => x.classList.remove("sel")); el.closest("li").classList.add("sel"); openViewer(id, all.find((p) => p.key === mem[id]).evidence); },
      async try() { const r = await api.selftest(id); toast(`Bộ kiểm nêu ra ${r.bat} trên ${r.cai} lỗi cài vào`); await refresh(); },
    },
    mount: () => {
      if (mem[id]) openViewer(id, all.find((p) => p.key === mem[id]).evidence);
      const box = document.querySelector("#ally-accuracy");          // phép thử lại mất vài giây ở lần đầu nên điền sau, không bắt người dùng chờ
      if (box) api.allyAccuracy().then((x) => { if (x.goi_y) box.textContent = `Thử lại trên ${x.so_goi} gói đã có kết quả, mỗi gói chỉ dùng dữ liệu công bố trước đó: ${pct(x.ty_le)} đơn vị được gợi ý về sau trúng tiếp gói đủ cỡ, so với ${pct(x.du_co)} nếu chọn ngẫu nhiên trong các đơn vị từng trúng gói đủ cỡ.`; }).catch(() => {});
    },
    html: `${note(at < 0 ? "info" : "bad", `<b>${esc(d.tom_tat)}</b>${hard ? ` ${hard} điểm chỉ sửa được trước khi đóng thầu.` : ""}`)}
      <div class="stats">${d.vong.map((v, i) => `<div class="${i === at ? "alert" : ""}"><b>${i + 1}. ${esc(v.ten)}</b><span>${i === at ? chip("Hồ sơ dừng ở đây", "bad", "cross") : tag("round", v.ket)}${at >= 0 && i > at ? "<br>Chấm trước, dù hồ sơ chưa tới vòng này" : ""}</span></div>`).join("")}</div>
      <div class="review"><div class="stack">${d.vong.map(round).join("")}<p class="sm mut">Trình tự theo Điều 32 Nghị định 214/2025/NĐ-CP, dừng ở vòng nào thì không chấm vòng sau. Đây là phép kiểm trên những gì công cụ đọc được, không phải kết quả đánh giá và không phải xác suất trúng thầu.</p></div>${viewerBox}</div>
      ${a ? section("Đơn vị có thể hỏi liên danh", `<p class="mut measure" style="padding-top:12px">${a.thieu.map(esc).join(". ")}. Các đơn vị dưới đây từng trúng gói cùng lĩnh vực từ ${shortMoney(a.muc)} trở lên, tức đã được một tổ chuyên gia khác chấm đạt ở cỡ gói đó.</p>
        ${a.don_vi.length ? `<div class="scroll"><table><thead><tr><th>Đơn vị</th><th>Vì sao</th><th>Gói đã trúng</th></tr></thead><tbody>${a.don_vi.map((x) => `<tr><td><b>${esc(x.ten)}</b></td><td>${esc(why(x))}</td><td>${x.goi.map((g) => `<div>${esc(g.ten_goi)}, ${esc([g.chu_dau_tu, g.noi].filter((x, i, a) => x && !(i && a[0].includes(x))).join(", "))}, ${shortMoney(g.gia_goi)}. ${source(g)}</div>`).join("")}</td></tr>`).join("")}</tbody></table></div>` : '<p class="mut">Chưa có đơn vị nào trong dữ liệu đủ cỡ. Thêm bảng kết quả ở trang Đối thủ và giá.</p>'}
        <p style="padding-top:12px"><b>Trước khi chọn, hỏi rõ:</b></p><ul class="ex">${a.can_hoi.map((x) => `<li>${esc(x)}.</li>`).join("")}</ul>
        <p class="sm mut" id="ally-accuracy"></p>`) : ""}
      ${section("Thử bộ kiểm trên chính thư bảo lãnh này", `<p class="mut measure" style="padding-top:12px">Công cụ cài từng lỗi vào bản sao của thư: bỏ một chữ, đổi một con số, sai một dấu trong tên. Sau đó chạy lại bộ kiểm để biết câu “không thấy lỗi” đáng tin tới đâu với đúng thư này. Thư gốc không bị đụng tới.</p>
        ${t ? `${note(t.sot.length || t.bao_nham.length ? "warn" : "ok", `<b>Nêu ra ${t.bat} trên ${t.cai} lỗi cài vào.</b> Báo nhầm ${t.bao_nham.length} trên ${t.vo_hai} cách viết vô hại.${t.sot.length ? ` Chưa nhận ra: ${t.sot.slice(0, 6).map(esc).join("; ")}.` : ""}`)}<div class="scroll"><table><thead><tr><th>Loại lỗi cài vào</th><th class="num">Số lỗi</th><th class="num">Báo lỗi</th><th class="num">Chuyển người xem</th><th class="num">Không nhận ra</th></tr></thead><tbody>${t.nhom.map((g) => `<tr><td>${esc(g.nhom)}</td><td class="num">${g.cai}</td><td class="num">${g.loi}</td><td class="num">${g.xem}</td><td class="num">${g.cai - g.loi - g.xem}</td></tr>`).join("")}</tbody></table></div><p class="sm mut">Phép thử chỉ nói về các loại lỗi trong bảng. Chữ ký, con dấu và thẩm quyền người ký vẫn phải do người xác nhận.</p>` : '<p class="mut">Chưa thử lần nào. Cần một thư bảo lãnh ở thẻ Hồ sơ dự thầu.</p>'}
        ${w ? `<div class="row" style="padding:12px 0"><button class="btn" data-act="try">${t ? "Thử lại" : "Thử ngay"}</button></div>` : ""}`)}`,
  };
}
