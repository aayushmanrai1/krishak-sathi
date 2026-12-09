"""Orders: a buyer asks to buy from a farmer's listing; the farmer accepts, delivers; the buyer confirms.

POST /api/orders                      buyer: request to buy (stock is reserved at once)
GET  /api/orders                      my orders (farmer: orders for my produce; buyer: my purchases; admin: all)
GET  /api/orders/summary              totals for my orders
GET  /api/orders/{id}                 one order (only its farmer, its buyer, or an admin)
POST /api/orders/{id}/accept          farmer
POST /api/orders/{id}/reject          farmer (stock goes back on the listing)
POST /api/orders/{id}/cancel          buyer (any time before delivery) or farmer (after accepting); only if no payment is recorded
POST /api/orders/{id}/deliver         farmer: record the quantity actually delivered
POST /api/orders/{id}/delivery/confirm   buyer: "I received it"
POST /api/orders/{id}/delivery/dispute   buyer: "There is a problem" (needs an admin to settle)
POST /api/orders/{id}/delivery/resolve   admin: settle a disputed or unconfirmed delivery (logged)

Status: PROPOSED (not in the original synopsis as a detailed flow), written, not yet run against a server.
No online payment is processed anywhere; see routers/payments.py.
"""
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, get_jwt_secret, require_roles
from app.otp import handover_code, handover_matches
from app.otp_schemas import HandoverOut
from app.security import LoginThrottle
from app.money import amount_paisa, to_hundredths
from app.order_rules import can_cancel, can_order_transition
from app.order_schemas import (
    AdminDeliverIn,
    DeliverIn,
    DisputeIn,
    OrderCreate,
    OrderOut,
    OrderPage,
    ReasonIn,
    ResolveIn,
    SummaryOut,
)
from app.orders_core import (
    history_entry,
    load_order_for,
    maybe_complete,
    new_order_doc,
    next_order_code,
    now,
    order_to_out,
    release_listing_reservation,
    reserve_listing_stock,
    rupees,
    update_order,
)

handover_throttle = LoginThrottle(max_failures=5, window_seconds=900)
router = APIRouter(prefix="/api/orders", tags=["orders"])

MIN_ORDER_PAISA = 100  # an order must be worth at least Rs 1


def _scope(user: dict) -> dict:
    if user["role"] == "farmer":
        return {"farmer_id": user["_id"]}
    if user["role"] == "buyer":
        return {"buyer_id": user["_id"]}
    return {}


def _own_farmer(order: dict, user: dict) -> None:
    if order["farmer_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only the farmer of this order can do this.")


def _own_buyer(order: dict, user: dict) -> None:
    if order["buyer_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only the buyer of this order can do this.")


def _changed(order_id, db: Database, user: dict) -> OrderOut:
    return order_to_out(db.orders.find_one({"_id": order_id}), user)


def _conflict(order: dict, message: str = "The order has changed. Reload and try again.") -> HTTPException:
    return HTTPException(status_code=409, detail=message)


# ---------------------------------------------------------------- create
@router.post("", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreate, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    try:
        listing_id = ObjectId(payload.listing_id)
    except InvalidId:
        raise HTTPException(status_code=404, detail="Listing not found.")
    listing = db.listings.find_one({"_id": listing_id})
    if listing is None or listing.get("status") != "active" or "quantity_c" not in listing:
        raise HTTPException(status_code=404, detail="This listing is not open for orders.")

    quantity_c = to_hundredths(payload.quantity)
    due = amount_paisa(quantity_c, listing["price_paisa"])
    if due < MIN_ORDER_PAISA:
        raise HTTPException(status_code=422, detail="The order total must be at least Rs 1.")
    if db.orders.find_one({"listing_id": listing_id, "buyer_id": user["_id"], "is_open": True}):
        raise HTTPException(status_code=409, detail="You already have an open order on this listing.")

    # Reserve the stock in one atomic step: succeeds only if enough is still left.
    if not reserve_listing_stock(db, listing_id, quantity_c):
        raise HTTPException(status_code=409, detail="Not enough quantity left on this listing.")

    farmer = db.users.find_one({"_id": listing["farmer_id"]}) or {}
    doc = new_order_doc(
        listing, farmer, user, quantity_c, listing["price_paisa"], status="requested",
        history=[history_entry("requested", "buyer")], needed_by=payload.needed_by, note=payload.note,
    )
    try:
        doc["code"] = next_order_code(db)
        doc["_id"] = db.orders.insert_one(doc).inserted_id
    except DuplicateKeyError:
        release_listing_reservation(db, listing_id, quantity_c)
        raise HTTPException(status_code=409, detail="You already have an open order on this listing.")
    except Exception:
        release_listing_reservation(db, listing_id, quantity_c)
        raise
    return order_to_out(doc, user)


# ---------------------------------------------------------------- read
@router.get("", response_model=OrderPage)
def list_orders(
    status: str | None = Query(default=None, pattern="^(requested|accepted|delivered|completed|rejected|cancelled)$"),
    limit: int = Query(default=20, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    query = _scope(user)
    if status:
        query["status"] = status
    total = db.orders.count_documents(query)
    docs = db.orders.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return OrderPage(total=total, limit=limit, skip=skip, items=_mark_rated(db, user, [order_to_out(d, user) for d in docs]))


@router.get("/summary", response_model=SummaryOut)  # must stay above "/{order_id}"
def summary(user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    rows = db.orders.aggregate(
        [
            {"$match": _scope(user)},
            {
                "$group": {
                    "_id": "$status",
                    "count": {"$sum": 1},
                    "due": {"$sum": "$amount_due_paisa"},
                    "paid": {"$sum": "$paid_paisa"},
                    "balance": {"$sum": "$balance_paisa"},
                }
            },
        ]
    )
    by_status: dict[str, int] = {}
    due = paid = balance = 0
    for row in rows:
        by_status[row["_id"]] = row["count"]
        if row["_id"] in ("accepted", "delivered", "completed"):
            due += row["due"]
            paid += row["paid"]
            balance += row["balance"]
    return SummaryOut(orders_by_status=by_status, total_due=rupees(due), total_paid=rupees(paid), total_balance=rupees(balance))


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    return _mark_rated(db, user, [order_to_out(load_order_for(db, order_id, user), user)])[0]


def _mark_rated(db: Database, user: dict, items: list) -> list:
    """Tells the app which orders this person already rated, so it never offers "Rate" again (before, the app only
    remembered this until logout and then got "already rated" from the server). Farmers since 26 Nov 2026; buyers,
    who now rate farmers, since 3 Dec 2026 (Proposed)."""
    if user["role"] not in ("farmer", "buyer") or not items:
        return items
    ids = [ObjectId(i.id) for i in items]
    rated = {str(r["order_id"]) for r in db.ratings.find({"rater_id": user["_id"], "order_id": {"$in": ids}}, {"order_id": 1})}
    for i in items:
        i.rated_by_me = i.id in rated
    return items


# ---------------------------------------------------------------- farmer answers
@router.post("/{order_id}/accept", response_model=OrderOut)
def accept(order_id: str, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    _own_farmer(order, user)
    if not can_order_transition(order["status"], "accepted"):
        raise _conflict(order, f"A {order['status']} order cannot be accepted.")
    ok = update_order(
        db, {"_id": order["_id"], "status": "requested"}, {"status": "accepted"},
        history=history_entry("accepted", "farmer"),
    )
    if not ok:
        raise _conflict(order)
    return _changed(order["_id"], db, user)


@router.post("/{order_id}/reject", response_model=OrderOut)
def reject(order_id: str, payload: ReasonIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    _own_farmer(order, user)
    if not can_order_transition(order["status"], "rejected"):
        raise _conflict(order, f"A {order['status']} order cannot be rejected.")
    ok = update_order(
        db, {"_id": order["_id"], "status": "requested"}, {"status": "rejected", "is_open": False, "reason": payload.reason},
        history=history_entry("rejected", "farmer", payload.reason),
    )
    if not ok:
        raise _conflict(order)
    release_listing_reservation(db, order["listing_id"], order["quantity_c"])
    return _changed(order["_id"], db, user)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel(order_id: str, payload: ReasonIn, user: dict = Depends(require_roles("buyer", "farmer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    actor = "buyer" if order["buyer_id"] == user["_id"] else "farmer"
    if not can_cancel(order["status"], actor):
        raise _conflict(order, f"A {order['status']} order cannot be cancelled by the {actor}.")
    ok = update_order(
        db,
        {"_id": order["_id"], "status": order["status"], "paid_paisa": 0, "pending_paisa": 0},
        {"status": "cancelled", "is_open": False, "reason": payload.reason},
        history=history_entry("cancelled", actor, payload.reason),
    )
    if not ok:
        raise _conflict(order, "This order cannot be cancelled now: a payment may be recorded on it. Ask an admin to help.")
    release_listing_reservation(db, order["listing_id"], order["quantity_c"])
    return _changed(order["_id"], db, user)


# ---------------------------------------------------------------- delivery
def _record_delivery(db: Database, order: dict, quantity: float, note: str | None, by_role: str, user: dict):
    """Moves an accepted order to delivered and updates the stock. Used by the farmer and by the admin."""
    delivered_c = to_hundredths(quantity)
    if delivered_c > order["quantity_c"]:
        raise HTTPException(status_code=422, detail="Delivered quantity cannot be more than the ordered quantity.")
    new_due = amount_paisa(delivered_c, order["price_paisa"])
    if new_due < MIN_ORDER_PAISA:
        raise HTTPException(status_code=422, detail="The delivered amount must be at least Rs 1.")
    delta = new_due - order["amount_due_paisa"]  # zero or negative

    stamp = now()
    ok = update_order(
        db,
        # open_paisa >= -delta means: the new amount is still at least what has been paid or claimed.
        {"_id": order["_id"], "status": "accepted", "open_paisa": {"$gte": -delta}},
        {
            "status": "delivered",
            "amount_due_paisa": new_due,
            "delivery": {
                "quantity_c": delivered_c, "recorded_at": stamp, "confirmed_at": None,
                "disputed": False, "dispute_note": None, "resolution_note": None,
            },
        },
        inc={"balance_paisa": delta, "open_paisa": delta},
        history=history_entry("delivered", by_role, note),
    )
    if not ok:
        raise _conflict(
            order,
            "The order changed, or payments already recorded are more than the delivered amount. "
            "Reload; if payments exceed the new amount an admin must void the extra payment first.",
        )
    ordered_c = order["quantity_c"]
    db.listings.update_one(
        {"_id": order["listing_id"]},
        {
            "$inc": {"reserved_c": -ordered_c, "sold_c": delivered_c, "remaining_c": ordered_c - delivered_c},
            "$set": {"updated_at": now()},
        },
    )
    return _changed(order["_id"], db, user)


@router.get("/{order_id}/handover-code", response_model=HandoverOut)
def get_handover_code(order_id: str, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    """Only the buyer can see this code. The farmer must type it to record the delivery (proves both are present)."""
    order = load_order_for(db, order_id, user)
    _own_buyer(order, user)
    if order["status"] != "accepted":
        raise HTTPException(status_code=409, detail="The handover code is available while the order is accepted and not yet delivered.")
    return HandoverOut(code=handover_code(str(order["_id"]), get_jwt_secret()))


@router.post("/{order_id}/deliver", response_model=OrderOut)
def deliver(order_id: str, payload: DeliverIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    _own_farmer(order, user)
    if order["status"] != "accepted":
        raise _conflict(order, "Only an accepted order can be marked delivered.")
    key = f"handover:{order['_id']}"
    if handover_throttle.is_blocked(key):
        raise HTTPException(status_code=429, detail="Too many wrong codes. Try again in 15 minutes.")
    if not handover_matches(payload.handover_code, str(order["_id"]), get_jwt_secret()):
        handover_throttle.record_failure(key)
        raise HTTPException(status_code=403, detail="The handover code is wrong. Ask the buyer to show the code in their app.")
    handover_throttle.reset(key)
    return _record_delivery(db, order, payload.quantity, payload.note, "farmer", user)


@router.post("/{order_id}/deliver/admin", response_model=OrderOut)
def deliver_for_farmer(order_id: str, payload: AdminDeliverIn, user: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    """Admin records a delivery when the handover code cannot be used (for example the buyer cannot be reached). Logged."""
    order = load_order_for(db, order_id, user)
    if order["status"] != "accepted":
        raise _conflict(order, "Only an accepted order can be marked delivered.")
    result = _record_delivery(db, order, payload.quantity, payload.note, "admin", user)
    log_admin_action(db, user, "deliver_for_farmer", "order", order["_id"], payload.note)
    return result


@router.post("/{order_id}/delivery/confirm", response_model=OrderOut)
def confirm_delivery(order_id: str, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    _own_buyer(order, user)
    ok = update_order(
        db,
        {"_id": order["_id"], "status": "delivered", "delivery.confirmed_at": None, "delivery.disputed": {"$ne": True}},
        {"delivery.confirmed_at": now()},
        history=history_entry("delivery confirmed", "buyer"),
    )
    if not ok:
        raise _conflict(order, "There is no delivery waiting for your confirmation on this order.")
    maybe_complete(db, order["_id"])
    return _changed(order["_id"], db, user)


@router.post("/{order_id}/delivery/dispute", response_model=OrderOut)
def dispute_delivery(order_id: str, payload: DisputeIn, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    _own_buyer(order, user)
    ok = update_order(
        db,
        {"_id": order["_id"], "status": "delivered", "delivery.confirmed_at": None, "delivery.disputed": {"$ne": True}},
        {"delivery.disputed": True, "delivery.dispute_note": payload.note},
        history=history_entry("delivery disputed", "buyer", payload.note),
    )
    if not ok:
        raise _conflict(order, "There is no unconfirmed delivery on this order to dispute.")
    return _changed(order["_id"], db, user)


@router.post("/{order_id}/delivery/resolve", response_model=OrderOut)
def resolve_delivery(order_id: str, payload: ResolveIn, user: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    delivery = order.get("delivery")
    if order["status"] != "delivered" or not delivery or delivery.get("confirmed_at") is not None:
        raise _conflict(order, "This order has no unsettled delivery.")

    old_c = delivery["quantity_c"]
    new_c = to_hundredths(payload.quantity) if payload.quantity is not None else old_c
    if new_c > old_c:
        raise HTTPException(status_code=422, detail="An admin can only lower the delivered quantity, not raise it.")
    new_due = amount_paisa(new_c, order["price_paisa"])
    if new_due < MIN_ORDER_PAISA:
        raise HTTPException(status_code=422, detail="The settled amount must be at least Rs 1.")
    delta = new_due - order["amount_due_paisa"]  # zero or negative

    ok = update_order(
        db,
        {"_id": order["_id"], "status": "delivered", "delivery.confirmed_at": None, "open_paisa": {"$gte": -delta}},
        {
            "amount_due_paisa": new_due,
            "delivery.quantity_c": new_c,
            "delivery.confirmed_at": now(),
            "delivery.disputed": False,
            "delivery.resolution_note": payload.note,
        },
        inc={"balance_paisa": delta, "open_paisa": delta},
        history=history_entry("delivery settled", "admin", payload.note),
    )
    if not ok:
        raise _conflict(order, "The order changed, or recorded payments are more than the settled amount. Void the extra payment first.")
    if new_c != old_c:
        diff = old_c - new_c
        db.listings.update_one(
            {"_id": order["listing_id"]},
            {"$inc": {"sold_c": -diff, "remaining_c": diff}, "$set": {"updated_at": now()}},
        )
    log_admin_action(db, user, "resolve_delivery", "order", order["_id"], payload.note)
    maybe_complete(db, order["_id"])
    return _changed(order["_id"], db, user)
