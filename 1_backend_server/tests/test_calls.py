"""Calls inside the app (Proposed, 3-4 Dec 2026): rules, the routes with a fake database, and missed calls in Updates."""
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.call_rules import (  # noqa: E402
    LOST_SECONDS,
    MAX_MINUTES,
    RING_SECONDS,
    CallError,
    can_call,
    check_sdp,
    next_status,
    settle,
)
from app.call_schemas import CallSdpIn  # noqa: E402
from app.feed import build_feed  # noqa: E402
from app.routers import calls  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

FARMER = {"_id": ObjectId(), "role": "farmer", "full_name": "Ram Farmer"}
BUYER = {"_id": ObjectId(), "role": "buyer", "full_name": "Sita Shop"}
OTHER_BUYER = {"_id": ObjectId(), "role": "buyer", "full_name": "Other Shop"}
OFFER = "v=0\r\no=- 1 2 IN IP4 192.168.1.5\r\ns=-\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
ANSWER = "v=0\r\no=- 3 4 IN IP4 192.168.1.9\r\ns=-\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
NOW = datetime(2026, 12, 4, 10, tzinfo=timezone.utc)


# ---- rules -------------------------------------------------------------------------------------------------------

def test_calls_open_with_the_phones_and_close_after_delivery():
    for role in ("farmer", "buyer"):
        assert can_call("accepted", role) and can_call("delivered", role)
        for status in ("requested", "completed", "rejected", "cancelled"):
            assert not can_call(status, role)
    assert not can_call("accepted", "admin")  # the admin never calls through the app


def test_steps_follow_the_table():
    assert next_status("ringing", "answer", "callee") == "answered"
    assert next_status("ringing", "decline", "callee") == "declined"
    assert next_status("ringing", "end", "caller") == "cancelled"
    assert next_status("answered", "end", "callee") == "ended"
    for status, action, side in [("ringing", "answer", "caller"), ("answered", "answer", "callee"),
                                 ("ended", "end", "caller"), ("missed", "answer", "callee")]:
        with pytest.raises(CallError):
            next_status(status, action, side)


def test_sdp_must_look_like_one_and_not_be_huge():
    assert check_sdp("  " + OFFER) == OFFER
    # browsers refuse a description without the line break at the end (found in the two-browser test, 4 Dec 2026)
    assert check_sdp(OFFER.strip()).endswith("\r\n") and check_sdp(OFFER + "\r\n\r\n") == OFFER
    for bad in [None, "", "hello", "v=0" + "a" * 30000]:
        with pytest.raises(CallError):
            check_sdp(bad)


def test_ringing_becomes_missed_and_a_silent_side_ends_the_call():
    ringing = {"status": "ringing", "created_at": NOW}
    assert settle(ringing, NOW + timedelta(seconds=RING_SECONDS - 1)) is None
    assert settle(ringing, NOW + timedelta(seconds=RING_SECONDS + 1)) == "missed"
    talking = {"status": "answered", "created_at": NOW, "answered_at": NOW, "seen_caller": NOW, "seen_callee": NOW}
    assert settle(talking, NOW + timedelta(seconds=LOST_SECONDS - 1)) is None
    assert settle(talking, NOW + timedelta(seconds=LOST_SECONDS + 1)) == "lost"
    long = {**talking, "seen_caller": NOW + timedelta(minutes=MAX_MINUTES), "seen_callee": NOW + timedelta(minutes=MAX_MINUTES)}
    assert settle(long, NOW + timedelta(minutes=MAX_MINUTES, seconds=5)) == "ended"


# ---- routes (fake database) --------------------------------------------------------------------------------------

def _db(status="accepted", buyer=BUYER):
    db = FakeDb()
    order = {"_id": ObjectId(), "code": "KS1300", "crop": "tomato", "status": status, "farmer_id": FARMER["_id"],
             "buyer_id": buyer["_id"], "farmer_name": FARMER["full_name"], "buyer_name": buyer["full_name"]}
    db.orders.insert_one(order)
    return db, str(order["_id"])


def test_buyer_calls_farmer_answers_and_either_hangs_up():
    db, oid = _db()
    out = calls.start_call(oid, CallSdpIn(sdp=OFFER), BUYER, db)
    assert out.status == "ringing" and out.i_am_caller and out.other_name == "Ram Farmer" and out.sdp is None
    ring = calls.incoming_call(FARMER, db).call
    assert ring.id == out.id and ring.sdp == OFFER and not ring.i_am_caller and ring.other_name == "Sita Shop"
    assert calls.incoming_call(BUYER, db).call is None  # the caller is not rung
    picked = calls.answer_call(out.id, CallSdpIn(sdp=ANSWER), FARMER, db)
    assert picked.status == "answered" and picked.sdp is None  # the farmer does not need his own answer back
    seen_by_buyer = calls.get_call(out.id, BUYER, db)
    assert seen_by_buyer.status == "answered" and seen_by_buyer.sdp == ANSWER
    assert calls.incoming_call(FARMER, db).call is None
    ended = calls.end_call(out.id, FARMER, db)
    assert ended.status == "ended"
    doc = db.calls.find_one({})
    assert doc["offer_sdp"] is None and doc["answer_sdp"] is None  # network addresses are not kept
    assert calls.end_call(out.id, BUYER, db).status == "ended"  # hanging up again does no harm


def test_decline_cancel_and_answer_after_the_end_is_refused():
    db, oid = _db()
    c1 = calls.start_call(oid, CallSdpIn(sdp=OFFER), FARMER, db)
    assert calls.decline_call(c1.id, BUYER, db).status == "declined"
    with pytest.raises(HTTPException) as e:
        calls.answer_call(c1.id, CallSdpIn(sdp=ANSWER), BUYER, db)
    assert e.value.status_code == 409
    c2 = calls.start_call(oid, CallSdpIn(sdp=OFFER), FARMER, db)
    assert calls.end_call(c2.id, FARMER, db).status == "cancelled"
    with pytest.raises(HTTPException) as e:
        calls.answer_call(c2.id, CallSdpIn(sdp=ANSWER), FARMER, db)  # the caller cannot answer his own call
    assert e.value.status_code == 409


def test_only_on_open_orders_only_the_two_people_and_a_bad_sdp_is_refused():
    for status in ("requested", "completed"):
        db, oid = _db(status)
        with pytest.raises(HTTPException) as e:
            calls.start_call(oid, CallSdpIn(sdp=OFFER), BUYER, db)
        assert e.value.status_code == 409
    db, oid = _db()
    with pytest.raises(HTTPException) as e:
        calls.start_call(oid, CallSdpIn(sdp=OFFER), OTHER_BUYER, db)
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        calls.start_call(oid, CallSdpIn(sdp="not a description"), BUYER, db)
    assert e.value.status_code == 422
    c = calls.start_call(oid, CallSdpIn(sdp=OFFER), BUYER, db)
    with pytest.raises(HTTPException) as e:
        calls.get_call(c.id, OTHER_BUYER, db)
    assert e.value.status_code == 404


def test_busy_while_a_call_is_on_and_free_again_after_it_times_out():
    db, oid = _db()
    db2_order = {"_id": ObjectId(), "code": "KS1301", "crop": "potato", "status": "accepted", "farmer_id": FARMER["_id"],
                 "buyer_id": OTHER_BUYER["_id"], "farmer_name": "Ram Farmer", "buyer_name": "Other Shop"}
    db.orders.insert_one(db2_order)
    c = calls.start_call(oid, CallSdpIn(sdp=OFFER), BUYER, db)
    with pytest.raises(HTTPException) as e:
        calls.start_call(str(db2_order["_id"]), CallSdpIn(sdp=OFFER), OTHER_BUYER, db)  # the farmer's phone is ringing
    assert e.value.status_code == 409 and "another call" in e.value.detail
    db.calls.update_one({"_id": ObjectId(c.id)}, {"$set": {"created_at": datetime.now(timezone.utc) - timedelta(minutes=5)}})
    assert calls.get_call(c.id, BUYER, db).status == "missed"  # nobody picked up in time
    assert calls.start_call(str(db2_order["_id"]), CallSdpIn(sdp=OFFER), OTHER_BUYER, db).status == "ringing"


# ---- Updates -----------------------------------------------------------------------------------------------------

def test_missed_calls_show_in_the_callee_updates_only():
    o = {"_id": "o1", "code": "KS1300", "crop": "tomato", "farmer_name": "Ram", "buyer_name": "Sita", "status_history": []}

    def call(status, minutes_ago, callee="f"):
        return {"order_id": "o1", "order_code": "KS1300", "crop": "tomato", "caller_name": "Sita", "caller_role": "buyer",
                "callee_id": callee, "status": status, "created_at": NOW - timedelta(minutes=minutes_ago)}

    got = build_feed({"_id": "f"}, "farmer", [o], [], NOW,
                     calls=[call("missed", 10), call("cancelled", 20), call("ringing", 30), call("ringing", 0),
                            call("ended", 40), call("declined", 50), call("missed", 5, callee="someone else")])
    # missed, gave up while ringing, and an old ring nobody settled are missed; one ringing right now is not (yet)
    assert [(i["kind"], i["other_name"]) for i in got] == [("call_missed", "Sita")] * 3
