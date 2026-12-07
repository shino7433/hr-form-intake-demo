"""読み取り結果の検査と伏せ字。ひとつでも Issue が付いた届出は取り込まない(人が確認する)。"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from datetime import date, timedelta

from .normalize import normalize_amount, normalize_date, normalize_employee_id, normalize_name, normalize_postal

MASKED = "(保持しません)"
_SEP = r"[\s\-‐‑‒–—―ー−－]*"  # 半角・全角の空白とハイフンの類似文字
_MY_NUMBER = re.compile(rf"(?<!\d)\d{{4}}{_SEP}\d{{4}}{_SEP}\d{{4}}(?!\d)")

COMMON_REQUIRED = ("employee_id", "name", "effective_date")
REQUIRED = {
    "address_change": ("postal_code", "address"),
    "commute_change": ("commute_route", "monthly_pass_yen"),
    "name_change": ("new_last_name", "new_last_name_kana"),
    "dependent_change": ("action", "dependent_name", "relationship"),
}
LABELS = {
    "employee_id": "社員番号", "name": "氏名", "effective_date": "異動日",
    "postal_code": "郵便番号", "address": "住所", "commute_route": "通勤経路",
    "monthly_pass_yen": "1か月定期代", "new_last_name": "新しい姓", "new_last_name_kana": "新しい姓(フリガナ)",
    "action": "区分", "dependent_name": "扶養家族の氏名", "relationship": "続柄", "form_type": "届出の種類",
}
FORM_NAMES = {"address_change": "住所変更届", "commute_change": "通勤経路変更届",
              "name_change": "氏名変更届", "dependent_change": "扶養異動届"}
DATE_PAST_DAYS = 90
DATE_FUTURE_DAYS = 180
MAX_PASS_YEN = 100_000


@dataclass(frozen=True)
class Issue:
    code: str
    message: str


def mask_sensitive(record: dict) -> dict:
    out = copy.deepcopy(record)
    if out.get("my_number"):
        out["my_number"] = MASKED

    def scrub(v):
        if isinstance(v, str):
            return _MY_NUMBER.sub(MASKED, v)
        if isinstance(v, list):
            return [scrub(x) for x in v]
        if isinstance(v, dict):
            return {k: scrub(x) for k, x in v.items()}
        return v

    return {k: (v if k == "my_number" else scrub(v)) for k, v in out.items()}


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def check(record: dict, master: dict[str, dict], today: date) -> list[Issue]:
    if record.get("extract_error"):
        return [Issue("extract_failed", f"読み取りに失敗しました: {record['extract_error']}")]

    issues: list[Issue] = []
    eid = normalize_employee_id(record.get("employee_id"))
    if eid and eid not in master:
        # 本人が特定できないので、それ以上の照合はしない
        return [Issue("unknown_employee", f"社員番号 {eid} が人事マスタにありません")]

    for u in record.get("unreadable") or []:
        label = LABELS.get(u.get("field"), u.get("field"))
        issues.append(Issue("unreadable", f"{label}を読み取れませんでした({u.get('reason', '理由不明')})"))

    form_type = record.get("form_type")
    if form_type not in REQUIRED:
        issues.append(Issue("missing_field", "届出の種類を判別できません"))
        required = COMMON_REQUIRED
    else:
        required = COMMON_REQUIRED + REQUIRED[form_type]
    unreadable_fields = {u.get("field") for u in record.get("unreadable") or []}
    for f in required:
        if _blank(record.get(f)) and f not in unreadable_fields:
            issues.append(Issue("missing_field", f"{LABELS.get(f, f)}が空欄です"))

    if eid and not _blank(record.get("name")):
        row = master[eid]
        if normalize_name(record["name"]) != normalize_name(row["last_name"] + row["first_name"]):
            issues.append(Issue("name_mismatch",
                                f"氏名「{record['name']}」が人事マスタ({row['last_name']} {row['first_name']})と一致しません"))

    if not _blank(record.get("effective_date")):
        iso = normalize_date(record["effective_date"])
        if iso is None:
            issues.append(Issue("bad_date", f"日付「{record['effective_date']}」を解釈できません"))
        else:
            d = date.fromisoformat(iso)
            if not (today - timedelta(days=DATE_PAST_DAYS) <= d <= today + timedelta(days=DATE_FUTURE_DAYS)):
                issues.append(Issue("date_out_of_range",
                                    f"日付 {iso} が想定の範囲(過去{DATE_PAST_DAYS}日〜{DATE_FUTURE_DAYS}日先)の外です"))

    if form_type in REQUIRED:
        own = set(COMMON_REQUIRED) | set(REQUIRED[form_type]) | ({"my_number"} if form_type == "dependent_change" else set())
        foreign = [f for t, fs in REQUIRED.items() if t != form_type for f in fs
                   if f not in own and not _blank(record.get(f))]
        if form_type != "dependent_change" and not _blank(record.get("my_number")):
            foreign.append("my_number")
        if foreign:
            names = "・".join(LABELS.get(f, "マイナンバー" if f == "my_number" else f) for f in foreign)
            issues.append(Issue("type_mismatch", f"{FORM_NAMES[form_type]}に、別の届出の項目({names})が記入されています"))

    if form_type == "dependent_change" and not _blank(record.get("action")):
        if record["action"] not in ("追加", "削除"):
            issues.append(Issue("bad_value", f"区分「{record['action']}」は「追加」「削除」のどちらでもありません"))
        elif record["action"] == "削除" and eid and str(master[eid].get("dependents_count", "")).strip() in ("0", ""):
            issues.append(Issue("inconsistent", "扶養家族の削除ですが、人事マスタの扶養人数が0人です"))

    if form_type == "address_change" and not _blank(record.get("postal_code")):
        if normalize_postal(record["postal_code"]) is None:
            issues.append(Issue("bad_postal", f"郵便番号「{record['postal_code']}」の形式が正しくありません"))

    if form_type == "commute_change" and record.get("monthly_pass_yen") is not None:
        yen = normalize_amount(record["monthly_pass_yen"])
        if yen is None or not (0 < yen <= MAX_PASS_YEN):
            issues.append(Issue("bad_amount", f"定期代「{record['monthly_pass_yen']}」が想定の範囲(1〜{MAX_PASS_YEN:,}円)の外です"))

    return issues
