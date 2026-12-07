from intake.diff import Change, build_changes

ROW = {"employee_id": "E0001", "last_name": "山田", "first_name": "太郎", "last_name_kana": "ヤマダ",
       "postal_code": "164-0001", "address": "東京都中野区中野1-1-1",
       "commute_route": "JR中央線 中野〜東京", "monthly_pass_yen": "18450", "dependents_count": "1"}


def test_changes_address():
    r = {"form_type": "address_change", "postal_code": "１５０－０００１", "address": "東京都渋谷区神宮前4-9-12"}
    assert build_changes(r, ROW) == [
        Change("postal_code", "郵便番号", "164-0001", "150-0001"),
        Change("address", "住所", "東京都中野区中野1-1-1", "東京都渋谷区神宮前4-9-12"),
    ]


def test_no_change_omitted():
    r = {"form_type": "address_change", "postal_code": "164-0001", "address": "東京都渋谷区神宮前4-9-12"}
    assert [c.field for c in build_changes(r, ROW)] == ["address"]


def test_commute_amount_normalized():
    r = {"form_type": "commute_change", "commute_route": "京王線 調布〜新宿", "monthly_pass_yen": "14,190円"}
    ch = build_changes(r, ROW)
    assert ch[1] == Change("monthly_pass_yen", "1か月定期代", "18450", "14190")


def test_name_change():
    r = {"form_type": "name_change", "new_last_name": "高橋", "new_last_name_kana": "タカハシ"}
    assert [(c.field, c.after) for c in build_changes(r, ROW)] == [("last_name", "高橋"), ("last_name_kana", "タカハシ")]


def test_dependents_count_add_and_remove():
    assert build_changes({"form_type": "dependent_change", "action": "追加"}, ROW) == [
        Change("dependents_count", "扶養人数", "1", "2")]
    assert build_changes({"form_type": "dependent_change", "action": "削除"}, ROW)[0].after == "0"
