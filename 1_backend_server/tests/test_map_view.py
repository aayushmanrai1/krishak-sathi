"""The map call shows each role only what it may see, and the admin's "publish all" needs a confirmation (25 Nov 2026)."""
from datetime import datetime, timezone

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.guidance_schemas import PublishAllIn  # noqa: E402
from app.routers import guidance, map_view  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)


def _listing(farmer_id, lat, lng, exact=False, status="active"):
    return {"_id": ObjectId(), "farmer_id": farmer_id, "farmer_name": "Hari", "crop": "tomato", "variety": None,
            "quantity_c": 10000, "reserved_c": 0, "sold_c": 0, "remaining_c": 10000, "unit": "kg", "price_per_unit": 6000,
            "ready_date": "2026-11-30", "district": "Ilam", "municipality": "Suryodaya", "ward": 4,
            "latitude": lat, "longitude": lng, "share_exact_location": exact, "notes": None, "photo_ids": [],
            "status": status, "created_at": NOW, "updated_at": NOW}


def _world():
    db = FakeDb()
    farmer = {"_id": ObjectId(), "role": "farmer", "full_name": "Hari", "farm": {"latitude": 26.9123, "longitude": 87.9234,
              "district": "Ilam", "zone": "mid_hill", "altitude_m": 1200}}
    buyer = {"_id": ObjectId(), "role": "buyer", "full_name": "Sita"}
    db.listings.insert_one(_listing(farmer["_id"], 26.9187, 87.9311))
    db.listings.insert_one(_listing(ObjectId(), 26.9456, 87.9512, exact=True))
    db.listings.insert_one(_listing(ObjectId(), 26.40, 87.70))  # south-west Jhapa: outside 30 km
    db.shops.insert_one({"buyer_id": buyer["_id"], "shop_name": "Sita Fresh", "district": "Ilam", "municipality": "Ilam",
                         "phone": "+9779800000002", "latitude": 26.9089, "longitude": 87.9278})
    db.input_shops.insert_one({"name": "Ilam Agrovet", "district": "Ilam", "municipality": "Ilam", "products": "seeds",
                               "phone": "027-520000", "latitude": 26.91, "longitude": 87.93, "active": True})
    return db, farmer, buyer


def test_farmer_sees_own_farm_own_listing_buyer_shops_without_phone_and_agrovets():
    db, farmer, _ = _world()
    out = map_view.my_map(user=farmer, db=db, latitude=None, longitude=None, radius_km=30)
    assert out["me"]["kind"] == "farm" and out["center"]["latitude"] == 26.9123
    assert len(out["listings"]) == 1 and out["listings"][0]["mine"] is True
    assert out["listings"][0]["latitude"] == 26.9187  # own listing: exact
    shop = out["buyer_shops"][0]
    assert "phone" not in shop and shop["latitude"] == 26.91 and shop["longitude"] == 87.93  # rounded, about 1 km
    assert out["input_shops"][0]["phone"] == "027-520000"


def test_buyer_sees_own_shop_and_nearby_listings_rounded_unless_shared():
    db, _, buyer = _world()
    out = map_view.my_map(user=buyer, db=db, latitude=None, longitude=None, radius_km=30)
    assert out["me"]["kind"] == "shop" and out["me"]["label"] == "Sita Fresh"
    assert out["buyer_shops"] == [] and out["input_shops"] == []
    points = {(x["latitude"], x["longitude"]) for x in out["listings"]}
    assert (26.92, 87.93) in points  # the farmer did not share the exact place
    assert (26.9456, 87.9512) in points  # this farmer chose to share it
    assert len(out["listings"]) == 2  # the far one is left out
    assert out["listings"][0]["distance_km"] <= out["listings"][1]["distance_km"]


def test_no_saved_place_starts_at_ilam_and_outside_ilam_jhapa_is_refused():
    db, _, _ = _world()
    newcomer = {"_id": ObjectId(), "role": "buyer", "full_name": "New"}
    out = map_view.my_map(user=newcomer, db=db, latitude=None, longitude=None, radius_km=30)
    assert out["me"] is None and out["center"] == {"latitude": 26.91, "longitude": 87.93}
    with pytest.raises(HTTPException) as e:
        map_view.my_map(user=newcomer, db=db, latitude=27.7, longitude=85.3, radius_km=30)  # Kathmandu
    assert e.value.status_code == 422


def test_publish_all_needs_the_admins_confirmation_and_is_logged():
    db = FakeDb()
    admin = {"_id": ObjectId(), "role": "admin", "full_name": "Admin"}
    for crop in ("tomato", "tomato", "potato"):
        db.crop_practices.insert_one({"crop": crop, "varieties": crop, "published": False, "verified": False})
    with pytest.raises(HTTPException):
        guidance.publish_all_practices(PublishAllIn(i_checked_against_the_book=False), admin=admin, db=db)
    assert db.admin_activity.docs == []
    out = guidance.publish_all_practices(PublishAllIn(i_checked_against_the_book=True, crop="tomato"), admin=admin, db=db)
    assert out.published == 2
    assert [d["published"] for d in db.crop_practices.docs] == [True, True, False]
    assert db.admin_activity.docs[0]["action"] == "practices_published_all"


def test_place_search_keeps_only_ilam_and_jhapa():
    items = [
        {"name": "Fikkal, Suryodaya, Ilam District, Koshi Province, Nepal", "latitude": 26.895, "longitude": 88.066},
        {"name": "Birtamod, Jhapa District, Koshi Province, Nepal", "latitude": 26.64, "longitude": 87.99},
        {"name": "Birtamod, Jhapa District, Koshi Province, Nepal", "latitude": 26.641, "longitude": 87.99},
        {"name": "Phidim, Panchthar District, Koshi Province, Nepal", "latitude": 27.15, "longitude": 87.76},  # in the box edge
        {"name": "Pokhara, Kaski District, Gandaki Province, Nepal", "latitude": 28.21, "longitude": 83.99},
    ]
    assert [x["name"].split(",")[0] for x in map_view.pilot_places(items)] == ["Fikkal", "Birtamod"]
