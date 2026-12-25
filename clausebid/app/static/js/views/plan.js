// Kế hoạch: các gói đang mở đặt cạnh nhau, chỗ nào trùng người trùng máy, và nên theo gói nào cùng lúc.
import { api } from "../api.js";
import { chip, date, due, esc, head, note, section, shortMoney } from "../ui.js";

const off = new Set();
export default async function ({ refresh }) {
  const d = await api.plan([...off]), rows = d.goi, name = Object.fromEntries(rows.map((x) => [x.id, x.ten]));
  if (!rows.length) return { title: "Kế hoạch", html: `<div class="stack">${head("Kế hoạch")}<div class="card empty"><h2>Chưa có gói nào đang mở</h2><p>Thêm hồ sơ mời thầu và điền ngày đóng thầu để xếp lịch các gói cạnh nhau.</p><a class="btn" href="#/packages">Mở danh sách gói thầu</a></div></div>` };
  const t0 = Math.min(...rows.map((x) => +new Date(x.tu))), t1 = Math.max(...rows.map((x) => +new Date(x.den))), at = (s) => (100 * (new Date(s) - t0)) / (t1 - t0);
  const ticks = []; for (let q = new Date(t0), i = 0; +q <= t1 && i < 40; i += 1) { q = new Date(q.getFullYear(), Math.floor(q.getMonth() / 3) * 3 + 3, 1); if (+q <= t1) ticks.push(q); }
  const step = Math.ceil(ticks.length / 6) || 1, axis = ticks.filter((_, i) => i % step === 0).map((q) => `<i style="left:${at(q)}%">${q.getMonth() + 1}/${q.getFullYear()}</i>`).join("");
  const state = (x) => x.bo ? chip("Đã bỏ chọn") : d.chon.includes(x.id) ? chip("Nên theo", "ok", "check") : x.quyet_dinh === "KHONG_NEN" ? chip("Không nên dự", "bad", "cross") : x.thieu.length ? chip("Thiếu nguồn lực", "warn", "warn") : chip("Trùng nguồn lực", "warn", "warn");
  const moc = rows.filter((x) => !x.bo).flatMap((x) => x.moc.map((m) => ({ ...m, goi: x }))).filter((m) => !due(m.ngay).startsWith("Đã")).sort((a, b) => a.ngay.localeCompare(b.ngay)).slice(0, 12);
  return {
    title: "Kế hoạch",
    on: { async pick(el) { el.checked ? off.delete(el.value) : off.add(el.value); await refresh(); } },
    html: `<div class="stack">${head("Kế hoạch", "Các gói đang mở đặt cạnh nhau. Bỏ chọn gói bạn không theo để xem lại.", '<a class="btn" href="/api/plan.ics">Đưa lịch vào điện thoại</a>')}
    ${d.xung_dot.length ? note("warn", `<b>Làm hết cùng lúc thì thiếu ${d.xung_dot.length} nguồn lực.</b> Nhân sự kê trùng thời gian ở gói khác có thể bị đánh giá không đạt.`) : note("ok", "<b>Các gói đang chọn không tranh nhau nhân sự hay thiết bị.</b>")}
    ${section("Thời gian thực hiện dự kiến", `<ul class="gantt">${rows.map((x) => `<li class="${d.chon.includes(x.id) ? "on" : ""}"><label class="c"><input type="checkbox" data-change="pick" value="${x.id}" ${x.bo ? "" : "checked"}><span><b>${esc(x.ten)}</b><br><span class="mut">${shortMoney(x.gia)}${x.thieu.length ? `, thiếu ${x.thieu.map((n) => `${n.can - n.co} ${esc(n.ten)}`).join(", ")}` : ""}</span></span></label><div class="lane"><span style="left:${at(x.tu)}%;width:${Math.max(1, at(x.den) - at(x.tu))}%" title="${date(x.tu)} đến ${date(x.den)}"></span></div><span class="right">${state(x)}</span></li>`).join("")}<li class="axis" aria-hidden="true"><span></span><div class="lane">${axis}</div><span></span></li></ul>
      <p class="sm mut">Tính từ ngày đóng thầu.${rows.some((x) => x.uoc) ? ` Có ${rows.filter((x) => x.uoc).length} gói chưa rõ thời gian thực hiện, tạm tính 12 tháng.` : ""}${d.chua_ro.length ? ` ${d.chua_ro.length} gói chưa có ngày đóng thầu nên chưa xếp được.` : ""}</p>`)}
    <div class="split even">${section("Nên theo cùng lúc", d.chon.length ? `<ul class="tasks">${d.chon.map((k) => { const x = rows.find((g) => g.id === k); return `<li><a href="#/packages/${k}"><span><b>${esc(x.ten)}</b></span><span class="right">${shortMoney(x.gia)}</span></a></li>`; }).join("")}</ul><p class="mut" style="margin-top:10px">Tổng ${shortMoney(d.tong_gia)}. ${d.tim_het ? "Đây là nhóm có tổng giá gói lớn nhất mà công ty đủ người và máy, đã thử mọi cách ghép." : "Nhiều gói nên chỉ ghép dần từ gói lớn nhất, chưa chắc là nhóm tốt nhất."}</p>` : '<p class="mut" style="padding:12px 0">Chưa có gói nào công ty đủ người và máy để theo.</p>')}
    ${section("Nguồn lực bị trùng", d.xung_dot.length ? `<table><thead><tr><th>Nguồn lực</th><th class="num">Cần</th><th class="num">Đang có</th></tr></thead><tbody>${d.xung_dot.map((x) => `<tr><td><b>${esc(x.ten)}</b><div class="mut">${x.goi.map((g) => esc(name[g])).join("; ")}</div></td><td class="num">${x.can}</td><td class="num">${x.co}</td></tr>`).join("")}</tbody></table>` : '<p class="mut" style="padding:12px 0">Không có nguồn lực nào bị trùng.</p>')}</div>
    ${section("Mốc sắp tới", moc.length ? `<ul class="tasks">${moc.map((m) => `<li><a href="#/packages/${m.goi.id}"><span><b>${esc(m.ten)}</b>${m.luat ? "" : ' <span class="mut">(gợi ý)</span>'}<br><span class="mut">${esc(m.goi.ten)}</span></span><span class="right">${date(m.ngay)}<br><span class="mut">${due(m.ngay)}</span></span></a></li>`).join("")}</ul>` : '<p class="mut" style="padding:12px 0">Không còn mốc nào.</p>')}</div>`,
  };
}
