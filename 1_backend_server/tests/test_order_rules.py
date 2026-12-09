from datetime import date

import pytest

from app.order_rules import (
    can_cancel,
    can_order_transition,
    can_payment_transition,
    can_record_payment,
    is_ready_to_complete,
    payment_status,
    validate_needed_by,
    validate_payment_date,
)

TODAY = date(2026, 11, 20)


def test_order_flow():
    assert can_order_transition("requested", "accepted")
    assert can_order_transition("accepted", "delivered")
    assert can_order_transition("delivered", "completed")
    assert not can_order_transition("requested", "delivered")  # cannot skip acceptance
    assert not can_order_transition("rejected", "accepted")
    assert not can_order_transition("completed", "cancelled")
    assert not can_order_transition("delivered", "cancelled")  # after delivery: dispute, not cancel


def test_cancel_rules():
    assert can_cancel("requested", "buyer")
    assert not can_cancel("requested", "farmer")  # the farmer rejects instead
    assert can_cancel("accepted", "buyer") and can_cancel("accepted", "farmer")
    assert not can_cancel("delivered", "buyer")


def test_payment_transitions():
    assert can_payment_transition("recorded", "confirmed")
    assert can_payment_transition("recorded", "rejected")
    assert can_payment_transition("confirmed", "voided")
    assert not can_payment_transition("confirmed", "rejected")
    assert not can_payment_transition("rejected", "confirmed")
    assert not can_payment_transition("voided", "confirmed")


def test_record_payment_only_on_live_orders():
    assert can_record_payment("accepted") and can_record_payment("delivered")
    for s in ("requested", "rejected", "cancelled", "completed"):
        assert not can_record_payment(s)


def test_payment_status():
    assert payment_status("requested", 1000, 0) == "not_applicable"
    assert payment_status("accepted", 1000, 0) == "pending"
    assert payment_status("accepted", 1000, 400) == "partial"
    assert payment_status("delivered", 1000, 1000) == "paid"


def base_order(**over):
    o = {"status": "delivered", "balance_paisa": 0, "delivery": {"confirmed_at": "t", "disputed": False}}
    o.update(over)
    return o


def test_ready_to_complete():
    assert is_ready_to_complete(base_order())
    assert not is_ready_to_complete(base_order(balance_paisa=100))
    assert not is_ready_to_complete(base_order(delivery={"confirmed_at": None, "disputed": False}))
    assert not is_ready_to_complete(base_order(delivery={"confirmed_at": "t", "disputed": True}))
    assert not is_ready_to_complete(base_order(status="accepted"))


def test_dates():
    assert validate_needed_by("2026-11-25", TODAY) == "2026-11-25"
    assert validate_payment_date("2026-11-20", TODAY) == "2026-11-20"
    for bad in ("", "25/11/2026", "2026-02-30", "2026-11-01"):
        with pytest.raises(ValueError):
            validate_needed_by(bad, TODAY)
    for bad in ("2026-11-25", "2025-01-01", "yesterday"):
        with pytest.raises(ValueError):
            validate_payment_date(bad, TODAY)
