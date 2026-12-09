"""Database indexes for orders, payments, ratings, price offers and complaints (safe to run every start-up)."""
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from app.call_rules import KEEP_DAYS as CALL_KEEP_DAYS
from app.message_rules import KEEP_DAYS


def ensure_order_indexes(db: Database) -> None:
    db.orders.create_index([("buyer_id", ASCENDING), ("created_at", DESCENDING)])
    db.orders.create_index([("farmer_id", ASCENDING), ("created_at", DESCENDING)])
    db.orders.create_index([("code", ASCENDING)], unique=True)
    # One OPEN order per buyer per listing, enforced by the database itself.
    db.orders.create_index(
        [("listing_id", ASCENDING), ("buyer_id", ASCENDING)],
        unique=True,
        partialFilterExpression={"is_open": True},
        name="one_open_order_per_buyer_listing",
    )
    db.payments.create_index([("order_id", ASCENDING), ("created_at", ASCENDING)])
    db.ratings.create_index([("order_id", ASCENDING), ("rater_id", ASCENDING)], unique=True)
    db.ratings.create_index([("ratee_id", ASCENDING), ("hidden", ASCENDING), ("created_at", DESCENDING)])
    db.admin_activity.create_index([("created_at", DESCENDING)])
    # Price offers (bargaining, Proposed 3 Dec 2026): one OPEN offer per buyer per listing, enforced by the database.
    db.offers.create_index([("buyer_id", ASCENDING), ("updated_at", DESCENDING)])
    db.offers.create_index([("farmer_id", ASCENDING), ("updated_at", DESCENDING)])
    db.offers.create_index([("code", ASCENDING)], unique=True)
    db.offers.create_index(
        [("listing_id", ASCENDING), ("buyer_id", ASCENDING)],
        unique=True,
        partialFilterExpression={"is_open": True},
        name="one_open_offer_per_buyer_listing",
    )
    # Complaints (Proposed 3 Dec 2026): one OPEN complaint per reporter per person or listing.
    db.complaints.create_index([("status", ASCENDING), ("created_at", ASCENDING)])
    db.complaints.create_index([("target_user_id", ASCENDING), ("status", ASCENDING)])
    db.complaints.create_index([("reporter_id", ASCENDING), ("created_at", DESCENDING)])
    db.complaints.create_index([("code", ASCENDING)], unique=True)
    db.complaints.create_index(
        [("reporter_id", ASCENDING), ("target_type", ASCENDING), ("target_id", ASCENDING)],
        unique=True,
        partialFilterExpression={"is_open": True},
        name="one_open_complaint_per_reporter_target",
    )
    # Messages on an order (Proposed 3 Dec 2026): read in order; the database deletes each one KEEP_DAYS after it was sent.
    db.order_messages.create_index([("order_id", ASCENDING), ("created_at", ASCENDING)])
    db.order_messages.create_index([("created_at", ASCENDING)], expireAfterSeconds=KEEP_DAYS * 24 * 3600)
    # Calls inside the app (Proposed, 3-4 Dec 2026): find my ringing or active call fast; call records deleted after
    # CALL_KEEP_DAYS. No voice is stored, only who called whom, when and how it ended.
    db.calls.create_index([("callee_id", ASCENDING), ("status", ASCENDING), ("created_at", DESCENDING)])
    db.calls.create_index([("caller_id", ASCENDING), ("status", ASCENDING)])
    db.calls.create_index([("created_at", ASCENDING)], expireAfterSeconds=CALL_KEEP_DAYS * 24 * 3600)
    # Shops and the nearby-listings search. Several shops per buyer since 4 Dec 2026 (Proposed): the old rule "one shop
    # per buyer" was a unique index on buyer_id, so it is removed first (once; afterwards there is nothing to remove).
    _drop_one_shop_rule(db)
    db.shops.create_index([("buyer_id", ASCENDING), ("created_at", ASCENDING)])
    db.listings.create_index([("status", ASCENDING), ("latitude", ASCENDING), ("longitude", ASCENDING)])


def _drop_one_shop_rule(db: Database) -> None:
    old = db.shops.index_information().get("buyer_id_1")
    if old and old.get("unique"):
        db.shops.drop_index("buyer_id_1")
