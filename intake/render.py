"""結果の出力: 取り込み用 CSV と、人が確認するための HTML(1枚・外部依存なし)。"""
from __future__ import annotations

import csv
from html import escape
from pathlib import Path

from .checks import LABELS
from .diff import Result
from .normalize import normalize_date, normalize_employee_id

CSV_COLUMNS = ["employee_id", "field", "before", "after", "effective_date", "source_file"]
FORM_TITLES = {
    "address_change": "住所変更届", "commute_change": "通勤経路変更届",
    "name_change": "氏名変更届", "dependent_change": "扶養異動届",
}
_SHOWN = ["employee_id", "name", "effective_date", "postal_code", "address", "commute_route",
          "monthly_pass_yen", "new_last_name", "new_last_name_kana", "action", "dependent_name",
          "relationship", "my_number"]
_EXTRA_LABELS = {"my_number": "マイナンバー"}


def write_csv(results: list[Result], path: str | Path) -> int:
    n = 0
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(CSV_COLUMNS)
        for r in results:
            if not r.importable:
                continue
            eid = normalize_employee_id(r.record.get("employee_id"))
            eff = normalize_date(r.record.get("effective_date"))
            for c in r.changes:
                wr.writerow([eid, c.field, c.before, c.after, eff, r.source])
                n += 1
    return n


def _card(r: Result) -> str:
    rec = r.record
    title = FORM_TITLES.get(rec.get("form_type"), "種類不明の届出")
    status = ('<span class="tag ok">取り込み可</span>' if r.importable
              else '<span class="tag ng">要確認</span>')
    who = " ".join(x for x in [normalize_employee_id(rec.get("employee_id")) or "", rec.get("name") or ""] if x)
    parts = [f'<article class="card {"is-ok" if r.importable else "is-ng"}">',
             f'<header><div><h2>{escape(title)}</h2><p class="who">{escape(who) or "(本人を特定できません)"}</p></div>'
             f'{status}</header>']
    if r.issues:
        parts.append('<ul class="issues">' + "".join(f"<li>{escape(i.message)}</li>" for i in r.issues) + "</ul>")
    if r.changes:
        rows = "".join(
            f'<tr><th>{escape(c.label)}</th><td class="before">{escape(c.before) or "—"}</td>'
            f'<td class="arrow">→</td><td class="after">{escape(c.after)}</td></tr>' for c in r.changes)
        eff = normalize_date(rec.get("effective_date"))
        if r.importable:
            cap = f"変更内容(適用日 {escape(eff)})" if eff else "変更内容"
        else:
            cap = "参考: 差分(取り込みません)"
        parts.append(f'<table class="diff"><caption>{cap}</caption>{rows}</table>')
    read = "".join(
        f"<dt>{escape(LABELS.get(k, _EXTRA_LABELS.get(k, k)))}</dt><dd>{escape(str(rec[k]))}</dd>"
        for k in _SHOWN if rec.get(k) not in (None, ""))
    if read:
        parts.append(f'<details><summary>読み取った値</summary><dl>{read}</dl></details>')
    parts.append(f'<footer>{escape(r.source)}</footer></article>')
    return "".join(parts)


_CSS = """
:root{--ink:#1d2433;--sub:#5b6577;--line:#e3e7ee;--bg:#f5f7fa;--ok:#1f7a4d;--okbg:#e6f4ec;--ng:#a15c00;--ngbg:#fff3e0;--accent:#2f5bd3}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.6 -apple-system,"Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:32px 24px 48px}
h1{font-size:22px;margin:0 0 4px}.lead{color:var(--sub);margin:0 0 20px}
.summary{display:flex;gap:12px;margin:0 0 24px;flex-wrap:wrap}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 18px;min-width:150px}
.stat b{display:block;font-size:26px;line-height:1.2}.stat.ok b{color:var(--ok)}.stat.ng b{color:var(--ng)}
.stat span{color:var(--sub);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:10px}
.card.is-ng{border-color:#f0c58a;box-shadow:inset 4px 0 0 #f0a640}
.card header{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.card h2{font-size:15px;margin:0}.who{margin:2px 0 0;color:var(--sub);font-size:13px}
.tag{font-size:12px;font-weight:600;padding:3px 10px;border-radius:99px;white-space:nowrap}
.tag.ok{background:var(--okbg);color:var(--ok)}.tag.ng{background:var(--ngbg);color:var(--ng)}
.issues{margin:0;padding:8px 12px 8px 28px;background:var(--ngbg);border-radius:8px;color:#7a4500;font-size:13px}
.diff{width:100%;border-collapse:collapse;font-size:13px;table-layout:fixed}.diff caption{text-align:left;color:var(--sub);font-size:12px;padding-bottom:4px}
.diff th{text-align:left;font-weight:500;color:var(--sub);width:6.5em;vertical-align:top;padding:4px 0}
.diff td{padding:4px 0;vertical-align:top}.before{color:#8a93a3;text-decoration:line-through;width:38%}.arrow{color:var(--accent);padding:4px 6px!important;width:2em;text-align:center}.after{font-weight:600}
details{font-size:12px;color:var(--sub)}summary{cursor:pointer}
dl{display:grid;grid-template-columns:8em 1fr;gap:2px 8px;margin:8px 0 0}dt{color:var(--sub)}dd{margin:0;color:var(--ink)}
footer{margin-top:auto;font-size:11px;color:#9aa3b2}
.note{margin-top:28px;color:var(--sub);font-size:12px}
"""


def write_html(results: list[Result], path: str | Path, generated_at: str) -> None:
    ok = sum(r.importable for r in results)
    ng = len(results) - ok
    rows = sum(len(r.changes) for r in results if r.importable)
    ordered = sorted(results, key=lambda r: (r.importable, r.source))  # 要確認を先頭に
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>届出の読み取り結果</title><style>{_CSS}</style></head>
<body><div class="wrap">
<h1>届出の読み取り結果</h1>
<p class="lead">サンプル株式会社(架空)の届出 {len(results)} 枚を読み取り、人事マスタと突き合わせました。作成 {escape(generated_at)}</p>
<section class="summary">
<div class="stat ok"><b>{ok}</b><span>取り込み可 {ok}件</span></div>
<div class="stat ng"><b>{ng}</b><span>要確認 {ng}件</span></div>
<div class="stat"><b>{rows}</b><span>マスタ更新の行(master_update.csv)</span></div>
</section>
<section class="grid">{"".join(_card(r) for r in ordered)}</section>
<p class="note">要確認の届出は取り込み用 CSV に入れていません。読み取れなかった値を推測で埋めることはせず、理由を表示して人の確認に回します。マイナンバーは結果に残しません。</p>
</div></body></html>
"""
    Path(path).write_text(html, encoding="utf-8")
