import pytest

from intake.master import load_master


def _write(tmp_path, rows):
    p = tmp_path / "m.csv"
    p.write_text("employee_id,last_name,first_name\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return p


def test_load_master(tmp_path):
    m = load_master(_write(tmp_path, ["E0001,山田,太郎", "E0002,鈴木,花子"]))
    assert m["E0002"]["last_name"] == "鈴木"


def test_duplicate_master_ids(tmp_path):
    with pytest.raises(ValueError, match="E0001"):
        load_master(_write(tmp_path, ["E0001,山田,太郎", "E0001,鈴木,花子"]))
