"""Turn Kalimati rows into simple, honest summaries. Standard library only.

Changed 3 Dec 2026 (student found the app's crop price did not match Kalimati): there is NO combined "typical" price
any more. Kalimati lists several varieties of a crop (e.g. five tomatoes) with different prices, and an average of them
is a number Kalimati never shows. Now every variety keeps its own Kalimati price, and its change is measured against the
SAME variety on an earlier market day. A crop only gets its lowest and highest price, both exact Kalimati numbers.
"""
from collections import Counter
from datetime import datetime, timedelta

CROPS_ORDER = ("tomato", "potato", "cauliflower", "cabbage", "green_beans")


def summarize(items: list[dict]) -> dict | None:
    """Unit, lowest and highest price (exact Kalimati numbers) and the number of varieties, for items in ONE unit.

    If items mix units (kg, dozen, ...), only the most common unit is used, so numbers are never mixed.
    """
    if not items:
        return None
    unit = Counter(i["unit"] for i in items).most_common(1)[0][0]
    same = [i for i in items if i["unit"] == unit]
    return {
        "unit": unit,
        "low": min(i["price_min"] for i in same),
        "high": max(i["price_max"] for i in same),
        "varieties": len(same),
    }


def change_pct(today: float | None, before: float | None) -> float | None:
    if today is None or before in (None, 0):
        return None
    return round((today - before) / before * 100, 1)


def variety_change(today: dict, before: dict | None) -> float | None:
    """Change of ONE variety's Kalimati average since its own previous market day. None when there is no earlier
    price, no average on either day (a hand-entered price may have none), or the unit changed."""
    if before is None or before.get("unit") != today.get("unit"):
        return None
    return change_pct(today.get("price_avg"), before.get("price_avg"))


def is_stale(last_updated: datetime | None, now: datetime, stale_after_hours: int) -> bool:
    return last_updated is None or now - last_updated > timedelta(hours=stale_after_hours)
