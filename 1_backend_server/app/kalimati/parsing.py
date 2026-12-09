"""Helpers for reading the Kalimati daily wholesale price bulletin.

Pure Python (standard library only) so it can be tested without installing anything.

IMPORTANT: this reads the PUBLIC web page. Kalimati has no documented API that we know
of, and the page layout can change. If the layout changes, parse_bulletin() raises
ParseError and the collector saves NOTHING (old prices stay in the database).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from html.parser import HTMLParser

MIN_ROWS = 30  # a real bulletin has ~100 rows; fewer means the page changed or failed to load


class ParseError(Exception):
    """The page could not be read as a Kalimati price bulletin."""


# ---------- text helpers ----------

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_INVISIBLE = dict.fromkeys(map(ord, "​‌‍﻿"), None)


def clean(text: str) -> str:
    """Normalise unicode and remove invisible characters."""
    return unicodedata.normalize("NFC", text).translate(_INVISIBLE)


def to_ascii_digits(text: str) -> str:
    """Turn Devanagari digits (e.g. ६५) into normal digits (65)."""
    return clean(text).translate(_DEVANAGARI_DIGITS)


def parse_number(text: str) -> float | None:
    """'रू ६५.००' -> 65.0, 'रू २,६००.००' -> 2600.0, '' -> None."""
    t = to_ascii_digits(text)
    t = re.sub(r"(रू|Rs\.?|NPR|₹)", "", t, flags=re.IGNORECASE)
    t = t.replace(",", "").strip()
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    return float(t)


# ---------- units ----------

_UNIT_MAP = {
    "केजी": "kg",
    "किलो": "kg",
    "किलोग्राम": "kg",
    "kg": "kg",
    "दर्जन": "dozen",
    "प्रतिगोटा": "piece",
    "गोटा": "piece",
}


def parse_unit(text: str) -> str | None:
    """'के.जी.' / 'केजी' / 'के जी' -> 'kg', 'दर्जन' -> 'dozen', 'प्रति गोटा' -> 'piece'."""
    key = re.sub(r"[\s.]", "", clean(text)).lower()
    return _UNIT_MAP.get(key)


# ---------- Nepali (BS) date ----------

_MONTHS = {
    "बैशाख": 1, "वैशाख": 1,
    "जेठ": 2, "जेष्ठ": 2,
    "असार": 3, "आषाढ": 3,
    "श्रावण": 4, "साउन": 4,
    "भदौ": 5, "भाद्र": 5,
    "असोज": 6, "आश्विन": 6,
    "कार्तिक": 7, "कात्तिक": 7,
    "मङ्सिर": 8, "मंसिर": 8, "मार्ग": 8,
    "पौष": 9, "पुस": 9,
    "माघ": 10,
    "फाल्गुण": 11, "फागुन": 11,
    "चैत्र": 12, "चैत": 12,
}
_MONTHS = {clean(k): v for k, v in _MONTHS.items()}
_MONTH_ALT = "|".join(re.escape(m) for m in sorted(_MONTHS, key=len, reverse=True))
_DATE_RE = re.compile(rf"({_MONTH_ALT})\s*([०-९0-9]{{1,2}})\s*,?\s*([०-९0-9]{{4}})")


def find_bs_date(text: str) -> str | None:
    """Find 'मङ्सिर ०३, २०८३' in text and return '2083-08-03' (BS year-month-day)."""
    m = _DATE_RE.search(clean(text))
    if not m:
        return None
    month = _MONTHS[m.group(1)]
    day = int(to_ascii_digits(m.group(2)))
    year = int(to_ascii_digits(m.group(3)))
    if not (1 <= day <= 32 and 2000 <= year <= 2200):
        return None
    return f"{year:04d}-{month:02d}-{day:02d}"


# ---------- item names ----------

def make_item_key(name_ne: str) -> str:
    """Stable key for an item: its Nepali name without spaces."""
    return re.sub(r"\s+", "", clean(name_ne))


def crop_group_for(name_ne: str) -> str | None:
    """Link a Kalimati item to one of the project's crops. Returns None if no match.

    Green beans (decided 25 Nov 2026, was an open decision): the fresh green/French beans, घिउ सिमी (लोकल) and
    घिउ सिमी (हाइब्रीड). Not राजमा (kidney-bean type) or टाटे सिमी (flat beans). Change GREEN_BEAN_ITEMS if the
    supervisor decides otherwise.
    """
    n = clean(name_ne)
    key = make_item_key(n)
    if n.startswith("गोलभेडा"):
        return "tomato"
    if "आलु" in n:
        return "potato"
    # Both 'काउली स्थानिय' and 'स्थानीय काउली(ज्यापु)'; not broccoli ('ब्रोकाउली').
    if n.startswith("काउली") or n.startswith("स्थानीय काउली"):
        return "cauliflower"
    if n.startswith("बन्दा"):
        return "cabbage"
    if key in GREEN_BEAN_ITEMS:
        return "green_beans"
    return None


GREEN_BEAN_ITEMS = {make_item_key(clean(x)) for x in ("घिउ सिमी(लोकल)", "घिउ सिमी(हाइब्रीड)")}


# ---------- HTML reading ----------

class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self.text_chunks: list[str] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self.tables:
            if self._row:
                self.tables[-1].append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._skip:
            return
        self.text_chunks.append(data)
        if self._cell is not None:
            self._cell.append(data)


@dataclass
class PriceRow:
    name_ne: str
    unit: str
    price_min: float
    price_max: float
    price_avg: float


@dataclass
class Bulletin:
    price_date_bs: str
    rows: list[PriceRow]
    warnings: list[str] = field(default_factory=list)


_LABEL_RE = re.compile(r"^(.*)\(([^()]*)\)\s*$")


def _row_from_cells(cells: list[str]) -> tuple[PriceRow | None, str | None]:
    """Returns (row, warning). (None, None) means a header/blank row to ignore silently."""
    if len(cells) == 5:  # name | unit | min | max | avg   (the /price page)
        label, unit_text, mn, mx, av = cells
        name = label.strip()
        unit = parse_unit(unit_text)
    elif len(cells) == 4:  # name (unit) | min | max | avg   (the home page)
        label, mn, mx, av = cells
        m = _LABEL_RE.match(label.strip())
        if not m:
            return None, f"no unit in label: {label!r}"
        name, unit = m.group(1).strip(), parse_unit(m.group(2))
    else:
        return None, None

    nums = [parse_number(x) for x in (mn, mx, av)]
    if all(n is None for n in nums):
        return None, None  # header row
    if not name or unit is None or any(n is None for n in nums):
        return None, f"could not read row: {cells!r}"
    price_min, price_max, price_avg = nums  # type: ignore[misc]
    if not (0 < price_min <= price_max <= 100000):
        return None, f"price range looks wrong: {cells!r}"
    if not (price_min - 0.01 <= price_avg <= price_max + 0.01):
        return None, f"average outside min/max: {cells!r}"
    return PriceRow(name, unit, price_min, price_max, price_avg), None


def parse_bulletin(html: str, min_rows: int = MIN_ROWS) -> Bulletin:
    """Read the bulletin date and price rows from the page HTML.

    Raises ParseError when the page does not look like a normal bulletin, so a broken
    fetch can never overwrite good data.
    """
    parser = _TableParser()
    parser.feed(html)
    parser.close()

    bs_date = find_bs_date(" ".join(parser.text_chunks))
    if not bs_date:
        raise ParseError("Could not find the bulletin date on the page.")

    rows: list[PriceRow] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for table in parser.tables:
        for cells in table:
            row, warning = _row_from_cells(cells)
            if warning:
                warnings.append(warning)
            if row is None:
                continue
            key = make_item_key(row.name_ne)
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    if len(rows) < min_rows:
        raise ParseError(
            f"Only {len(rows)} price rows found (expected at least {min_rows}). "
            "The page layout may have changed, or the prices are loaded by JavaScript."
        )
    return Bulletin(price_date_bs=bs_date, rows=rows, warnings=warnings)
