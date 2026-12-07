"""最終レビューの指摘(2026-12-07)を固定するテスト。"""
import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from intake.checks import check, mask_sensitive
from intake.diff import Change, Result
from intake.normalize import normalize_date
from intake.pipeline import evaluate, run
from intake.render import write_html

TODAY = date(2026, 12, 7)
MASTER = {
    "E0001": {"employee_id": "E0001", "last_name": "山田", "first_name": "太郎", "dependents_count": "0"},
    "E0002": {"employee_id": "E0002", "last_name": "鈴木", "first_name": "花子", "dependents_count": "2"},
}
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("s", ["1234－5678－9012", "１２３４－５６７８－９０１２", "1234ー5678ー9012",
                               "1234–5678–9012", "1234  5678  9012", "１２３４５６７８９０１２"])
def test_mask_my_number_variants(s):
    m = mask_sensitive({"note": f"番号は{s}です", "unreadable": [{"field": "x", "reason": s}]})
    blob = json.dumps(m, ensure_ascii=False)
    assert s not in blob and "(保持しません)" in blob


def test_wrong_shape_isolated(tmp_path):
    def bad(path):
        return {"form_type": "address_change", "employee_id": 11, "unreadable": "none"}
    results = run(ROOT / "samples" / "forms", ROOT / "samples" / "master.csv", tmp_path, bad, TODAY)
    assert len(results) == 10 and all([i.code for i in r.issues] == ["extract_failed"] for r in results)


def dep(**kw):
    base = {"form_type": "dependent_change", "employee_id": "E0002", "name": "鈴木 花子",
            "effective_date": "2027-01-05", "action": "追加", "dependent_name": "鈴木 一", "relationship": "子",
            "unreadable": []}
    base.update(kw)
    return base


def test_unknown_action_is_issue():
    assert "bad_value" in [i.code for i in check(dep(action="追加する"), MASTER, TODAY)]


def test_remove_when_zero_is_issue():
    r = dep(employee_id="E0001", name="山田 太郎", action="削除")
    assert "inconsistent" in [i.code for i in check(r, MASTER, TODAY)]


def test_era_out_of_span():
    assert normalize_date("平成38年1月5日") is None
    assert normalize_date("平成31年5月1日") is None
    assert normalize_date("令和0年5月1日") is None
    assert normalize_date("令和元年5月1日") == "2019-05-01"
    assert normalize_date("平成31年4月30日") == "2019-04-30"


def test_type_mismatch_fields():
    r = {"form_type": "address_change", "employee_id": "E0002", "name": "鈴木 花子", "effective_date": "2027-01-05",
         "postal_code": "150-0001", "address": "東京都渋谷区1-1", "commute_route": "京王線 調布〜新宿",
         "monthly_pass_yen": "14,190円", "unreadable": []}
    assert "type_mismatch" in [i.code for i in check(r, MASTER, TODAY)]


def test_cli_does_not_persist_session(tmp_path, monkeypatch):
    from intake.extract import extract_cli
    p = tmp_path / "a.pdf"
    p.write_bytes(b"%PDF")
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "{\"unreadable\": []}"}), stderr="")
    monkeypatch.setattr(subprocess, "run", fake_run)
    extract_cli(p)
    assert "--no-session-persistence" in seen["cmd"]


def test_api_max_tokens_room():
    from types import SimpleNamespace
    from intake.extract import extract_api
    captured = {}

    class M:
        def create(self, **k):
            captured.update(k)
            return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="{}")])
    p = ROOT / "samples" / "forms" / "f01_address_change.pdf"
    extract_api(p, SimpleNamespace(beta=SimpleNamespace(messages=M())))
    assert captured["max_tokens"] >= 16000


def test_issue_card_caption(tmp_path):
    r = Result("f09.pdf", {"form_type": "commute_change", "employee_id": "E0026", "effective_date": "2027-01-04"},
               [__import__("intake.checks", fromlist=["Issue"]).Issue("name_mismatch", "x")],
               [Change("commute_route", "通勤経路", "A", "B")])
    p = tmp_path / "r.html"
    write_html([r], p, generated_at="t")
    assert "参考: 差分(取り込みません)" in p.read_text(encoding="utf-8")
