"""表記揺れの正規化(全角数字・和暦・空白)。直せないものは None を返し、推測で埋めない。"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

_ERAS = {"令和": 2018, "R": 2018, "平成": 1988, "H": 1988}


def _nfkc(s: str) -> str:
    # 全角英数字・全角ハイフン類を半角へ。長音記号に化けたハイフンも揃える
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"[‐‑‒–—―ー−－]", "-", s).strip()


def normalize_postal(s: str | None) -> str | None:
    if not s:
        return None
    t = _nfkc(s).replace("〒", "").replace(" ", "")
    m = re.fullmatch(r"(\d{3})-?(\d{4})", t)
    return f"{m.group(1)}-{m.group(2)}" if m else None


def _ymd(y: int, m: int, d: int) -> str | None:
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def normalize_date(s: str | None) -> str | None:
    if not s:
        return None
    t = unicodedata.normalize("NFKC", s).strip()
    m = re.fullmatch(r"(令和|平成|R|H)\s*(\d{1,2}|元)\s*[年.\-/]\s*(\d{1,2})\s*[月.\-/]\s*(\d{1,2})\s*日?", t)
    if m:
        n = 1 if m.group(2) == "元" else int(m.group(2))
        iso = _ymd(_ERAS[m.group(1)] + n, int(m.group(3)), int(m.group(4)))
        # 元号の実在の期間の外(平成38年・令和0年など)は読み取りではなく推測になるので変換しない
        if iso is None or n < 1:
            return None
        if m.group(1) in ("平成", "H") and iso > "2019-04-30":
            return None
        if m.group(1) in ("令和", "R") and iso < "2019-05-01":
            return None
        return iso
    t = _nfkc(t)
    m = re.fullmatch(r"(\d{4})\s*[年/\-.]\s*(\d{1,2})\s*[月/\-.]\s*(\d{1,2})\s*日?", t)
    if m:
        return _ymd(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def normalize_name(s: str | None) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or ""))


def normalize_employee_id(s: str | None) -> str | None:
    if not s:
        return None
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).upper()


def normalize_amount(v) -> int | None:
    """「13,820円」「13820」「１３，８２０」→ 13820。数字が無ければ None。"""
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    t = re.sub(r"[,円\s]", "", unicodedata.normalize("NFKC", str(v)))
    return int(t) if re.fullmatch(r"\d+", t) else None
