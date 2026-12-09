"""Photos come WITH the harvest (Proposed, 4 Dec 2026, the student's request): the farmer adds them on the new
harvest form, and buyers never see a harvest without a photo. A draft may have none."""
import base64

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from app.listing_schemas import ListingCreate  # noqa: E402
from app.photo_rules import MAX_PHOTOS, publish_photo_problem, remove_photo_problem  # noqa: E402
from app.routers import listings  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0" + b"x" * 2000
FARMER = {"_id": ObjectId(), "role": "farmer", "full_name": "Test Farmer"}


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def harvest(**extra) -> ListingCreate:
    from datetime import date, timedelta
    return ListingCreate(crop="tomato", quantity=10, unit="kg", price_per_unit=50,
                         ready_date=(date.today() + timedelta(days=3)).isoformat(), district="Ilam", **extra)


# ---------------------------------------------------------------- rules

def test_publishing_needs_a_photo():
    assert publish_photo_problem(0) is not None
    assert publish_photo_problem(1) is None
    assert publish_photo_problem(MAX_PHOTOS) is None


def test_last_photo_of_a_published_harvest_stays():
    assert remove_photo_problem("active", 1) is not None
    assert remove_photo_problem("active", 2) is None
    assert remove_photo_problem("draft", 1) is None   # a draft is not shown to buyers
    assert remove_photo_problem("paused", 1) is None  # a paused harvest neither; resuming needs a photo again


def test_at_most_5_photos_with_the_harvest():
    harvest(photos=[b64(JPEG)] * MAX_PHOTOS)
    with pytest.raises(ValidationError):
        harvest(photos=[b64(JPEG)] * (MAX_PHOTOS + 1))


# ---------------------------------------------------------------- creating a harvest

def test_publish_with_photos_saves_the_harvest_and_its_photos_together():
    db = FakeDb()
    out = listings.create_listing(harvest(publish=True, photos=[b64(JPEG), b64(JPEG)]), FARMER, db)
    assert out.status == "active"
    assert len(out.photo_ids) == 2
    saved = db.listing_photos.docs
    assert [str(p["_id"]) for p in saved] == out.photo_ids
    assert all(p["listing_id"] == ObjectId(out.id) and p["farmer_id"] == FARMER["_id"] for p in saved)
    assert bytes(saved[0]["data"]) == JPEG


def test_publish_without_a_photo_is_refused_and_nothing_is_saved():
    db = FakeDb()
    with pytest.raises(HTTPException) as e:
        listings.create_listing(harvest(publish=True), FARMER, db)
    assert e.value.status_code == 422 and "photo" in e.value.detail
    assert db.listings.docs == [] and db.listing_photos.docs == []


def test_a_draft_may_have_no_photo():
    out = listings.create_listing(harvest(publish=False), FARMER, FakeDb())
    assert out.status == "draft" and out.photo_ids == []


def test_a_bad_photo_refuses_the_whole_harvest():
    db = FakeDb()
    with pytest.raises(HTTPException) as e:
        listings.create_listing(harvest(publish=True, photos=[b64(JPEG), b64(b"\x89PNG" + b"x" * 2000)]), FARMER, db)
    assert e.value.status_code == 422
    assert db.listings.docs == [] and db.listing_photos.docs == []  # not half saved


def test_a_draft_without_photos_cannot_be_published_later_either():
    from app.listing_schemas import StatusChange
    db = FakeDb()
    out = listings.create_listing(harvest(publish=False), FARMER, db)
    with pytest.raises(HTTPException) as e:
        listings.change_status(out.id, StatusChange(status="active"), FARMER, db)
    assert e.value.status_code == 409 and "photo" in e.value.detail
    assert db.listings.docs[0]["status"] == "draft"
