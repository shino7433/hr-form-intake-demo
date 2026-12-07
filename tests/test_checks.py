from datetime import date

from intake.checks import check, mask_sensitive

TODAY = date(2026, 12, 7)
MASTER = {
    "E0001": {"employee_id": "E0001", "last_name": "山田", "first_name": "太郎"},
}


def rec(**kw):
    base = {"form_type": "address_change", "employee_id": "E0001", "name": "山田 太郎",
            "effective_date": "2027-01-05", "postal_code": "150-0001",
            "address": "東京都渋谷区神宮前1-1-1", "unreadable": []}
    base.update(kw)
    return base


def codes(r):
    return [i.code for i in check(r, MASTER, TODAY)]


def test_clean_record_has_no_issues():
    assert codes(rec()) == []


def test_name_space_insensitive():
    assert codes(rec(name="山田　太郎")) == []


def test_name_mismatch():
    assert "name_mismatch" in codes(rec(name="山田 次郎"))


def test_unknown_employee():
    assert codes(rec(employee_id="E9999", name="誰か")) == ["unknown_employee"]


def test_missing_field_by_type():
    assert "missing_field" in codes(rec(address=None))
    assert "missing_field" in codes(rec(form_type="commute_change", commute_route=None, monthly_pass_yen=12000,
                                       postal_code=None, address=None))


def test_bad_postal():
    assert "bad_postal" in codes(rec(postal_code="15-01"))


def test_bad_date():
    assert "bad_date" in codes(rec(effective_date="令和8年2月30日"))


def test_date_out_of_range():
    assert "date_out_of_range" in codes(rec(effective_date="2027-12-01"))
    assert "date_out_of_range" in codes(rec(effective_date="2026-08-01"))


def test_bad_amount():
    r = rec(form_type="commute_change", commute_route="JR線 A〜B", monthly_pass_yen=0)
    assert "bad_amount" in codes(r)
    r["monthly_pass_yen"] = 250000
    assert "bad_amount" in codes(r)


def test_unreadable_reported():
    assert "unreadable" in codes(rec(unreadable=[{"field": "address", "reason": "かすれ"}]))


def test_name_change_matches_old_name():
    r = rec(form_type="name_change", name="山田 太郎", new_last_name="高橋", new_last_name_kana="タカハシ",
            postal_code=None, address=None)
    assert codes(r) == []


def test_extract_failed_passthrough():
    assert codes({"extract_error": "timeout", "unreadable": []}) == ["extract_failed"]


def test_mask_my_number():
    r = {"my_number": "1234 5678 9012", "note": "番号 123456789012 です", "name": "山田"}
    m = mask_sensitive(r)
    assert m["my_number"] == "(保持しません)"
    assert "123456789012" not in m["note"]
    assert r["my_number"] == "1234 5678 9012"
