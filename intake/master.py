"""人事マスタ(CSV)の読み込み。社員番号の重複は取り込み事故の元なので起動時に止める。"""
from __future__ import annotations

import csv
from pathlib import Path


def load_master(path: str | Path) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    with Path(path).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            eid = row["employee_id"].strip()
            if eid in rows:
                raise ValueError(f"人事マスタに同じ社員番号が2行あります: {eid}")
            rows[eid] = row
    return rows
