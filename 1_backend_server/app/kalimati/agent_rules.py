"""Rules for the Kalimati price agent: when to check, which days were missed, and whether it is healthy.

Plain Python, no FastAPI, no database, no internet, so every rule is easy to test (tests/test_price_agent.py).
Status: Implemented, Proposed (3 Dec 2026). It replaces the old "every 6 hours" collector loop.

Words used here:
  * a "run"  = one visit to Kalimati's public page (one request), saved in the price_agent_runs collection.
  * a "day"  = one calendar day in Nepal (AD date, Nepal time) and what the agent learned about it, saved in
               price_agent_days: "saved" (a new price list), "no_list" (Kalimati published none) or
               "same_list" (the site still showed an older list).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

NEPAL = timezone(timedelta(hours=5, minutes=45))

# Kalimati usually puts the day's list up in the morning. This window is our guess from the history we read, not a
# published time; widen it if the agent's run log shows lists appearing later.
MORNING_START_HOUR = 6
MORNING_END_HOUR = 14
CHECK_EVERY_MORNING = timedelta(hours=1)  # until today's list is in: at most ~8 requests a morning
CHECK_EVERY_OTHERWISE = timedelta(hours=6)  # once the list is in (catches late corrections)
RETRY_AFTER_FAILURE = timedelta(minutes=30)
WAIT_AFTER_MANY_FAILURES = timedelta(hours=6)
FAILURES_BEFORE_LONG_WAIT = 3
WAIT_AFTER_REFUSED = timedelta(hours=24)  # HTTP 403/429: Kalimati said no; leave it alone for a day
MIN_GAP_BETWEEN_RUNS = timedelta(minutes=45)  # a second backend copy (e.g. port 8001) never doubles the requests
MAX_GAP_DAYS_PER_RUN = 7  # missed days filled per run, 20 s apart (same pace as the history script)
GAP_FILL_PAUSE_SECONDS = 20

# "Works 100 %" (the condition before the old one-year history may be removed): this many Nepal days in a row, up to
# yesterday, each one handled by the agent (list saved, or Kalimati published none), with no refusal in that time.
READY_AFTER_DAYS = 14

DONE_DAY_STATUSES = {"saved", "no_list", "same_list"}
OUTCOMES = {"new_list", "same_list", "no_list", "failed", "refused"}


def nepal_day(moment: datetime) -> date:
    """The calendar day in Nepal at [moment] (which must carry a time zone)."""
    return moment.astimezone(NEPAL).date()


def _aware(moment: datetime) -> datetime:
    """MongoDB gives back times without a time zone; they are UTC."""
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- when to check next

def live_runs(runs_newest_first: list[dict]) -> list[dict]:
    """Visits to the home page only. A missed past day that cannot be read must not slow down or alarm the daily
    visits (fixed 3 Dec 2026). Runs saved before "kind" existed count as live."""
    return [r for r in runs_newest_first if r.get("kind", "live") == "live"]


def failures_in_a_row(runs_newest_first: list[dict]) -> int:
    count = 0
    for run in live_runs(runs_newest_first):
        if run.get("outcome") != "failed":
            break
        count += 1
    return count


def wait_before_next_check(now: datetime, runs_newest_first: list[dict], today_done: bool) -> timedelta:
    """How long the agent sleeps before its next visit.

    [runs_newest_first]: recent runs (any backend copy). [today_done]: today's Nepal day is already "saved".
    Works out the time of the next visit first and only then subtracts [now], so a restart never brings a visit
    forward (fixed 3 Dec 2026).
    """
    now = _aware(now)
    refused = [r for r in runs_newest_first if r.get("outcome") == "refused"]
    if refused and now - _aware(refused[0]["started_at"]) < WAIT_AFTER_REFUSED:
        return _aware(refused[0]["started_at"]) + WAIT_AFTER_REFUSED - now  # any request refused: a full day off
    live = live_runs(runs_newest_first)
    if not live:
        return timedelta(0)
    last = _aware(live[0]["started_at"])
    failed = failures_in_a_row(live)
    if failed >= FAILURES_BEFORE_LONG_WAIT:
        return max(timedelta(0), last + WAIT_AFTER_MANY_FAILURES - now)
    if failed:
        return max(timedelta(0), last + RETRY_AFTER_FAILURE - now)
    local = now.astimezone(NEPAL)
    in_morning = MORNING_START_HOUR <= local.hour < MORNING_END_HOUR
    nxt = last + (CHECK_EVERY_MORNING if (in_morning and not today_done) else CHECK_EVERY_OTHERWISE)
    if not today_done and local.hour < MORNING_START_HOUR:
        # night: never sleep past the start of the morning window
        morning = local.replace(hour=MORNING_START_HOUR, minute=5, second=0, microsecond=0)
        nxt = min(nxt, morning)
    elif not today_done and local.hour >= MORNING_END_HOUR:
        # evening: be there for tomorrow morning
        tomorrow = (local + timedelta(days=1)).replace(hour=MORNING_START_HOUR, minute=5, second=0, microsecond=0)
        nxt = min(nxt, tomorrow)
    return max(timedelta(0), nxt - now)


def too_soon(now: datetime, runs_newest_first: list[dict]) -> bool:
    """True if any copy of the agent visited Kalimati less than MIN_GAP_BETWEEN_RUNS ago."""
    if not runs_newest_first:
        return False
    return _aware(now) - _aware(runs_newest_first[0]["started_at"]) < MIN_GAP_BETWEEN_RUNS


# ---------------------------------------------------------------- outcome of one visit

def classify(price_date_bs: str | None, known_dates_bs: set[str], refused: bool = False, failed: bool = False) -> str:
    """Name what one visit found. [known_dates_bs]: BS dates already in the database BEFORE this visit."""
    if refused:
        return "refused"
    if failed:
        return "failed"
    if price_date_bs is None:
        return "no_list"
    return "same_list" if price_date_bs in known_dates_bs else "new_list"


# ---------------------------------------------------------------- missed days

def missed_days(today: date, first_day: date | None, done_days: set[date], limit: int = MAX_GAP_DAYS_PER_RUN) -> list[date]:
    """Days from the agent's first day up to YESTERDAY with no record yet, oldest first, at most [limit].

    Days before the agent's first day are never "missed": the one-year history covers them.
    """
    if first_day is None:
        return []
    start = max(first_day, today - timedelta(days=60))  # never reach back more than 2 months
    out = []
    d = start
    while d < today and len(out) < limit:
        if d not in done_days:
            out.append(d)
        d += timedelta(days=1)
    return out


# ---------------------------------------------------------------- health and readiness

@dataclass
class Health:
    state: str  # "ok", "waiting" (today's list not in yet, still normal), "late", "failing", "refused", "never_ran"
    message: str
    last_check_at: datetime | None
    last_new_list_at: datetime | None
    latest_price_date_bs: str | None
    days_in_a_row: int
    ready_to_remove_history: bool


def days_in_a_row(yesterday: date, first_day: date | None, done_days: set[date]) -> int:
    """Nepal days in a row, ending yesterday, that the agent handled."""
    if first_day is None:
        return 0
    count, d = 0, yesterday
    while d >= first_day and d in done_days:
        count += 1
        d -= timedelta(days=1)
    return count


def health(
    now: datetime,
    runs_newest_first: list[dict],
    days: dict[date, str],
    latest_price_date_bs: str | None,
) -> Health:
    """[days]: Nepal day -> status from price_agent_days. [runs_newest_first]: at least the last 14 days of runs."""
    now = _aware(now)
    today = nepal_day(now)
    if not runs_newest_first:
        return Health("never_ran", "The price agent has not run yet.", None, None, latest_price_date_bs, 0, False)
    live = live_runs(runs_newest_first) or runs_newest_first
    last = live[0]
    last_check = _aware(last["started_at"])
    new_lists = [r for r in runs_newest_first if r.get("outcome") == "new_list"]
    last_new = _aware(new_lists[0]["started_at"]) if new_lists else None
    done = {d for d, s in days.items() if s in DONE_DAY_STATUSES}
    first_day = min(days) if days else None
    streak = days_in_a_row(today - timedelta(days=1), first_day, done)
    window_start = now - timedelta(days=READY_AFTER_DAYS)
    refused_lately = any(r.get("outcome") == "refused" and _aware(r["started_at"]) >= window_start for r in runs_newest_first)
    ready = streak >= READY_AFTER_DAYS and not refused_lately

    local_hour = now.astimezone(NEPAL).hour
    today_saved = days.get(today) == "saved"
    refused_today = any(r.get("outcome") == "refused" and now - _aware(r["started_at"]) < WAIT_AFTER_REFUSED for r in runs_newest_first)
    if refused_today:
        state, msg = "refused", "Kalimati refused the last request (HTTP 403/429). The agent waits a day before trying again."
    elif failures_in_a_row(runs_newest_first) >= FAILURES_BEFORE_LONG_WAIT:
        state, msg = "failing", "The last visits failed (no internet or the site is down). Old prices stay; it keeps trying."
    elif now - last_check > CHECK_EVERY_OTHERWISE + timedelta(hours=1):
        state, msg = "late", "No visit for over 7 hours. Is the backend running with the price agent on?"
    elif today_saved:
        state, msg = "ok", "Today's Kalimati list is saved."
    elif local_hour < MORNING_END_HOUR:
        state, msg = "waiting", "Today's Kalimati list is not up yet; the agent checks every hour this morning."
    else:
        state, msg = "late", "No new Kalimati list today yet (it may be a market holiday)."
    return Health(state, msg, last_check, last_new, latest_price_date_bs, streak, ready)
