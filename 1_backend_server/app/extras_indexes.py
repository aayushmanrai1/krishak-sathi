"""Indexes for crop reports, guides, input shops and input requests (safe to run on every start-up)."""
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database


def ensure_extras_indexes(db: Database) -> None:
    db.crop_reports.create_index([("farmer_id", ASCENDING), ("created_at", DESCENDING)])
    db.crop_reports.create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    db.guides.create_index([("crop", ASCENDING)], unique=True)
    db.input_shops.create_index([("active", ASCENDING), ("district", ASCENDING)])
    db.shops.create_index([("latitude", ASCENDING), ("longitude", ASCENDING)])
    db.input_orders.create_index([("farmer_id", ASCENDING), ("created_at", DESCENDING)])
    db.input_orders.create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    db.crop_practices.create_index([("crop", ASCENDING), ("varieties", ASCENDING)], unique=True)
    db.crop_practices.create_index([("published", ASCENDING), ("crop", ASCENDING)])
    db.crop_problems.create_index([("key", ASCENDING)], unique=True)  # diseases and pests from the book (2 Dec 2026)
    db.crop_problems.create_index([("published", ASCENDING), ("crop", ASCENDING)])
