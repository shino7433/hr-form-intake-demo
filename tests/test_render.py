from intake.checks import Issue
from intake.diff import Change, Result
from intake.render import write_csv, write_html


def _results():
    ok = Result("f01.pdf", {"form_type": "address_change", "employee_id": "E0001", "name": "山田 太郎",
                            "effective_date": "令和9年1月5日", "address": "<script>alert(1)</script>"},
                [], [Change("address", "住所", "旧住所", "<script>alert(1)</script>")])
    ng = Result("f08.pdf", {"form_type": "address_change", "employee_id": "E0310"},
                [Issue("unknown_employee", "社員番号 E0310 が人事マスタにありません")],
                [])
    return [ok, ng]


def test_csv_excludes_issues(tmp_path):
    p = tmp_path / "u.csv"
    n = write_csv(_results(), p)
    lines = p.read_text(encoding="utf-8").splitlines()
    assert n == 1
    assert lines[0] == "employee_id,field,before,after,effective_date,source_file"
    assert lines[1].startswith("E0001,address,旧住所,") and lines[1].endswith(",2027-01-05,f01.pdf")


def test_html_escapes(tmp_path):
    p = tmp_path / "r.html"
    write_html(_results(), p, generated_at="2026-12-07 20:00")
    s = p.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in s
    assert "&lt;script&gt;" in s


def test_html_summary_counts(tmp_path):
    p = tmp_path / "r.html"
    write_html(_results(), p, generated_at="2026-12-07 20:00")
    s = p.read_text(encoding="utf-8")
    assert "取り込み可 1件" in s and "要確認 1件" in s
    assert "社員番号 E0310 が人事マスタにありません" in s
