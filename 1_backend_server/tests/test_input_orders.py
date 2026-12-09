"""Farm-input order requests: the status table and the request shape (added 25 Nov 2026)."""
from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.input_order_rules import ADMIN_TRANSITIONS, INPUT_ORDER_STATUSES, admin_can_set, farmer_can_cancel, is_open, needs_reason
from app.input_order_schemas import InputOrderIn

SHOP = "a" * 24


def good(**over):
    data = {"shop_id": SHOP, "items": [{"name": " Tomato seed  (Srijana) ", "quantity": 2.005, "unit": "packet"}]}
    return {**data, **over}


def test_table_covers_every_status_and_ends_are_final():
    assert set(ADMIN_TRANSITIONS) == set(INPUT_ORDER_STATUSES)
    for end in ("collected", "not_available", "cancelled"):
        assert ADMIN_TRANSITIONS[end] == set() and not is_open(end)


def test_normal_path_and_no_skipping():
    assert admin_can_set("requested", "forwarded")
    assert admin_can_set("forwarded", "ready")
    assert admin_can_set("ready", "collected")
    assert not admin_can_set("requested", "collected")  # must be passed on and made ready first
    assert not admin_can_set("collected", "cancelled")
    assert not admin_can_set("ready", "requested")


def test_farmer_cancels_only_before_ready():
    assert farmer_can_cancel("requested") and farmer_can_cancel("forwarded")
    assert not farmer_can_cancel("ready") and not farmer_can_cancel("collected")


def test_saying_no_needs_a_reason():
    assert needs_reason("not_available") and needs_reason("cancelled")
    assert not needs_reason("forwarded")


def test_request_is_cleaned():
    r = InputOrderIn(**good())
    assert r.items[0].name == "Tomato seed (Srijana)" and r.items[0].quantity == 2.0


@pytest.mark.parametrize("bad", [
    {"items": []},
    {"items": [{"name": "x", "quantity": 1, "unit": "kg"}]},
    {"items": [{"name": "Urea", "quantity": 0, "unit": "kg"}]},
    {"items": [{"name": "Urea", "quantity": 1, "unit": "tonne"}]},
    {"items": [{"name": "Urea", "quantity": 1, "unit": "kg"}] * 11},
    {"pickup_by": (date.today() - timedelta(days=1)).isoformat()},
    {"shop_id": "short"},
])
def test_bad_requests_are_refused(bad):
    with pytest.raises(ValidationError):
        InputOrderIn(**good(**bad))
