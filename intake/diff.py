"""人事マスタの現在値と届出の内容を比べ、変更前 → 変更後の差分を作る。"""
from __future__ import annotations

from dataclasses import dataclass, field

from .checks import Issue
from .normalize import normalize_amount, normalize_postal


@dataclass(frozen=True)
class Change:
    field: str
    label: str
    before: str
    after: str


@dataclass
class Result:
    source: str
    record: dict
    issues: list[Issue] = field(default_factory=list)
    changes: list[Change] = field(default_factory=list)

    @property
    def importable(self) -> bool:
        return not self.issues


def _pairs(record: dict, row: dict) -> list[tuple[str, str, str | None]]:
    t = record.get("form_type")
    if t == "address_change":
        return [("postal_code", "郵便番号", normalize_postal(record.get("postal_code"))),
                ("address", "住所", record.get("address"))]
    if t == "commute_change":
        yen = normalize_amount(record.get("monthly_pass_yen"))
        return [("commute_route", "通勤経路", record.get("commute_route")),
                ("monthly_pass_yen", "1か月定期代", None if yen is None else str(yen))]
    if t == "name_change":
        return [("last_name", "姓", record.get("new_last_name")),
                ("last_name_kana", "姓(フリガナ)", record.get("new_last_name_kana"))]
    if t == "dependent_change":
        delta = {"追加": 1, "削除": -1}.get(record.get("action") or "")
        if delta is None:
            return []
        current = int(row.get("dependents_count") or 0)
        return [("dependents_count", "扶養人数", str(max(current + delta, 0)))]
    return []


def build_changes(record: dict, master_row: dict) -> list[Change]:
    out = []
    for f, label, after in _pairs(record, master_row):
        if after is None:
            continue
        before = (master_row.get(f) or "").strip()
        if after.strip() != before:
            out.append(Change(f, label, before, after.strip()))
    return out
