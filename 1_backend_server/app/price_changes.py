"""Kalimati prices of one day, each with its OWN change since its own previous market day. No FastAPI here.

Added 3 Dec 2026 (Proposed, Implemented) so the price screen can show the change of all ~112 Kalimati items, not only
the 15 varieties of the 5 crops. Asking the database once per item would take many seconds from Nepal to Atlas, so:
  1. one request for the newest earlier market day of the whole list (most items were sold that day too);
  2. one request for the items that were missing that day, looking further back;
  3. one request per item that is still missing (rare: a new item, or one not sold for weeks).
The answer is the same as asking each item separately (see tests/test_price_dashboard.py).
"""
from pymongo.database import Database

from app.kalimati.english_names import with_english_name
from app.price_summary import variety_change

LOOK_BACK_ROWS_PER_ITEM = 30  # step 2 reads at most this many older rows per missing item


def newest_date(db: Database, query: dict | None = None) -> str | None:
    doc = db.market_prices.find_one(query or {}, {"price_date_bs": 1}, sort=[("price_date_bs", -1)])
    return doc["price_date_bs"] if doc else None


def prices_with_changes(db: Database, date_bs: str, query: dict | None = None) -> list[dict]:
    """Every price saved for [date_bs] (and [query]), sorted by Nepali name, each with previous_date_bs,
    previous_avg and change_vs_previous_pct of the SAME item on its own previous market day."""
    items = [
        with_english_name(d)
        for d in db.market_prices.find({**(query or {}), "price_date_bs": date_bs}, {"_id": 0}).sort("item_name_ne", 1)
    ]
    keys = [i["item_key"] for i in items]
    before: dict[str, dict] = {}
    previous_day = newest_date(db, {"price_date_bs": {"$lt": date_bs}})
    if previous_day and keys:
        for d in db.market_prices.find({"item_key": {"$in": keys}, "price_date_bs": previous_day}, {"_id": 0}):
            before[d["item_key"]] = d
        missing = [k for k in keys if k not in before]
        if missing:
            older = db.market_prices.find(
                {"item_key": {"$in": missing}, "price_date_bs": {"$lt": previous_day}}, {"_id": 0}
            ).sort("price_date_bs", -1).limit(LOOK_BACK_ROWS_PER_ITEM * len(missing))
            for d in older:
                before.setdefault(d["item_key"], d)  # newest first, so the first one seen is the item's previous day
        for k in keys:
            if k not in before:
                d = db.market_prices.find_one(
                    {"item_key": k, "price_date_bs": {"$lt": date_bs}}, {"_id": 0}, sort=[("price_date_bs", -1)]
                )
                if d:
                    before[k] = d
    for item in items:
        b = before.get(item["item_key"])
        item["previous_date_bs"] = b["price_date_bs"] if b else None
        item["previous_avg"] = b.get("price_avg") if b else None
        item["change_vs_previous_pct"] = variety_change(item, b)
    return items
