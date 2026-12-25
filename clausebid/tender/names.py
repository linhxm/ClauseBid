"""So tên riêng trong thư bảo lãnh: đơn vị thụ hưởng, nhà thầu, gói thầu. Thiếu một chữ, sai một dấu đều phải nêu ra.

Điểm d khoản 3 Điều 26 NĐ 214/2025: thư bảo lãnh không đúng tên đơn vị thụ hưởng là không hợp lệ. Vì vậy phải so ở mọi chỗ
nhắc tên, không chỉ dòng đầu, và không bỏ qua chữ nào.
"""
from __future__ import annotations

import difflib
import re

from ..core.textvi import nfc

# Viết tắt quen dùng: cùng một đơn vị nhưng không còn đúng nguyên văn, nên để người xem quyết định.
SHORT = {"qlda": "quản lý dự án", "bqlda": "ban quản lý dự án", "bql": "ban quản lý", "đtxd": "đầu tư xây dựng", "ubnd": "ủy ban nhân dân", "tnhh": "trách nhiệm hữu hạn",
         "cp": "cổ phần", "mtv": "một thành viên", "tm": "thương mại", "dv": "dịch vụ", "xd": "xây dựng", "tp": "thành phố", "ptnt": "phát triển nông thôn", "đt": "đầu tư", "cty": "công ty", "bv": "bệnh viện"}
OLD = (("uỷ", "ủy"), ("oà", "òa"), ("oá", "óa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"), ("uý", "úy"), ("uỳ", "ùy"), ("uỹ", "ũy"), ("uỵ", "ụy"), ("oè", "òe"), ("oé", "óe"))
Word = tuple[str, int, int]


def words(s: str, base: int = 0) -> list[Word]:
    """Từng chữ viết thường, giữ dấu, kèm vị trí gốc. Hai cách đặt dấu cũ và mới được coi là một."""
    out = []
    for m in re.finditer(r"\w+", s):
        w = nfc(m[0]).lower()
        for a, b in OLD:
            w = w.replace(a, b)
        out.append((w, base + m.start(), base + m.end()))
    return out


def full(ws: list[str]) -> list[str]:
    return [x for w in ws for x in SHORT.get(w, w).split()]


def compare(name: str, got: list[str]) -> tuple[bool | None, str]:
    """(True đúng nguyên văn, None viết tắt, False sai) và câu nêu chữ khác."""
    want = [w for w, *_ in words(name)]
    if want == got:
        return True, ""
    if full(want) == full(got):
        return None, "viết tắt, không đúng nguyên văn"
    say = []
    for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        x, y = " ".join(want[a:b]), " ".join(got[c:d])
        if op != "equal":
            say.append(f"thiếu chữ “{x}”" if not y else f"thừa chữ “{y}”" if not x else f"“{x}” thành “{y}”")
    return False, ", ".join(say)


def mentions(text: str, name: str, others: list[str] = (), after: str = "") -> list[tuple[bool | None, str, int, int]]:
    """Mọi chỗ nhắc tới tên này: đúng, viết tắt, hoặc gần giống nhưng sai chữ. `others` là tên của đơn vị khác trong cùng thư.

    `after`: chỗ gần giống chỉ tính khi đứng ngay sau cụm này. Tên gói thật có khi chỉ là “Thi công xây dựng”, trùng với chữ trong tên công ty.
    """
    want = [w for w, *_ in words(name)]
    n, ws = len(want), words(text)
    if not n:
        return []
    toks, taken, out = [w for w, *_ in ws], [False] * len(ws), []
    for x in sorted({tuple(w for w, *_ in words(o)) for o in others if o} - {tuple(want)}, key=len, reverse=True):
        for i in range(len(toks) - len(x) + 1):         # tên của đơn vị khác không phải là cách viết sai của tên này
            if len(x) >= 3 and tuple(toks[i:i + len(x)]) == x and not (len(x) < n and toks[i:i + n] == want):
                taken[i:i + len(x)] = [True] * len(x)
    for i in range(len(toks) - n + 1):
        if toks[i:i + n] == want and not any(taken[i:i + n]):
            taken[i:i + n] = [True] * n
            out.append((True, "", ws[i][1], ws[i + n - 1][2]))
    if n < 3:
        return out
    found, bag = [], set(want)
    for i in range(len(toks)):
        if taken[i] or toks[i] not in bag and SHORT.get(toks[i], "").split(" ")[0] not in bag:
            continue
        for size in range(2, n + 3):
            piece = toks[i:i + size]
            if len(piece) < size or len(full(piece)) < n - max(2, n // 4) or any(taken[i:i + size]) or (piece[-1] not in bag and SHORT.get(piece[-1], " ").split(" ")[-1] not in bag):
                continue
            if after and after not in " ".join(toks[max(0, i - len(after.split()) - 2):i]):
                continue
            r = max(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() for a, b in ((want, piece), (full(want), full(piece))))
            if r >= (.8 if n > 4 else .75):
                found.append((r, -size, i, size))
    for _, _, i, size in sorted(found, reverse=True):
        if any(taken[i:i + size]):
            continue
        taken[i:i + size] = [True] * size
        ok, why = compare(name, toks[i:i + size])
        out.append((ok, why, ws[i][1], ws[i + size - 1][2]))
    return sorted(out, key=lambda x: x[2])
