from datetime import datetime, timedelta, timezone


from app.feed import build_feed, count_unread

NOW = datetime(2026, 11, 21, 10, tzinfo=timezone.utc)
FARMER, BUYER = "farmer-id", "buyer-id"
OID = "order-id"


def order(history):
    return {"_id": OID, "code": "KS1001", "crop": "tomato", "farmer_name": "Ram", "buyer_name": "Shop", "status_history": history}


def h(status, role, minutes_ago, note=None):
    return {"status": status, "by_role": role, "at": NOW - timedelta(minutes=minutes_ago), "note": note}


def test_farmer_sees_only_the_other_sides_actions():
    o = order([h("requested", "buyer", 50), h("accepted", "farmer", 40), h("delivered", "farmer", 30), h("delivery confirmed", "buyer", 20)])
    kinds = [i["kind"] for i in build_feed({"_id": FARMER}, "farmer", [o], [], NOW)]
    assert kinds == ["delivery_confirmed", "requested"]  # newest first; own actions left out


def test_buyer_sees_farmer_and_admin_and_system():
    o = order([h("requested", "buyer", 50), h("accepted", "farmer", 40), h("delivery settled", "admin", 30), h("completed", "system", 10)])
    kinds = [i["kind"] for i in build_feed({"_id": BUYER}, "buyer", [o], [], NOW)]
    assert kinds == ["completed", "delivery_settled", "accepted"]


def test_old_events_dropped():
    o = order([h("requested", "buyer", 60 * 24 * 40)])
    assert build_feed({"_id": FARMER}, "farmer", [o], [], NOW) == []


def pay(by_role, status="recorded", resolved_by=None, resolved_ago=None, created_ago=30):
    return {"order_id": OID, "recorded_by_role": by_role, "amount_paisa": 150000, "status": status, "reason": None,
            "created_at": NOW - timedelta(minutes=created_ago),
            "resolved_at": NOW - timedelta(minutes=resolved_ago) if resolved_ago is not None else None, "resolved_by": resolved_by}


def test_payments():
    o = order([])
    got = build_feed({"_id": FARMER}, "farmer", [o], [pay("buyer")], NOW)
    assert [(i["kind"], i["amount"]) for i in got] == [("payment_recorded", 1500.0)]
    # farmer recorded it, the buyer later confirmed it -> farmer is told; buyer's own record is not an update for the buyer
    p = pay("farmer", "confirmed", resolved_by=BUYER, resolved_ago=5)
    assert [i["kind"] for i in build_feed({"_id": FARMER}, "farmer", [o], [p], NOW)] == ["payment_confirmed"]
    assert build_feed({"_id": BUYER}, "buyer", [o], [p], NOW)[0]["kind"] == "payment_recorded"
    # recorded and confirmed in one step by the farmer: nothing extra for the farmer
    q = pay("farmer", "confirmed", resolved_by=FARMER, resolved_ago=30)
    assert build_feed({"_id": FARMER}, "farmer", [o], [q], NOW) == []


def test_unread_count():
    o = order([h("requested", "buyer", 50), h("delivery confirmed", "buyer", 10)])
    items = build_feed({"_id": FARMER}, "farmer", [o], [], NOW)
    assert count_unread(items, None) == 2
    assert count_unread(items, NOW - timedelta(minutes=20)) == 1
    assert count_unread(items, NOW) == 0


def test_input_request_changes_by_admin_reach_the_farmer():
    from datetime import datetime, timedelta, timezone

    from app.feed import build_feed

    now = datetime(2026, 11, 25, tzinfo=timezone.utc)
    req = {"_id": "r1", "code": "IN1001", "shop_name": "Ilam Agrovet", "history": [
        {"status": "requested", "at": now - timedelta(hours=3), "by": "farmer", "note": None},
        {"status": "ready", "at": now - timedelta(hours=1), "by": "admin", "note": None},
    ]}
    items = build_feed({"_id": "f1"}, "farmer", [], [], now, [req])
    assert [i["kind"] for i in items] == ["input_ready"]  # the farmer's own step is not an update
    assert items[0]["other_name"] == "Ilam Agrovet" and items[0]["order_code"] == "IN1001"


def test_price_offers_reach_the_other_side_with_the_unit():
    """Bargaining (Proposed, 3 Dec 2026): each side sees the other's offers, never its own; the unit is kept for "per kg"."""
    f = {"_id": "of1", "code": "OF1001", "crop": "tomato", "unit": "kg", "farmer_name": "Ram", "buyer_name": "Shop",
         "status": "declined", "ended_by": "farmer", "ended_at": NOW - timedelta(minutes=5), "end_note": "Too low",
         "moves": [{"by": "buyer", "price_paisa": 4500, "at": NOW - timedelta(minutes=30), "note": "I can collect"},
                   {"by": "farmer", "price_paisa": 5550, "at": NOW - timedelta(minutes=20), "note": None}]}
    farmer = build_feed({"_id": FARMER}, "farmer", [], [], NOW, offers=[f])
    assert [(i["kind"], i["amount"], i["unit"], i["other_name"]) for i in farmer] == [("offer_new", 45.0, "kg", "Shop")]
    buyer = build_feed({"_id": BUYER}, "buyer", [], [], NOW, offers=[f])
    assert [(i["kind"], i["amount"]) for i in buyer] == [("offer_declined", None), ("offer_counter", 55.5)]
    assert buyer[0]["note"] == "Too low" and buyer[0]["other_name"] == "Ram"
