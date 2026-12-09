"""Two-way ratings and complaints (Proposed, 3 Dec 2026)."""
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.complaint_rules import (
    ADMIN_ACTIONS,
    COMPLAINT_STATUSES,
    COMPLAINT_TRANSITIONS,
    REASONS,
    REASONS_BY_TARGET,
    action_fits,
    can_report_person,
    can_transition,
    needs_note,
    reason_fits,
    target_kind,
)
from app.complaint_schemas import ComplaintActionIn, ComplaintIn
from app.feed import build_feed
from app.rating_rules import rating_block_reason, side_in_order

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------- ratings
def order(status, confirmed=False):
    return {"farmer_id": "F", "buyer_id": "B", "status": status,
            "delivery": {"confirmed_at": NOW if confirmed else None} if status in ("delivered", "completed") else None}


def test_sides():
    assert side_in_order(order("accepted"), "F") == "farmer"
    assert side_in_order(order("accepted"), "B") == "buyer"
    assert side_in_order(order("accepted"), "X") is None


def test_farmer_rates_the_buyer_after_delivery_as_before():
    assert rating_block_reason(order("delivered"), "farmer") is None  # also when the buyer has not paid yet
    assert rating_block_reason(order("completed", True), "farmer") is None
    assert "after the order is delivered" in rating_block_reason(order("accepted"), "farmer")


def test_buyer_rates_the_farmer_only_after_confirming_the_vegetables_arrived():
    assert "confirm that you received" in rating_block_reason(order("accepted"), "buyer")
    assert "confirm that you received" in rating_block_reason(order("delivered"), "buyer")  # not confirmed yet
    assert rating_block_reason(order("delivered", confirmed=True), "buyer") is None
    assert rating_block_reason(order("completed", confirmed=True), "buyer") is None
    assert rating_block_reason(order("completed"), "admin") is not None


# ---------------------------------------------------------------- complaints
def test_reason_lists_fit_the_target():
    assert set(r for rs in REASONS_BY_TARGET.values() for r in rs) == set(REASONS)
    assert reason_fits("did_not_pay", "buyer") and not reason_fits("did_not_pay", "farmer")
    assert reason_fits("not_as_shown", "farmer") and reason_fits("not_as_shown", "listing")
    assert reason_fits("fake_listing", "listing") and not reason_fits("fake_listing", "buyer")
    assert not reason_fits("other", None)
    assert needs_note("other") and not needs_note("did_not_pay")


def test_admins_cannot_be_reported():
    assert target_kind("user", "admin") is None
    assert target_kind("user", "farmer") == "farmer" and target_kind("listing", None) == "listing"


def test_only_people_you_dealt_with_and_of_the_other_role():
    assert can_report_person("buyer", "farmer", had_dealings=True)
    assert can_report_person("farmer", "buyer", had_dealings=True)
    assert not can_report_person("buyer", "farmer", had_dealings=False)
    assert not can_report_person("buyer", "buyer", had_dealings=True)
    assert not can_report_person("farmer", "admin", had_dealings=True)


def test_admin_actions_table():
    assert set(COMPLAINT_TRANSITIONS) == set(COMPLAINT_STATUSES)
    assert set(ADMIN_ACTIONS.values()) == set(COMPLAINT_STATUSES) - {"open"}
    assert can_transition("open", "warned") and not can_transition("dismissed", "warned")
    assert action_fits("pause_listing", "listing") and not action_fits("pause_listing", "user")
    assert action_fits("warn", "listing") and action_fits("suspend", "user") and not action_fits("delete", "user")


def test_complaint_shapes():
    ok = ComplaintIn(target_type="user", target_id="a" * 24, reason="did_not_pay", note="  Not  paid ")
    assert ok.note == "Not paid"
    with pytest.raises(ValidationError):
        ComplaintIn(target_type="user", target_id="a" * 24, reason="other")  # 'other' needs a note
    with pytest.raises(ValidationError):
        ComplaintIn(target_type="shop", target_id="a" * 24, reason="other", note="bad shop")
    with pytest.raises(ValidationError):
        ComplaintActionIn(action="warn", reason="  ")


# ---------------------------------------------------------------- bell (Updates)
def offer(**over):
    base = {
        "_id": "of1", "code": "OF1001", "crop": "tomato", "farmer_name": "Sita", "buyer_name": "Green Basket",
        "moves": [
            {"by": "buyer", "price_paisa": 4500, "note": "Collect today", "at": NOW - timedelta(hours=3)},
            {"by": "farmer", "price_paisa": 5500, "note": None, "at": NOW - timedelta(hours=2)},
        ],
        "status": "open",
    }
    return {**base, **over}


def test_bell_shows_the_other_sides_offers_only():
    farmer_items = build_feed({}, "farmer", [], [], NOW, offers=[offer()])
    assert [(i["kind"], i["amount"], i["other_name"]) for i in farmer_items] == [("offer_new", 45.0, "Green Basket")]
    assert farmer_items[0]["note"] == "Collect today"
    buyer_items = build_feed({}, "buyer", [], [], NOW, offers=[offer()])
    assert [(i["kind"], i["amount"]) for i in buyer_items] == [("offer_counter", 55.0)]


def test_bell_says_when_the_other_side_ended_it_or_time_ran_out():
    declined = offer(status="declined", ended_by="farmer", ended_at=NOW, end_note="Sold at the market")
    assert "offer_declined" in [i["kind"] for i in build_feed({}, "buyer", [], [], NOW, offers=[declined])]
    assert "offer_declined" not in [i["kind"] for i in build_feed({}, "farmer", [], [], NOW, offers=[declined])]
    expired = offer(status="expired", ended_by="system", ended_at=NOW)
    for role in ("farmer", "buyer"):
        assert "offer_expired" in [i["kind"] for i in build_feed({}, role, [], [], NOW, offers=[expired])]
    agreed = offer(status="agreed", ended_by="buyer", ended_at=NOW)
    assert not any(i["kind"].startswith("offer_agreed") for i in build_feed({}, "farmer", [], [], NOW, offers=[agreed]))


def test_bell_shows_complaint_results_without_the_admins_words_to_the_reporter():
    done = {"_id": "c1", "code": "CP1001", "status": "warned", "target_name": "Green Basket", "resolved_at": NOW,
            "admin_reason": "Second late payment"}
    reporter = build_feed({}, "farmer", [], [], NOW, my_complaints=[done])
    assert reporter[0]["kind"] == "complaint_actioned" and reporter[0]["note"] is None
    reported = build_feed({}, "buyer", [], [], NOW, about_me=[done])
    assert reported[0]["kind"] == "warning" and reported[0]["note"] == "Second late payment"
    assert reported[0]["other_name"] == "Krishak Sathi"  # never the reporter's name
    dismissed = {**done, "status": "dismissed"}
    assert build_feed({}, "farmer", [], [], NOW, my_complaints=[dismissed])[0]["kind"] == "complaint_closed"
    assert build_feed({}, "buyer", [], [], NOW, about_me=[dismissed]) == []
