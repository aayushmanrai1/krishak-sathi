"""Daily Kalimati price collector.

Run it by hand:   python -m app.kalimati.collector
Test mode (reads and shows, saves NOTHING):   python -m app.kalimati.collector --dry-run
Keep the raw page for inspection:             python -m app.kalimati.collector --dry-run --save-html kalimati_page.html
or on a schedule (see README).

Safety rules:
  * If the page cannot be read as a normal bulletin, NOTHING is saved (old prices stay).
  * It sends one request per run, with a clear User-Agent.
  * Status: PROPOSED. Not yet checked against Kalimati's real page HTML, and permission
    from Kalimati has not been confirmed. See README.
"""
import logging
import ssl
import sys
import urllib.request

import certifi

from app.kalimati.parsing import ParseError, parse_bulletin

log = logging.getLogger("kalimati_collector")


def fetch_html(url: str, contact: str = "") -> str:
    agent = "KrishakSathi-academic-project/0.1"
    if contact:
        agent += f" (contact: {contact})"
    request = urllib.request.Request(url, headers={"User-Agent": agent, "Accept-Language": "ne,en;q=0.8"})
    # Some Python installs on Mac lack trusted certificates, so we give it the certifi bundle.
    # Certificate checking stays ON.
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=20, context=context) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def run() -> int:
    """Fetch, check and save today's prices. Returns the number of prices saved."""
    from app.config import get_settings
    from app.database import ensure_indexes, get_db
    from app.prices_store import save_price

    settings = get_settings()
    html = fetch_html(settings.kalimati_url, settings.collector_contact)
    bulletin = parse_bulletin(html)  # raises ParseError if the page looks wrong

    for warning in bulletin.warnings:
        log.warning("skipped row: %s", warning)

    db = get_db()
    ensure_indexes(db)
    for row in bulletin.rows:
        save_price(
            db,
            name_ne=row.name_ne,
            unit=row.unit,
            price_min=row.price_min,
            price_max=row.price_max,
            price_avg=row.price_avg,
            price_date_bs=bulletin.price_date_bs,
            source="kalimati_auto",
            source_url=settings.kalimati_url,
        )
    log.info("saved %d prices for %s (BS)", len(bulletin.rows), bulletin.price_date_bs)
    return len(bulletin.rows)


def dry_run(save_html: str | None = None) -> int:
    """Fetch and read the page, print what was found, save NOTHING to the database."""
    from app.config import get_settings

    settings = get_settings()
    html = fetch_html(settings.kalimati_url, settings.collector_contact)
    print(f"Fetched {len(html)} characters from {settings.kalimati_url}")
    if save_html:
        with open(save_html, "w", encoding="utf-8") as handle:
            handle.write(html)
        print(f"Raw page saved to {save_html}")
    bulletin = parse_bulletin(html)
    print(f"Date (BS): {bulletin.price_date_bs}   Rows read: {len(bulletin.rows)}   Skipped: {len(bulletin.warnings)}")
    for row in bulletin.rows[:12]:
        print(f"  {row.name_ne} | {row.unit} | min {row.price_min} | max {row.price_max} | avg {row.price_avg}")
    for warning in bulletin.warnings[:5]:
        print("  skipped:", warning)
    print("Nothing was saved (test mode).")
    return len(bulletin.rows)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = sys.argv[1:]
    try:
        if "--dry-run" in args:
            save = args[args.index("--save-html") + 1] if "--save-html" in args and args.index("--save-html") + 1 < len(args) else None
            dry_run(save)
            return 0
        run()
    except ParseError as error:
        log.error("Price page could not be read. NO CHANGES MADE. %s", error)
        return 1
    except Exception as error:  # network, database, etc.
        log.error("Collector failed. NO CHANGES MADE. %s: %s", type(error).__name__, error)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
