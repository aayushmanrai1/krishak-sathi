"""The Kalimati price agent: keeps today's Kalimati wholesale prices in the database without anyone pressing a button.

Status: Implemented, Proposed (3 Dec 2026). NOT started yet: it runs only when PRICE_AGENT=true (see below).

What it does, in plain words:
  1. Visits Kalimati's public home page (ONE request) and reads the price list with the same reader as before
     (parsing.py). If the page looks wrong, nothing is saved and the old prices stay.
  2. Saves the prices (source "kalimati_auto") and writes what happened to price_agent_runs.
  3. Notes which Nepal day the list belongs to in price_agent_days.
  4. If the backend was off on some days, it asks Kalimati's price page for those missed days, one per request,
     20 s apart, at most 7 per visit (the same polite pace as the history script).
  5. Decides when to come back (agent_rules.wait_before_next_check): every hour in the morning until today's list
     is in, then every 6 hours; 30 min after a failure; 24 hours after Kalimati refuses (HTTP 403/429).

Ways to run it (from 1_backend_server, with .venv/bin/python):
  python -m app.kalimati.agent --status            what the agent has done; reads the database only, no internet
  python -m app.kalimati.agent --once --dry-run    one visit to Kalimati, shows the prices, saves NOTHING
  python -m app.kalimati.agent --once              one real visit (saves prices, fills missed days)
Inside the backend: PRICE_AGENT=true starts it about 20 s after start-up (it replaces PRICE_COLLECT_EVERY_HOURS).

These are Kalimati WHOLESALE reference prices in Kathmandu, not farm-gate prices in Ilam or Jhapa.
"""
from __future__ import annotations

import logging
import sys
import time
import urllib.error
from datetime import date, datetime, timedelta, timezone
from typing import Callable

from app.kalimati import agent_rules as rules
from app.kalimati.parsing import Bulletin, ParseError, parse_bulletin

log = logging.getLogger("kalimati_agent")

SOURCE = "kalimati_auto"


# ---------------------------------------------------------------- database helpers

def recent_runs(db, limit: int = 400) -> list[dict]:
    return list(db.price_agent_runs.find({}).sort("started_at", -1).limit(limit))


def first_day(db) -> date | None:
    oldest = db.price_agent_runs.find_one({}, sort=[("started_at", 1)])
    return rules.nepal_day(rules._aware(oldest["started_at"])) if oldest else None


def day_records(db) -> dict[date, dict]:
    return {date.fromisoformat(d["day"]): d for d in db.price_agent_days.find({})}


def _known_bs(db, price_date_bs: str) -> bool:
    return db.market_prices.find_one({"price_date_bs": price_date_bs}) is not None


def _list_belongs_to_earlier_day(records: dict[date, dict], day: date, price_date_bs: str) -> bool:
    return any(d < day and r.get("price_date_bs") == price_date_bs for d, r in records.items())


def _set_day(db, day: date, status: str, price_date_bs: str | None, rows: int, how: str, now: datetime) -> None:
    doc = {"day": day.isoformat(), "status": status, "price_date_bs": price_date_bs, "rows": rows, "how": how, "updated_at": now}
    # One atomic update-or-insert. Two copies of the agent (the backend and a manual --once run) can no longer
    # both insert the same day and crash with a duplicate-key error (fixed 7 Dec 2026).
    db.price_agent_days.update_one({"day": day.isoformat()}, {"$set": doc}, upsert=True)


def _save_bulletin(db, bulletin: Bulletin, source_url: str) -> int:
    """Saves new or changed prices only. An unchanged list is not saved again, so its "fetched at" time stays the time
    Kalimati's list was first seen and the app's "prices are old" warning still works (fixed 3 Dec 2026).
    Returns how many prices were saved."""
    from app.kalimati.parsing import make_item_key
    from app.prices_store import save_price

    stored = {d["item_key"]: d for d in db.market_prices.find({"price_date_bs": bulletin.price_date_bs})}
    saved = 0
    for row in bulletin.rows:
        old = stored.get(make_item_key(row.name_ne))
        if old and (old.get("unit"), old.get("price_min"), old.get("price_max"), old.get("price_avg")) == (
            row.unit, row.price_min, row.price_max, row.price_avg
        ):
            continue
        saved += 1
        save_price(
            db, name_ne=row.name_ne, unit=row.unit, price_min=row.price_min, price_max=row.price_max,
            price_avg=row.price_avg, price_date_bs=bulletin.price_date_bs, source=SOURCE, source_url=source_url,
        )
    return saved


def _record_run(db, *, started: datetime, kind: str, outcome: str, for_day: date, bulletin: Bulletin | None, error: str = "") -> dict:
    run = {
        "started_at": started,
        "finished_at": datetime.now(timezone.utc),
        "kind": kind,  # "live" (home page) or "missed_day" (price page for a past day)
        "for_day": for_day.isoformat(),
        "outcome": outcome,
        "price_date_bs": bulletin.price_date_bs if bulletin else None,
        "rows": len(bulletin.rows) if bulletin else 0,
        "skipped_rows": len(bulletin.warnings) if bulletin else 0,
        "error": error[:300],  # short; never contains secrets (only network / page messages)
    }
    db.price_agent_runs.insert_one(run)
    return run


# ---------------------------------------------------------------- one visit

def _is_refusal(error: Exception) -> bool:
    from app.kalimati.backfill import SiteRefused

    return isinstance(error, SiteRefused) or (isinstance(error, urllib.error.HTTPError) and error.code in (403, 429))


def visit_live(db, now: datetime, fetch_home: Callable[[], str], source_url: str) -> dict:
    """One visit to the home page. Saves the list if it reads cleanly. Returns the run record."""
    today = rules.nepal_day(now)
    try:
        html = fetch_home()
        bulletin = parse_bulletin(html)
    except ParseError as error:
        return _record_run(db, started=now, kind="live", outcome="failed", for_day=today, bulletin=None, error=f"page not readable: {error}")
    except Exception as error:  # network trouble, HTTP errors
        outcome = "refused" if _is_refusal(error) else "failed"
        return _record_run(db, started=now, kind="live", outcome=outcome, for_day=today, bulletin=None, error=f"{type(error).__name__}: {error}")
    outcome = rules.classify(bulletin.price_date_bs, {bulletin.price_date_bs} if _known_bs(db, bulletin.price_date_bs) else set())
    _save_bulletin(db, bulletin, source_url)
    records = day_records(db)
    if not _list_belongs_to_earlier_day(records, today, bulletin.price_date_bs):
        _set_day(db, today, "saved", bulletin.price_date_bs, len(bulletin.rows), "live", now)
    return _record_run(db, started=now, kind="live", outcome=outcome, for_day=today, bulletin=bulletin)


def fill_missed_days(db, now: datetime, fetch_day: Callable[[date], str], source_url: str, pause: Callable[[], None]) -> list[dict]:
    """Ask for the days the agent missed (backend off), oldest first, one request each with a pause between."""
    records = day_records(db)
    done = {d for d, r in records.items() if r.get("status") in rules.DONE_DAY_STATUSES}
    todo = rules.missed_days(rules.nepal_day(now), first_day(db), done)
    wall_start = datetime.now(timezone.utc)
    runs = []
    for day in todo:
        pause()
        started = now + (datetime.now(timezone.utc) - wall_start)  # [now] plus the time spent pausing
        try:
            html = fetch_day(day)
        except Exception as error:
            outcome = "refused" if _is_refusal(error) else "failed"
            runs.append(_record_run(db, started=started, kind="missed_day", outcome=outcome, for_day=day, bulletin=None, error=f"{type(error).__name__}: {error}"))
            break  # stop for now; the next visit tries again
        try:
            bulletin = parse_bulletin(html)
        except ParseError:
            _set_day(db, day, "no_list", None, 0, "missed_day", started)
            runs.append(_record_run(db, started=started, kind="missed_day", outcome="no_list", for_day=day, bulletin=None))
            continue
        records = day_records(db)
        if _list_belongs_to_earlier_day(records, day, bulletin.price_date_bs):
            _set_day(db, day, "same_list", bulletin.price_date_bs, 0, "missed_day", started)
            runs.append(_record_run(db, started=started, kind="missed_day", outcome="same_list", for_day=day, bulletin=bulletin))
            continue
        outcome = rules.classify(bulletin.price_date_bs, {bulletin.price_date_bs} if _known_bs(db, bulletin.price_date_bs) else set())
        _save_bulletin(db, bulletin, source_url)
        _set_day(db, day, "saved", bulletin.price_date_bs, len(bulletin.rows), "missed_day", started)
        runs.append(_record_run(db, started=started, kind="missed_day", outcome=outcome, for_day=day, bulletin=bulletin))
    return runs


def _undo_today_if_list_was_older(db, today: date) -> None:
    """After missed days are filled in, the list first filed under today may turn out to be an earlier day's list
    (the backend was off that day and the site had not put up today's list yet). Then today is not done: remove the
    record so the agent keeps checking every hour (fixed 3 Dec 2026)."""
    records = day_records(db)
    mine = records.get(today)
    if mine and mine.get("status") == "saved" and _list_belongs_to_earlier_day(records, today, mine.get("price_date_bs")):
        db.price_agent_days.delete_one({"day": today.isoformat()})


def refresh_english_names(db, now: datetime, nepali_html: str | None, fetch_english: Callable[[], str],
                          pause: Callable[[], None], names_path=None) -> str | None:
    """Kalimati's English item names (app/kalimati/english_names.py), fetched only when today's list has an item with no
    English name yet, and at most once a day (any try counts, so a failing site is not asked every hour). One extra
    request, after the usual pause. A failure never touches the prices. Added 3 Dec 2026. Returns the outcome or None."""
    from app.kalimati import english_names as en
    from app.kalimati.parsing import make_item_key

    path = names_path or en.NAMES_CSV
    if not nepali_html:
        return None
    bulletin = parse_bulletin(nepali_html)
    keys = [make_item_key(r.name_ne) for r in bulletin.rows]
    known = en.read_names(path)
    if all(k in known for k in keys):
        return None
    last_try = db.price_agent_runs.find_one({"kind": "english_names"}, sort=[("started_at", -1)])
    if last_try and now - rules._aware(last_try["started_at"]) < en.REFRESH_AT_MOST_EVERY:
        return None
    pause()
    outcome, error, found = "names_saved", "", 0
    try:
        pairs, problems = en.pair_names(nepali_html, fetch_english())
        en.save_names(pairs, bulletin.price_date_bs, now, path)
        found = len(pairs)
        error = "; ".join(problems)
    except Exception as exc:
        outcome = "refused" if _is_refusal(exc) else "failed"
        error = f"{type(exc).__name__}: {exc}"
    db.price_agent_runs.insert_one({
        "started_at": now, "finished_at": datetime.now(timezone.utc), "kind": "english_names", "for_day": rules.nepal_day(now).isoformat(),
        "outcome": outcome, "price_date_bs": bulletin.price_date_bs, "rows": found, "skipped_rows": 0, "error": error[:300],
    })
    log.info("English names: %s (%d names) %s", outcome, found, error)
    return outcome


def check_once(db, now: datetime, fetch_home: Callable[[], str], fetch_day: Callable[[date], str], source_url: str,
               pause: Callable[[], None], fetch_english: Callable[[], str] | None = None, names_path=None) -> timedelta:
    """One turn of the agent. Returns how long to wait before the next turn."""
    runs = recent_runs(db, 50)
    today_done = day_records(db).get(rules.nepal_day(now), {}).get("status") == "saved"
    not_yet = rules.wait_before_next_check(now, runs, today_done)
    if not_yet > timedelta(0):
        # e.g. right after a backend restart: keep to the schedule instead of visiting at once (fixed 3 Dec 2026)
        log.info("Next Kalimati visit is not due yet (in %.0f minutes).", not_yet.total_seconds() / 60)
        return not_yet
    if rules.too_soon(now, runs):
        log.info("Another copy of the agent visited Kalimati moments ago; skipping this turn.")
    else:
        page: dict = {}

        def fetch_and_keep() -> str:
            page["html"] = fetch_home()
            return page["html"]

        run = visit_live(db, now, fetch_and_keep, source_url)
        log.info("Kalimati visit: %s (list %s, %d prices)", run["outcome"], run["price_date_bs"], run["rows"])
        if run["outcome"] in ("new_list", "same_list"):
            for r in fill_missed_days(db, now, fetch_day, source_url, pause):
                log.info("Missed day %s: %s (list %s)", r["for_day"], r["outcome"], r["price_date_bs"])
            _undo_today_if_list_was_older(db, rules.nepal_day(now))
            if fetch_english is not None:
                try:
                    refresh_english_names(db, now, page.get("html"), fetch_english, pause, names_path)
                except Exception as error:  # never let the names stop the price agent
                    log.warning("English names not refreshed: %s: %s", type(error).__name__, error)
        elif run["error"]:
            log.warning("Kalimati visit %s: %s (old prices stay)", run["outcome"], run["error"])
    records = day_records(db)
    today_done = records.get(rules.nepal_day(now), {}).get("status") == "saved"
    return rules.wait_before_next_check(now, recent_runs(db, 50), today_done)


def current_health(db, now: datetime | None = None) -> rules.Health:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=rules.READY_AFTER_DAYS + 1)
    runs = list(db.price_agent_runs.find({"started_at": {"$gte": since}}).sort("started_at", -1))
    if not runs:
        runs = recent_runs(db, 1)
    days = {d: r.get("status", "") for d, r in day_records(db).items()}
    newest = db.market_prices.find_one({}, sort=[("price_date_bs", -1)])
    return rules.health(now, runs, days, newest["price_date_bs"] if newest else None)


# ---------------------------------------------------------------- real network + database

def _real_fetchers(settings):
    from app.kalimati import backfill
    from app.kalimati.collector import fetch_html

    session_box: dict = {}

    def fetch_home() -> str:
        return fetch_html(settings.kalimati_url, settings.collector_contact)

    def fetch_day(day: date) -> str:
        if "s" not in session_box:
            session_box["s"] = backfill.open_session(settings.collector_contact)
        try:
            return backfill.fetch_day(session_box["s"], day)
        except urllib.error.HTTPError as error:
            if error.code != 419:  # 419 = form token expired: get a new one once
                raise
            session_box["s"] = backfill.open_session(settings.collector_contact)
            return backfill.fetch_day(session_box["s"], day)

    def fetch_english() -> str:
        from app.kalimati.english_names import fetch_english_home

        return fetch_english_home(settings.collector_contact)

    return fetch_home, fetch_day, fetch_english


def _polite_pause() -> None:
    from app.kalimati.backfill import pause_seconds

    time.sleep(pause_seconds(rules.GAP_FILL_PAUSE_SECONDS))


def run_one_turn() -> float:
    """Used by the backend loop and --once. Returns seconds to wait."""
    from app.config import get_settings
    from app.database import ensure_indexes, get_db

    settings = get_settings()
    db = get_db()
    ensure_indexes(db)
    fetch_home, fetch_day, fetch_english = _real_fetchers(settings)
    wait = check_once(db, datetime.now(timezone.utc), fetch_home, fetch_day, settings.kalimati_url, _polite_pause, fetch_english)
    return max(60.0, wait.total_seconds())


def _print_status() -> int:
    from app.database import get_db

    db = get_db()
    h = current_health(db)
    when = lambda t: t.astimezone(rules.NEPAL).strftime("%d %b %Y %H:%M Nepal time") if t else "never"  # noqa: E731
    print(f"State:               {h.state}  ({h.message})")
    print(f"Last visit:          {when(h.last_check_at)}")
    print(f"Last new list found: {when(h.last_new_list_at)}")
    print(f"Newest prices (BS):  {h.latest_price_date_bs}")
    print(f"Days in a row OK:    {h.days_in_a_row} (needs {rules.READY_AFTER_DAYS} before the old history may be removed)")
    print(f"Ready to remove history: {'yes' if h.ready_to_remove_history else 'no'}")
    print("\nLast 10 visits:")
    for r in recent_runs(db, 10):
        print(f"  {when(rules._aware(r['started_at']))}  {r['kind']:<10} {r['outcome']:<9} list {r.get('price_date_bs') or '-':<10} "
              f"{r.get('rows', 0):>3} prices  {r.get('error', '')}")
    return 0


def _dry_run() -> int:
    from app.kalimati import collector

    return 0 if collector.dry_run() > 0 else 1


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = sys.argv[1:]
    try:
        if "--status" in args:
            return _print_status()
        if "--once" in args and "--dry-run" in args:
            return _dry_run()
        if "--once" in args:
            wait = run_one_turn()
            log.info("Done. The agent would come back in %.0f minutes.", wait / 60)
            return 0
    except ParseError as error:
        log.error("Price page could not be read. NO CHANGES MADE. %s", error)
        return 1
    except Exception as error:
        log.error("Agent failed. %s: %s", type(error).__name__, error)
        return 2
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
