"""A user's own main crops on the price dashboard (Proposed, 3 Dec 2026): rules and saving on the account."""
import pytest
from fastapi import HTTPException

from app.prices_store import save_price
from app.price_pick_rules import DEFAULT_PICKS, MAX_PICKS, PickError, clean_picks, parse_pick, picks_for_user
from app.routers.price_picks import PricePicksIn, get_picks, save_picks
from tests.fake_mongo import FakeDb


def test_parse_pick():
    assert parse_pick("crop:tomato") == ("crop", "tomato")
    assert parse_pick(" item:प्याजसुकेको(भारतीय) ") == ("item", "प्याजसुकेको(भारतीय)")
    for bad in ("tomato", "crop:onion", "item:", "item:two words", "fruit:apple", "item:" + "x" * 121):
        assert parse_pick(bad) is None, bad


def test_clean_picks_keeps_order_drops_repeats_and_refuses_bad_or_too_many():
    assert clean_picks(["item:अदुवा", "crop:potato", "item:अदुवा"]) == ["item:अदुवा", "crop:potato"]
    assert clean_picks([]) == []
    with pytest.raises(PickError):
        clean_picks(["crop:apple"])
    with pytest.raises(PickError):
        clean_picks([f"item:x{i}" for i in range(MAX_PICKS + 1)])


def test_default_is_the_five_crops_but_an_emptied_list_stays_empty():
    assert picks_for_user({}) == list(DEFAULT_PICKS) and len(DEFAULT_PICKS) == 5
    assert picks_for_user({"price_picks": []}) == []


def _user(db):
    db.users.insert_one({"_id": "u1", "phone": "9800000000", "role": "buyer", "status": "active"})
    return db.users.find_one({"_id": "u1"})


def test_saved_on_the_account():
    db = FakeDb()
    save_price(db, name_ne="अदुवा", unit="kg", price_min=100, price_max=120, price_avg=110, price_date_bs="2083-08-17",
               source="kalimati_auto")
    user = _user(db)
    assert get_picks(user).is_default is True
    out = save_picks(PricePicksIn(picks=["item:अदुवा", "crop:tomato"]), user, db)
    assert out.picks == ["item:अदुवा", "crop:tomato"]
    again = db.users.find_one({"_id": "u1"})
    assert again["price_picks"] == ["item:अदुवा", "crop:tomato"]
    assert get_picks(again).is_default is False


def test_at_most_five_main_crops_a_sixth_is_refused():
    db = FakeDb()
    save_price(db, name_ne="अदुवा", unit="kg", price_min=100, price_max=120, price_avg=110, price_date_bs="2083-08-17",
               source="kalimati_auto")
    user = _user(db)
    assert MAX_PICKS == 5
    with pytest.raises(HTTPException) as e:
        save_picks(PricePicksIn(picks=[*DEFAULT_PICKS, "item:अदुवा"]), user, db)  # the 5 crops are already full
    assert e.value.status_code == 422 and "Remove one" in e.value.detail
    swapped = [*DEFAULT_PICKS[:4], "item:अदुवा"]  # remove one crop first, then add ginger
    assert save_picks(PricePicksIn(picks=swapped), user, db).picks == swapped
    assert picks_for_user({"price_picks": [f"item:x{i}" for i in range(7)]}) == [f"item:x{i}" for i in range(5)]


def test_an_item_kalimati_never_listed_is_refused():
    db = FakeDb()
    user = _user(db)
    with pytest.raises(HTTPException) as e:
        save_picks(PricePicksIn(picks=["item:नभएको"]), user, db)
    assert e.value.status_code == 422
    assert "price_picks" not in db.users.find_one({"_id": "u1"})
