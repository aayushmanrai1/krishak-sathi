"""Saving prices to MongoDB. Used by the collector and by the admin endpoint."""
from datetime import datetime, timezone

from app.kalimati.parsing import crop_group_for, make_item_key


def save_price(
    db,
    *,
    name_ne: str,
    unit: str,
    price_min: float,
    price_max: float,
    price_avg: float | None,
    price_date_bs: str,
    source: str,
    source_url: str | None = None,
    name_en: str | None = None,
) -> dict:
    """Insert or update one price (one per item per day). Returns the saved document."""
    key = make_item_key(name_ne)
    doc = {
        "item_key": key,
        "item_name_ne": name_ne.strip(),
        "item_name_en": name_en,
        "crop_group": crop_group_for(name_ne),
        "unit": unit,
        "price_min": price_min,
        "price_max": price_max,
        "price_avg": price_avg,
        "price_date_bs": price_date_bs,
        "source": source,
        "source_url": source_url,
        "fetched_at": datetime.now(timezone.utc),
    }
    db.market_prices.update_one(
        {"item_key": key, "price_date_bs": price_date_bs}, {"$set": doc}, upsert=True
    )
    return doc


def regroup_crops(db) -> int:
    """Re-link every saved price to a crop with the current rules (after crop_group_for changes).
    Demo rows keep their own crop. Returns how many rows changed."""
    changed = 0
    for doc in db.market_prices.find({"source": {"$ne": "demo_seed"}}, {"item_name_ne": 1, "crop_group": 1}):
        group = crop_group_for(doc["item_name_ne"])
        if group != doc.get("crop_group"):
            db.market_prices.update_one({"_id": doc["_id"]}, {"$set": {"crop_group": group}})
            changed += 1
    return changed
