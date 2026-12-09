"""The Kalimati price agent (app/kalimati/agent.py, agent_rules.py) with a pretend Kalimati and a pretend database.

No internet: every "page" below is made by make_html() from test_parsing.py, which imitates Kalimati's table.
"""
import urllib.error
from datetime import date, datetime, timedelta, timezone

from app.kalimati import agent
from app.kalimati import agent_rules as rules
from app.scripts.remove_price_history import history_dates_to_remove
from tests.fake_mongo import FakeDb
from tests.test_parsing import FILLER, REAL_STYLE_ROWS, make_html

NPT = rules.NEPAL


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """A moment in December 2026, Nepal time, given back in UTC like the database stores it."""
    return datetime(2026, 12, day, hour, minute, tzinfo=NPT).astimezone(timezone.utc)


def page(bs_day: int) -> str:
    digits = str(bs_day).translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    return make_html(REAL_STYLE_ROWS + FILLER, date=f"वि.सं. मङ्सिर {digits}, २०८३")


def no_pause():
    pass


def never(day):
    raise AssertionError(f"should not ask for a past day ({day})")


# ---------------------------------------------------------------- scheduling rules

def run(when, outcome="same_list"):
    return {"started_at": when, "outcome": outcome}


def test_first_visit_is_immediate():
    assert rules.wait_before_next_check(at(3, 9), [], today_done=False) == timedelta(0)


def test_hourly_in_the_morning_until_todays_list_is_in():
    assert rules.wait_before_next_check(at(3, 9, 10), [run(at(3, 9))], today_done=False) == timedelta(minutes=50)


def test_every_six_hours_once_todays_list_is_in():
    assert rules.wait_before_next_check(at(3, 9), [run(at(3, 9), "new_list")], today_done=True) == timedelta(hours=6)


def test_at_night_it_wakes_for_the_morning_not_later():
    wait = rules.wait_before_next_check(at(3, 2), [run(at(3, 2))], today_done=False)
    assert wait == timedelta(hours=4, minutes=5)


def test_failures_retry_soon_then_back_off():
    assert rules.wait_before_next_check(at(3, 9), [run(at(3, 9), "failed")], False) == timedelta(minutes=30)
    three = [run(at(3, 9), "failed"), run(at(3, 8), "failed"), run(at(3, 7), "failed")]
    assert rules.wait_before_next_check(at(3, 9), three, False) == timedelta(hours=6)


def test_refused_means_leave_kalimati_alone_for_a_day():
    assert rules.wait_before_next_check(at(3, 9), [run(at(3, 9), "refused")], False) == timedelta(hours=24)


def test_second_backend_copy_does_not_double_requests():
    assert rules.too_soon(at(3, 9, 30), [run(at(3, 9))])
    assert not rules.too_soon(at(3, 10), [run(at(3, 9))])


def test_missed_days_only_after_the_agent_started_and_never_today():
    done = {date(2026, 12, 1)}
    assert rules.missed_days(date(2026, 12, 4), date(2026, 12, 1), done) == [date(2026, 12, 2), date(2026, 12, 3)]
    assert rules.missed_days(date(2026, 12, 4), None, set()) == []
    assert len(rules.missed_days(date(2026, 12, 30), date(2026, 12, 1), set())) == rules.MAX_GAP_DAYS_PER_RUN


# ---------------------------------------------------------------- one visit, pretend Kalimati

def test_new_list_is_saved_and_today_is_done():
    db = FakeDb()
    wait = agent.check_once(db, at(3, 9), lambda: page(17), never, "https://example.test", no_pause)
    assert db.market_prices.count_documents({"price_date_bs": "2083-08-17", "source": "kalimati_auto"}) == 41
    (r,) = db.price_agent_runs.docs
    assert r["outcome"] == "new_list" and r["rows"] == 41
    assert db.price_agent_days.find_one({"day": "2026-12-03"})["status"] == "saved"
    assert wait == timedelta(hours=6)


def test_yesterdays_list_in_the_early_morning_does_not_count_as_today():
    db = FakeDb()
    agent.check_once(db, at(2, 9), lambda: page(16), never, "u", no_pause)
    wait = agent.check_once(db, at(3, 6, 5), lambda: page(16), never, "u", no_pause)
    assert db.price_agent_days.find_one({"day": "2026-12-03"}) is None
    assert db.price_agent_runs.docs[-1]["outcome"] == "same_list"
    assert wait == timedelta(hours=1)  # keep checking hourly this morning


def test_a_broken_page_saves_nothing():
    db = FakeDb()
    agent.check_once(db, at(3, 9), lambda: "<html>maintenance</html>", never, "u", no_pause)
    assert db.market_prices.count_documents({}) == 0
    (r,) = db.price_agent_runs.docs
    assert r["outcome"] == "failed" and "page not readable" in r["error"]


def test_http_429_is_recorded_as_refused():
    def refuse():
        raise urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None)

    db = FakeDb()
    wait = agent.check_once(db, at(3, 9), refuse, never, "u", no_pause)
    assert db.price_agent_runs.docs[0]["outcome"] == "refused"
    assert wait == timedelta(hours=24)


def test_missed_days_are_filled_with_a_pause_between_requests():
    db = FakeDb()
    agent.check_once(db, at(1, 9), lambda: page(15), never, "u", no_pause)  # agent starts on 1 Dec
    asked, pauses = [], []
    pages = {date(2026, 12, 2): page(16), date(2026, 12, 3): "<html>no list today</html>"}

    def fetch_day(day):
        asked.append(day)
        return pages[day]

    agent.check_once(db, at(4, 9), lambda: page(18), fetch_day, "u", lambda: pauses.append(1))
    assert asked == [date(2026, 12, 2), date(2026, 12, 3)] and len(pauses) == 2
    days = {d: r["status"] for d, r in agent.day_records(db).items()}
    assert days == {date(2026, 12, 1): "saved", date(2026, 12, 2): "saved", date(2026, 12, 3): "no_list", date(2026, 12, 4): "saved"}
    assert db.market_prices.count_documents({"price_date_bs": "2083-08-16"}) == 41


def test_missed_day_that_shows_an_older_list_is_same_list():
    db = FakeDb()
    agent.check_once(db, at(1, 9), lambda: page(15), never, "u", no_pause)
    agent.check_once(db, at(3, 9), lambda: page(17), lambda d: page(15), "u", no_pause)
    assert agent.day_records(db)[date(2026, 12, 2)]["status"] == "same_list"


def test_missed_day_fill_stops_at_the_first_network_error():
    db = FakeDb()
    agent.check_once(db, at(1, 9), lambda: page(15), never, "u", no_pause)

    def fail(day):
        raise OSError("no internet")

    agent.check_once(db, at(5, 9), lambda: page(19), fail, "u", no_pause)
    missed = [r for r in db.price_agent_runs.docs if r["kind"] == "missed_day"]
    assert len(missed) == 1 and missed[0]["outcome"] == "failed"


# ---------------------------------------------------------------- health and "works 100 %"

def test_health_never_ran():
    assert agent.current_health(FakeDb(), at(3, 9)).state == "never_ran"


def test_ready_only_after_14_good_days_in_a_row():
    db = FakeDb()
    for i in range(15):
        day = 1 + i
        agent.check_once(db, at(day, 9), lambda d=day: page(d), never, "u", no_pause)
    h = agent.current_health(db, at(15, 10))
    assert h.state == "ok" and h.days_in_a_row == 14 and h.ready_to_remove_history

    db2 = FakeDb()
    for i in range(15):
        day = 1 + i
        if day == 8:
            continue  # backend off that day, and no later visit filled it in
        agent.check_once(db2, at(day, 9), lambda d=day: page(d), lambda d: (_ for _ in ()).throw(OSError("x")), "u", no_pause)
    assert not agent.current_health(db2, at(15, 10)).ready_to_remove_history


def test_refusal_in_the_last_two_weeks_blocks_ready():
    now = at(20, 10)
    runs = [run(now - timedelta(days=2), "refused"), run(now, "new_list")]
    days = {date(2026, 12, d): "saved" for d in range(1, 21)}
    assert not rules.health(now, runs, days, "2083-08-20").ready_to_remove_history


def test_history_removal_keeps_the_newest_market_days():
    history = ["2083-08-01", "2083-08-02", "2083-08-03", "2083-08-04"]
    assert history_dates_to_remove(history, 3, {"2083-08-05", "2083-08-06"}) == ["2083-08-01", "2083-08-02", "2083-08-03"]
    assert history_dates_to_remove(history, 0, set()) == history


# ---------------------------------------------------------------- problems found in the 3 Dec 2026 review

def test_restart_at_night_waits_for_the_morning_not_less():
    # last visit 01:00, backend restarted at 02:00: next visit at 06:05 (the old rule said 05:05)
    assert rules.wait_before_next_check(at(3, 2), [run(at(3, 1))], today_done=False) == timedelta(hours=4, minutes=5)
    # last visit 23:35: the normal 6 hours (05:35) comes before 06:05
    assert rules.wait_before_next_check(at(3, 2), [run(at(2, 23, 35))], today_done=False) == timedelta(hours=3, minutes=35)


def test_missed_day_failures_do_not_slow_the_live_visits():
    runs = [
        {"started_at": at(3, 9, 1), "outcome": "failed", "kind": "missed_day"},
        {"started_at": at(3, 9), "outcome": "same_list", "kind": "live"},
    ]
    assert rules.wait_before_next_check(at(3, 9, 1), runs, today_done=False) == timedelta(minutes=59)
    three = [{"started_at": at(3, 9 - i), "outcome": "failed", "kind": "missed_day"} for i in range(3)]
    three.insert(0, {"started_at": at(3, 9, 0), "outcome": "same_list", "kind": "live"})
    h = rules.health(at(3, 9, 5), three, {date(2026, 12, 3): "saved"}, "2083-08-17")
    assert h.state == "ok"


def test_yesterdays_list_found_after_a_missed_day_does_not_mark_today_done():
    db = FakeDb()
    agent.check_once(db, at(1, 9), lambda: page(15), never, "u", no_pause)  # 1 Dec saved
    # backend off on 2 Dec; on 3 Dec at 06:05 the site still shows 2 Dec's list
    wait = agent.check_once(db, at(3, 6, 5), lambda: page(16), lambda d: page(16), "u", no_pause)
    days = agent.day_records(db)
    assert days[date(2026, 12, 2)]["status"] == "saved"
    assert date(2026, 12, 3) not in days  # today is NOT done yet
    assert wait == timedelta(hours=1)  # keeps checking hourly for today's list


def test_same_list_again_does_not_make_old_prices_look_new():
    db = FakeDb()
    agent.check_once(db, at(3, 9), lambda: page(17), never, "u", no_pause)
    first = {d["item_key"]: d["fetched_at"] for d in db.market_prices.docs}
    agent.check_once(db, at(3, 16), lambda: page(17), never, "u", no_pause)
    assert {d["item_key"]: d["fetched_at"] for d in db.market_prices.docs} == first


def test_a_restart_keeps_to_the_schedule():
    db = FakeDb()
    agent.check_once(db, at(3, 9), lambda: page(17), never, "u", no_pause)  # today done: next visit 15:00

    def must_not_visit():
        raise AssertionError("visited Kalimati before the next visit was due")

    wait = agent.check_once(db, at(3, 11), must_not_visit, never, "u", no_pause)
    assert wait == timedelta(hours=4)
    assert len(db.price_agent_runs.docs) == 1
