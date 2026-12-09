"""Fetch PAST Kalimati prices (one full price list per day) and save them, politely.

Kalimati has no API. Its public price page (https://kalimatimarket.gov.np/price) shows the full list for any
date you pick, and its price-history page warns that many quick requests from one address can get it blocked.
So this script asks for ONE day at a time with a long pause (20 seconds by default), newest day first.

    python -m app.kalimati.backfill --days 90               last 3 months (about 35 minutes)
    python -m app.kalimati.backfill --days 365              last year (about 2 hours)
    python -m app.kalimati.backfill --days 7 --dry-run      read and show, save NOTHING

It can be stopped (Ctrl + C) and started again: days already done are listed in 5_data_and_sources/kalimati/fetch_log.csv and
skipped. Every price is also written to 5_data_and_sources/kalimati/kalimati_prices.csv (a copy for the report / analysis).
Rows are saved with source='kalimati_history'. A day the market did not publish is logged and skipped.
It stops at once if the site refuses (HTTP 403/429), and after 3 failures in a row.

Status: PROPOSED (added 25 Nov 2026). Uses the same page reader as the daily collector (parsing.py).
"""
from __future__ import annotations

import csv
import http.cookiejar
import logging
import random
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from app.kalimati.parsing import Bulletin, ParseError, crop_group_for, parse_bulletin

log = logging.getLogger("kalimati_backfill")

BASE = "https://kalimatimarket.gov.np"
DATA_DIR = Path(__file__).resolve().parents[3] / "5_data_and_sources" / "kalimati"
PRICES_CSV = DATA_DIR / "kalimati_prices.csv"
LOG_CSV = DATA_DIR / "fetch_log.csv"
PRICE_COLUMNS = ["date_ad", "date_bs", "item_name_ne", "unit", "price_min", "price_max", "price_avg", "crop_group"]
LOG_COLUMNS = ["date_ad", "status", "date_bs", "rows"]
MAX_FAILURES_IN_A_ROW = 3


class SiteRefused(Exception):
    """The site said no (403/429): stop at once and try much later."""


# ---------------------------------------------------------------- plain helpers (tested without network)

def days_to_fetch(today: date, days: int, done: set[str]) -> list[date]:
    """The last [days] days up to [today], newest first, without the ones already in [done] (ISO dates)."""
    wanted = [today - timedelta(days=i) for i in range(days)]
    return [d for d in wanted if d.isoformat() not in done]


def read_done(path: Path = LOG_CSV) -> set[str]:
    """AD dates (YYYY-MM-DD) already handled in an earlier run."""
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as f:
        return {row["date_ad"] for row in csv.DictReader(f) if row.get("status") in {"saved", "no_bulletin", "same_day"}}


def append_rows(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        if new:
            writer.writeheader()
        writer.writerows(rows)


def price_rows(day: date, bulletin: Bulletin) -> list[dict]:
    return [
        {
            "date_ad": day.isoformat(), "date_bs": bulletin.price_date_bs, "item_name_ne": r.name_ne, "unit": r.unit,
            "price_min": r.price_min, "price_max": r.price_max, "price_avg": r.price_avg,
            "crop_group": crop_group_for(r.name_ne) or "",
        }
        for r in bulletin.rows
    ]


def pause_seconds(delay: float, rng: random.Random | None = None) -> float:
    """The pause before the next request: [delay] plus up to 25 % random extra, never under 5 seconds."""
    rng = rng or random
    return max(5.0, delay * (1 + 0.25 * rng.random()))


# ---------------------------------------------------------------- talking to the site

@dataclass
class Session:
    opener: urllib.request.OpenerDirector
    token: str


def _opener(contact: str) -> urllib.request.OpenerDirector:
    import certifi  # same as the daily collector: certificate checking stays ON

    context = ssl.create_default_context(cafile=certifi.where())
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), urllib.request.HTTPSHandler(context=context)
    )
    agent = "KrishakSathi-academic-project/0.1 (price history, one request per 20 s)"
    if contact:
        agent += f" (contact: {contact})"
    opener.addheaders = [("User-Agent", agent), ("Accept-Language", "ne,en;q=0.8")]
    return opener


def open_session(contact: str) -> Session:
    opener = _opener(contact)
    page = opener.open(BASE + "/price", timeout=30).read().decode("utf-8", errors="replace")
    match = re.search(r'name="_token" value="([^"]+)"', page)
    if not match:
        raise ParseError("The price page has no form token; the page layout may have changed.")
    return Session(opener, match.group(1))


def fetch_day(session: Session, day: date) -> str:
    data = urllib.parse.urlencode({"_token": session.token, "datePricing": day.isoformat()}).encode()
    request = urllib.request.Request(BASE + "/price", data=data, headers={"Referer": BASE + "/price"})
    try:
        with session.opener.open(request, timeout=60) as response:
            return response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise SiteRefused(f"HTTP {error.code}") from error
        raise


# ---------------------------------------------------------------- the run

def run(days: int, delay: float, dry_run: bool) -> int:
    from app.config import get_settings

    settings = get_settings()
    done = read_done()
    todo = days_to_fetch(date.today(), days, done)
    log.info("%d days wanted, %d already done, %d to fetch (pause %.0f s each)", days, days - len(todo), len(todo), delay)
    if not todo:
        return 0
    db = None
    if not dry_run:
        from app.database import ensure_indexes, get_db
        from app.prices_store import regroup_crops

        db = get_db()
        ensure_indexes(db)
        regroup_crops(db)  # older rows get the current crop links (green beans, all cauliflower names)
    session = open_session(settings.collector_contact)
    seen_bs: set[str] = set()
    failures = saved_days = 0
    for i, day in enumerate(todo):
        if i:
            time.sleep(pause_seconds(delay))
        try:
            try:
                html = fetch_day(session, day)
            except urllib.error.HTTPError as error:
                if error.code != 419:  # 419 = form token expired: get a new one and try once more
                    raise
                session = open_session(settings.collector_contact)
                html = fetch_day(session, day)
            failures = 0
        except SiteRefused as error:
            log.error("Kalimati refused the request (%s). Stopping now; try again much later.", error)
            return 3
        except Exception as error:  # network trouble
            failures += 1
            log.warning("%s: failed (%s: %s)", day, type(error).__name__, error)
            if failures >= MAX_FAILURES_IN_A_ROW:
                log.error("%d failures in a row. Stopping; run again later to continue.", failures)
                return 2
            continue
        try:
            bulletin = parse_bulletin(html)
        except ParseError:
            log.info("%s: no price list published", day)
            if not dry_run:
                append_rows(LOG_CSV, LOG_COLUMNS, [{"date_ad": day.isoformat(), "status": "no_bulletin", "date_bs": "", "rows": 0}])
            continue
        if bulletin.price_date_bs in seen_bs:
            log.info("%s: the site showed %s again (no new list that day)", day, bulletin.price_date_bs)
            if not dry_run:
                append_rows(LOG_CSV, LOG_COLUMNS, [{"date_ad": day.isoformat(), "status": "same_day", "date_bs": bulletin.price_date_bs, "rows": 0}])
            continue
        seen_bs.add(bulletin.price_date_bs)
        rows = price_rows(day, bulletin)
        if dry_run:
            log.info("%s -> %s: %d prices (dry run, nothing saved)", day, bulletin.price_date_bs, len(rows))
            continue
        from app.prices_store import save_price

        for r in bulletin.rows:
            save_price(
                db, name_ne=r.name_ne, unit=r.unit, price_min=r.price_min, price_max=r.price_max, price_avg=r.price_avg,
                price_date_bs=bulletin.price_date_bs, source="kalimati_history", source_url=BASE + "/price",
            )
        append_rows(PRICES_CSV, PRICE_COLUMNS, rows)
        append_rows(LOG_CSV, LOG_COLUMNS, [{"date_ad": day.isoformat(), "status": "saved", "date_bs": bulletin.price_date_bs, "rows": len(rows)}])
        saved_days += 1
        log.info("%s -> %s: %d prices saved (%d/%d)", day, bulletin.price_date_bs, len(rows), i + 1, len(todo))
    log.info("Finished: %d days saved.", saved_days)
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = sys.argv[1:]

    def value(name: str, default: float) -> float:
        return float(args[args.index(name) + 1]) if name in args and args.index(name) + 1 < len(args) else default

    days = int(value("--days", 90))
    delay = value("--delay", 20)
    if delay < 10:
        print("Please keep at least 10 seconds between requests (Kalimati's request).")
        return 1
    try:
        return run(days, delay, "--dry-run" in args)
    except KeyboardInterrupt:
        log.info("Stopped by you. Run the same command again to continue.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
