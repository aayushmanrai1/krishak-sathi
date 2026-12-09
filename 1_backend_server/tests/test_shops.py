"""Several shops per buyer: add, change, remove, choose the main shop (Proposed, 4 Dec 2026)."""
from datetime import datetime, timezone

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from app.routers import map_view, nearby, shops  # noqa: E402
from app.shop_rules import MAX_SHOPS, in_order, main_shop, pick_main  # noqa: E402
from app.shop_schemas import ShopIn  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

ILAM = (26.9089, 87.9278)
BIRTAMOD = (26.6440, 87.9890)


def _world():
    db = FakeDb()
    buyer = {"_id": ObjectId(), "role": "buyer", "full_name": "Sita"}
    other = {"_id": ObjectId(), "role": "buyer", "full_name": "Ram"}
    return db, buyer, other


def _shop(name, place=ILAM, district="Ilam"):
    return ShopIn(shop_name=name, district=district, latitude=place[0], longitude=place[1])


def test_main_shop_rule_for_old_data_without_a_mark():
    old = {"_id": 1, "created_at": datetime(2026, 11, 1, tzinfo=timezone.utc)}
    new = {"_id": 2, "created_at": datetime(2026, 12, 1, tzinfo=timezone.utc)}
    assert pick_main([]) is None
    assert pick_main([new, old]) is old  # nothing marked: the oldest
    assert pick_main([old, {**new, "is_main": True}])["_id"] == 2
    assert [s["_id"] for s in in_order([old, {**new, "is_main": True}])] == [2, 1]  # main first


def test_add_several_change_one_choose_main_remove():
    db, buyer, other = _world()
    first = shops.add_shop(_shop("Sita Fresh, Ilam bazaar"), user=buyer, db=db)
    assert first.is_main  # the first shop is the main one
    second = shops.add_shop(_shop("Sita stall, Birtamod", BIRTAMOD, "Jhapa"), user=buyer, db=db)
    assert not second.is_main
    shops.add_shop(_shop("Ram Store"), user=other, db=db)  # someone else's shop

    mine = shops.list_shops(user=buyer, db=db)
    assert [s.shop_name for s in mine.items] == ["Sita Fresh, Ilam bazaar", "Sita stall, Birtamod"]
    assert mine.main_id == first.id and mine.max_shops == MAX_SHOPS

    changed = shops.change_shop(second.id, _shop("Sita stall (bus park)", BIRTAMOD, "Jhapa"), user=buyer, db=db)
    assert changed.shop_name == "Sita stall (bus park)" and not changed.is_main

    after = shops.set_main_shop(second.id, user=buyer, db=db)
    assert after.main_id == second.id and after.items[0].id == second.id  # main first
    assert sum(s.is_main for s in after.items) == 1
    assert shops.my_shop(user=buyer, db=db).id == second.id  # the old endpoint gives the main shop

    left = shops.remove_shop(second.id, user=buyer, db=db)  # removing the main one: the other becomes main
    assert [s.id for s in left.items] == [first.id] and left.main_id == first.id and left.items[0].is_main
    empty = shops.remove_shop(first.id, user=buyer, db=db)
    assert empty.items == [] and empty.main_id is None
    with pytest.raises(HTTPException) as no_shop:
        shops.my_shop(user=buyer, db=db)
    assert no_shop.value.status_code == 404
    assert len(shops.list_shops(user=other, db=db).items) == 1  # Ram's shop untouched


def test_cannot_change_or_remove_someone_elses_shop_or_a_bad_id():
    db, buyer, other = _world()
    rams = shops.add_shop(_shop("Ram Store"), user=other, db=db)
    for call in (
        lambda: shops.change_shop(rams.id, _shop("Mine now"), user=buyer, db=db),
        lambda: shops.remove_shop(rams.id, user=buyer, db=db),
        lambda: shops.set_main_shop(rams.id, user=buyer, db=db),
        lambda: shops.remove_shop("not-an-id", user=buyer, db=db),
    ):
        with pytest.raises(HTTPException) as err:
            call()
        assert err.value.status_code == 404
    assert shops.list_shops(user=other, db=db).items[0].shop_name == "Ram Store"


def test_at_most_max_shops():
    db, buyer, _ = _world()
    for n in range(MAX_SHOPS):
        shops.add_shop(_shop(f"Shop {n + 1}"), user=buyer, db=db)
    with pytest.raises(HTTPException) as err:
        shops.add_shop(_shop("One too many"), user=buyer, db=db)
    assert err.value.status_code == 409 and str(MAX_SHOPS) in err.value.detail


def test_only_ilam_and_jhapa():
    with pytest.raises(ValidationError):
        ShopIn(shop_name="Kathmandu shop", district="Kathmandu")
    with pytest.raises(ValidationError):  # Kathmandu's position, though the district says Ilam
        ShopIn(shop_name="Wrong place", district="Ilam", latitude=27.7172, longitude=85.3240)


def test_old_one_shop_endpoint_saves_the_first_shop_then_changes_the_main_one():
    db, buyer, _ = _world()
    saved = shops.save_shop(_shop("Sita Fresh"), user=buyer, db=db)
    assert saved.is_main
    shops.add_shop(_shop("Second", BIRTAMOD, "Jhapa"), user=buyer, db=db)
    shops.save_shop(_shop("Sita Fresh (renamed)"), user=buyer, db=db)
    names = [s.shop_name for s in shops.list_shops(user=buyer, db=db).items]
    assert names == ["Sita Fresh (renamed)", "Second"]


def test_a_shop_saved_before_several_shops_keeps_being_main():
    db, buyer, _ = _world()
    db.shops.insert_one({"_id": ObjectId(), "buyer_id": buyer["_id"], "shop_name": "Old shop", "district": "Ilam",
                         "latitude": ILAM[0], "longitude": ILAM[1], "updated_at": datetime(2026, 11, 20, tzinfo=timezone.utc),
                         "created_at": datetime(2026, 11, 20, tzinfo=timezone.utc)})  # no is_main mark
    new = shops.add_shop(_shop("New stall", BIRTAMOD, "Jhapa"), user=buyer, db=db)
    assert not new.is_main
    mine = shops.list_shops(user=buyer, db=db)
    assert mine.items[0].shop_name == "Old shop" and mine.items[0].is_main
    assert main_shop(db, buyer["_id"])["shop_name"] == "Old shop"


def test_near_me_and_the_map_start_from_the_main_shop_and_show_the_others():
    db, buyer, _ = _world()
    ilam = shops.add_shop(_shop("Ilam shop"), user=buyer, db=db)
    jhapa = shops.add_shop(_shop("Birtamod stall", BIRTAMOD, "Jhapa"), user=buyer, db=db)
    page = nearby.nearby_listings(latitude=None, longitude=None, radius_km=25, crop=None, limit=20, user=buyer, db=db)
    assert (page.origin_latitude, page.origin_longitude) == ILAM
    out = map_view.my_map(user=buyer, db=db, latitude=None, longitude=None, radius_km=30)
    assert out["me"]["label"] == "Ilam shop"
    assert [s["shop_name"] for s in out["my_shops"]] == ["Birtamod stall"]

    shops.set_main_shop(jhapa.id, user=buyer, db=db)
    page = nearby.nearby_listings(latitude=None, longitude=None, radius_km=25, crop=None, limit=20, user=buyer, db=db)
    assert (page.origin_latitude, page.origin_longitude) == BIRTAMOD
    out = map_view.my_map(user=buyer, db=db, latitude=None, longitude=None, radius_km=30)
    assert out["me"]["label"] == "Birtamod stall" and out["my_shops"][0]["id"] == ilam.id
