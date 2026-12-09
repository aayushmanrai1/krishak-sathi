"""The price dashboard shows every Kalimati variety with its own exact price (no made-up crop average).
Prices below are Kalimati's real list of 2083-08-17 for tomato, compared with an invented earlier day."""
from datetime import datetime, timezone

from app.prices_store import save_price
from app.routers.price_dashboard import dashboard, history
from tests.fake_mongo import FakeDb

TOMATO_0817 = [
    ("गोलभेडा ठूलो(नेपाली)", 60, 70, 65), ("गोलभेडा ठूलो(भारतीय)", 60, 70, 65), ("गोलभेडा सानो(लोकल)", 15, 25, 19.17),
    ("गोलभेडा सानो(टनेल)", 25, 45, 34.33), ("गोलभेडा सानो(तराई)", 30, 45, 36),
]


def saved(db, rows, date_bs, source="kalimati_auto"):
    for name, lo, hi, avg in rows:
        save_price(db, name_ne=name, unit="kg", price_min=lo, price_max=hi, price_avg=avg, price_date_bs=date_bs, source=source)


def tomato(out):
    return next(c for c in out.crops if c.crop == "tomato")


def test_every_variety_keeps_its_exact_kalimati_price():
    db = FakeDb()
    saved(db, TOMATO_0817, "2083-08-17")
    card = tomato(dashboard(db))
    assert card.status == "ok" and card.varieties == 5 and card.low == 15 and card.high == 70
    assert {(v.item_name_ne, v.price_min, v.price_max, v.price_avg) for v in card.items} == set(TOMATO_0817)
    assert not hasattr(card, "typical")


def test_change_is_against_the_same_variety_on_its_previous_day():
    db = FakeDb()
    saved(db, [("गोलभेडा ठूलो(नेपाली)", 50, 60, 55), ("गोलभेडा सानो(लोकल)", 15, 25, 20)], "2083-08-16")
    saved(db, [("गोलभेडा सानो(तराई)", 30, 40, 36)], "2083-08-10")  # missing on 08-16: compared with 08-10
    saved(db, TOMATO_0817, "2083-08-17")
    by_name = {v.item_name_ne: v for v in tomato(dashboard(db)).items}
    nepali = by_name["गोलभेडा ठूलो(नेपाली)"]
    assert nepali.previous_date_bs == "2083-08-16" and nepali.previous_avg == 55 and nepali.change_vs_previous_pct == 18.2
    assert by_name["गोलभेडा सानो(लोकल)"].change_vs_previous_pct == -4.1  # (19.17 - 20) / 20
    assert by_name["गोलभेडा सानो(तराई)"].previous_date_bs == "2083-08-10" and by_name["गोलभेडा सानो(तराई)"].change_vs_previous_pct == 0.0
    assert by_name["गोलभेडा ठूलो(भारतीय)"].change_vs_previous_pct is None  # no earlier price for this variety


def test_crops_without_prices_say_no_data():
    db = FakeDb()
    saved(db, TOMATO_0817, "2083-08-17")
    statuses = {c.crop: c.status for c in dashboard(db).crops}
    assert statuses == {"tomato": "ok", "potato": "no_data", "cauliflower": "no_data", "cabbage": "no_data", "green_beans": "no_data"}


def test_history_of_one_variety_is_its_own_kalimati_prices():
    db = FakeDb()
    saved(db, [("गोलभेडा ठूलो(नेपाली)", 50, 60, 55)], "2083-08-16")
    saved(db, TOMATO_0817, "2083-08-17")
    h = history(crop="tomato", days=14, item="गोलभेडाठूलो(नेपाली)", db=db)
    assert [(p.price_date_bs, p.low, p.high, p.avg) for p in h.points] == [("2083-08-16", 50, 60, 55), ("2083-08-17", 60, 70, 65)]
    assert h.item_key == "गोलभेडाठूलो(नेपाली)" and h.unit == "kg"


def test_crop_history_is_lowest_and_highest_only():
    db = FakeDb()
    saved(db, TOMATO_0817, "2083-08-17")
    (p,) = history(crop="tomato", days=14, item=None, db=db).points
    assert (p.low, p.high, p.avg, p.varieties) == (15, 70, None, 5)


# ---------- 3 Dec 2026: all Kalimati items with their own change, and the user's own main crops (Proposed) ----------

ONION = "प्याज सुकेको(भारतीय)"  # an item outside the 5 crops
ONION_KEY = "प्याजसुकेको(भारतीय)"


def test_all_items_carry_their_own_change_also_outside_the_five_crops():
    db = FakeDb()
    saved(db, [(ONION, 80, 90, 85), ("गोलभेडा ठूलो(नेपाली)", 50, 60, 55)], "2083-08-16")
    saved(db, [("अदुवा", 100, 120, 110)], "2083-08-10")  # ginger: not sold on 08-16, compared with 08-10
    saved(db, [(ONION, 90, 100, 93.5), ("गोलभेडा ठूलो(नेपाली)", 60, 70, 65), ("अदुवा", 100, 120, 110), ("लसुन", 200, 220, 210)],
          "2083-08-17")
    out = dashboard(db)
    assert out.price_date_bs == "2083-08-17"
    by_name = {i.item_name_ne: i for i in out.all_items}
    assert set(by_name) == {ONION, "गोलभेडा ठूलो(नेपाली)", "अदुवा", "लसुन"}
    assert by_name[ONION].change_vs_previous_pct == 10.0 and by_name[ONION].previous_date_bs == "2083-08-16"
    assert by_name["अदुवा"].previous_date_bs == "2083-08-10" and by_name["अदुवा"].change_vs_previous_pct == 0.0
    assert by_name["लसुन"].change_vs_previous_pct is None  # garlic: no earlier price at all


def test_latest_prices_carry_each_items_own_change():
    from app.routers.prices import latest_prices

    db = FakeDb()
    saved(db, [(ONION, 80, 90, 85)], "2083-08-16")
    saved(db, [(ONION, 90, 100, 93.5)], "2083-08-17")
    item = latest_prices(crop=None, db=db).items[0]
    assert (item.previous_date_bs, item.previous_avg, item.change_vs_previous_pct) == ("2083-08-16", 85, 10.0)


def test_own_main_crops_in_the_users_order_with_any_kalimati_item():
    db = FakeDb()
    saved(db, [(ONION, 80, 90, 85)], "2083-08-16")
    saved(db, TOMATO_0817 + [(ONION, 90, 100, 93.5)], "2083-08-17")
    out = dashboard(db, pick=[f"item:{ONION_KEY}", "crop:tomato", "item:नभएको", "crop:tomato"])
    assert out.picks == [f"item:{ONION_KEY}", "crop:tomato", "item:नभएको"]  # same pick twice is shown once
    onion, tom, unknown = out.crops
    assert onion.kind == "item" and onion.status == "ok" and onion.item_name_ne == ONION and onion.crop is None
    assert (onion.low, onion.high, onion.varieties) == (90, 100, 1) and onion.items[0].change_vs_previous_pct == 10.0
    assert tom.kind == "crop" and tom.varieties == 5
    assert unknown.status == "no_data" and unknown.item_key == "नभएको"


def test_empty_pick_list_and_the_default_five_crops():
    db = FakeDb()
    saved(db, TOMATO_0817, "2083-08-17")
    assert dashboard(db, pick=[""]).crops == []  # '?pick=' alone: the user removed every main crop
    assert [c.pick for c in dashboard(db).crops] == ["crop:tomato", "crop:potato", "crop:cauliflower", "crop:cabbage", "crop:green_beans"]


def test_a_bad_pick_is_refused():
    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as e:
        dashboard(FakeDb(), pick=["crop:onion"])  # only the 5 crops can be a whole crop; onion is an item
    assert e.value.status_code == 422
    with pytest.raises(HTTPException) as e:
        dashboard(FakeDb(), pick=[f"item:x{i}" for i in range(6)])  # at most 5 main crops
    assert e.value.status_code == 422


def test_history_of_an_item_outside_the_five_crops():
    db = FakeDb()
    saved(db, [(ONION, 80, 90, 85)], "2083-08-16")
    saved(db, [(ONION, 90, 100, 93.5)], "2083-08-17")
    h = history(crop=None, days=14, item=ONION_KEY, db=db)
    assert [(p.price_date_bs, p.avg) for p in h.points] == [("2083-08-16", 85), ("2083-08-17", 93.5)]
