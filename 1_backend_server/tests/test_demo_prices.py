import re

from app.demo_prices import DEMO_DATES, DEMO_ITEMS, build_demo_rows, make_series


def test_dates_are_valid_bs_shape_and_in_order():
    assert len(DEMO_DATES) == 32
    assert DEMO_DATES == sorted(DEMO_DATES)
    assert len(set(DEMO_DATES)) == 32
    for d in DEMO_DATES:
        m = re.fullmatch(r"2083-(\d{2})-(\d{2})", d)
        assert m and 1 <= int(m.group(2)) <= 29  # every Nepali month has at least 29 days
    assert DEMO_DATES[-1] < "2083-08-04"  # real data starts on 2083-08-04


def test_series_is_sane_and_repeatable():
    a = make_series(60, 70, 32, "x")
    assert a == make_series(60, 70, 32, "x")  # same seed, same data
    for lo, hi, avg in a:
        assert 1 <= lo <= avg <= hi


def test_prices_actually_move():
    lows = [lo for lo, _, _ in make_series(60, 70, 32, "tomato")]
    assert max(lows) - min(lows) >= 5


def test_last_demo_day_is_close_to_todays_price():
    lo, hi, _ = make_series(60, 70, 32, "y")[-1]
    assert 45 <= lo <= 80 and 50 <= hi <= 90


def test_all_rows_built():
    rows = build_demo_rows()
    assert len(rows) == len(DEMO_ITEMS) * 32
    crops = {r["crop_group"] for r in rows}
    assert crops == {"tomato", "potato", "cauliflower", "cabbage", "green_beans"}
