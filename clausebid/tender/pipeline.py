"""Luồng Track 1 từ tệp đến kết quả, và kho lưu dạng JSON."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import threading
import time
import uuid
from collections import defaultdict
from pathlib import Path

import yaml

from ..core import vnpt
from ..core.budget import Budget
from ..core.gate import VERIFIER_VERSION, Gate
from ..core.llm import Gateway
from ..core.textvi import nfc
from ..core.trace import ACTOR, Trace, verify_chain
from . import agent, ally, ask, bid, checks, compare, draft, extract, feed, find, fit, ingest, laws, market, matrix, mutate, panel, plan, rules, template

NOTICE = {"ten_goi": "Tên gói thầu", "chu_dau_tu": "Chủ đầu tư", "loai": "Lĩnh vực", "gia": "Giá gói thầu",
          "phat_hanh": "Ngày phát hành HSMT", "dong_thau": "Thời điểm đóng thầu", "bao_dam": "Giá trị bảo đảm dự thầu",
          "thoi_gian": "Thời gian thực hiện gói thầu", "phuong_thuc": "Phương thức lựa chọn nhà thầu"}
ORDER = {"CONFIRMED": 0, "REVIEW": 1, "UNCERTAIN": 2}


def var_dir() -> Path:
    return Path(os.getenv("CLAUSEBID_VAR", "var"))


def _spans(v: list[int]) -> str:
    """[1, 2, 3, 7] thành “1 đến 3, 7”."""
    out: list[list[int]] = []
    for x in v:
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return ", ".join(f"{a} đến {b}" if b > a + 1 else f"{a}, {b}" if b > a else str(a) for a, b in out)


def replace_file(p: Path, text: str) -> None:
    """Ghi ra tệp tạm rồi đổi tên, để mất điện giữa chừng không làm hỏng dữ liệu cũ."""
    tmp = p.with_name(f"{p.name}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(text, encoding="utf-8")
    for i in range(6):
        try:
            return tmp.replace(p) and None
        except PermissionError:             # Windows giữ tệp trong lúc có luồng khác đang đọc
            if i == 5:
                raise
            time.sleep(0.05 * (i + 1))


def fingerprint(r: dict) -> str:
    """Dấu của một lần soát: cùng tệp, cùng luật thì phải ra cùng dấu, chạy bao nhiêu lần cũng vậy."""
    drop = {"captured_at", "path", "duyet", "duyet_boi", "duyet_luc", "latency_ms"}

    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items() if k not in drop}
        return [clean(v) for v in x] if isinstance(x, (list, tuple)) else x
    return hashlib.sha256(json.dumps(clean({k: r[k] for k in ("sha256", "goi", "phat_hien", "yeu_cau")}), ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]


class Service:
    def __init__(self, var: str | Path | None = None, llm: Gateway | None = None):
        self.var = Path(var) if var else var_dir()
        for d in ("reports", "files", "trace", "laws", "rules/drafts"):
            (self.var / d).mkdir(parents=True, exist_ok=True)
        ingest.CACHE = self.var / "ocr"
        self.llm = llm if llm is not None else vnpt.llm()
        self.desks: dict[str, tuple[str, ask.Desk]] = {}        # chỉ mục hỏi đáp của các gói vừa mở
        self.mutex = threading.RLock()              # nhiều người cùng thao tác: đọc, sửa, ghi phải liền một khối
        self.busy: dict[str, threading.RLock] = defaultdict(threading.RLock)     # mỗi gói chỉ soát một lượt tại một thời điểm
        self.state_path = self.var / "state.json"
        self.state = {"khoa": {}, "su_kien": [], "tat": {}, "cho": []} | (
            json.loads(self.state_path.read_text(encoding="utf-8")) if self.state_path.is_file() else {})
        self.law_index = laws.LawIndex()
        self.store = laws.LawStore(self.var / "laws.json")
        self.feed = feed.Feed(self.var)
        self.reload()

    def reload(self) -> None:
        self.laws = laws.LawTable.load(extra=self.store.rows)
        self.rules = rules.load_rules(extra=self.var / "rules")
        self.drafts = rules.load_rules(self.var / "rules/drafts")

    # ---- tiện ích ----
    @property
    def mode(self) -> str:
        return (f"có mô hình ({len(self.llm.models)} mô hình qua gateway)" if self.llm
                else "ngoại tuyến: kiểm tất định và mẫu câu, chưa gọi mô hình VNPT")

    def gate(self) -> Gate:
        return Gate(self.llm, ingest.read_span, Budget(total_s=180, reserve_s=10))

    def audit(self, event: str, **data) -> None:
        """Nhật ký hệ thống: tài khoản, văn bản, luật kiểm, xóa gói. Cùng chuỗi hash với nhật ký từng gói."""
        with self.mutex:
            Trace(self.var / "trace" / "system.jsonl").log(event, **data)

    def audit_log(self, limit: int = 200) -> dict:
        f = self.var / "trace" / "system.jsonl"
        if not f.is_file():
            return {"nguyen_ven": True, "dong": []}
        return {"nguyen_ven": verify_chain(f), "dong": [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()[-limit:]][::-1]}

    def _save_state(self):
        replace_file(self.state_path, json.dumps(self.state, ensure_ascii=False, indent=1, default=str))

    def path(self, rid: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{12}", rid):
            raise KeyError(rid)
        return self.var / "reports" / f"{rid}.json"

    def get(self, rid: str) -> dict:
        p = self.path(rid)
        with self.mutex:
            if not p.is_file():
                raise KeyError(rid)
            return {"tep_kem": [], "phu_trach": ""} | json.loads(p.read_text(encoding="utf-8"))

    def save(self, r: dict) -> dict:
        with self.mutex:
            replace_file(self.path(r["id"]), json.dumps(r, ensure_ascii=False, indent=1, default=str))
            return self.get(r["id"])

    def all(self) -> list[dict]:
        with self.mutex:
            rs = [self.get(p.stem) for p in (self.var / "reports").glob("*.json")]
        return sorted(rs, key=lambda r: r["luc"], reverse=True)

    # ---- bước 1: rà HSMT ----
    def notice(self, rid: str, tbmt: dict) -> ingest.Document | None:
        """Ghi phần nhập tay thành một tệp nguồn, để trích dẫn từ nó cũng mở lại và đối chiếu được."""
        lines = [f"{NOTICE[k]}: {' '.join(str(v).split())}" for k, v in tbmt.items() if k in NOTICE and str(v or "").strip()]
        if not lines:
            return None
        f = self.var / "files" / f"{rid}-thong-bao-moi-thau.txt"
        f.write_text("Thông tin người dùng nhập từ thông báo mời thầu\n" + "\n".join(lines) + "\n", encoding="utf-8")
        return ingest.load(f)

    def package(self, r: dict) -> extract.Package:
        return extract.parse(ingest.load(r["path"]), self.notice(r["id"], r.get("tbmt", {})), [ingest.load(x["path"]) for x in r.get("tep_kem", [])])

    def review(self, path: str | Path, profile: dict | None = None, rid: str | None = None, tbmt: dict | None = None,
               more: list[str] | None = None) -> dict:
        """Soát một bộ HSMT: tệp chính và các tệp kèm. Có `rid` thì soát lại gói cũ, giữ mọi lựa chọn của người dùng."""
        if rid:
            self.get(rid)
        new, rid = rid is None, rid or uuid.uuid4().hex[:12]
        with self.busy[rid]:
            return self._review(path, profile, rid, tbmt, more, new)

    def _review(self, path, profile, rid: str, tbmt, more, new: bool) -> dict:
        t0 = time.monotonic()
        self.apply_due(dt.date.today())
        ingest.retry_ocr()
        old = {} if new else self.get(rid)
        tbmt = old.get("tbmt", {}) if tbmt is None else tbmt
        more = [x["path"] for x in old.get("tep_kem", [])] if more is None else more
        doc, extra = ingest.load(path), [ingest.load(x) for x in more]
        p = extract.parse(doc, self.notice(rid, tbmt), extra)
        tr = Trace(self.var / "trace" / f"{rid}.jsonl")
        for d in p.files:
            tr.log("doc", tep=d.name, sha256=d.sha256, trang=len(d.pages), dieu_khoan=sum(c.src is d for c in p.clauses),
                   yeu_cau=sum(q.evidence.path == d.path for q in p.reqs))
        g = self.gate()
        found = checks.run_checks(p, self.laws, g)
        tr.log("kiem_tat_dinh", so=len(found))
        live = [x for x in self.rules if x.id not in self.state["tat"]]
        sem, stats = rules.run_rules(p, live, self.laws, g, self.llm, set(self.state["khoa"]))
        stats["luat_tat"] = len(self.rules) - len(live)
        tr.log("luat_yaml", so=len(sem), **stats)
        typed = {(d.path, x.no): x.by for d in p.files for x in d.pages if x.by}
        for c in found + sem:                       # chữ chép từ ảnh có thể sai nên không được coi là đã xác định
            if (by := sorted({typed[k] for e in c.evidence if (k := (e.path, e.page)) in typed})):
                c.checks["tu_anh"] = by
                if c.verdict == "CONFIRMED":
                    c.verdict, c.reason = "REVIEW", "Đoạn trích lấy từ ảnh, cần đối chiếu bản gốc."
        claims = sorted(found + sem, key=lambda c: ORDER[c.verdict])
        for c in claims:
            tr.log("ket_luan", id=c.claim_id, verdict=c.verdict, checks={k: c.checks.get(k) for k in ("exists", "entailment", "consensus")})
        missing = [n for n, v in (("tên gói thầu", p.ten_goi), ("chủ đầu tư", p.chu_dau_tu), ("ngày phát hành", p.phat_hanh),
                                  ("thời điểm đóng thầu", p.dong_thau)) if not v]
        unread = {d.name: [x.no for x in d.pages if x.unread] for d in p.files}
        n_unread = sum(map(len, unread.values()))
        warn = ([f"HSMT không ghi {', '.join(missing)}. Các kiểm tra phụ thuộc vào đó bị bỏ qua; hãy điền từ thông báo mời thầu."] if missing else []) + \
               [f"Trang {_spans(v)} của {k} là ảnh chưa đọc được chữ. Nội dung các trang này CHƯA được kiểm." for k, v in unread.items() if v] + \
               [f"Trang {_spans(v)} của {d.name} có phông chữ lỗi nên chữ bị rụng ký tự, con số có thể thiếu. Hãy dùng bản PDF khác hoặc đọc bằng SmartReader."
                for d in p.files if (v := [x.no for x in d.pages if x.broken])] + \
               [f"Tệp {d.name} {d.note}." for d in p.files if d.note]
        if typed:
            warn.append(f"{len(typed)} trang dùng chữ lấy từ ảnh ({', '.join(sorted(set(typed.values())))}). Phát hiện dựa trên các trang này cần đối chiếu bản gốc.")
        if stats["lo_loi"]:
            warn.append(f"Mô hình không trả lời được {stats['lo_loi']} lô điều khoản. Các lô đó chỉ được lọc bằng từ khóa.")
        if stats["luat_khoa"]:
            warn.append(f"{len(stats['luat_khoa'])} luật kiểm đang khóa vì quy định thay đổi nên chưa chạy cho gói này. Rà lại luật, mở khóa rồi soát lại.")
        nl = fit.fit(p, profile) if profile else None
        ask = sum(c.verdict != "CONFIRMED" for c in claims)
        if nl and nl["quyet_dinh"] == "NEN_DU" and ask:
            nl |= {"quyet_dinh": "HOI_TRUOC", "ly_do": f"Đủ năng lực, nhưng HSMT có {ask} điều khoản nên hỏi làm rõ trước khi quyết."}
        r = {"id": rid, "luc": dt.datetime.now().isoformat(timespec="seconds"), "tep": doc.name, "path": str(path),
             "sha256": doc.sha256, "tep_kem": [{"tep": d.name, "path": d.path, "sha256": d.sha256, "trang": len(d.pages)} for d in extra],
             "che_do": self.mode, "canh_bao": warn, "chua_doc": n_unread,
             "goi": {k: getattr(p, k) for k in ("ten_goi", "chu_dau_tu", "loai", "gia", "dia_diem", "phat_hanh", "dong_thau", "thoi_gian", "mau", "tui")}
                    | {"suy_loai": p.suy_loai}, "phan": p.phan,
             "luat_ap_dung": self.laws.framework_at(p.phat_hanh) if p.phat_hanh else None,
             "han": checks.deadlines(p), "phat_hien": [c.as_dict() for c in claims], "thong_ke": stats,
             "yeu_cau": [{"loai": q.kind, "ten": extract.LABELS[q.kind], "text": q.text, "noi": f"{q.chapter}, {q.label}", "gia_tri": q.value, "them": q.extra,
                          "evidence": q.evidence.__dict__} for q in p.reqs],
             "tbmt": tbmt, "thieu": missing, "tep_tbmt": p.notice.path if p.notice else None,
             "mau": {k: v for k, v in template.split(p).items() if k != "doan"}, "dap_ung": old.get("dap_ung", {}), "sua_doi": old.get("sua_doi"),
             "nang_luc": nl, "hsdt": None, "can_chay_lai": "", "phu_trach": "",
             "giay": round(time.monotonic() - t0, 2), "trang": sum(len(d.pages) for d in p.files), "dieu_khoan": len(p.clauses)}
        r["van_tay"] = fingerprint(r)
        r["giong_truoc"] = None if new else old.get("van_tay") == r["van_tay"]
        tr.log("van_tay", dau=r["van_tay"])
        with self.mutex:
            if not new:                             # đọc lại ngay trước khi ghi: trong lúc soát có thể có người vừa duyệt
                old = self.get(rid)
                r["phu_trach"], r["dap_ung"], r["sua_doi"] = old["phu_trach"], old.get("dap_ung", {}), old.get("sua_doi")
                kept = {c["claim_id"]: {k: c[k] for k in ("duyet", "duyet_boi", "duyet_luc") if k in c} for c in old["phat_hien"] if c.get("duyet")}
                for c in r["phat_hien"]:
                    c |= kept.get(c["claim_id"], {})
            out = self.save(r)
        bids = [d["path"] for d in (old.get("hsdt") or {}).get("tai_lieu", [])]
        return self.check_bid(rid, bids, (profile or {}).get("ten", "")) if bids and all(Path(x).is_file() for x in bids) else out     # kiểm lại theo HSMT mới

    def revise(self, rid: str, path: str, profile: dict | None) -> dict:
        """Chủ đầu tư phát hành bản sửa đổi: so với bản đang dùng, rồi soát lại theo bản mới. Lựa chọn duyệt và đánh dấu được giữ."""
        with self.busy[rid]:
            r = self.get(rid)
            diff = compare.compare(self.package(r), self.package(r | {"path": path}))
            out = self.review(path, profile, rid)
            with self.mutex:
                out = self.get(rid)
                out["sua_doi"] = diff | {"tep_cu": r["tep"], "tep_moi": out["tep"], "luc": out["luc"], "path_cu": r["path"]}
                Trace(self.var / "trace" / f"{rid}.jsonl").log("sua_doi_hsmt", tep_cu=r["tep"], tep_moi=out["tep"], **diff["dem"])
                return self.save(out)

    # ---- kết quả đấu thầu và kế hoạch nhiều gói ----
    def awards(self) -> list[market.Award]:
        f = self.var / "ket-qua"
        return [*market.seed(), *(a for x in sorted(f.glob("*.*")) for a in market.read(x)[0])] if f.is_dir() else list(market.seed())

    def notices(self) -> list[find.Notice]:
        """Gói đang mời thầu: dữ liệu công khai có sẵn, gói tự lấy, cộng bảng hoặc chữ người dùng đưa vào. Trùng mã thì bản mới của người dùng thắng."""
        f, out = self.var / "thong-bao", {x.id: x for x in [*find.seed(), *self.feed.notices()]}
        for x in sorted(f.glob("*.*")) if f.is_dir() else []:
            out |= {n.id: n for n in (find.paste(x.read_text(encoding="utf-8")) if x.suffix == ".txt" else find.read(x)[0])}
        return list(out.values())

    def find(self, profile: dict) -> dict:
        return find.rank(self.notices(), profile, self.awards(), dt.date.today())

    def forecast(self, rid: str, company: str = "") -> dict:
        r = self.get(rid)
        return market.forecast(self.awards(), r["goi"], market.key(company))

    def quote(self, rid: str, cost: int, margin: float) -> dict:
        """Không lưu và không ghi nhật ký: giá vốn là bí mật của công ty."""
        return market.quote(self.awards(), self.get(rid)["goi"], cost, margin)

    def portfolio(self, profile: dict, skip: set[str]) -> dict:
        return plan.portfolio(self.all(), profile, dt.date.today(), skip)

    # ---- hỏi hồ sơ ----
    def desk(self, rid: str) -> ask.Desk:
        r = self.get(rid)
        key = f"{r['luc']}|{len(r['phat_hien'])}"
        if (hit := self.desks.get(rid)) and hit[0] == key:
            return hit[1]
        with self.busy[rid]:
            if (hit := self.desks.get(rid)) and hit[0] == key:
                return hit[1]
            d = ask.Desk(self.package(r), r)
            self.desks[rid] = (key, d)
            for k in list(self.desks)[:-6]:
                self.desks.pop(k, None)
            return d

    def ask(self, rid: str, q: str) -> dict:
        day = self.get(rid)["goi"]["phat_hanh"]
        out = ask.answer(self.desk(rid), q, self.llm, self.find_law, dt.date.fromisoformat(day) if day else dt.date.today())
        Trace(self.var / "trace" / f"{rid}.jsonl").log("hoi", hoi=q[:200], may=out["may"], so_cau=len(out["tra_loi"]), so_doan=len(out["doan"]), bo=out["bo"])
        return out

    # ---- phần riêng của gói và bảng đáp ứng ----
    def own(self, rid: str) -> dict:
        d = self.desk(rid)
        if d.own is None:
            d.own = template.split(d.p)
        return d.own

    def matrix(self, rid: str) -> list[dict]:
        r = self.get(rid)
        return matrix.build(self.desk(rid).p, r["nang_luc"], self.own(rid), r["hsdt"])

    # ---- chấm thử, đối tác liên danh, tự thử bộ kiểm ----
    def panel(self, rid: str, company: str = "") -> dict:
        r = self.get(rid)
        return panel.grade(r["nang_luc"], r["hsdt"], self.matrix(rid), r["dap_ung"]) | {"doi_tac": self.allies(rid, company), "tu_thu": (r["hsdt"] or {}).get("tu_thu")}

    def allies(self, rid: str, company: str = "") -> dict | None:
        return ally.suggest(self.awards(), self.desk(rid).p, self.get(rid)["nang_luc"], company)

    def selftest(self, rid: str, company: str = "", write: bool = True) -> dict | None:
        """Cài lỗi vào bản sao thư bảo lãnh của gói rồi đếm số lỗi bắt được. Thư gốc không bị đụng tới."""
        with self.busy[rid]:
            docs = [ingest.load(d["path"]) for d in (self.get(rid)["hsdt"] or {}).get("tai_lieu", []) if Path(d["path"]).is_file()]
            if not (letter := next((d for d in docs if bid.kind_of(d) == "bao_lanh"), None)):
                return None
            got = mutate.run(self.desk(rid).p, letter, self.gate(), docs, company)
            if got and write:
                Trace(self.var / "trace" / f"{rid}.jsonl").log("tu_thu", tep=letter.name, sha256=letter.sha256, cai=got["cai"], bat=got["bat"], bao_nham=len(got["bao_nham"]))
                with self.mutex:
                    r = self.get(rid)
                    r["hsdt"]["tu_thu"] = got
                    self.save(r)
            return got

    def mark(self, rid: str, item: str, xong: bool, ghi_chu: str) -> dict:
        """Đánh dấu một dòng của bảng đáp ứng. Mã dòng tính từ nội dung nên soát lại vẫn giữ được."""
        if item not in {x["id"] for x in self.matrix(rid)}:
            raise KeyError(item)
        with self.mutex:
            r = self.get(rid)
            r.setdefault("dap_ung", {})[item] = {"xong": xong, "ghi_chu": ghi_chu, "nguoi": ACTOR.get(), "luc": dt.datetime.now().isoformat(timespec="seconds")}
            if not xong and not ghi_chu:
                r["dap_ung"].pop(item)
            return self.save(r)["dap_ung"]

    def decide(self, rid: str, claim_id: str, value: str) -> dict:
        with self.mutex:
            r = self.get(rid)
            for c in r["phat_hien"]:
                if c["claim_id"] == claim_id:
                    c |= {"duyet": value, "duyet_boi": ACTOR.get(), "duyet_luc": dt.datetime.now().isoformat(timespec="seconds")}
                    Trace(self.var / "trace" / f"{rid}.duyet.jsonl").log("duyet", id=claim_id, gia_tri=value)
                    return self.save(r)
        raise KeyError(claim_id)

    def assign(self, rid: str, who: str) -> dict:
        with self.mutex:
            r = self.get(rid)
            r["phu_trach"] = who
            Trace(self.var / "trace" / f"{rid}.duyet.jsonl").log("phan_cong", cho=who)
            return self.save(r)

    # ---- trang ảnh: người dùng đọc giúp ----
    def image_pages(self, rid: str) -> list[dict]:
        r, out = self.get(rid), []
        for path in dict.fromkeys([r["path"], *(x["path"] for x in r["tep_kem"]), *(d["path"] for d in (r["hsdt"] or {}).get("tai_lieu", []))]):
            if not Path(path).is_file():
                continue
            d = ingest.load(path)
            out += [{"path": path, "tep": d.name, "page": x.no, "chua_doc": x.unread, "nguoi": x.by, "text": x.text} for x in d.pages if x.unread or x.by]
        return out

    def type_page(self, rid: str, path: str, page: int, text: str, who: str, profile: dict | None) -> dict:
        with self.busy[rid]:
            ingest.save_typed(path, page, text, who)
            Trace(self.var / "trace" / f"{rid}.jsonl").log("nhap_chu", tep=Path(path).name, trang=page, so_ky_tu=len(text.strip()))
            return self.review(self.get(rid)["path"], profile, rid)

    def delete(self, rid: str) -> None:
        """Xóa kết quả và tệp đã tải lên. Tệp nằm ngoài kho, ví dụ gói mẫu, thì giữ nguyên."""
        with self.busy[rid], self.mutex:
            r, store = self.get(rid), (self.var / "files").resolve()
            mine = {f for f in self._files(r) if Path(f).resolve().is_relative_to(store)}
            gone = {ingest.sha_file(f) for f in mine if Path(f).is_file()}
            others = [x for x in self.all() if x["id"] != rid]
            still = {ingest.sha_file(f) for x in others for f in self._files(x) if Path(f).is_file()}
            for f in mine:
                Path(f).unlink(missing_ok=True)
            for sha in gone - still:                # chữ đọc từ ảnh cũng là nội dung hồ sơ, phải xóa theo
                for d in ("ocr", "typed"):
                    (self.var / d / f"{sha}.json").unlink(missing_ok=True)
            for f in (self.path(rid), *(self.var / "trace").glob(f"{rid}.*jsonl")):
                f.unlink(missing_ok=True)
        self.audit("xoa_goi", id=rid, ten=r["goi"]["ten_goi"] or r["tep"])

    @staticmethod
    def _files(r: dict) -> list[str]:
        return [f for f in (r["path"], r.get("tep_tbmt"), (r.get("sua_doi") or {}).get("path_cu"), *(x["path"] for x in r["tep_kem"]),
                            *(d["path"] for d in (r["hsdt"] or {}).get("tai_lieu", []))) if f]

    def history(self, rid: str) -> dict:
        """Nhật ký soát và nhật ký duyệt, kèm kết quả kiểm chuỗi hash của từng tệp."""
        self.get(rid)
        files = [f for f in (self.var / "trace" / f"{rid}.jsonl", self.var / "trace" / f"{rid}.duyet.jsonl") if f.is_file()]
        rows = [json.loads(x) for f in files for x in f.read_text(encoding="utf-8").splitlines()]
        return {"nguyen_ven": all(verify_chain(f) for f in files), "dong": sorted(rows, key=lambda x: x["at"])}

    def papers(self, rid: str, company: str, partners: list[str]) -> list[dict]:
        p = self.desk(rid).p
        return [{"loai": k, "ten": t, "con_dien": draft.docx_file(k, p, company, partners)[1]} for k, t in draft.KINDS.items() if k == "UQ" or (k == "04B") == bool(partners)]

    # ---- bước 2: kiểm HSDT ----
    def check_bid(self, rid: str, paths: list[str], company: str = "") -> dict:
        with self.busy[rid]:
            p, docs = self.package(self.get(rid)), [ingest.load(x) for x in paths]
            got = bid.check_bid(p, docs, self.gate(), company)
            Trace(self.var / "trace" / f"{rid}.jsonl").log("kiem_hsdt", tep=[d["tep"] for d in got["tai_lieu"]], ket_luan=got["ket_luan"], **got["dem"],
                                                                 # đủ để dựng lại đúng lượt kiểm này khi khách báo có lỗi bị bỏ sót
                                                                 sha256=[d.sha256 for d in docs], phat_hanh=str(p.phat_hanh or ""), mau_ho_so=p.mau, thuong_thao=p.thuong_thao, bo_kiem=VERIFIER_VERSION,
                                                                 muc=[f"{i['id']}:{i['status']}" for d in got["tai_lieu"] for i in d["muc"]])
            with self.mutex:
                r = self.get(rid)
                r["hsdt"] = got
                return self.save(r)

    def add_bid(self, rid: str, paths: list[str], company: str = "") -> dict:
        """Thêm tệp hồ sơ dự thầu. Thư mới thay thư cũ cùng loại, loại khác giữ nguyên."""
        kind = lambda x: bid.kind_of(ingest.load(x))        # noqa: E731
        fresh = {kind(x) for x in paths} - {"khac"}
        old = [d["path"] for d in (self.get(rid)["hsdt"] or {}).get("tai_lieu", []) if d["loai"] not in fresh and Path(d["path"]).is_file()]
        return self.check_bid(rid, [*old, *paths], company)

    @staticmethod
    def sort_files(paths: list[str]) -> tuple[list[str], list[str]]:
        """Người dùng thả mọi tệp vào một chỗ: tách hồ sơ mời thầu và hồ sơ dự thầu theo nội dung trang đầu."""
        mine = []
        for x in paths:
            d = ingest.load(x)
            head = " ".join(d.pages[0].text[:700].lower().split()) if d.pages else ""
            if "hồ sơ mời thầu" not in nfc(head)[:200] and bid.kind_of(d) != "khac":
                mine.append(x)
        return [x for x in paths if x not in mine], mine

    # ---- trợ lý ----
    def agent(self, rid: str, profile: dict, goal: str = "", write: bool = True) -> dict:
        """Chạy vòng trợ lý. Không đổi gì từ lần trước thì trả ngay kết quả cũ. Người chỉ có quyền xem thì chạy mà không lưu."""
        with self.busy[rid]:
            r = self.get(rid)
            if not goal and (old := r.get("tro_ly")) and old["dau"] == agent.stamp(r, profile):
                return old
            out = agent.Agent(self, rid, profile, goal, write).run()
            with self.mutex:
                r = self.get(rid)               # vòng trợ lý có thể vừa soát lại
                out["dau"] = agent.stamp(r, profile)
                if write and not goal:
                    r["tro_ly"] = out
                    self.save(r)
            return out

    # ---- bước 3: quy định đổi ----
    def law_change(self, van_ban: str, dieu: list[str], ly_do: str) -> dict:
        """Khóa mọi luật dựa vào điều bị sửa; đánh dấu biên bản đã dùng các luật đó."""
        with self.mutex:
            hit = [x for x in self.rules if x.can_cu["van_ban_id"] == van_ban and (not dieu or x.can_cu.get("dieu") in dieu)]
            for x in hit:
                self.state["khoa"][x.id] = {"ly_do": ly_do, "version": x.version}
            ids = {x.id for x in hit}
            stale = self._stale(ly_do, lambda r: any(c["checks"].get("rule") in ids for c in r["phat_hien"]))
            ev = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "van_ban": van_ban, "dieu": dieu, "ly_do": ly_do,
                  "luat_khoa": sorted(ids), "bien_ban": stale}
            self.state["su_kien"].insert(0, ev)
            self._save_state()
        self.audit("quy_dinh_doi", van_ban=van_ban, dieu=dieu, ly_do=ly_do, luat_khoa=sorted(ids))
        return ev

    def _stale(self, why: str, pick) -> list[str]:
        out = []
        for r in self.all():
            if pick(r):
                r["can_chay_lai"] = why
                self.save(r)
                out.append(r["id"])
        return out

    def unlock(self, rule_id: str) -> list[str]:
        """Mở lại sau khi người duyệt sửa luật. Không qua bộ tự kiểm thì vẫn khóa."""
        with self.mutex:
            self.reload()
            bad = rules.self_test(next(x for x in self.rules if x.id == rule_id))
            if not bad:
                self.state["khoa"].pop(rule_id, None)
                self._save_state()
                self.audit("mo_khoa_luat", luat=rule_id)
        return bad

    def upcoming(self, today: dt.date) -> list[dict]:
        def hit(x: laws.Law) -> list[str]:
            touch = {k: [s.get("dieu") for s in y.sua_boi if s["id"] == x.id] for k, y in self.laws.laws.items()}
            return [r.id for r in self.rules if (r.can_cu["van_ban_id"] in touch and any(d is None or not d or r.can_cu.get("dieu") in d for d in touch[r.can_cu["van_ban_id"]]))
                    or self.laws.laws[r.can_cu["van_ban_id"]].thay_boi == x.id or "/QH" in x.id]
        return [{"id": x.id, "ten": x.ten, "tu": x.tu, "con_ngay": (x.tu - today).days, "luat_anh_huong": hit(x),
                 "ghi_chu": x.ghi_chu} for x in self.laws.laws.values() if x.status(today) == "ENACTED_NOT_EFFECTIVE"]

    # ---- bổ sung văn bản pháp luật ----
    def law_text(self, id_: str) -> str:
        x = self.laws.get(id_)
        f = x.file() if x else None
        if not f:
            return ""
        return f.read_text(encoding="utf-8") if f.suffix == ".txt" and f.is_relative_to(laws.ROOT / "data") else "\n".join(p.text for p in ingest.load(f).pages)

    def find_law(self, query: str, day: dt.date | None = None, k: int = 8) -> list[dict]:
        return self.law_index.search(self.laws, self.law_text, query, day, k)

    def article(self, id_: str, dieu: str) -> str:
        return laws.split_articles(self.law_text(id_)).get(dieu, "")

    def save_law(self, row: dict) -> dict:
        """Lưu văn bản. Điều bị sửa hay văn bản bị thay thế sẽ khóa luật kiểm liên quan, đúng vào ngày có hiệu lực."""
        with self.mutex:
            old = next((r for r in self.store.rows if r["id"] == row["id"]), {})
            row |= {"tep": row.get("tep") or old.get("tep", ""), "them_boi": ACTOR.get() or "người dùng", "luc": dt.datetime.now().isoformat(timespec="seconds")}
            self.store.put(row)
            self.state["cho"] = [x for x in self.state["cho"] if x["boi"] != row["id"]]
            done = {(s["id"], tuple(s["dieu"])) for s in old.get("sua", [])} | {(k, ()) for k in old.get("thay_the", [])}
            for k, d in [(s["id"], s["dieu"]) for s in row["sua"]] + [(k, []) for k in row["thay_the"]]:
                if (k, tuple(d)) not in done or (old.get("tu") and old["tu"] > dt.date.today()):
                    self.state["cho"].append({"boi": row["id"], "van_ban": k, "dieu": d, "tu": str(row["tu"])})
            self.reload()
            self._save_state()
            self.audit("luu_van_ban", id=row["id"], tu=row["tu"], da_doi_chieu=bool(row["kiem"]))
            return {"id": row["id"], "su_kien": self.apply_due(dt.date.today()), "cho": [x for x in self.state["cho"] if x["boi"] == row["id"]]}

    def drop_law(self, id_: str) -> None:
        with self.mutex:
            base = laws.LawTable.load().get(id_)
            used = [r.ten for r in self.rules + self.drafts if r.can_cu["van_ban_id"] == id_]
            if used and not base:
                raise ValueError(f"Luật kiểm “{used[0]}” đang dựa vào văn bản này")
            if not (old := self.store.drop(id_)):
                raise KeyError(id_)
            if old.get("tep") and Path(old["tep"]).resolve().is_relative_to((self.var / "laws").resolve()):
                Path(old["tep"]).unlink(missing_ok=True)
            self.state["cho"] = [x for x in self.state["cho"] if x["boi"] != id_]
            self.reload()
            self._save_state()
        self.audit("bo_van_ban", id=id_)

    def apply_due(self, today: dt.date) -> list[dict]:
        """Tới ngày hiệu lực của văn bản mới thì khóa luật kiểm liên quan, không cần ai nhớ."""
        with self.mutex:
            due = [x for x in self.state["cho"] if x["tu"] <= today.isoformat()]
            if not due:
                return []
            self.state["cho"] = [x for x in self.state["cho"] if x not in due]
            return [self.law_change(x["van_ban"], x["dieu"], f"{x['boi']} " + (f"sửa Điều {', '.join(x['dieu'])} của {x['van_ban']}" if x["dieu"] else f"thay thế {x['van_ban']}")) for x in due]

    # ---- bổ sung luật kiểm ----
    def build_rule(self, form: dict, raw_ok: bool) -> rules.Rule:
        base = next((x for x in self.rules if x.id == form.get("id")), None) or next((x for x in self.drafts if x.id == form.get("id")), None)
        if form.get("id") and not base:
            raise ValueError("Mã luật không tồn tại")
        if not form.get("id"):
            used = [int(x.id[5:]) for x in self.rules + self.drafts if re.fullmatch(r"USER-\d+", x.id)]
            form = form | {"id": f"USER-{max(used, default=0) + 1:03d}"}
        r = rules.from_form(form, self.laws, base, raw_ok)
        live = next((x for x in self.rules if x.id == r.id), None)
        r.d["version"] = live.version + 1 if live else 1
        return r

    def rule_problems(self, r: rules.Rule) -> list[str]:
        """Mọi lý do khiến luật chưa được phép chạy."""
        out, law, c = rules.self_test(r), self.laws.get(r.can_cu["van_ban_id"]), r.can_cu
        if not law.kiem:
            out.append(f"{law.id} chưa được đánh dấu là đã đối chiếu nguồn")
        if (text := self.law_text(law.id)):
            art = laws.split_articles(text).get(c["dieu"])
            flat = lambda s: " ".join(nfc(s).lower().split())     # noqa: E731
            if art is None:
                out.append(f"Toàn văn {law.id} không có Điều {c['dieu']}")
            elif flat(c["trich"]) not in flat(art):
                out.append(f"Đoạn trích không có trong Điều {c['dieu']} của {law.id}")
        return out

    def try_rule(self, r: rules.Rule) -> dict:
        """Chạy thử trên các gói đang có, để thấy trước luật sẽ báo gì. Không lưu lại gì."""
        hits, n = [], 0
        for rep in self.all():
            try:
                p = self.package(rep)
            except (OSError, ValueError):
                continue
            if r.applies(p.loai, p.phat_hanh):
                continue
            n += 1
            hits += [{"id": rep["id"], "goi": rep["goi"]["ten_goi"] or rep["tep"], "trang": c.page, "doan": " ".join(c.text.split())[:300]}
                     for c in p.clauses if rules.fires(r, c.text)]
        return {"loi": self.rule_problems(r), "so_goi": n, "trung": hits[:30], "so_trung": len(hits), "co_toan_van": bool(self.law_text(r.can_cu["van_ban_id"]))}

    def save_draft(self, r: rules.Rule) -> dict:
        r.d |= {"soan_boi": ACTOR.get(), "soan_luc": dt.datetime.now().isoformat(timespec="seconds")}
        with self.mutex:
            replace_file(self.var / "rules/drafts" / f"{r.id}.yaml", yaml.safe_dump(r.d, allow_unicode=True, sort_keys=False, width=200))
            self.reload()
        self.audit("soan_luat", luat=r.id, ten=r.ten)
        return {"id": r.id, "loi": self.rule_problems(r)}

    def drop_draft(self, rule_id: str) -> None:
        with self.mutex:
            if rule_id not in {x.id for x in self.drafts}:
                raise KeyError(rule_id)
            (self.var / "rules/drafts" / f"{rule_id}.yaml").unlink()
            self.reload()
        self.audit("bo_ban_nhap", luat=rule_id)

    def approve_rule(self, rule_id: str) -> list[str]:
        """Đưa bản nháp vào chạy. Còn một lỗi tự kiểm cũng không được."""
        with self.mutex:
            r = next((x for x in self.drafts if x.id == rule_id), None)
            if not r:
                raise KeyError(rule_id)
            if (bad := self.rule_problems(r)):
                return bad
            r.d |= {"duyet_boi": ACTOR.get(), "duyet_luc": dt.datetime.now().isoformat(timespec="seconds")}
            replace_file(self.var / "rules" / f"{r.id}.yaml", yaml.safe_dump(r.d, allow_unicode=True, sort_keys=False, width=200))
            (self.var / "rules/drafts" / f"{r.id}.yaml").unlink()
            self.state["khoa"].pop(r.id, None)
            self.state["tat"].pop(r.id, None)
            self.reload()
            self._save_state()
            self._outdated(f"Luật kiểm “{r.ten}” vừa có bản {r.version}", r)
        self.audit("duyet_luat", luat=r.id, version=r.version, ten=r.ten)
        return []

    def _outdated(self, why: str, r: rules.Rule) -> None:
        today = dt.date.today().isoformat()
        self._stale(why, lambda x: (x["goi"]["dong_thau"] or "9") >= today
                    and not r.applies(x["goi"]["loai"], dt.date.fromisoformat(x["goi"]["phat_hanh"]) if x["goi"]["phat_hanh"] else None))

    def switch_rule(self, rule_id: str, on: bool) -> None:
        with self.mutex:
            r = next((x for x in self.rules if x.id == rule_id), None)
            if not r:
                raise KeyError(rule_id)
            if on:
                self.state["tat"].pop(rule_id, None)
            else:
                self.state["tat"][rule_id] = {"nguoi": ACTOR.get(), "luc": dt.datetime.now().isoformat(timespec="seconds")}
            self._save_state()
            self._outdated(f"Luật kiểm “{r.ten}” vừa được {'bật' if on else 'tắt'}", r)
        self.audit("bat_luat" if on else "tat_luat", luat=rule_id)
