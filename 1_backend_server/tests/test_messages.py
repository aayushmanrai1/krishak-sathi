"""Messages on an order between the farmer and the buyer (Proposed, 3 Dec 2026): rules, the two routes, and Updates."""
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.feed import build_feed  # noqa: E402
from app.message_rules import (  # noqa: E402
    MAX_PER_ORDER,
    QUICK_REPLIES,
    QUICK_REPLY_EN,
    TEXT_MAX,
    MessageError,
    can_write,
    check_message,
)
from app.message_schemas import MessageIn  # noqa: E402
from app.routers import messages  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

FARMER = {"_id": ObjectId(), "role": "farmer", "full_name": "Ram Farmer"}
BUYER = {"_id": ObjectId(), "role": "buyer", "full_name": "Sita Shop"}
STRANGER = {"_id": ObjectId(), "role": "buyer", "full_name": "Other Shop"}
ADMIN = {"_id": ObjectId(), "role": "admin", "full_name": "Admin"}


# ---- rules -------------------------------------------------------------------------------------------------------

def test_messages_open_with_the_phones_and_close_after_delivery():
    for role in ("farmer", "buyer"):
        assert can_write("accepted", role) and can_write("delivered", role)
        for status in ("requested", "rejected", "cancelled", "completed"):
            assert not can_write(status, role)
    assert not can_write("accepted", "admin")  # the admin never writes


def test_ready_made_messages_fit_the_role_and_all_have_english():
    assert "ready" in QUICK_REPLIES["farmer"] and "ready" not in QUICK_REPLIES["buyer"]
    assert "coming_now" in QUICK_REPLIES["buyer"] and "coming_now" not in QUICK_REPLIES["farmer"]
    for keys in QUICK_REPLIES.values():
        assert set(keys) <= set(QUICK_REPLY_EN)
    assert check_message("farmer", "ready", None) == ("ready", None)
    with pytest.raises(MessageError):
        check_message("buyer", "ready", None)  # a buyer's produce is never "ready"
    with pytest.raises(MessageError):
        check_message("farmer", "made_up", None)


def test_exactly_one_kind_and_typed_text_is_cleaned_and_short():
    assert check_message("buyer", None, "  I can  come at 10  ") == (None, "I can come at 10")
    for quick, text in [(None, None), (None, "   "), ("ok", "hello")]:
        with pytest.raises(MessageError):
            check_message("buyer", quick, text)
    assert check_message("buyer", None, "a" * TEXT_MAX)[1] == "a" * TEXT_MAX
    with pytest.raises(MessageError):
        check_message("buyer", None, "a" * (TEXT_MAX + 1))


# ---- routes (fake database) --------------------------------------------------------------------------------------

def _db(status="accepted"):
    db = FakeDb()
    order = {"_id": ObjectId(), "code": "KS1200", "crop": "tomato", "status": status,
             "farmer_id": FARMER["_id"], "buyer_id": BUYER["_id"], "farmer_name": "Ram Farmer", "buyer_name": "Sita Shop"}
    db.orders.insert_one(order)
    return db, str(order["_id"])


def test_farmer_and_buyer_talk_and_each_sees_whose_message_is_whose():
    db, oid = _db()
    messages.send_message(oid, MessageIn(quick="ready"), FARMER, db)
    messages.send_message(oid, MessageIn(text="Coming at 10"), BUYER, db)
    page = messages.list_messages(oid, BUYER, db)
    assert [(m.by_role, m.quick, m.text, m.mine) for m in page.items] == [
        ("farmer", "ready", None, False), ("buyer", None, "Coming at 10", True)]
    assert page.can_write and page.quick_replies == list(QUICK_REPLIES["buyer"])


def test_no_messages_before_the_farmer_accepts_or_after_completion():
    for status in ("requested", "completed", "cancelled"):
        db, oid = _db(status)
        with pytest.raises(HTTPException) as e:
            messages.send_message(oid, MessageIn(quick="call_me"), BUYER, db)
        assert e.value.status_code == 409
    db, oid = _db("completed")
    assert messages.list_messages(oid, FARMER, db).can_write is False  # still readable, no longer writable


def test_strangers_get_404_and_bad_messages_422():
    db, oid = _db()
    with pytest.raises(HTTPException) as e:
        messages.list_messages(oid, STRANGER, db)
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        messages.send_message(oid, MessageIn(quick="ready"), BUYER, db)  # a farmer-only message
    assert e.value.status_code == 422


def test_at_most_100_messages_per_order():
    db, oid = _db()
    for i in range(MAX_PER_ORDER):
        db.order_messages.insert_one({"order_id": ObjectId(oid), "sender_id": BUYER["_id"], "by_role": "buyer",
                                      "by_name": "Sita Shop", "quick": "ok", "text": None,
                                      "created_at": datetime.now(timezone.utc) + timedelta(seconds=i)})
    with pytest.raises(HTTPException) as e:
        messages.send_message(oid, MessageIn(quick="thanks"), FARMER, db)
    assert e.value.status_code == 409 and "call" in e.value.detail


def test_admin_reads_only_reported_orders_and_it_is_logged():
    db, oid = _db()
    messages.send_message(oid, MessageIn(text="Where are you?"), BUYER, db)
    with pytest.raises(HTTPException) as e:
        messages.list_messages(oid, ADMIN, db)
    assert e.value.status_code == 403
    db.complaints.insert_one({"order_id": ObjectId(oid), "code": "CP1"})
    page = messages.list_messages(oid, ADMIN, db)
    assert [m.text for m in page.items] == ["Where are you?"] and not page.can_write and page.quick_replies == []
    logged = db.admin_activity.docs
    assert len(logged) == 1 and logged[0]["action"] == "order_messages_read" and "KS1200" in logged[0]["detail"]


# ---- Updates -----------------------------------------------------------------------------------------------------

def test_updates_show_only_the_newest_message_from_the_other_side():
    now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
    o = {"_id": "o1", "code": "KS1200", "crop": "tomato", "farmer_name": "Ram", "buyer_name": "Sita", "status_history": []}

    def m(by, minutes_ago, quick=None, text=None):
        return {"order_id": "o1", "by_role": by, "quick": quick, "text": text, "created_at": now - timedelta(minutes=minutes_ago)}

    msgs = [m("buyer", 30, text="Coming at 10"), m("buyer", 5, quick="late"), m("farmer", 1, quick="ok")]
    farmer = build_feed({"_id": "f"}, "farmer", [o], [], now, messages=msgs)
    assert [(i["kind"], i["quick"], i["note"], i["other_name"]) for i in farmer] == [("message", "late", None, "Sita")]
    buyer = build_feed({"_id": "b"}, "buyer", [o], [], now, messages=msgs)
    assert [(i["kind"], i["quick"]) for i in buyer] == [("message", "ok")]
    old = [m("buyer", 60 * 24 * 40, text="old")]
    assert build_feed({"_id": "f"}, "farmer", [o], [], now, messages=old) == []
