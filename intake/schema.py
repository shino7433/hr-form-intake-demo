"""Claude に返させる読み取り結果の形(構造化出力の JSON スキーマ)と指示文。"""

FORM_TYPES = ["address_change", "commute_change", "name_change", "dependent_change"]


def _s(desc: str) -> dict:
    return {"type": ["string", "null"], "description": desc}


_PROPS = {
    "form_type": {"type": ["string", "null"], "enum": FORM_TYPES + [None],
                  "description": "届出の種類。住所変更届=address_change / 通勤経路変更届=commute_change / 氏名変更届=name_change / 扶養異動届=dependent_change"},
    "employee_id": _s("社員番号(原文のまま)"),
    "name": _s("提出者の氏名(原文のまま)。氏名変更届では旧氏名"),
    "effective_date": _s("異動日・適用開始日・変更日(原文の表記のまま。和暦を西暦に直さない)"),
    "postal_code": _s("新しい郵便番号(原文のまま)"),
    "address": _s("新しい住所(原文のまま)"),
    "commute_route": _s("新しい通勤経路(原文のまま)"),
    "monthly_pass_yen": _s("1か月定期代(原文の表記のまま。例「13,820円」)"),
    "new_last_name": _s("新しい姓"),
    "new_last_name_kana": _s("新しい姓のフリガナ"),
    "action": {"type": ["string", "null"], "enum": ["追加", "削除", None], "description": "扶養異動の区分"},
    "dependent_name": _s("扶養家族の氏名"),
    "relationship": _s("扶養家族の続柄"),
    "my_number": _s("マイナンバーの記入があれば原文のまま(結果には残さず、プログラム側で伏せ字にする)"),
    "unreadable": {
        "type": "array",
        "description": "記入はあるが読み取れなかった・判別できなかった項目。空欄はここに入れない",
        "items": {"type": "object", "additionalProperties": False, "required": ["field", "reason"],
                  "properties": {"field": {"type": "string"}, "reason": {"type": "string"}}},
    },
}

SCHEMA = {"type": "object", "additionalProperties": False, "required": list(_PROPS), "properties": _PROPS}

SYSTEM = """あなたは人事部で届出の書類を読み取る担当者です。渡された PDF の届出から項目を読み取り、指定の JSON で返してください。
規則:
- 書かれている文字をそのまま写します。日付・郵便番号・金額・社員番号も原文の表記のまま返し、変換や補正をしません。
- 空欄の項目と、その届出に存在しない項目は null にします。
- 記入はあるのに読めない・判別できない項目は null にし、unreadable に {field, reason} で理由を書きます。
- 推測で値を補ってはいけません。人事マスタへの反映は人が確認するので、迷ったら null と unreadable にしてください。
- 氏名変更届では name に旧氏名を入れます。"""

USER_TEXT = "この届出を読み取ってください。"
