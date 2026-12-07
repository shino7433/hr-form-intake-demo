import json
import re
from datetime import date
from pathlib import Path

from intake.pipeline import run

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 7)

# 読み取りの代わりに、届出の内容をそのまま返す固定の結果(make_samples の FORM_SPECS と対応)
FIXED = {
    "f01_address_change.pdf": {"form_type": "address_change", "employee_id": "E0003", "name": "田中 一郎",
                               "effective_date": "令和9年1月5日", "postal_code": "152-0004",
                               "address": "東京都目黒区鷹番2-14-3 メゾン鷹番201"},
    "f02_address_change.pdf": {"form_type": "address_change", "employee_id": "Ｅ００１１", "name": "井上　健一",
                               "effective_date": "2026年12月20日", "postal_code": "１５０－０００１",
                               "address": "東京都渋谷区神宮前4-9-12"},
    "f03_commute_change.pdf": {"form_type": "commute_change", "employee_id": "E0007", "name": "加藤 大輔",
                               "effective_date": "2027/01/01", "commute_route": "JR山手線 目黒〜東京(品川乗換)",
                               "monthly_pass_yen": "13,820円"},
    "f04_commute_change.pdf": {"form_type": "commute_change", "employee_id": "E0019", "name": "橋本 誠",
                               "effective_date": "令和8年12月16日", "commute_route": "京王線 調布〜新宿",
                               "monthly_pass_yen": "14,190円"},
    "f05_name_change.pdf": {"form_type": "name_change", "employee_id": "E0014", "name": "佐藤 美咲",
                            "effective_date": "2026年12月1日", "new_last_name": "高橋", "new_last_name_kana": "タカハシ"},
    "f06_dependent_add.pdf": {"form_type": "dependent_change", "employee_id": "E0005", "name": "渡辺 翔",
                              "effective_date": "2026年11月28日", "action": "追加", "dependent_name": "渡辺 陽向",
                              "relationship": "子", "my_number": "1234 5678 9012"},
    "f07_dependent_remove.pdf": {"form_type": "dependent_change", "employee_id": "E0022", "name": "前田 香織",
                                 "effective_date": "2027年1月1日", "action": "削除", "dependent_name": "前田 浩二",
                                 "relationship": "配偶者"},
    "f08_address_change.pdf": {"form_type": "address_change", "employee_id": "E0310", "name": "林 直樹",
                               "effective_date": "2027年2月1日", "postal_code": "113-0033", "address": "東京都文京区本郷3-2-7"},
    "f09_commute_change.pdf": {"form_type": "commute_change", "employee_id": "E0026", "name": "中村 健",
                               "effective_date": "2027/01/04", "commute_route": "東京メトロ南北線 王子〜溜池山王",
                               "monthly_pass_yen": "12,350円"},
    "f10_address_change.pdf": {"form_type": "address_change", "employee_id": "E0029", "name": "近藤 里奈",
                               "effective_date": "2026年12月26日", "postal_code": None, "address": "東京都台東区谷中5-6-11"},
}


def fixed_extractor(path: Path) -> dict:
    return {**FIXED[path.name], "unreadable": []}


def test_pipeline_end_to_end(tmp_path):
    results = run(ROOT / "samples" / "forms", ROOT / "samples" / "master.csv", tmp_path, fixed_extractor, TODAY)
    ng = {r.source: [i.code for i in r.issues] for r in results if r.issues}
    assert ng == {"f08_address_change.pdf": ["unknown_employee"],
                  "f09_commute_change.pdf": ["name_mismatch"],
                  "f10_address_change.pdf": ["missing_field"]}
    rows = (tmp_path / "master_update.csv").read_text(encoding="utf-8").splitlines()
    assert len(rows) - 1 == 2 + 2 + 2 + 2 + 2 + 1 + 1  # f01..f07 の変更行
    assert (tmp_path / "report.html").exists()


def test_results_json_masked(tmp_path):
    run(ROOT / "samples" / "forms", ROOT / "samples" / "master.csv", tmp_path, fixed_extractor, TODAY)
    s = (tmp_path / "results.json").read_text(encoding="utf-8")
    assert not re.search(r"\d{4}\s?\d{4}\s?\d{4}", s)
    data = json.loads(s)
    assert data["reference_date"] == "2026-12-07" and len(data["results"]) == 10


def test_extract_failure_isolated(tmp_path):
    def flaky(path: Path) -> dict:
        if path.name.startswith("f02"):
            raise RuntimeError("API timeout")
        return fixed_extractor(path)

    results = run(ROOT / "samples" / "forms", ROOT / "samples" / "master.csv", tmp_path, flaky, TODAY)
    assert len(results) == 10
    f02 = next(r for r in results if r.source.startswith("f02"))
    assert [i.code for i in f02.issues] == ["extract_failed"]
