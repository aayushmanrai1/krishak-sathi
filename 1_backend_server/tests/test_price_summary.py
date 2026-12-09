from datetime import datetime, timedelta, timezone

from app.price_summary import change_pct, is_stale, summarize, variety_change


def row(unit="kg", lo=10.0, hi=20.0, avg=None):
    return {"unit": unit, "price_min": lo, "price_max": hi, "price_avg": avg}


def test_summarize_tomato_like_has_no_made_up_average():
    items = [row(lo=60, hi=70, avg=65), row(lo=10, hi=20, avg=15), row(lo=35, hi=55, avg=42.2), row(lo=35, hi=50, avg=42.5)]
    s = summarize(items)
    assert s["low"] == 10 and s["high"] == 70 and s["varieties"] == 4 and s["unit"] == "kg"
    assert "typical" not in s  # an average of varieties is a number Kalimati never shows (removed 3 Dec 2026)


def test_variety_change_compares_the_same_variety_only():
    assert variety_change(row(avg=65), row(avg=60)) == 8.3
    assert variety_change(row(avg=65), None) is None
    assert variety_change(row(avg=65), row(avg=None)) is None  # a hand-entered price without an average
    assert variety_change(row("kg", avg=65), row("dozen", avg=60)) is None


def test_units_are_never_mixed():
    s = summarize([row("kg", 10, 20, 15), row("kg", 30, 40, 35), row("dozen", 100, 200, 150)])
    assert s["unit"] == "kg" and s["varieties"] == 2 and s["high"] == 40


def test_empty():
    assert summarize([]) is None


def test_change_pct():
    assert change_pct(55, 50) == 10.0
    assert change_pct(45, 50) == -10.0
    assert change_pct(50, 0) is None
    assert change_pct(None, 50) is None


def test_stale():
    now = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    assert not is_stale(now - timedelta(hours=5), now, 48)
    assert is_stale(now - timedelta(hours=49), now, 48)
    assert is_stale(None, now, 48)
