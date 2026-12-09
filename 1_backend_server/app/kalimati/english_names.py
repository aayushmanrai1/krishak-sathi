"""English names of Kalimati items, taken from Kalimati's own English price page (not our own translation).

Status: Implemented, Proposed (3 Dec 2026, asked by the student: show item names in English when the app is in English).

How the names are found: Kalimati's home page has the same price list in Nepali and, after https://kalimatimarket.gov.np/lang/en,
in English (e.g. गोलभेडा ठूलो(नेपाली) = "Tomato Big(Nepali)"). The two lists have the same rows in the same order. Rows are
paired by position, and a pair is accepted only when its lowest, highest and average prices are identical on both pages,
so a name can never land on the wrong item. If the two lists differ in length or too many rows disagree, NOTHING is saved.

The names are kept in 5_data_and_sources/kalimati/item_names_en.csv (one row per item, with the date it was checked), and
the API adds them to prices when it answers (the prices in the database are not changed). An item with no English name
yet is shown with its Nepali name.

    python -m app.kalimati.english_names --from-files NEPALI.html ENGLISH.html    pair two saved pages (no internet)
    python -m app.kalimati.english_names --update --dry-run                      read both pages (2 visits, 20 s apart), save nothing
    python -m app.kalimati.english_names --update                                read both pages and save the names

The price agent also refreshes the names by itself, at most once a day and only when an item has no English name yet.
"""
from __future__ import annotations

import csv
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.kalimati.parsing import _LABEL_RE, ParseError, _TableParser, clean, make_item_key, parse_number, parse_unit

log = logging.getLogger("kalimati_names")

NAMES_CSV = Path(__file__).resolve().parents[3] / "5_data_and_sources" / "kalimati" / "item_names_en.csv"
COLUMNS = ["item_key", "item_name_ne", "item_name_en", "unit", "price_date_bs", "checked_at"]
MAX_DISAGREEING_ROWS = 3  # more than this and the pages are not the same list: save nothing
REFRESH_AT_MOST_EVERY = timedelta(hours=24)


class NamePairingError(Exception):
    """The Nepali and English pages could not be paired safely; nothing was saved."""


@dataclass
class _Row:
    label: str
    unit: str | None
    prices: tuple[float | None, float | None, float | None]


def _price_rows(html: str) -> list[_Row]:
    """The rows of the price table (label, unit, min, max, avg), in page order, header left out."""
    parser = _TableParser()
    parser.feed(html)
    parser.close()
    best: list[_Row] = []
    for table in parser.tables:
        rows = []
        for cells in table:
            if len(cells) == 4:
                label_unit, mn, mx, av = cells
                m = _LABEL_RE.match(label_unit.strip())
                label, unit = (m.group(1).strip(), parse_unit(m.group(2))) if m else (label_unit.strip(), None)
            elif len(cells) == 5:
                label, unit_text, mn, mx, av = cells
                label, unit = label.strip(), parse_unit(unit_text)
            else:
                continue
            prices = (parse_number(mn), parse_number(mx), parse_number(av))
            if all(p is None for p in prices):
                continue  # header
            rows.append(_Row(clean(label), unit, prices))
        if len(rows) > len(best):
            best = rows
    return best


def pair_names(nepali_html: str, english_html: str) -> tuple[list[dict], list[str]]:
    """Pair each Nepali item with Kalimati's English name. Returns (pairs, problems). Raises NamePairingError when the
    two pages are not the same list."""
    ne, en = _price_rows(nepali_html), _price_rows(english_html)
    if not ne or len(ne) != len(en):
        raise NamePairingError(f"The Nepali page has {len(ne)} price rows and the English page {len(en)}; not the same list.")
    pairs, problems = [], []
    for a, b in zip(ne, en):
        if a.prices != b.prices or None in a.prices:
            problems.append(f"{a.label} / {b.label}: prices differ ({a.prices} vs {b.prices})")
            continue
        if not b.label or b.label == a.label:
            problems.append(f"{a.label}: no English name on the English page")
            continue
        pairs.append({"item_key": make_item_key(a.label), "item_name_ne": a.label, "item_name_en": b.label, "unit": a.unit or ""})
    if len(problems) > MAX_DISAGREEING_ROWS:
        raise NamePairingError(f"{len(problems)} rows disagree between the two pages; nothing saved. First: {problems[0]}")
    return pairs, problems


# ---------------------------------------------------------------- the names file

def read_names(path: Path = NAMES_CSV) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {row["item_key"]: row for row in csv.DictReader(f) if row.get("item_key") and row.get("item_name_en")}


def save_names(pairs: list[dict], price_date_bs: str, now: datetime, path: Path = NAMES_CSV) -> int:
    """Add or update names; items not on today's page keep their old name. Returns how many rows changed."""
    rows = read_names(path)
    changed = 0
    for p in pairs:
        old = rows.get(p["item_key"])
        if old is None or old.get("item_name_en") != p["item_name_en"]:
            changed += 1
        rows[p["item_key"]] = {**p, "price_date_bs": price_date_bs, "checked_at": now.astimezone(timezone.utc).isoformat(timespec="seconds")}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for key in sorted(rows):
            writer.writerow({c: rows[key].get(c, "") for c in COLUMNS})
    os.replace(tmp, path)  # never leave a half-written file
    _cache.clear()
    return changed


def last_checked(path: Path = NAMES_CSV) -> datetime | None:
    times = [r.get("checked_at") for r in read_names(path).values() if r.get("checked_at")]
    return datetime.fromisoformat(max(times)) if times else None


_cache: dict = {}


def english_name(item_key: str, path: Path = NAMES_CSV) -> str | None:
    """Kalimati's English name for an item, or None. Re-reads the file when it changes."""
    try:
        stamp = path.stat().st_mtime
    except FileNotFoundError:
        return None
    if _cache.get("stamp") != (str(path), stamp):
        _cache.clear()
        _cache["stamp"] = (str(path), stamp)
        _cache["names"] = {k: r["item_name_en"] for k, r in read_names(path).items()}
    return _cache["names"].get(item_key)


def with_english_name(doc: dict) -> dict:
    """A price document with item_name_en filled from Kalimati's English page when it has none of its own."""
    if not doc.get("item_name_en"):
        doc["item_name_en"] = english_name(doc.get("item_key", ""))
    return doc


def needs_refresh(item_keys: list[str], now: datetime, path: Path = NAMES_CSV) -> bool:
    """True when some item has no English name yet and the names were not checked in the last 24 hours."""
    known = read_names(path)
    if all(k in known for k in item_keys):
        return False
    checked = last_checked(path)
    return checked is None or now - checked >= REFRESH_AT_MOST_EVERY


# ---------------------------------------------------------------- reading Kalimati

def fetch_english_home(contact: str = "") -> str:
    """Kalimati's home page in English: /lang/en sets the language (a cookie) and sends us to the home page."""
    import http.cookiejar
    import ssl
    import urllib.request

    import certifi  # certificate checking stays ON

    context = ssl.create_default_context(cafile=certifi.where())
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), urllib.request.HTTPSHandler(context=context)
    )
    agent = "KrishakSathi-academic-project/0.1"
    if contact:
        agent += f" (contact: {contact})"
    opener.addheaders = [("User-Agent", agent), ("Referer", "https://kalimatimarket.gov.np/")]
    with opener.open("https://kalimatimarket.gov.np/lang/en", timeout=30) as response:
        return response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def refresh_from_pages(nepali_html: str, english_html: str, now: datetime, dry_run: bool = False) -> tuple[int, int, list[str]]:
    """Pair and (unless dry_run) save. Returns (names found, names changed, problems)."""
    from app.kalimati.parsing import parse_bulletin

    date_bs = parse_bulletin(nepali_html).price_date_bs  # the Nepali page must be a normal bulletin
    pairs, problems = pair_names(nepali_html, english_html)
    changed = 0 if dry_run else save_names(pairs, date_bs, now)
    return len(pairs), changed, problems


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = sys.argv[1:]
    dry = "--dry-run" in args
    now = datetime.now(timezone.utc)
    try:
        if "--from-files" in args:
            i = args.index("--from-files")
            ne, en = (Path(args[i + 1]).read_text(encoding="utf-8"), Path(args[i + 2]).read_text(encoding="utf-8"))
        elif "--update" in args:
            import time

            from app.config import get_settings
            from app.kalimati.backfill import pause_seconds
            from app.kalimati.collector import fetch_html

            settings = get_settings()
            ne = fetch_html(settings.kalimati_url, settings.collector_contact)
            time.sleep(pause_seconds(20))
            en = fetch_english_home(settings.collector_contact)
        else:
            print(__doc__)
            return 1
        found, changed, problems = refresh_from_pages(ne, en, now, dry)
    except (NamePairingError, ParseError) as error:
        log.error("NOTHING SAVED. %s", error)
        return 1
    for p in problems:
        log.warning("left out: %s", p)
    log.info("%d English names found, %d new or changed%s.", found, changed, " (dry run, nothing saved)" if dry else f", saved to {NAMES_CSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
