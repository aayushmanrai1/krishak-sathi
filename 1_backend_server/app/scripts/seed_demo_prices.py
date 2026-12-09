"""Fill the database with DEMO prices (about a month), or remove them again.

  python -m app.scripts.seed_demo_prices            add demo prices (safe to repeat)
  python -m app.scripts.seed_demo_prices --remove   delete ALL demo prices (real Kalimati prices stay)

Demo prices are invented. They are tagged source='demo_seed', and the price API warns while any exist.
Real Kalimati rows are never overwritten: a day that already has a real price is skipped.
"""
import sys
from datetime import datetime, timezone

from app.database import ensure_indexes, get_db
from app.demo_prices import DEMO_SOURCE, build_demo_rows
from app.kalimati.parsing import make_item_key


def seed() -> None:
    db = get_db()
    ensure_indexes(db)
    added = skipped = 0
    for row in build_demo_rows():
        key = make_item_key(row["name_ne"])
        existing = db.market_prices.find_one({"item_key": key, "price_date_bs": row["price_date_bs"]}, {"source": 1})
        if existing and existing.get("source") != DEMO_SOURCE:
            skipped += 1  # a real or admin-entered price is there: leave it alone
            continue
        db.market_prices.update_one(
            {"item_key": key, "price_date_bs": row["price_date_bs"]},
            {"$set": {
                "item_key": key, "item_name_ne": row["name_ne"], "item_name_en": None, "crop_group": row["crop_group"],
                "unit": row["unit"], "price_min": row["price_min"], "price_max": row["price_max"],
                "price_avg": row["price_avg"], "price_date_bs": row["price_date_bs"], "source": DEMO_SOURCE,
                "source_url": "DEMO DATA - invented for demonstration", "fetched_at": datetime.now(timezone.utc),
            }},
            upsert=True,
        )
        added += 1
    print(f"Demo prices saved: {added}. Skipped (real prices already there): {skipped}.")
    print("The price API now says 'includes demo data'. Remove with: python -m app.scripts.seed_demo_prices --remove")


def remove() -> None:
    result = get_db().market_prices.delete_many({"source": DEMO_SOURCE})
    print(f"Demo prices removed: {result.deleted_count}. Real prices were not touched.")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv[1:] else seed()
