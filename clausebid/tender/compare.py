"""So hai bản hồ sơ mời thầu của cùng một gói: con số nào đổi, câu nào thêm, bỏ hay sửa."""
from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher

from ..core.textvi import fmt_date, fmt_money, fold
from .extract import LABELS, Package

_CUT = re.compile(r"(?<=[.;:!?])\s+(?=\S)|\n(?=\s*(?:[-+•]|\d+(?:\.\d+)*[.)]|[a-zđ]\)))")
IMPORTANT = re.compile(r"\d|phải|không được|bị loại|bắt buộc|tối thiểu|trong vòng", re.I)
FACTS = (("dong_thau", "Thời điểm đóng thầu"), ("phat_hanh", "Ngày phát hành"), ("gia", "Giá gói thầu"), ("thoi_gian", "Thời gian thực hiện"), ("loai", "Lĩnh vực"))


def _lines(p: Package) -> list[tuple[str, str, object, int, int]]:
    out = []
    for c in p.clauses:
        if p.notice and c.src is p.notice:
            continue
        at = 0
        for m in [*_CUT.finditer(c.text), None]:
            b = m.start() if m else len(c.text)
            t = c.text[at:b]
            a = at + len(t) - len(t.lstrip())
            if len(k := fold(t)) > 3:
                out.append((k, " ".join(t.split()), c, a, b))
            at = m.end() if m else b
    return out


def _show(kind: str, v) -> str:
    if v is None or v == "":
        return "không ghi"
    if kind in {"gia", "doanh_thu", "hop_dong_tt", "bao_dam", "nguon_luc"} and isinstance(v, (int, float)):
        return fmt_money(int(v))
    if hasattr(v, "year"):
        return fmt_date(v)
    if kind == "thoi_gian":
        return f"{round(v, 1):g} tháng".replace(".", ",")
    return str(v)


def _spans(a: str, b: str) -> tuple[list, list]:
    """Khoảng chữ bị bỏ ở bản cũ và được thêm ở bản mới, tính theo từ."""
    wa, wb = [m.span() for m in re.finditer(r"\S+", a)], [m.span() for m in re.finditer(r"\S+", b)]
    old, new = [], []
    for op, i, j, k, n in SequenceMatcher(None, [a[x:y] for x, y in wa], [b[x:y] for x, y in wb], autojunk=False).get_opcodes():
        if op != "equal":
            if j > i:
                old.append([wa[i][0], wa[j - 1][1]])
            if n > k:
                new.append([wb[k][0], wb[n - 1][1]])
    return old, new


def compare(old: Package, new: Package) -> dict:
    facts = [{"ten": t, "cu": _show(k, getattr(old, k)), "moi": _show(k, getattr(new, k))} for k, t in FACTS if getattr(old, k) != getattr(new, k)]

    def need(p: Package) -> dict:
        return {(r.kind, str(r.value), r.extra.get("so_luong")): r for r in p.reqs}

    a, b, reqs = need(old), need(new), []
    gone, came = [r for k, r in a.items() if k not in b], [r for k, r in b.items() if k not in a]
    text = lambda r: (f"{r.extra['so_luong']} " if r.kind in {"nhan_su", "thiet_bi"} else f"{r.extra['so_luong']} hợp đồng, " if r.extra.get("so_luong") else "") + _show(r.kind, r.value)       # noqa: E731
    for r in gone:
        # Cùng loại, và với nhân sự hay thiết bị thì phải cùng tên, mới coi là một yêu cầu được sửa
        mate = next((x for x in came if x.kind == r.kind and (r.kind not in {"nhan_su", "thiet_bi", "chung_chi"} or fold(str(x.value)) == fold(str(r.value)))), None)
        if mate:
            came.remove(mate)
        reqs.append({"ten": LABELS[r.kind], "cu": text(r), "moi": text(mate) if mate else "đã bỏ", "evidence": mate.evidence.__dict__ if mate else None})
    reqs += [{"ten": LABELS[r.kind], "cu": "không có", "moi": text(r), "evidence": r.evidence.__dict__} for r in came]

    la, lb = _lines(old), _lines(new)
    ca, cb = Counter(x[0] for x in la), Counter(x[0] for x in lb)
    left, right = [], []
    for src, other, dst in ((la, Counter(cb), left), (lb, Counter(ca), right)):
        for x in src:
            if other[x[0]] > 0:
                other[x[0]] -= 1
            else:
                dst.append(x)
    rows, used = [], set()
    for x in right:
        best, mate = 0.6, None
        wx = x[0].split()
        for i, y in enumerate(left):
            if i in used or y[2].role != x[2].role or not 0.4 <= len(y[0]) / len(x[0]) <= 2.5:
                continue
            m = SequenceMatcher(None, y[0].split(), wx, autojunk=False)
            if m.quick_ratio() > best and (s := m.ratio()) > best:
                best, mate = s, i
        ev = x[2].span(new.doc, x[3], x[4]).__dict__
        row = {"trang": x[2].page, "moi": x[1], "evidence": ev, "noi": x[2].chapter}
        if mate is None:
            rows.append(row | {"kieu": "them", "cu": "", "to_cu": [], "to_moi": []})
        else:
            used.add(mate)
            o, n = _spans(left[mate][1], x[1])
            rows.append(row | {"kieu": "sua", "cu": left[mate][1], "to_cu": o, "to_moi": n})
    rows += [{"kieu": "bo", "trang": y[2].page, "cu": y[1], "moi": "", "to_cu": [], "to_moi": [], "evidence": None, "noi": y[2].chapter} for i, y in enumerate(left) if i not in used]
    for r in rows:
        r["quan_trong"] = bool(IMPORTANT.search(" ".join((r["moi"] or r["cu"])[a:b] for a, b in r["to_moi"]) if r["kieu"] == "sua" and r["to_moi"] else r["moi"] or r["cu"]))
    return {"thong_tin": facts, "yeu_cau": reqs, "doan": rows, "dem": {k: sum(r["kieu"] == k for r in rows) for k in ("sua", "them", "bo")}}
