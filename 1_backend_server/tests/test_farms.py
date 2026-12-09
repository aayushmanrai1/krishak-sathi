"""Several farms per farmer: add, edit, remove the place, delete, choose the main farm (26 Nov 2026)."""
import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.farm_rules import MAX_FARMS, default_name, farms_of  # noqa: E402
from app.guidance_schemas import FarmIn  # noqa: E402
from app.routers import guidance  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402


@pytest.fixture
def world(monkeypatch):
    monkeypatch.setattr(guidance, "lookup_elevation", lambda lat, lng, url: 1232.0)
    db = FakeDb()
    db.users.insert_one({"_id": ObjectId(), "role": "farmer", "full_name": "Hari", "phone": "+9779800000001"})
    return db


def me(db):
    return db.users.docs[0]


def test_old_single_farm_becomes_the_first_farm():
    user = {"farm": {"district": "Ilam", "zone": "mid_hills"}}
    farms = farms_of(user)
    assert len(farms) == 1 and farms[0]["name"] == "My farm" and farms[0]["district"] == "Ilam" and farms[0]["id"]


def test_names_given_when_left_empty():
    assert default_name([]) == "My farm"
    assert default_name([{"name": "My farm"}]) == "Farm 2"


def test_add_edit_main_and_delete(world):
    db = world
    first = guidance.add_farm(FarmIn(name="Upper field", district="Ilam", latitude=26.91, longitude=87.93), user=me(db), db=db)
    assert first.is_main and first.zone == "mid_hills" and first.altitude_m == 1232
    second = guidance.add_farm(FarmIn(district="Jhapa"), user=me(db), db=db)
    assert second.name == "Farm 2" and not second.is_main and second.zone == "terai"  # no place: zone from the district
    assert me(db)["farm"]["name"] == "Upper field"  # the copy used by the Guide is the main farm

    # remove the place of the first farm (no latitude/longitude): zone then comes from the district
    edited = guidance.edit_farm(first.id, FarmIn(name="Upper field", district="Ilam"), user=me(db), db=db)
    assert edited.latitude is None and edited.altitude_m is None

    # the Guide's advice follows the main farm
    listed = guidance.set_main_farm(second.id, user=me(db), db=db)
    assert listed.main_id == second.id and me(db)["farm"]["district"] == "Jhapa"
    assert guidance.my_farm(user=me(db), db=db).name == "Farm 2"

    # deleting the main farm makes the other one main
    left = guidance.delete_farm(second.id, user=me(db), db=db)
    assert [f.name for f in left.items] == ["Upper field"] and left.main_id == first.id
    assert me(db)["farm"]["name"] == "Upper field"

    # deleting the last farm leaves none
    empty = guidance.delete_farm(first.id, user=me(db), db=db)
    assert empty.items == [] and me(db)["farm"] is None
    assert guidance.my_farm(user=me(db), db=db).saved is False


def test_unknown_farm_and_too_many(world):
    db = world
    with pytest.raises(HTTPException) as e:
        guidance.delete_farm("nope", user=me(db), db=db)
    assert e.value.status_code == 404
    for _ in range(MAX_FARMS):
        guidance.add_farm(FarmIn(district="Ilam"), user=me(db), db=db)
    with pytest.raises(HTTPException) as e:
        guidance.add_farm(FarmIn(district="Ilam"), user=me(db), db=db)
    assert e.value.status_code == 409


def test_put_me_farm_still_works_for_the_main_farm(world):
    db = world
    out = guidance.save_farm(FarmIn(district="Ilam", latitude=26.91, longitude=87.93), user=me(db), db=db)
    assert out.is_main and out.name == "My farm"
    out = guidance.save_farm(FarmIn(district="Jhapa"), user=me(db), db=db)
    assert len(me(db)["farms"]) == 1 and out.district == "Jhapa" and out.name == "My farm"
