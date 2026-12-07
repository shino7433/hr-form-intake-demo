from intake.normalize import normalize_date, normalize_name, normalize_postal


def test_postal_normalized():
    assert normalize_postal("１２３４５６７") == "123-4567"
    assert normalize_postal("１５０－０００１") == "150-0001"
    assert normalize_postal("150-0001") == "150-0001"


def test_postal_invalid():
    assert normalize_postal("15-0001") is None
    assert normalize_postal("") is None
    assert normalize_postal(None) is None


def test_wareki_date():
    assert normalize_date("令和8年1月5日") == "2026-01-05"
    assert normalize_date("R8.1.5") == "2026-01-05"
    assert normalize_date("平成31年4月30日") == "2019-04-30"


def test_western_dates():
    assert normalize_date("2026年12月20日") == "2026-12-20"
    assert normalize_date("2027/01/01") == "2027-01-01"
    assert normalize_date("２０２６－１２－０１") == "2026-12-01"


def test_bad_date():
    assert normalize_date("令和8年2月30日") is None
    assert normalize_date("あした") is None
    assert normalize_date(None) is None


def test_name_space_insensitive():
    assert normalize_name("山田　太郎") == normalize_name("山田 太郎") == normalize_name("山田太郎")
