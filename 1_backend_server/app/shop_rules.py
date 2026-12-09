"""Several shops per buyer: which one is the main shop (PROPOSED, added 4 Dec 2026 at the student's request).

A buyer may keep up to MAX_SHOPS shops (for example a shop in Ilam bazaar and a stall in Birtamod). One of them is the
main shop: Near me, Road distance and the map start from it, and the older one-shop endpoints (GET/PUT /api/me/shop)
read and change it. Shops saved before 4 Dec 2026 have no is_main mark; then the oldest one counts as the main shop.
Plain Python (no FastAPI) so it is easy to test; the shops router does the saving.
"""
from pymongo.database import Database

MAX_SHOPS = 10


def _age(shop: dict):
    created = shop.get("created_at")
    return (created is None, created or 0)  # shops without a date sort last


def pick_main(shops: list[dict]) -> dict | None:
    """The shop marked main; if none is marked (older data), the oldest shop; None when there are no shops."""
    if not shops:
        return None
    for shop in shops:
        if shop.get("is_main"):
            return shop
    return min(shops, key=_age)


def in_order(shops: list[dict]) -> list[dict]:
    """The list as the app shows it: the main shop first, then the others from oldest to newest."""
    main = pick_main(shops)
    return sorted(shops, key=lambda s: (s is not main, _age(s)))


def shops_of(db: Database, buyer_id) -> list[dict]:
    return list(db.shops.find({"buyer_id": buyer_id}))


def main_shop(db: Database, buyer_id) -> dict | None:
    """The buyer's main shop (where Near me and the map start), or None."""
    return pick_main(shops_of(db, buyer_id))
