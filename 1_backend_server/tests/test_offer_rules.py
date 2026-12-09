"""Bargaining rules (price offers; Proposed, 3 Dec 2026)."""
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.offer_rules import (
    ANSWER_HOURS,
    END_STATUS,
    MAX_OFFERS_EACH,
    OFFER_STATUSES,
    OFFER_TRANSITIONS,
    OfferError,
    can_answer,
    can_end,
    can_transition,
    check_counter,
    check_first_offer,
    expires_at,
    is_expired,
    last_price,
    min_first_offer,
    moves_left,
    price_on_table,
    rs,
    whose_turn,
)
from app.offer_schemas import CounterIn, OfferCreate

LISTED = 6000  # Rs 60 per kg


def m(by, rupees):
    return {"by": by, "price_paisa": rupees * 100}


def test_table_covers_every_status_and_only_open_can_change():
    assert set(OFFER_TRANSITIONS) == set(OFFER_STATUSES)
    for status in OFFER_STATUSES:
        if status != "open":
            assert OFFER_TRANSITIONS[status] == set()
    assert can_transition("open", "agreed") and not can_transition("agreed", "open")
    assert END_STATUS == {"farmer": "declined", "buyer": "withdrawn"}


def test_first_offer_must_be_below_listed_and_at_least_half():
    check_first_offer(5000, LISTED)
    check_first_offer(3000, LISTED)  # exactly half is allowed
    assert min_first_offer(LISTED) == 3000
    assert min_first_offer(6001) == 3001  # rounded up, never below half
    with pytest.raises(OfferError, match="not below the listed price"):
        check_first_offer(6000, LISTED)
    with pytest.raises(OfferError, match="at least half"):
        check_first_offer(2999, LISTED)


def test_turns_alternate_and_the_newest_price_is_on_the_table():
    moves = [m("buyer", 45)]
    assert whose_turn([]) == "buyer"
    assert whose_turn(moves) == "farmer"
    assert price_on_table(moves) == 4500
    moves.append(m("farmer", 55))
    assert whose_turn(moves) == "buyer" and price_on_table(moves) == 5500
    assert last_price(moves, "buyer") == 4500 and last_price(moves, "farmer") == 5500


def test_farmer_counter_must_lie_between_the_offer_and_the_listed_price():
    moves = [m("buyer", 45)]
    check_counter(moves, "farmer", 5500, LISTED)
    with pytest.raises(OfferError, match="lower than your last price"):
        check_counter(moves, "farmer", 6000, LISTED)  # the listed price is the farmer's first price
    with pytest.raises(OfferError, match="Accept the buyer's offer instead"):
        check_counter(moves, "farmer", 4500, LISTED)
    with pytest.raises(OfferError, match="Wait for the other side"):
        check_counter(moves, "buyer", 5000, LISTED)


def test_nobody_goes_backwards():
    moves = [m("buyer", 45), m("farmer", 55)]
    check_counter(moves, "buyer", 5000, LISTED)
    with pytest.raises(OfferError, match="higher than your last offer"):
        check_counter(moves, "buyer", 4400, LISTED)  # buyer cannot lower their own offer
    with pytest.raises(OfferError, match="Accept the farmer's price instead"):
        check_counter(moves, "buyer", 5500, LISTED)
    moves.append(m("buyer", 50))
    with pytest.raises(OfferError, match="lower than your last price"):
        check_counter(moves, "farmer", 5600, LISTED)  # farmer cannot raise their own last price


def test_each_side_has_a_limited_number_of_offers():
    moves = []
    prices = {"buyer": [40, 42, 44], "farmer": [58, 56, 54]}
    for i in range(MAX_OFFERS_EACH):
        moves.append(m("buyer", prices["buyer"][i]))
        moves.append(m("farmer", prices["farmer"][i]))
    assert moves_left(moves, "buyer") == 0 and moves_left(moves, "farmer") == 0
    assert whose_turn(moves) == "buyer"
    with pytest.raises(OfferError, match="used all your offers"):
        check_counter(moves, "buyer", 4600, LISTED)
    assert can_answer("open", moves, "buyer")  # but the buyer may still accept (or withdraw)


def test_who_may_answer_or_end():
    moves = [m("buyer", 45)]
    assert can_answer("open", moves, "farmer") and not can_answer("open", moves, "buyer")
    assert not can_answer("agreed", moves, "farmer")
    assert can_end("open", "buyer") and can_end("open", "farmer")
    assert not can_end("declined", "farmer") and not can_end("open", "admin")


def test_offers_end_after_48_hours_without_an_answer():
    start = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
    end = expires_at(start)
    assert end - start == timedelta(hours=ANSWER_HOURS) == timedelta(hours=48)
    assert not is_expired("open", end, end - timedelta(seconds=1))
    assert is_expired("open", end, end)
    assert not is_expired("agreed", end, end + timedelta(days=1))


def test_money_in_messages():
    assert rs(6000) == "Rs 60" and rs(6050) == "Rs 60.50"


def test_offer_request_is_cleaned_and_checked():
    o = OfferCreate(listing_id="a" * 24, quantity=20, price=52.5, note="  I can   collect today ")
    assert o.note == "I can collect today"
    for bad in ({"price": 52.555}, {"quantity": 0}, {"note": "x" * 101}, {"listing_id": "short"}):
        with pytest.raises(ValidationError):
            OfferCreate(**{"listing_id": "a" * 24, "quantity": 20, "price": 52, **bad})
    assert CounterIn(price=55).note is None
