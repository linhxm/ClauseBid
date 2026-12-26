"""Máy chủ cục bộ cho ClauseBid. Chạy: python -m clausebid.app"""
from __future__ import annotations

import asyncio
import datetime as dt
import io
import json
import os
import re
import shutil
import uuid
from pathlib import Path
from urllib.parse import quote, urlsplit

from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..core import vnpt
from ..core.textvi import nfc
from ..core.trace import ACTOR
from ..tender import ally, ask, draft, feed, find, ingest, laws, market, matrix, plan, report, rules
from ..tender.pipeline import Service, replace_file
from .auth import COOKIE, HOURS, PERMS, ROLES, AuthError, Users, can

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
MAX = 30 * 1024 * 1024
LOCAL = {"127.0.0.1", "::1", "testclient"}
LOGIN = os.getenv("CLAUSEBID_LOGIN") == "1"          # mặc định tắt: một người dùng, trên chính máy này
SOLO = {"username": "", "ten": "người dùng", "vai_tro": "approver", "phai_doi": False}

app = FastAPI(title="ClauseBid", docs_url=None, redoc_url=None, openapi_url=None)
svc = Service()
users = Users(svc.var)


def profile() -> dict:
    p = svc.var / "nang-luc.json"
    return json.loads((p if p.is_file() else ROOT / "data/profiles/sample-company.json").read_text(encoding="utf-8"))


def fetch(rid: str) -> dict:
    try:
        return svc.get(rid)
    except KeyError:
        raise HTTPException(404, "Không tìm thấy hồ sơ này") from None


async def keep(f: UploadFile) -> Path:
    name = Path(f.filename or "tep").name
    if (ext := Path(name).suffix.lower()) not in ingest.SUFFIXES:
        raise HTTPException(415, f"{name}: {ingest.SAVE_AS.get(ext, 'chỉ nhận PDF, Word, Excel, CSV, TXT hoặc ảnh')}")
    data = await f.read(MAX + 1)
    if len(data) > MAX:
        raise HTTPException(413, "Tệp lớn hơn 30 MB")
    folder = svc.var / "files" / uuid.uuid4().hex[:8]
    folder.mkdir(parents=True)
    p = folder / re.sub(r"[^\w.\- ]", "_", name)
    p.write_bytes(data)
    return p


async def guarded(fn, *a, **k):
    """Tệp hỏng hay định dạng lạ thì báo rõ cho người dùng, không trả lỗi 500 trống."""
    try:
        return await run_in_threadpool(fn, *a, **k)
    except KeyError as e:
        raise HTTPException(404, f"Không tìm thấy {e}") from None
    except (ValueError, RuntimeError, OSError, SyntaxError) as e:
        raise HTTPException(422, f"Không đọc được tệp: {e}") from None


def me(request: Request) -> dict:
    return request.state.user


def need(perm: str):
    """Mọi lệnh ghi phải khai quyền của nó. test_app kiểm rằng không đường nào quên."""
    def check(request: Request) -> None:
        if not can(request.state.user, perm):
            raise HTTPException(403, f"Tài khoản của bạn không có quyền này: {PERMS[perm].lower()}")
    check.perm = perm
    return Depends(check)


OPEN = {("GET", "/api/session"), ("POST", "/api/login"), ("POST", "/api/setup")}
ACCOUNT = {"/api/login", "/api/setup", "/api/logout", "/api/password"}


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.middleware("http")
async def guard(request: Request, call_next):
    """Chưa đăng nhập thì không đọc được gì ngoài vỏ giao diện. Lệnh ghi phải tới từ chính trang này."""
    path, user = request.url.path, users.who(request.cookies.get(COOKIE)) if LOGIN else SOLO
    request.state.user = user
    if not LOGIN:       # không có mật khẩu thì chỉ máy này được vào, kể cả khi trang lạ trỏ tên miền của nó về đây
        host = urlsplit(f"//{request.headers.get('host', '')}").hostname
        if not request.client or request.client.host not in LOCAL or host not in {"127.0.0.1", "localhost", "::1", "testserver"}:
            return JSONResponse({"detail": "Đăng nhập đang tắt nên chỉ mở được trên máy đang chạy ClauseBid"}, 403)
        if path in ACCOUNT:
            return JSONResponse({"detail": "Đăng nhập đang tắt"}, 404)
    if path.startswith("/api/"):
        origin = request.headers.get("origin")
        if request.method != "GET" and origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Yêu cầu không tới từ trang ClauseBid"}, 403)
        if (request.method, path) not in OPEN:
            if not user:
                return JSONResponse({"detail": "Phiên đăng nhập đã hết. Đăng nhập lại để tiếp tục."}, 401)
            if user["phai_doi"] and path not in ("/api/password", "/api/logout"):
                return JSONResponse({"detail": "Đổi mật khẩu trước khi tiếp tục"}, 403)
    if user and LOGIN:
        ACTOR.set(f"{user['ten']} ({user['username']})")
    r = await call_next(request)
    r.headers.setdefault("Cache-Control", "no-store" if path.startswith("/api/") else "no-cache")       # để sửa giao diện hay dữ liệu là thấy ngay
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "same-origin"
    r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return r


@app.get("/")
def index():
    return FileResponse(HERE / "static/index.html")


# ---------- phiên đăng nhập ----------
def signed_in(token: str) -> JSONResponse:
    u = users.public(users.who(token))
    r = JSONResponse({"nguoi": u})
    r.set_cookie(COOKIE, token, max_age=HOURS * 3600, httponly=True, samesite="strict", secure=os.getenv("CLAUSEBID_HTTPS") == "1")
    return r


def tried(fn, *a, **k):
    try:
        return fn(*a, **k)
    except AuthError as e:
        raise HTTPException(422, str(e)) from None
    except KeyError:
        raise HTTPException(404, "Không có người dùng này") from None


class Login(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=200)


class NewUser(Login):
    ten: str = Field(max_length=80)
    vai_tro: str = "staff"


@app.get("/api/session")
def session(request: Request):
    if not LOGIN:
        return {"dang_nhap": False, "nguoi": {"username": "local", "phai_doi": False, "quyen": sorted(ROLES[SOLO["vai_tro"]][1])}, "chua_co_ai": False}
    u = request.state.user
    return {"dang_nhap": True, "nguoi": users.public(u) if u else None, "chua_co_ai": not users.rows}


@app.post("/api/setup")
def setup(request: Request, d: NewUser):
    if not request.client or request.client.host not in LOCAL:
        raise HTTPException(403, "Tài khoản quản trị đầu tiên phải tạo trên chính máy đang chạy ClauseBid")
    u = tried(users.setup, d.username, d.ten, d.password)
    svc.audit("tao_quan_tri", tai_khoan=u["username"])
    return signed_in(users.start(u["username"]))


@app.post("/api/login")
def login(request: Request, d: Login):
    try:
        token = users.login(d.username, d.password, request.client.host if request.client else "")
    except AuthError as e:
        svc.audit("dang_nhap_hong", tai_khoan=d.username[:32])
        raise HTTPException(401, str(e)) from None
    svc.audit("dang_nhap", tai_khoan=d.username.strip().lower())
    return signed_in(token)


@app.post("/api/logout")
def logout(request: Request):
    users.end(request.cookies.get(COOKIE))
    r = JSONResponse({})
    r.delete_cookie(COOKIE)
    return r


class Password(BaseModel):
    cu: str = Field(max_length=200)
    moi: str = Field(max_length=200)


@app.post("/api/password")
def password(request: Request, d: Password):
    tried(users.change_password, me(request)["username"], d.cu, d.moi, request.cookies.get(COOKIE, ""))
    svc.audit("doi_mat_khau")
    return {}


# ---------- quản lý người dùng ----------
@app.get("/api/users", dependencies=[need("user.manage")])
def list_users():
    return {"nguoi": users.list(), "vai_tro": [{"id": k, "ten": t} for k, (t, _) in ROLES.items()], "nhat_ky": svc.audit_log()}


@app.get("/api/people")
def people():
    """Tên để chọn người phụ trách. Ai đăng nhập cũng xem được, nên không kèm vai trò hay lần đăng nhập."""
    return [{"username": u["username"], "ten": u["ten"]} for u in (users.list() if LOGIN else []) if not u["khoa"] and "package.write" in u["quyen"]]


@app.post("/api/users", dependencies=[need("user.manage")])
def add_user(d: NewUser):
    u = tried(users.create, d.username, d.ten, d.vai_tro, d.password)
    svc.audit("them_nguoi", tai_khoan=u["username"], vai_tro=u["vai_tro"])
    return u


class UserEdit(BaseModel):
    ten: str | None = Field(None, max_length=80)
    vai_tro: str | None = None
    khoa: bool | None = None
    password: str | None = Field(None, max_length=200)


@app.put("/api/users/{username}", dependencies=[need("user.manage")])
def edit_user(request: Request, username: str, d: UserEdit):
    if username == me(request)["username"] and (d.khoa or d.password):
        raise HTTPException(422, "Không tự khóa hay tự đặt lại mật khẩu ở đây. Dùng mục Đổi mật khẩu")
    u = tried(users.update, username, **d.model_dump())
    svc.audit("sua_nguoi", tai_khoan=username, doi=[k for k, v in d.model_dump().items() if v is not None])
    return u


# ---------- trạng thái chung ----------
def rule_view(r: rules.Rule) -> dict:
    return {"id": r.id, "ten": r.ten, "version": r.version, "can_cu": r.can_cu, "khoa": svc.state["khoa"].get(r.id), "tat": svc.state["tat"].get(r.id),
            "pham_vi": r.pham_vi, "hieu_luc": r.hieu_luc, "dieu_kien": r.dieu_kien, "goi_y": r.goi_y, "cau_hoi": r.cau_hoi,
            "ngoai_le": [x["mo_ta"] for x in r.ngoai_le], "bang_chung": [x["mo_ta"] for x in r.evidence_required],
            "phai_bat": r.vi_du_phai_bat, "khong_bat": r.vi_du_khong_bat, "bieu_mau": rules.to_form(r),
            "soan_boi": r.d.get("soan_boi", ""), "duyet_boi": r.d.get("duyet_boi", "")}


@app.get("/api/status")
def status():
    today = dt.date.today()
    svc.apply_due(today)
    added = {x["id"] for x in svc.store.rows}
    return {"che_do": svc.mode, "co_mo_hinh": bool(svc.llm), "dich_vu": vnpt.services(), "hom_nay": today,
            "van_ban": [{"id": x.id, "ten": x.ten, "tu": x.tu, "den": x.den, "trang_thai": x.status(today), "thay_boi": x.thay_boi,
                         "sua_boi": [s["id"] for s in x.sua_boi], "nguon": x.nguon, "kiem": x.kiem, "ghi_chu": x.ghi_chu, "them_boi": x.them_boi, "da_them": x.id in added, "co_toan_van": bool(x.file())}
                        for x in svc.laws.laws.values()],
            "luat": [rule_view(r) for r in svc.rules], "nhap": [rule_view(r) | {"loi": svc.rule_problems(r)} for r in svc.drafts], "cho": svc.state["cho"],
            "sap_co_hieu_luc": svc.upcoming(today), "su_kien": svc.state["su_kien"][:10]}


@app.get("/api/profile")
def get_profile():
    return profile()


@app.put("/api/profile", dependencies=[need("profile.write")])
def put_profile(p: dict):
    try:
        assert isinstance(p["ten"], str) and (p.get("doanh_thu_binh_quan") is None or p["doanh_thu_binh_quan"] >= 0)
        for h in p.get("hop_dong", []):
            h["ten"], h["loai"], h["hoan_thanh"], h["gia_tri"] + 0
        for k in ("nhan_su", "thiet_bi"):
            for x in p.get(k, []):
                x["ten"].lower(), x["so_luong"] + 0
        for x in p.get("chung_chi", []):
            x["ten"].lower(), dt.date.fromisoformat(x["het_han"])
    except (AssertionError, KeyError, TypeError, AttributeError, ValueError) as e:
        raise HTTPException(422, f"Hồ sơ năng lực sai cấu trúc: {type(e).__name__} {e}") from None
    replace_file(svc.var / "nang-luc.json", json.dumps(p, ensure_ascii=False, indent=1))
    svc.audit("sua_nang_luc")
    return p


@app.get("/api/reports")
def reports():
    rank = {"NEN_DU": 0, "HOI_TRUOC": 1, "CAN_BO_SUNG": 2, "CHUA_DU_DU_LIEU": 3, "KHONG_NEN": 4}
    today = dt.date.today().isoformat()
    rows = [{"id": r["id"], "tep": r["tep"], "luc": r["luc"], "goi": r["goi"], "so_duyet": sum(bool(c.get("duyet")) for c in r["phat_hien"]), "han": r["han"], "can_chay_lai": r["can_chay_lai"], "phu_trach": r["phu_trach"], "chua_doc": r.get("chua_doc", 0),
             "da_dong": bool(r["goi"]["dong_thau"]) and r["goi"]["dong_thau"] < today,
             "canh_bao": r["canh_bao"], "thieu": r.get("thieu", []), "nang_luc": {k: r["nang_luc"][k] for k in ("quyet_dinh", "ly_do", "dat", "tong", "diem")} if r["nang_luc"] else None,
             "dem": {v: sum(c["verdict"] == v for c in r["phat_hien"]) for v in ("CONFIRMED", "REVIEW", "UNCERTAIN")},
             "hsdt": r["hsdt"]["ket_luan"] if r["hsdt"] else None} for r in svc.all()]
    return sorted(rows, key=lambda x: (x["da_dong"], rank.get((x["nang_luc"] or {}).get("quyet_dinh"), 3), -(x["nang_luc"] or {}).get("diem", 0)))


@app.post("/api/reports", dependencies=[need("package.write")])
async def create(request: Request, files: list[UploadFile], goi: str = Form("", max_length=300)):
    """Các tệp gửi cùng lúc là một bộ HSMT của một gói. Tệp chính là PDF hoặc Word đầu tiên.
    goi là mã gói chọn ở trang Tìm gói: thông tin trong thông báo mời thầu được điền sẵn."""
    n = next((x for x in svc.notices() if x.id == goi), None) if goi else None
    if goi and not n:
        raise HTTPException(404, "Không còn gói này trong danh sách")
    paths = [str(await keep(f)) for f in files]
    try:
        main, mine = await guarded(svc.sort_files, paths)
        if not main:
            raise HTTPException(422, "Các tệp này là hồ sơ dự thầu. Hãy thả kèm hồ sơ mời thầu, hoặc mở gói thầu đã có rồi thêm ở thẻ Hồ sơ dự thầu")
        main.sort(key=lambda x: not x.lower().endswith((".pdf", ".docx")))
        r = await guarded(svc.review, main[0], profile(), None, told(n) if n else None, main[1:])
        if mine:
            r = await guarded(svc.check_bid, r["id"], mine, profile()["ten"])
    except HTTPException:
        drop_files(paths)
        raise
    return svc.assign(r["id"], me(request)["username"]) if LOGIN else r


def told(n: find.Notice) -> dict:
    """Thông báo mời thầu thành phần nhập tay của gói."""
    name = n.name if len(n.name) > 40 or not n.project else f"{n.name}, {n.project}"
    return {k: v for k, v in {"ten_goi": name, "chu_dau_tu": n.buyer, "loai": find.LABELS.get(n.kind, ""), "gia": f"{n.price:,} đồng".replace(",", ".") if n.price else "",
                              "dong_thau": f"{dt.date.fromisoformat(n.close):%d/%m/%Y}" if n.close else ""}.items() if v}


def drop_files(paths: list[str]) -> None:
    for x in paths:
        Path(x).unlink(missing_ok=True)


@app.post("/api/reports/{rid}/files", dependencies=[need("package.write")])
async def add_files(rid: str, files: list[UploadFile]):
    r = fetch(rid)
    paths = [str(await keep(f)) for f in files]
    try:
        main, mine = await guarded(svc.sort_files, paths)
        if main:
            r = await guarded(svc.review, r["path"], profile(), rid, None, [x["path"] for x in r["tep_kem"]] + main)
        return await guarded(svc.add_bid, rid, mine, profile()["ten"]) if mine else r
    except HTTPException:
        drop_files(paths)
        raise


class FileRef(BaseModel):
    path: str


@app.post("/api/reports/{rid}/files/remove", dependencies=[need("package.write")])
async def remove_file(rid: str, d: FileRef):
    r = fetch(rid)
    rest = [x["path"] for x in r["tep_kem"] if x["path"] != d.path]
    if len(rest) == len(r["tep_kem"]):
        raise HTTPException(404, "Chỉ bỏ được tệp kèm của gói này")
    out = await guarded(svc.review, r["path"], profile(), rid, None, rest)
    if Path(d.path).resolve().is_relative_to((svc.var / "files").resolve()):
        drop_files([d.path])
    return out


class Assign(BaseModel):
    username: str = ""


@app.put("/api/reports/{rid}/assign", dependencies=[need("package.write")])
def assign(rid: str, d: Assign):
    fetch(rid)
    if d.username and not ((u := users.rows.get(d.username)) and not u["khoa"] and can(u, "package.write")):
        raise HTTPException(422, "Người này không nhận được gói thầu")
    return svc.assign(rid, d.username)


@app.get("/api/reports/{rid}/images")
def images(rid: str):
    fetch(rid)
    return svc.image_pages(rid)


class Typed(BaseModel):
    path: str
    page: int
    text: str = Field(max_length=60_000)


@app.put("/api/reports/{rid}/images", dependencies=[need("package.write")])
async def type_page(request: Request, rid: str, d: Typed):
    """Người dùng chép chữ của một trang ảnh hay chữ viết tay. Lưu xong thì soát lại cả gói."""
    path = known_path(fetch(rid), d.path)
    return await guarded(svc.type_page, rid, path, d.page, d.text, me(request)["ten"], profile())


@app.post("/api/samples", dependencies=[need("package.write")])
async def samples(bo: str = "samples"):
    """Nạp bộ hồ sơ mẫu, hoặc bộ HSMT thật đã công bố (bo=public); gói đã có thì chạy lại trên đúng mã cũ, không nhân bản."""
    if bo not in {"samples", "public"}:
        raise HTTPException(404, "Không có bộ hồ sơ này")
    old = {r["path"]: r["id"] for r in svc.all()}
    await asyncio.gather(*(guarded(svc.review, str(p), profile(), old.get(str(p))) for p in sorted((ROOT / "data" / bo).glob("*.pdf"))))
    return reports()


@app.get("/api/reports/{rid}")
def one(rid: str):
    return fetch(rid)


@app.delete("/api/reports/{rid}", dependencies=[need("package.delete")])
def remove(rid: str):
    fetch(rid)
    svc.delete(rid)
    return {"da_xoa": rid}


@app.get("/api/reports/{rid}/history")
def history(rid: str):
    fetch(rid)
    return svc.history(rid)


class Goal(BaseModel):
    muc_tieu: str = Field("", max_length=400)


@app.get("/api/reports/{rid}/agent")
async def see_agent(rid: str):
    """Trợ lý ở chế độ chỉ đọc: không soát lại, không lưu."""
    fetch(rid)
    return await guarded(svc.agent, rid, profile(), "", False)


@app.post("/api/reports/{rid}/agent", dependencies=[need("package.write")])
async def run_agent(rid: str, d: Goal):
    fetch(rid)
    return await guarded(svc.agent, rid, profile(), " ".join(d.muc_tieu.split()))


@app.get("/api/reports/{rid}/bank.docx")
async def bank_file(rid: str):
    r = fetch(rid)
    data = await guarded(lambda: report.bank_docx(r, svc.desk(rid).p, profile()["ten"]))
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": "attachment; filename=bank-guarantee-request.docx"})


@app.post("/api/reports/{rid}/rerun", dependencies=[need("package.write")])
async def rerun(rid: str):
    return await guarded(svc.review, fetch(rid)["path"], profile(), rid)


class Notice(BaseModel):
    ten_goi: str = ""
    chu_dau_tu: str = ""
    loai: str = ""
    gia: int | None = None
    phat_hanh: dt.date | None = None
    dong_thau: dt.date | None = None
    bao_dam: int | None = None
    thoi_gian: str = Field("", max_length=20)
    phuong_thuc: str = ""


@app.put("/api/reports/{rid}/notice", dependencies=[need("package.write")])
async def notice(rid: str, n: Notice):
    """Thông tin nằm ở thông báo mời thầu trên Hệ thống, không có trong tệp HSMT."""
    if n.phat_hanh and n.dong_thau and n.dong_thau <= n.phat_hanh:
        raise HTTPException(422, "Ngày đóng thầu phải sau ngày phát hành")
    if n.loai not in {"", "Hàng hóa", "Xây lắp", "Phi tư vấn", "Tư vấn"}:
        raise HTTPException(422, "Lĩnh vực không hợp lệ")
    if n.phuong_thuc not in {"", "Một giai đoạn một túi hồ sơ", "Một giai đoạn hai túi hồ sơ"}:
        raise HTTPException(422, "Phương thức không hợp lệ")
    if n.thoi_gian and not re.fullmatch(r"\d{1,4} (?:ngày|tháng|năm)", nfc(n.thoi_gian.strip())):
        raise HTTPException(422, "Thời gian thực hiện ghi dạng 90 ngày, 12 tháng hoặc 2 năm")
    d = {k: f"{v:%d/%m/%Y}" if isinstance(v, dt.date) else f"{v:,} đồng".replace(",", ".") if isinstance(v, int) else v
         for k, v in n.model_dump().items() if v}
    return await guarded(svc.review, fetch(rid)["path"], profile(), rid, d)


# ---------- phần riêng của gói, bảng đáp ứng ----------
@app.get("/api/reports/{rid}/own")
async def own(rid: str):
    fetch(rid)
    return await guarded(svc.own, rid)


@app.get("/api/reports/{rid}/matrix")
async def get_matrix(rid: str):
    r = fetch(rid)
    return {"nhom": matrix.GROUPS, "dong": await guarded(svc.matrix, rid), "da_danh_dau": r.get("dap_ung", {})}


@app.get("/api/reports/{rid}/panel")
async def get_panel(rid: str):
    fetch(rid)
    return await guarded(svc.panel, rid, profile()["ten"])


@app.post("/api/reports/{rid}/selftest", dependencies=[need("package.write")])
async def selftest(rid: str):
    fetch(rid)
    if not (got := await guarded(svc.selftest, rid, profile()["ten"])):
        raise HTTPException(422, "Cần một thư bảo lãnh đọc được chữ ở thẻ Hồ sơ dự thầu để thử")
    return got


@app.get("/api/ally/accuracy")
async def ally_accuracy():
    return await guarded(ally_score)


def ally_score() -> dict:
    """Kiểm ngược mất vài giây nên chỉ tính lại khi dữ liệu kết quả đổi."""
    rows = svc.awards()
    if ALLY.get("so") != len(rows):
        ALLY.update(so=len(rows), kq=ally.backtest(rows))
    return ALLY["kq"]


ALLY: dict = {}


class Mark(BaseModel):
    id: str = Field(max_length=20)
    xong: bool
    ghi_chu: str = Field("", max_length=500)


@app.put("/api/reports/{rid}/matrix", dependencies=[need("package.write")])
async def mark(rid: str, d: Mark):
    fetch(rid)
    return await guarded(svc.mark, rid, d.id, d.xong, " ".join(d.ghi_chu.split()))


@app.get("/api/reports/{rid}/matrix.xlsx")
async def matrix_file(rid: str):
    r = fetch(rid)
    return Response(matrix.xlsx(r, await guarded(svc.matrix, rid), r.get("dap_ung", {})), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=response-matrix.xlsx"})


# ---------- bản sửa đổi, lịch, kế hoạch nhiều gói ----------
@app.post("/api/reports/{rid}/revise", dependencies=[need("package.write")])
async def revise(rid: str, file: UploadFile):
    fetch(rid)
    p = await keep(file)
    try:
        return await guarded(svc.revise, rid, str(p), profile())
    except HTTPException:
        drop_files([str(p)])
        raise


def calendar(rs: list[dict]) -> Response:
    if not any(plan.steps(r) for r in rs):
        raise HTTPException(422, "Chưa có ngày đóng thầu nên chưa lập được lịch")
    return Response(plan.ics(rs), media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": "attachment; filename=clausebid.ics"})


@app.get("/api/reports/{rid}/plan.ics")
def package_calendar(rid: str):
    return calendar([fetch(rid)])


@app.get("/api/plan")
async def get_plan(bo: str = ""):
    return await guarded(svc.portfolio, profile(), set(bo.split(",")))


@app.get("/api/plan.ics")
def plan_calendar():
    today = dt.date.today().isoformat()
    return calendar([r for r in svc.all() if (r["goi"]["dong_thau"] or "") >= today])


# ---------- tìm gói đang mời thầu ----------
@app.get("/api/find")
async def get_find():
    folder = svc.var / "thong-bao"
    return await guarded(svc.find, profile()) | {"tep": [x.name[9:] for x in sorted(folder.glob("*.*"))] if folder.is_dir() else []}


@app.get("/api/find/accuracy")
async def find_accuracy():
    return await guarded(lambda: find.backtest(svc.awards()))


@app.get("/api/find/template.csv")
def find_template():
    cols = "Mã TBMT,Tên gói thầu,Tên dự án,Chủ đầu tư,Địa điểm,Lĩnh vực,Giá gói thầu,Ngày đăng tải,Thời điểm đóng thầu,Liên kết\r\n"
    return Response("\ufeff" + cols, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=notices-template.csv"})


def keep_notices(name: str, data: bytes) -> dict:
    folder = svc.var / "thong-bao"
    folder.mkdir(exist_ok=True)
    p = folder / f"{uuid.uuid4().hex[:8]}-{re.sub(r'[^\w.\- ]', '_', name)}"
    p.write_bytes(data)
    try:
        rows, bad = (find.paste(data.decode("utf-8")), []) if p.suffix == ".txt" else find.read(p)
        if not rows:
            raise ValueError("không có gói nào dùng được, mỗi gói cần ít nhất dòng “Tên gói thầu”")
    except Exception as e:
        p.unlink(missing_ok=True)
        raise ValueError(str(e) if isinstance(e, ValueError) else type(e).__name__) from None
    svc.audit("them_thong_bao", tep=name, so_goi=len(rows))
    return {"so_goi": len(rows), "bo_qua": bad[:20], "so_bo_qua": len(bad)}


@app.post("/api/find", dependencies=[need("package.write")])
async def add_notices(file: UploadFile):
    """Danh sách gói đang mời thầu: Excel hoặc CSV, mỗi dòng một gói."""
    name = Path(file.filename or "goi-thau").name
    if Path(name).suffix.lower() not in {".xlsx", ".xlsm", ".csv"}:
        raise HTTPException(415, "Danh sách gói thầu nhận tệp Excel hoặc CSV")
    data = await file.read(MAX + 1)
    if len(data) > MAX:
        raise HTTPException(413, "Tệp lớn hơn 30 MB")
    return await guarded(keep_notices, name, data)


class Pasted(BaseModel):
    chu: str = Field(min_length=10, max_length=200_000)


@app.post("/api/find/paste", dependencies=[need("package.write")])
async def paste_notices(d: Pasted):
    return await guarded(keep_notices, f"Dán lúc {dt.datetime.now():%Hh%M %d-%m}.txt", d.chu.encode())


@app.delete("/api/find/{name}", dependencies=[need("package.write")])
def drop_notices(name: str):
    hit = [x for x in (svc.var / "thong-bao").glob("*.*") if x.name[9:] == name]
    if not hit:
        raise HTTPException(404, "Không có danh sách này")
    hit[0].unlink()
    svc.audit("bo_thong_bao", tep=name)
    return {"da_xoa": name}


# ---------- kết quả đấu thầu đã công bố ----------
@app.get("/api/market")
async def get_market(q: str = "", loai: str = ""):
    def build():
        rows = [a for a in svc.awards() if not loai or a.kind == loai]
        k, folder = market.key(q), svc.var / "ket-qua"
        hit = [a for a in rows if any(k in market.key(x) for x in (a.buyer, a.name, *(f for b in a.bids for f in b.firms)))] if k else rows
        return {"thong_ke": market.stats(rows), "nha_thau": [x for x in market.firms(rows) if not k or k in x["khoa"]][:20], "goi": [market.view(a) for a in sorted(hit, key=lambda a: a.day, reverse=True)[:40]],
                "so_khop": len(hit), "tep": [x.name[9:] for x in sorted(folder.glob("*.*"))] if folder.is_dir() else []}
    return await guarded(build)


@app.get("/api/market/accuracy")
async def market_accuracy():
    return await guarded(lambda: market.backtest(svc.awards()))


@app.post("/api/market", dependencies=[need("package.write")])
async def add_market(file: UploadFile):
    """Bảng kết quả của người dùng: Excel hoặc CSV, mỗi dòng một nhà thầu."""
    name = Path(file.filename or "ket-qua").name
    if Path(name).suffix.lower() not in {".xlsx", ".xlsm", ".csv"}:
        raise HTTPException(415, "Bảng kết quả nhận tệp Excel hoặc CSV")
    data = await file.read(MAX + 1)
    if len(data) > MAX:
        raise HTTPException(413, "Tệp lớn hơn 30 MB")
    folder = svc.var / "ket-qua"
    folder.mkdir(exist_ok=True)
    p = folder / f"{uuid.uuid4().hex[:8]}-{re.sub(r'[^\w.\- ]', '_', name)}"
    p.write_bytes(data)
    try:
        rows, bad = await guarded(market.read, p)
        if not rows:
            raise HTTPException(422, "Bảng không có dòng nào dùng được. " + " ".join(bad[:2]))
    except Exception as e:
        p.unlink(missing_ok=True)
        raise e if isinstance(e, HTTPException) else HTTPException(422, f"Không đọc được bảng: {type(e).__name__}") from None
    svc.audit("them_ket_qua", tep=name, so_goi=len(rows))
    return {"so_goi": len(rows), "bo_qua": bad[:20], "so_bo_qua": len(bad)}


@app.delete("/api/market/{name}", dependencies=[need("package.write")])
def drop_market(name: str):
    hit = [x for x in (svc.var / "ket-qua").glob("*.*") if x.name[9:] == name]
    if not hit:
        raise HTTPException(404, "Không có bảng này")
    hit[0].unlink()
    svc.audit("bo_ket_qua", tep=name)
    return {"da_xoa": name}


@app.get("/api/market/template.csv")
def market_template():
    cols = "Mã gói,Ngày mở thầu,Chủ đầu tư,Địa phương,Tên gói thầu,Lĩnh vực,Giá gói thầu,Số nhà thầu,Nhà thầu,Giá dự thầu,Kết quả,Lý do\r\n"
    return Response("\ufeff" + cols, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=results-template.csv"})


@app.get("/api/reports/{rid}/forecast")
async def forecast(rid: str):
    fetch(rid)
    return await guarded(svc.forecast, rid, profile()["ten"])


class Quote(BaseModel):
    gia_von: str = Field(max_length=40)
    lai: float = Field(5, ge=0, lt=100)


@app.post("/api/reports/{rid}/quote", dependencies=[need("package.write")])
async def quote(rid: str, d: Quote):
    fetch(rid)
    if not (cost := market.money(d.gia_von)):
        raise HTTPException(422, "Giá vốn chưa đọc được, hãy nhập số đồng hoặc như “105 tỷ”")
    return await guarded(svc.quote, rid, cost, d.lai)


# ---------- hỏi hồ sơ ----------
@app.get("/api/reports/{rid}/ask")
async def ask_package(rid: str, q: str):
    if not 2 <= len(q.strip()) <= 400:
        raise HTTPException(422, "Câu hỏi dài từ 2 đến 400 ký tự")
    fetch(rid)
    return await guarded(svc.ask, rid, q)


@app.get("/api/reports/{rid}/suggest")
async def suggest(rid: str):
    fetch(rid)
    return ask.suggest(await guarded(svc.desk, rid))


@app.get("/api/reports/{rid}/brief")
def brief(rid: str):
    return {"text": ask.brief(fetch(rid)), "vnpt": vnpt.ready("VOICE")}


async def service(fn, *a):
    try:
        return await run_in_threadpool(fn, *a)
    except vnpt.VnptError as e:
        raise HTTPException(503, str(e)) from None


@app.get("/api/reports/{rid}/brief.mp3")
async def brief_audio(rid: str):
    """Âm thanh đi qua máy chủ này nên trình duyệt không phải gọi địa chỉ ngoài."""
    data = await service(vnpt.audio, ask.brief(fetch(rid)))
    return Response(data, media_type="audio/mpeg")


@app.post("/api/voice", dependencies=[need("package.write")])
async def voice(file: UploadFile):
    data = await file.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024 or data[:4] != b"RIFF":
        raise HTTPException(422, "Chỉ nhận đoạn ghi âm wav dưới 8 MB")
    return {"text": await service(vnpt.listen, data)}


class Decision(BaseModel):
    claim_id: str
    value: str


@app.post("/api/reports/{rid}/decide", dependencies=[need("package.decide")])
def decide(rid: str, d: Decision):
    if d.value not in {"chấp nhận", "bác bỏ", ""}:
        raise HTTPException(422, "Giá trị duyệt không hợp lệ")
    fetch(rid)
    try:
        return svc.decide(rid, d.claim_id, d.value)
    except KeyError:
        raise HTTPException(404, "Không tìm thấy phát hiện này") from None


@app.post("/api/reports/{rid}/bid", dependencies=[need("package.write")])
async def bid(rid: str, files: list[UploadFile]):
    fetch(rid)
    return await guarded(svc.check_bid, rid, [str(await keep(f)) for f in files], profile()["ten"])


BID_SAMPLES = {
    "guarantee-amount-mismatch": "Thư bảo lãnh: số và chữ lệch nhau", "guarantee-short-validity": "Thư bảo lãnh: thiếu ngày hiệu lực",
    "guarantee-wrong-beneficiary": "Thư bảo lãnh: sai bên thụ hưởng", "guarantee-wrong-package": "Thư bảo lãnh: sai tên gói thầu",
    "guarantee-low-value": "Thư bảo lãnh: thiếu giá trị", "guarantee-signed-early": "Thư bảo lãnh: ký trước ngày phát hành HSMT",
    "guarantee-outdated-form": "Thư bảo lãnh: dùng mẫu cũ", "guarantee-conditional": "Thư bảo lãnh: kèm điều kiện bất lợi",
    "guarantee-missing-words": "Thư bảo lãnh: thiếu hai chữ “hoặc không”", "guarantee-missing-last-line": "Thư bảo lãnh: thiếu câu vô điều kiện",
    "guarantee-missing-pledge": "Thư bảo lãnh: thiếu nội dung cam kết",
    "guarantee-valid": "Thư bảo lãnh: đúng yêu cầu", "bid-form": "Đơn dự thầu: đúng yêu cầu",
    "joint-venture-wrong-share": "Thỏa thuận liên danh: tổng tỷ lệ không đủ 100%", "price-table-errors": "Bảng giá: sai phép nhân, lệch hàng, thiếu giá", "price-table-correct": "Bảng giá: đúng"}


def partners(lien_danh: str) -> list[str]:
    return [" ".join(x.split())[:160] for x in lien_danh.split(";") if x.strip()][:8]


@app.get("/api/reports/{rid}/drafts")
async def drafts(rid: str, lien_danh: str = ""):
    fetch(rid)
    return await guarded(svc.papers, rid, profile()["ten"], partners(lien_danh))


@app.get("/api/reports/{rid}/draft/{kind}.docx")
async def draft_file(rid: str, kind: str, lien_danh: str = ""):
    fetch(rid)
    if kind not in draft.KINDS:
        raise HTTPException(404, "Không có mẫu này")
    data, _ = await guarded(lambda: draft.docx_file(kind, svc.desk(rid).p, profile()["ten"], partners(lien_danh)))
    name = {"04A": "bid-guarantee-04A", "04B": "bid-guarantee-04B", "UQ": "authorization-letter"}[kind]
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f"attachment; filename={name}.docx"})


@app.get("/api/bid-samples")
def bid_samples():
    return [{"id": k, "ten": v} for k, v in BID_SAMPLES.items()]


@app.post("/api/reports/{rid}/bid-sample", dependencies=[need("package.write")])
async def bid_sample(rid: str, names: list[str]):
    if not names or not set(names) <= set(BID_SAMPLES):
        raise HTTPException(404, "Không có hồ sơ mẫu này")
    fetch(rid)
    return await guarded(svc.check_bid, rid, [str(ROOT / f"data/bids/{n}{'.xlsx' if n.startswith('price') else '.pdf'}") for n in names], profile()["ten"])


@app.get("/api/reports/{rid}/report.md")
def md(rid: str):
    return PlainTextResponse(report.review_md(fetch(rid)), media_type="text/markdown; charset=utf-8",
                             headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote("review-record.md")}"})


@app.get("/api/reports/{rid}/clarification")
def clarify(rid: str):
    r = fetch(rid)
    return {"so_muc": len(report.picked(r)), "noi_dung": "\n".join(report.clarify_lines(r))}


@app.get("/api/reports/{rid}/clarification.docx")
def clarify_docx(rid: str):
    r = fetch(rid)
    if not report.picked(r):
        raise HTTPException(409, "Chưa chấp nhận phát hiện nào để đưa vào văn bản")
    return Response(report.clarify_docx(r), media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": "attachment; filename=de-nghi-lam-ro.docx"})


def known_path(r: dict, path: str) -> str:
    """Chỉ mở tệp đã thuộc hồ sơ này, không mở đường dẫn tùy ý."""
    if path not in svc._files(r):
        raise HTTPException(404, "Tệp không thuộc hồ sơ này")
    return path


@app.get("/api/reports/{rid}/page")
def page_text(rid: str, path: str, page: int, start: int, end: int):
    d = ingest.load(known_path(fetch(rid), path))
    if not 0 < page <= len(d.pages):
        raise HTTPException(404, "Không có trang này")
    t = d.pages[page - 1].text
    at = 0.0                                # vị trí thật của đoạn tô trên trang, để khung xem cuộn đúng chỗ
    if path.lower().endswith(".pdf") and end > start and not d.pages[page - 1].by:
        import pymupdf
        with pymupdf.open(stream=Path(path).read_bytes(), filetype="pdf") as f:
            boxes = highlight_boxes(f[page - 1], t[:start], t[start:end])
            at = boxes[0].y0 / f[page - 1].rect.height if boxes else 0.0
    return {"ty_le": round(at, 3), "truoc": t[:start], "doan": t[start:end], "sau": t[end:], "co_anh": Path(path).suffix.lower() in ingest.IMAGES | {".pdf"},
            "nguoi": d.pages[page - 1].by, "chua_doc": d.pages[page - 1].unread, "so_trang": len(d.pages)}


def highlight_boxes(pg, before: str, value: str) -> list:
    """Đếm ký tự nhìn thấy để tìm đúng chỗ. Không dùng search_for vì nó vỡ khi một dòng có nhiều phông."""
    import pymupdf
    skip, take = (len("".join(x.split())) for x in (before, value))
    boxes, i = [], 0
    for block in pg.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            box = pymupdf.Rect()
            for ch in (c for sp in line["spans"] for c in sp["chars"]):
                if len(nfc(ch["c"]).strip()):
                    if skip <= i < skip + take:
                        box |= pymupdf.Rect(ch["bbox"])
                    i += 1
            if not box.is_empty:
                boxes.append(box)
    return boxes


@app.get("/api/reports/{rid}/page.png")
def page_png(rid: str, path: str, page: int, start: int, end: int):
    import pymupdf
    path = known_path(fetch(rid), path)
    t = page_text(rid, path, page, start, end)
    if not t["co_anh"]:
        raise HTTPException(404, "Tệp này không có ảnh trang")
    if path.lower().endswith(".webp"):
        return FileResponse(path, media_type="image/webp")
    with pymupdf.open(stream=Path(path).read_bytes(), filetype=Path(path).suffix[1:].lower()) as d:
        pg = d[page - 1]
        if Path(path).suffix.lower() in ingest.IMAGES:      # ảnh chụp: chỉ thu nhỏ, không có chữ để tô
            k = min(1.0, 1800 / max(pg.rect.width, pg.rect.height))
            return Response(pg.get_pixmap(matrix=pymupdf.Matrix(k, k)).tobytes("png"), media_type="image/png")
        for box in highlight_boxes(pg, t["truoc"], t["doan"]):
            a = pg.add_highlight_annot(box)
            a.set_colors(stroke=(1, .86, .25))
            a.update()
        png = pg.get_pixmap(dpi=120).tobytes("png")
    return Response(png, media_type="image/png")


class Change(BaseModel):
    van_ban: str
    dieu: list[str] = []
    ly_do: str = "Quy định thay đổi"


@app.post("/api/laws/change", dependencies=[need("rule.approve")])
def law_change(c: Change):
    if not svc.laws.get(c.van_ban):
        raise HTTPException(404, f"Bảng hiệu lực chưa có {c.van_ban}")
    return svc.law_change(c.van_ban, c.dieu, c.ly_do)


@app.post("/api/laws/read", dependencies=[need("rule.approve")])
async def law_read(file: UploadFile):
    """Đọc toàn văn một văn bản mới và điền sẵn biểu mẫu. Chưa lưu gì vào bảng hiệu lực."""
    p = await keep(file)
    try:
        doc = await guarded(ingest.load, p)
        got = laws.read_law("\n".join(x.text for x in doc.pages))
    except HTTPException:
        drop_files([str(p)])
        raise
    return {"ma": p.parent.name, "tep": p.name, "chua_doc": sum(x.unread for x in doc.pages), "de_xuat": got | {"sua": [{"id": k, "dieu": v} for k, v in got["sua"].items()]}}


class Amend(BaseModel):
    id: str
    dieu: list[str] = []


class LawIn(BaseModel):
    id: str = Field(max_length=40)
    ten: str = Field(max_length=700)          # tên thông tư sửa đổi thường rất dài
    tu: dt.date
    den: dt.date | None = None
    nguon: str = Field("", max_length=500)
    da_doi_chieu: bool = False
    ghi_chu: str = Field("", max_length=1000)
    sua: list[Amend] = []
    thay_the: list[str] = []
    ma: str = ""


@app.post("/api/laws", dependencies=[need("rule.approve")])
def save_law(d: LawIn):
    m = laws.CITE.fullmatch(nfc(d.id.strip()).upper())
    if not m:
        raise HTTPException(422, "Số hiệu phải có dạng 214/2025/NĐ-CP, 79/2025/TT-BTC hoặc 60/2026/QH16")
    if not d.ten.strip():
        raise HTTPException(422, "Chưa điền tên văn bản")
    if d.den and d.den < d.tu:
        raise HTTPException(422, "Ngày hết hiệu lực phải sau ngày có hiệu lực")
    if d.nguon and urlsplit(d.nguon).scheme not in ("http", "https"):
        raise HTTPException(422, "Nguồn phải là địa chỉ bắt đầu bằng http")
    if d.da_doi_chieu and not d.nguon:
        raise HTTPException(422, "Điền địa chỉ nguồn chính thức thì mới đánh dấu được là đã đối chiếu")
    id_, row = laws.norm_id(m), d.model_dump(exclude={"ma", "da_doi_chieu"})
    for k in [x.id for x in d.sua] + d.thay_the:
        if k == id_ or not svc.laws.get(k):
            raise HTTPException(422, f"Văn bản bị sửa hoặc thay thế chưa có trong danh sách: {k}")
    for x in row["sua"]:
        x["dieu"] = [y.strip().lower() for y in x["dieu"] if re.fullmatch(r"\d{1,3}[a-zđ]?", y.strip().lower())]
    if d.ma:
        got = list((svc.var / "files" / d.ma).glob("*")) if re.fullmatch(r"[0-9a-f]{8}", d.ma) else []
        if not got:
            raise HTTPException(422, "Không thấy tệp toàn văn vừa tải, hãy tải lại")
        dest = svc.var / "laws" / f"{d.ma}{got[0].suffix.lower()}"
        shutil.move(got[0], dest)
        row["tep"] = str(dest)
    return svc.save_law(row | {"id": id_, "ten": " ".join(d.ten.split()), "kiem": dt.date.today() if d.da_doi_chieu else None})


class LawRef(BaseModel):
    id: str


@app.post("/api/laws/remove", dependencies=[need("rule.approve")])
def remove_law(d: LawRef):
    try:
        svc.drop_law(d.id)
    except KeyError:
        raise HTTPException(404, "Chỉ bỏ được văn bản do người dùng thêm") from None
    except ValueError as e:
        raise HTTPException(409, str(e)) from None
    return {}


# ---------- tự cập nhật từ nguồn công khai ----------
def feed_view() -> dict:
    return svc.feed.state | {"dang_chay": svc.feed.busy, "van_ban_moi": svc.feed.laws(svc.laws)}


@app.get("/api/feed")
def get_feed():
    return feed_view()


@app.post("/api/feed", dependencies=[need("package.write")])
async def run_feed():
    """Đọc tin mới ngay. Chỉ tải trang công khai về, không gửi dữ liệu của gói hay của công ty đi."""
    try:
        got = await asyncio.to_thread(svc.feed.update, svc.laws)
    except feed.FeedError as e:
        raise HTTPException(409, str(e)) from None
    svc.audit("tu_cap_nhat", goi=got["goi"], luat=got["luat"])
    return feed_view()


class Auto(BaseModel):
    bat: bool


@app.put("/api/feed", dependencies=[need("package.write")])
def switch_feed(d: Auto):
    svc.feed.switch(d.bat)
    svc.audit("doi_tu_cap_nhat", bat=d.bat)
    return feed_view()


class Seen(BaseModel):
    id: str = Field(max_length=40)


@app.post("/api/feed/dismiss", dependencies=[need("rule.approve")])
def dismiss_law(d: Seen):
    if d.id not in {x["id"] for x in svc.feed.laws(svc.laws)}:
        raise HTTPException(404, "Không có văn bản này trong danh sách chờ xem")
    svc.feed.dismiss(d.id)
    svc.audit("bo_qua_van_ban_moi", van_ban=d.id)
    return feed_view()


@app.post("/api/feed/law", dependencies=[need("rule.approve")])
async def fetch_law(d: Seen):
    """Tải toàn văn một văn bản mới từ nguồn chính thức rồi điền sẵn biểu mẫu. Chưa lưu gì vào bảng hiệu lực: người dùng xem lại rồi mới lưu."""
    x = next((x for x in svc.feed.laws(svc.laws) if x["id"] == d.id), None)
    if not x:
        raise HTTPException(404, "Không có văn bản này trong danh sách chờ xem")
    try:
        name, data = await asyncio.to_thread(feed.full_text, x["nguon"])
    except feed.FeedError as e:
        raise HTTPException(502, str(e)) from None
    got = await law_read(UploadFile(io.BytesIO(data), filename=name))
    p = got["de_xuat"]
    got["de_xuat"] = p | {"id": x["id"], "ten": x["ten"], "tu": x["tu"] or p["tu"], "nguon": x["nguon"]}          # số hiệu và ngày lấy theo trang công bố
    return got


@app.get("/api/laws/article")
def article(id: str, dieu: str):
    """Nguyên văn một điều, để người soạn luật kiểm chép đúng đoạn trích."""
    return {"co_toan_van": bool(svc.law_text(id)), "noi_dung": svc.article(id, dieu)}


@app.get("/api/laws/search")
def search_law(q: str, ngay: dt.date | None = None):
    """Tìm theo khoản trong toàn văn đã nạp. `ngay`: chỉ lấy văn bản còn hiệu lực ngày đó."""
    if not q.strip() or len(q) > 300:
        raise HTTPException(422, "Nhập nội dung cần tìm, tối đa 300 ký tự")
    return svc.find_law(q, ngay)


# ---------- luật kiểm ----------
def known_rule(rule_id: str) -> None:
    if rule_id not in {r.id for r in svc.rules}:
        raise HTTPException(404, "Không có luật này")


@app.post("/api/rules/{rule_id}/unlock", dependencies=[need("rule.approve")])
def unlock(rule_id: str):
    known_rule(rule_id)
    return {"loi": svc.unlock(rule_id)}


class Switch(BaseModel):
    bat: bool


@app.post("/api/rules/{rule_id}/switch", dependencies=[need("rule.approve")])
def switch(rule_id: str, d: Switch):
    known_rule(rule_id)
    svc.switch_rule(rule_id, d.bat)
    return {}


def built(request: Request, form: dict) -> rules.Rule:
    try:
        return svc.build_rule(form, can(me(request), "rule.approve"))
    except (ValueError, TypeError, AttributeError) as e:
        raise HTTPException(422, str(e)) from None


@app.post("/api/rules/try", dependencies=[need("rule.draft")])
def try_rule(request: Request, form: dict):
    return svc.try_rule(built(request, form))


@app.post("/api/rules/draft", dependencies=[need("rule.draft")])
def save_rule_draft(request: Request, form: dict):
    return svc.save_draft(built(request, form))


@app.delete("/api/rules/draft/{rule_id}", dependencies=[need("rule.draft")])
def drop_draft(rule_id: str):
    try:
        svc.drop_draft(rule_id)
    except KeyError:
        raise HTTPException(404, "Không có bản nháp này") from None
    return {}


@app.post("/api/rules/draft/{rule_id}/approve", dependencies=[need("rule.approve")])
def approve(rule_id: str):
    try:
        return {"loi": svc.approve_rule(rule_id)}
    except KeyError:
        raise HTTPException(404, "Không có bản nháp này") from None
