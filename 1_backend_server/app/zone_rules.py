"""Farming zones (Terai/besi, mid-hills, high hills) and Nepali-month reading. Standard library only.

Status: PROPOSED (added 25 Nov 2026, part of the zone-based Guide).

Zones are the three columns the Koshi Province Agriculture Diary 2083 uses for planting times:
उच्च पहाड (high hills), मध्य पहाड (mid-hills) and तराई/बेसी (Terai and low river valleys).
The diary gives no single height limit for them. The defaults below follow its wording on printed page 101
("तराई, भित्री मधेशको समुन्द्र सतहदेखि ८०० मि. सम्म ... मध्य पहाडको ८००–१८०० मि."), so: below 800 m Terai/besi,
800–1800 m mid-hills, above 1800 m high hills. They are settings (ZONE_TERAI_MAX_M, ZONE_MID_MAX_M) to be
confirmed with the local agriculture office, and a farmer can always choose the zone by hand.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

ZONES = ("terai", "mid_hills", "high_hills")
DEFAULT_TERAI_MAX_M = 800
DEFAULT_MID_MAX_M = 1800

# Pilot districts only. Elsewhere the farmer chooses (or gives a location).
DISTRICT_DEFAULT_ZONE = {"jhapa": "terai", "ilam": "mid_hills"}


def zone_for_altitude(altitude_m: float, terai_max_m: float = DEFAULT_TERAI_MAX_M, mid_max_m: float = DEFAULT_MID_MAX_M) -> str:
    if altitude_m < terai_max_m:
        return "terai"
    if altitude_m < mid_max_m:
        return "mid_hills"
    return "high_hills"


def decide_zone(
    chosen: str | None,
    altitude_m: float | None,
    district: str | None,
    terai_max_m: float = DEFAULT_TERAI_MAX_M,
    mid_max_m: float = DEFAULT_MID_MAX_M,
) -> tuple[str | None, str | None]:
    """(zone, why): the farmer's own choice first, then the height of the farm, then the district."""
    if chosen in ZONES:
        return chosen, "farmer"
    if altitude_m is not None:
        return zone_for_altitude(altitude_m, terai_max_m, mid_max_m), "altitude"
    if district:
        z = DISTRICT_DEFAULT_ZONE.get(district.strip().lower())
        if z:
            return z, "district"
    return None, None


# ---------------------------------------------------------------- Nepali months

MONTHS_EN = ("Baisakh", "Jestha", "Asar", "Shrawan", "Bhadra", "Asoj", "Kartik", "Mangsir", "Poush", "Magh", "Falgun", "Chaitra")
MONTHS_NE = ("बैशाख", "जेठ", "असार", "साउन", "भदौ", "असोज", "कात्तिक", "मंसिर", "पुष", "माघ", "फागुन", "चैत")

# Spellings seen in the diary and in common use (month number 1 = Baisakh).
_SPELLINGS = {
    1: ["बैशाख", "वैशाख", "वैंशाख", "बैसाख", "बैंशाख"],
    2: ["जेठ", "जेष्ठ", "ज्येष्ठ", "जेष्ट"],
    3: ["असार", "आषाढ", "असाढ", "आसाढ", "आषाड"],
    4: ["साउन", "श्रावण", "श्रावन", "सावन", "साउन"],
    5: ["भदौ", "भाद्र", "भाद्रपद", "भदौं", "भदौँ"],
    6: ["असोज", "आश्विन", "असौज"],
    7: ["कात्तिक", "कार्तिक", "कातिक", "कार्तीक"],
    8: ["मंसिर", "मङ्सिर", "मंसीर", "मार्ग", "मसिर", "मैसिर", "मङ्सीर"],
    9: ["पुष", "पौष", "पुस", "पूष"],
    10: ["माघ"],
    11: ["फागुन", "फाल्गुन", "फाल्गुण", "फागुण"],
    12: ["चैत्र", "चैत"],
}


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text or "").replace("‌", "").replace("‍", "")


_LOOKUP = {_norm(s): n for n, names in _SPELLINGS.items() for s in names}
_MONTH_RE = "|".join(re.escape(s) for s in sorted(_LOOKUP, key=len, reverse=True))
_RANGE = re.compile(rf"({_MONTH_RE})\s*[-–—]\s*({_MONTH_RE})")
_SINGLE = re.compile(rf"({_MONTH_RE})")


def month_span(start: int, end: int) -> list[int]:
    """Months from start to end inclusive, going round the year (Falgun–Baisakh = 11, 12, 1)."""
    out, m = [], start
    while True:
        out.append(m)
        if m == end:
            return out
        m = m % 12 + 1


def parse_months(text: str | None) -> list[int]:
    """'फागुन-चैत' -> [11, 12]; 'फागुन/भदौ' -> [5, 11]; 'माघ-फागुन/साउन-भदौ' -> [4, 5, 10, 11];
    'असार/श्रावण फागुन/चैत्र' -> [3, 4, 11, 12]; '---' or '' -> []. A month joined to another by a dash is a range,
    any other month on its own is a single month. Words in brackets and 'मध्य' are ignored."""
    t = _norm(text)
    t = re.sub(r"\([^)]*\)", " ", t)  # notes such as (बर्खे), (प्लास्टिक घरभित्र)
    found: set[int] = set()
    for m in _RANGE.finditer(t):
        found.update(month_span(_LOOKUP[m.group(1)], _LOOKUP[m.group(2)]))
    rest = _RANGE.sub(" ", t)
    for m in _SINGLE.finditer(rest):
        found.add(_LOOKUP[m.group(1)])
    return sorted(found)


# Approximate first day (AD) of each Nepali month, used only when no Kalimati date is at hand.
_BS_MONTH_STARTS = ((4, 14), (5, 15), (6, 15), (7, 17), (8, 17), (9, 17), (10, 18), (11, 17), (12, 16), (1, 15), (2, 13), (3, 15))


def approx_bs_month(day: date) -> int:
    """The Nepali month a date falls in, give or take a day or two at the month edges."""
    best = None
    for i, (mo, d) in enumerate(_BS_MONTH_STARTS):
        start = date(day.year if (mo, d) <= (day.month, day.day) else day.year - 1, mo, d)
        if start <= day and (best is None or start > best[0]):
            best = (start, i + 1)
    return best[1]
