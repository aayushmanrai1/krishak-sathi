"""MongoDB connection (PyMongo, as in the approved synopsis)."""
from functools import lru_cache

import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from app.config import get_settings


@lru_cache
def get_client() -> MongoClient:
    uri = get_settings().mongodb_uri
    options = {}
    if "mongodb.net" in uri:
        # Atlas uses TLS. Some Python installs (e.g. Anaconda on Mac) lack trusted certificates,
        # so we give PyMongo the certifi bundle. Certificate checking stays ON.
        options["tlsCAFile"] = certifi.where()
    # tz_aware=True makes stored times come back with a time zone (UTC).
    return MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True, **options)


def get_db() -> Database:
    return get_client()[get_settings().mongodb_db]


def ensure_indexes(db: Database) -> None:
    """One price per item per day: saving the same item/day again updates it, never duplicates."""
    db.market_prices.create_index(
        [("item_key", ASCENDING), ("price_date_bs", ASCENDING)], unique=True
    )
    db.market_prices.create_index([("price_date_bs", DESCENDING)])
    db.market_prices.create_index([("crop_group", ASCENDING)])
    # Kalimati price agent: its visit log (kept 120 days) and one record per Nepal day
    db.price_agent_runs.create_index([("started_at", DESCENDING)])
    db.price_agent_runs.create_index([("finished_at", ASCENDING)], expireAfterSeconds=120 * 24 * 3600)
    db.price_agent_days.create_index([("day", ASCENDING)], unique=True)
    # Listings: browsing filters and "my listings"
    db.listings.create_index([("status", ASCENDING), ("crop", ASCENDING), ("district", ASCENDING)])
    db.listings.create_index([("farmer_id", ASCENDING), ("created_at", DESCENDING)])
    db.listings.create_index([("created_at", DESCENDING)])
    db.listing_photos.create_index([("listing_id", ASCENDING)])
    # Users: one account per phone number and per email (email is optional).
    db.users.create_index([("phone", ASCENDING)], unique=True)
    db.users.create_index(
        [("email", ASCENDING)], unique=True, partialFilterExpression={"email": {"$type": "string"}}
    )

    # One-time codes and tokens (expire automatically)
    db.otps.create_index([("delete_at", ASCENDING)], expireAfterSeconds=0)
    db.otps.create_index([("purpose", ASCENDING), ("target", ASCENDING), ("created_at", DESCENDING)])
    db.used_proofs.create_index([("created_at", ASCENDING)], expireAfterSeconds=3600)
    db.remember_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    db.remember_tokens.create_index([("token_hash", ASCENDING)], unique=True)
    db.remember_tokens.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
