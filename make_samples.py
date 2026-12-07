"""デモ用のダミーデータを作る: 架空の人事マスタ(CSV)と届出 PDF 10 枚。

すべて架空です(会社名「サンプル株式会社」・人名・住所の番地)。
様式の揺れ(記入欄の配置違い・和暦と西暦・全角数字)と、
「要確認」に落ちるべき見本(社員番号の書き間違い・氏名不一致・必須欄の空欄)を意図的に入れています。

    python make_samples.py
"""
from __future__ import annotations

import csv
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).parent
SAMPLES = ROOT / "samples"
FORMS = SAMPLES / "forms"
COMPANY = "サンプル株式会社"

# フォントは PDF に埋め込む(埋め込まないと、閲覧環境や読み取り側で日本語が描画されず文字が欠ける)
FONTS = ROOT / "fonts"
GOTHIC = "BIZUDGothic"
MINCHO = "BIZUDMincho"
for _name, _file in ((GOTHIC, "BIZUDGothic-Regular.ttf"), (MINCHO, "BIZUDMincho-Regular.ttf")):
    if not (FONTS / _file).exists():
        raise SystemExit(f"fonts/{_file} がありません。先に ./get_fonts.sh を実行してください")
    pdfmetrics.registerFont(TTFont(_name, str(FONTS / _file)))

MASTER_COLUMNS = [
    "employee_id", "last_name", "first_name", "last_name_kana", "first_name_kana",
    "postal_code", "address", "commute_route", "monthly_pass_yen", "dependents_count",
]

# 架空の社員 30 名(固定。乱数は使わない = 毎回同じ物ができる)
_PEOPLE = [
    ("山田", "太郎", "ヤマダ", "タロウ"), ("鈴木", "花子", "スズキ", "ハナコ"),
    ("田中", "一郎", "タナカ", "イチロウ"), ("伊藤", "陽菜", "イトウ", "ヒナ"),
    ("渡辺", "翔", "ワタナベ", "ショウ"), ("小林", "結衣", "コバヤシ", "ユイ"),
    ("加藤", "大輔", "カトウ", "ダイスケ"), ("吉田", "美穂", "ヨシダ", "ミホ"),
    ("山本", "拓海", "ヤマモト", "タクミ"), ("松本", "彩", "マツモト", "アヤ"),
    ("井上", "健一", "イノウエ", "ケンイチ"), ("木村", "真由", "キムラ", "マユ"),
    ("林", "直樹", "ハヤシ", "ナオキ"), ("佐藤", "美咲", "サトウ", "ミサキ"),
    ("清水", "亮", "シミズ", "リョウ"), ("山口", "千尋", "ヤマグチ", "チヒロ"),
    ("森", "悠斗", "モリ", "ユウト"), ("池田", "麻衣", "イケダ", "マイ"),
    ("橋本", "誠", "ハシモト", "マコト"), ("阿部", "優子", "アベ", "ユウコ"),
    ("石川", "蓮", "イシカワ", "レン"), ("前田", "香織", "マエダ", "カオリ"),
    ("藤田", "隼人", "フジタ", "ハヤト"), ("岡田", "沙織", "オカダ", "サオリ"),
    ("後藤", "智也", "ゴトウ", "トモヤ"), ("中島", "健太", "ナカジマ", "ケンタ"),
    ("長谷川", "葵", "ハセガワ", "アオイ"), ("村上", "大和", "ムラカミ", "ヤマト"),
    ("近藤", "里奈", "コンドウ", "リナ"), ("坂本", "颯", "サカモト", "ハヤテ"),
]
_TOWNS = [
    ("164-0001", "東京都中野区中野"), ("167-0051", "東京都杉並区荻窪"),
    ("158-0094", "東京都世田谷区玉川"), ("143-0016", "東京都大田区大森北"),
    ("176-0001", "東京都練馬区練馬"), ("135-0016", "東京都江東区東陽"),
    ("211-0004", "神奈川県川崎市中原区新丸子東"), ("330-0063", "埼玉県さいたま市浦和区高砂"),
    ("272-0034", "千葉県市川市市川"), ("181-0013", "東京都三鷹市下連雀"),
]
_ROUTES = [
    ("JR中央線 中野〜東京", 18450), ("東京メトロ丸ノ内線 荻窪〜大手町", 15230),
    ("東急田園都市線 二子玉川〜渋谷", 11530), ("JR京浜東北線 大森〜東京", 12880),
    ("西武池袋線 練馬〜池袋", 9800), ("東京メトロ東西線 東陽町〜大手町", 7640),
    ("東急東横線 新丸子〜渋谷", 10920), ("JR京浜東北線 浦和〜東京", 21470),
    ("JR総武線 市川〜東京", 16020), ("JR中央線 三鷹〜東京", 20110),
]


def master_rows() -> list[dict]:
    rows = []
    for i, (ln, fn, lk, fk) in enumerate(_PEOPLE, start=1):
        postal, town = _TOWNS[i % len(_TOWNS)]
        route, yen = _ROUTES[i % len(_ROUTES)]
        rows.append({
            "employee_id": f"E{i:04d}", "last_name": ln, "first_name": fn,
            "last_name_kana": lk, "first_name_kana": fk,
            "postal_code": postal, "address": f"{town}{(i % 5) + 1}-{(i * 7) % 20 + 1}-{i % 9 + 1}",
            "commute_route": route, "monthly_pass_yen": str(yen),
            "dependents_count": str(i % 3),
        })
    return rows


# 届出 10 枚。expect = README と検証用のメモ(処理には使わない)
FORM_SPECS = [
    dict(file="f01_address_change.pdf", kind="address_change", layout="A", expect="取り込み可(和暦の日付)",
         fields={"社員番号": "E0003", "氏名": "田中 一郎", "異動日": "令和9年1月5日",
                 "新しい郵便番号": "152-0004", "新しい住所": "東京都目黒区鷹番2-14-3 メゾン鷹番201"}),
    dict(file="f02_address_change.pdf", kind="address_change", layout="B", expect="取り込み可(全角数字の郵便番号・様式違い)",
         fields={"社員番号": "Ｅ００１１", "氏名": "井上　健一", "異動日": "2026年12月20日",
                 "新しい郵便番号": "１５０－０００１", "新しい住所": "東京都渋谷区神宮前4-9-12"}),
    dict(file="f03_commute_change.pdf", kind="commute_change", layout="A", expect="取り込み可",
         fields={"社員番号": "E0007", "氏名": "加藤 大輔", "適用開始日": "2027/01/01",
                 "新しい通勤経路": "JR山手線 目黒〜東京(品川乗換)", "1か月定期代": "13,820円"}),
    dict(file="f04_commute_change.pdf", kind="commute_change", layout="B", expect="取り込み可(様式違い)",
         fields={"社員番号": "E0019", "氏名": "橋本 誠", "適用開始日": "令和8年12月16日",
                 "新しい通勤経路": "京王線 調布〜新宿", "1か月定期代": "14,190円"}),
    dict(file="f05_name_change.pdf", kind="name_change", layout="A", expect="取り込み可(旧姓で照合)",
         fields={"社員番号": "E0014", "旧氏名": "佐藤 美咲", "変更日": "2026年12月1日",
                 "新しい姓": "高橋", "新しい姓(フリガナ)": "タカハシ"}),
    dict(file="f06_dependent_add.pdf", kind="dependent_change", layout="A",
         expect="取り込み可(マイナンバーは結果に残さない)",
         fields={"社員番号": "E0005", "氏名": "渡辺 翔", "異動日": "2026年11月28日", "区分": "追加",
                 "扶養家族の氏名": "渡辺 陽向", "続柄": "子", "扶養家族のマイナンバー": "1234 5678 9012"}),
    dict(file="f07_dependent_remove.pdf", kind="dependent_change", layout="B", expect="取り込み可",
         fields={"社員番号": "E0022", "氏名": "前田 香織", "異動日": "2027年1月1日", "区分": "削除",
                 "扶養家族の氏名": "前田 浩二", "続柄": "配偶者", "備考": "配偶者の就職のため"}),
    dict(file="f08_address_change.pdf", kind="address_change", layout="A", expect="要確認: 社員番号がマスタに無い(E0013 の書き間違い)",
         fields={"社員番号": "E0310", "氏名": "林 直樹", "異動日": "2027年2月1日",
                 "新しい郵便番号": "113-0033", "新しい住所": "東京都文京区本郷3-2-7"}),
    dict(file="f09_commute_change.pdf", kind="commute_change", layout="B", expect="要確認: 氏名がマスタと一致しない",
         fields={"社員番号": "E0026", "氏名": "中村 健", "適用開始日": "2027/01/04",
                 "新しい通勤経路": "東京メトロ南北線 王子〜溜池山王", "1か月定期代": "12,350円"}),
    dict(file="f10_address_change.pdf", kind="address_change", layout="B", expect="要確認: 新しい郵便番号が空欄",
         fields={"社員番号": "E0029", "氏名": "近藤 里奈", "異動日": "2026年12月26日",
                 "新しい郵便番号": "", "新しい住所": "東京都台東区谷中5-6-11"}),
]

TITLES = {
    "address_change": "住所変更届", "commute_change": "通勤経路変更届",
    "name_change": "氏名変更届", "dependent_change": "扶養異動届",
}


def _draw_form(path: Path, spec: dict) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    c.setTitle(TITLES[spec["kind"]])
    c.setFont(GOTHIC, 20)
    c.drawCentredString(w / 2, h - 70, TITLES[spec["kind"]])
    c.setFont(GOTHIC, 10)
    c.drawRightString(w - 50, h - 95, f"{COMPANY} 人事部 御中")
    items = list(spec["fields"].items())
    if spec["layout"] == "A":
        # 様式A: 左に項目名・右に記入欄の表
        y = h - 140
        for label, value in items:
            c.rect(50, y - 8, 150, 30)
            c.rect(200, y - 8, w - 250, 30)
            c.setFont(GOTHIC, 10)
            c.drawString(58, y + 3, label)
            c.setFont(MINCHO, 13)
            c.drawString(210, y + 2, value)
            y -= 30
    else:
        # 様式B: 項目名が上・記入欄が下の2段組み。並び順も変える
        items = items[1:2] + items[:1] + items[2:]
        y = h - 140
        for label, value in items:
            c.setFont(GOTHIC, 9)
            c.drawString(60, y + 20, f"■ {label}")
            c.line(60, y - 4, w - 60, y - 4)
            c.setFont(MINCHO, 13)
            c.drawString(70, y, value)
            y -= 48
    c.setFont(GOTHIC, 9)
    c.drawString(50, 60, "※ 記入内容に誤りがないことを確認のうえ提出してください。")
    c.drawRightString(w - 50, 60, "サンプル株式会社 様式(架空)")
    c.showPage()
    c.save()


def main() -> None:
    FORMS.mkdir(parents=True, exist_ok=True)
    with (SAMPLES / "master.csv").open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=MASTER_COLUMNS)
        wr.writeheader()
        wr.writerows(master_rows())
    for spec in FORM_SPECS:
        _draw_form(FORMS / spec["file"], spec)
    print(f"master.csv(30名)と届出 {len(FORM_SPECS)} 枚を {SAMPLES} に作りました")


if __name__ == "__main__":
    main()
