// Mọi lời gọi máy chủ đi qua đây.
async function call(method, url, { json, form } = {}) {
  const opt = { method };
  if (json !== undefined) { opt.headers = { "Content-Type": "application/json" }; opt.body = JSON.stringify(json); }
  if (form) opt.body = form;
  let res;
  try { res = await fetch("/api/" + url, opt); } catch { throw Error("Không kết nối được máy chủ. Kiểm tra cửa sổ lệnh đang chạy BidProof."); }
  const body = await res.json().catch(() => ({}));
  if (res.status === 401 && url !== "login") dispatchEvent(new Event("signed-out"));
  if (!res.ok) throw Object.assign(Error(typeof body.detail === "string" ? body.detail : `Máy chủ báo lỗi ${res.status}`), { status: res.status });
  return body;
}
const files = (field, list) => { const f = new FormData(); for (const x of list) f.append(field, x); return f; };
const span = (e) => new URLSearchParams({ path: e.path, page: e.page, start: e.char[0], end: e.char[1] });

export const api = {
  session: () => call("GET", "session"),
  setup: (d) => call("POST", "setup", { json: d }),
  login: (d) => call("POST", "login", { json: d }),
  logout: () => call("POST", "logout"),
  password: (cu, moi) => call("POST", "password", { json: { cu, moi } }),
  users: () => call("GET", "users"),
  people: () => call("GET", "people"),
  addUser: (d) => call("POST", "users", { json: d }),
  editUser: (name, d) => call("PUT", `users/${encodeURIComponent(name)}`, { json: d }),
  status: () => call("GET", "status"),
  reports: () => call("GET", "reports"),
  report: (id) => call("GET", `reports/${id}`),
  upload: (list, goi = "") => { const d = files("files", list); if (goi) d.append("goi", goi); return call("POST", "reports", { form: d }); },
  find: () => call("GET", "find"),
  findAccuracy: () => call("GET", "find/accuracy"),
  addNotices: (file) => call("POST", "find", { form: files("file", [file]) }),
  pasteNotices: (chu) => call("POST", "find/paste", { json: { chu } }),
  dropNotices: (name) => call("DELETE", `find/${encodeURIComponent(name)}`),
  addFiles: (id, list) => call("POST", `reports/${id}/files`, { form: files("files", list) }),
  removeFile: (id, path) => call("POST", `reports/${id}/files/remove`, { json: { path } }),
  assign: (id, username) => call("PUT", `reports/${id}/assign`, { json: { username } }),
  images: (id) => call("GET", `reports/${id}/images`),
  typePage: (id, path, page, text) => call("PUT", `reports/${id}/images`, { json: { path, page, text } }),
  samples: (bo = "samples") => call("POST", `samples?bo=${bo}`),
  ask: (id, q) => call("GET", `reports/${id}/ask?${new URLSearchParams({ q })}`),
  agent: (id, write) => (write ? call("POST", `reports/${id}/agent`, { json: {} }) : call("GET", `reports/${id}/agent`)),
  agentDo: (id, muc_tieu) => call("POST", `reports/${id}/agent`, { json: { muc_tieu } }),
  own: (id) => call("GET", `reports/${id}/own`),
  matrix: (id) => call("GET", `reports/${id}/matrix`),
  mark: (id, item, xong) => call("PUT", `reports/${id}/matrix`, { json: { id: item, xong } }),
  revise: (id, file) => { const d = new FormData(); d.append("file", file); return call("POST", `reports/${id}/revise`, { form: d }); },
  plan: (bo) => call("GET", `plan?bo=${bo.join(",")}`),
  market: (f) => call("GET", `market?${new URLSearchParams(f)}`),
  accuracy: () => call("GET", "market/accuracy"),
  addMarket: (file) => { const d = new FormData(); d.append("file", file); return call("POST", "market", { form: d }); },
  dropMarket: (name) => call("DELETE", `market/${encodeURIComponent(name)}`),
  forecast: (id) => call("GET", `reports/${id}/forecast`),
  suggest: (id) => call("GET", `reports/${id}/suggest`),
  brief: (id) => call("GET", `reports/${id}/brief`),
  voice: (f) => call("POST", "voice", { form: files("file", [f]) }),
  searchLaw: (q) => call("GET", `laws/search?${new URLSearchParams({ q })}`),
  rerun: (id) => call("POST", `reports/${id}/rerun`),
  remove: (id) => call("DELETE", `reports/${id}`),
  notice: (id, d) => call("PUT", `reports/${id}/notice`, { json: d }),
  decide: (id, claim_id, value) => call("POST", `reports/${id}/decide`, { json: { claim_id, value } }),
  clarification: (id) => call("GET", `reports/${id}/clarification`),
  history: (id) => call("GET", `reports/${id}/history`),
  bid: (id, list) => call("POST", `reports/${id}/bid`, { form: files("files", list) }),
  drafts: (id, ld) => call("GET", `reports/${id}/drafts?${new URLSearchParams({ lien_danh: ld })}`),
  draftFile: (id, kind, ld) => `/api/reports/${id}/draft/${kind}.docx?${new URLSearchParams({ lien_danh: ld })}`,
  bidSamples: () => call("GET", "bid-samples"),
  bidSample: (id, names) => call("POST", `reports/${id}/bid-sample`, { json: names }),
  profile: () => call("GET", "profile"),
  saveProfile: (p) => call("PUT", "profile", { json: p }),
  readLaw: (file) => call("POST", "laws/read", { form: files("file", [file]) }),
  saveLaw: (d) => call("POST", "laws", { json: d }),
  removeLaw: (id) => call("POST", "laws/remove", { json: { id } }),
  article: (id, dieu) => call("GET", `laws/article?${new URLSearchParams({ id, dieu })}`),
  unlock: (id) => call("POST", `rules/${id}/unlock`),
  switchRule: (id, bat) => call("POST", `rules/${id}/switch`, { json: { bat } }),
  tryRule: (f) => call("POST", "rules/try", { json: f }),
  draftRule: (f) => call("POST", "rules/draft", { json: f }),
  dropDraft: (id) => call("DELETE", `rules/draft/${id}`),
  approveRule: (id) => call("POST", `rules/draft/${id}/approve`),
  page: (id, e) => call("GET", `reports/${id}/page?${span(e)}`),
  pageImage: (id, e) => `/api/reports/${id}/page.png?${span(e)}`,
  clarificationFile: (id) => `/api/reports/${id}/clarification.docx`,
  matrixFile: (id) => `/api/reports/${id}/matrix.xlsx`,
  reportFile: (id) => `/api/reports/${id}/report.md`,
};
