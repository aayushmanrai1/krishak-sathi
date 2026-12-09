"""The Kalimati history script's plain helpers (no network, no database)."""
import random
from datetime import date

from app.kalimati.backfill import append_rows, days_to_fetch, pause_seconds, price_rows, read_done
from app.kalimati.parsing import Bulletin, PriceRow


def test_days_newest_first_and_skips_done():
    days = days_to_fetch(date(2026, 11, 25), 4, {"2026-11-24"})
    assert days == [date(2026, 11, 25), date(2026, 11, 23), date(2026, 11, 22)]


def test_pause_is_never_short():
    rng = random.Random(1)
    assert all(20 <= pause_seconds(20, rng) <= 25 for _ in range(50))
    assert pause_seconds(1) == 5.0


def test_log_resume(tmp_path):
    log = tmp_path / "log.csv"
    assert read_done(log) == set()
    cols = ["date_ad", "status", "date_bs", "rows"]
    append_rows(log, cols, [{"date_ad": "2026-11-25", "status": "saved", "date_bs": "2083-08-09", "rows": 100}])
    append_rows(log, cols, [{"date_ad": "2026-11-24", "status": "no_bulletin", "date_bs": "", "rows": 0}])
    append_rows(log, cols, [{"date_ad": "2026-11-23", "status": "failed", "date_bs": "", "rows": 0}])
    assert read_done(log) == {"2026-11-25", "2026-11-24"}  # failed days are tried again


def test_price_rows_carry_both_dates_and_crop():
    b = Bulletin(price_date_bs="2083-08-09", rows=[PriceRow("घिउ सिमी(लोकल)", "kg", 100.0, 120.0, 110.0)], warnings=[])
    (row,) = price_rows(date(2026, 11, 25), b)
    assert row["date_ad"] == "2026-11-25" and row["date_bs"] == "2083-08-09"
    assert row["crop_group"] == "green_beans" and row["price_avg"] == 110.0
