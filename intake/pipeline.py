"""読み取り → 伏せ字 → 検査 → 差分 → 出力 を届出ごとに流す。1枚の失敗で全体を止めない。"""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from .checks import Issue, check, mask_sensitive
from .diff import Change, Result, build_changes
from .master import load_master
from .normalize import normalize_employee_id
from .render import write_csv, write_html


def evaluate(source: str, record: dict, master: dict[str, dict], today: date) -> Result:
    """形の崩れた読み取り結果(型違いなど)でも全体を止めず、その届出だけ extract_failed にする。"""
    try:
        return _evaluate(source, record, master, today)
    except Exception as e:
        failed = {"extract_error": f"読み取り結果の形が想定と違います({type(e).__name__})", "unreadable": []}
        return Result(source, failed, check(failed, master, today), [])


def _evaluate(source: str, record: dict, master: dict[str, dict], today: date) -> Result:
    if not isinstance(record, dict):
        raise TypeError("record is not an object")
    rec = mask_sensitive(record)
    issues = check(rec, master, today)
    eid = normalize_employee_id(rec.get("employee_id"))
    changes = build_changes(rec, master[eid]) if eid in master and not rec.get("extract_error") else []
    return Result(source, rec, issues, changes)


def write_outputs(results: list[Result], out_dir: Path, today: date) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"reference_date": today.isoformat(),
               "results": [{"source": r.source, "record": r.record,
                            "issues": [asdict(i) for i in r.issues],
                            "changes": [asdict(c) for c in r.changes]} for r in results]}
    (out_dir / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    write_csv(results, out_dir / "master_update.csv")
    write_html(results, out_dir / "report.html", generated_at=f"{today.isoformat()} 基準")


def run(forms_dir, master_path, out_dir, extractor: Callable[[Path], dict], today: date,
        on_progress: Callable[[str], None] | None = None) -> list[Result]:
    master = load_master(master_path)
    results = []
    for pdf in sorted(Path(forms_dir).glob("*.pdf")):
        try:
            record = extractor(pdf)
        except Exception as e:  # 1枚の失敗は要確認として残し、残りを続ける
            record = {"extract_error": f"{type(e).__name__}: {e}", "unreadable": []}
        results.append(evaluate(pdf.name, record, master, today))
        if on_progress:
            on_progress(pdf.name)
    write_outputs(results, Path(out_dir), today)
    return results


def rerun_from_json(json_path, master_path, out_dir, today: date | None = None) -> list[Result]:
    """保存済みの読み取り結果から、検査と出力だけを作り直す(API を呼ばない)。"""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    ref = today or date.fromisoformat(data["reference_date"])
    master = load_master(master_path)
    results = [evaluate(x["source"], x["record"], master, ref) for x in data["results"]]
    write_outputs(results, Path(out_dir), ref)
    return results
