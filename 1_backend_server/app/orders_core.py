"""Helpers shared by the orders, payments and ratings routers."""
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.database import Database

from app.money import amount_paisa, from_hundredths
from app.order_rules import payment_status
from app.order_schemas import DeliveryOut, HistoryOut, OrderOut, PaymentOut

PHONE_VISIBLE_STATUSES = ("accepted", "delivered", "completed")
OPEN_STATUSES = ("requested", "accepted", "delivered")


def now() -> datetime:
    return datetime.now(timezone.utc)


def oid(value: str, what: str = "Order") -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=404, detail=f"{what} not found.")


def rupees(paisa: int) -> float:
    return round(paisa / 100, 2)


def role_in_order(order: dict, user: dict) -> str | None:
    if user["role"] == "admin":
        return "admin"
    if order["buyer_id"] == user["_id"]:
        return "buyer"
    if order["farmer_id"] == user["_id"]:
        return "farmer"
    return None


def load_order_for(db: Database, order_id: str, user: dict) -> dict:
    """Return the order, or 404 (not 403, so strangers cannot learn that an order exists)."""
    order = db.orders.find_one({"_id": oid(order_id)})
    if order is None or role_in_order(order, user) is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


def history_entry(status: str, by_role: str, note: str | None = None) -> dict:
    return {"status": status, "at": now(), "by_role": by_role, "note": note}


def update_order(db: Database, flt: dict, set_: dict, inc: dict | None = None, history: dict | None = None) -> bool:
    """One atomic update. True only if the order matched the filter (so it was still in the expected state)."""
    update: dict = {"$set": {**set_, "updated_at": now()}}
    if inc:
        update["$inc"] = inc
    if history:
        update["$push"] = {"status_history": history}
    return db.orders.update_one(flt, update).modified_count == 1


def reserve_listing_stock(db: Database, listing_id, quantity_c: int) -> bool:
    """Move stock from 'remaining' to 'reserved' in one atomic step. False when not enough is left (or the listing is
    no longer active), so two buyers can never reserve the same kilos."""
    return db.listings.update_one(
        {"_id": listing_id, "status": "active", "remaining_c": {"$gte": quantity_c}},
        {"$inc": {"remaining_c": -quantity_c, "reserved_c": quantity_c}, "$set": {"updated_at": now()}},
    ).modified_count == 1


def release_listing_reservation(db: Database, listing_id, quantity_c: int) -> None:
    """Give reserved stock back to 'remaining' (order rejected or cancelled)."""
    db.listings.update_one(
        {"_id": listing_id, "reserved_c": {"$gte": quantity_c}},
        {"$inc": {"reserved_c": -quantity_c, "remaining_c": quantity_c}, "$set": {"updated_at": now()}},
    )


def next_code(db: Database, counter: str, prefix: str) -> str:
    """Short readable codes: KS1001 for orders, OF1001 for price offers, CP1001 for complaints."""
    doc = db.counters.find_one_and_update(
        {"_id": counter}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"{prefix}{1000 + doc['seq']}"


def next_order_code(db: Database) -> str:
    return next_code(db, "orders", "KS")


def new_order_doc(listing: dict, farmer: dict, buyer: dict, quantity_c: int, price_paisa: int, *, status: str,
                  history: list[dict], needed_by: str | None = None, note: str | None = None,
                  offer: dict | None = None) -> dict:
    """The database record of a new order (without its code and _id). Used by a normal order request (status
    'requested', the listed price) and by an agreed price offer (status 'accepted', the agreed price; 3 Dec 2026)."""
    due = amount_paisa(quantity_c, price_paisa)
    stamp = now()
    doc = {
        "listing_id": listing["_id"],
        "farmer_id": listing["farmer_id"],
        "farmer_name": listing["farmer_name"],
        "farmer_phone": farmer.get("phone"),
        "buyer_id": buyer["_id"],
        "buyer_name": buyer["full_name"],
        "buyer_phone": buyer.get("phone"),
        "crop": listing["crop"],
        "variety": listing.get("variety"),
        "unit": listing["unit"],
        "price_paisa": price_paisa,  # price is frozen at order time
        "quantity_c": quantity_c,
        "amount_due_paisa": due,
        "paid_paisa": 0,
        "pending_paisa": 0,
        "balance_paisa": due,
        "open_paisa": due,
        "status": status,
        "is_open": True,
        "needed_by": needed_by,
        "note": note,
        "reason": None,
        "delivery": None,
        "status_history": history,
        "created_at": stamp,
        "updated_at": stamp,
    }
    if offer is not None:  # bargained: keep the listed price and the offer for the record
        doc["offer_id"] = offer["_id"]
        doc["offer_code"] = offer["code"]
        doc["listed_price_paisa"] = offer["listed_price_paisa"]
    return doc


def maybe_complete(db: Database, order_id) -> bool:
    """Complete the order when: delivered + buyer-accepted (or admin-settled) + fully paid."""
    return update_order(
        db,
        {
            "_id": order_id,
            "status": "delivered",
            "delivery.confirmed_at": {"$ne": None},
            "delivery.disputed": {"$ne": True},
            "balance_paisa": 0,
        },
        {"status": "completed", "is_open": False},
        history=history_entry("completed", "system", "Delivered, accepted and fully paid."),
    )


def order_to_out(doc: dict, viewer: dict) -> OrderOut:
    show_phones = viewer["role"] == "admin" or doc["status"] in PHONE_VISIBLE_STATUSES
    delivery = doc.get("delivery")
    delivery_out = None
    if delivery:
        delivery_out = DeliveryOut(
            quantity=from_hundredths(delivery["quantity_c"]),
            recorded_at=delivery["recorded_at"],
            confirmed_at=delivery.get("confirmed_at"),
            disputed=bool(delivery.get("disputed")),
            dispute_note=delivery.get("dispute_note"),
            resolution_note=delivery.get("resolution_note"),
        )
    due, paid = doc["amount_due_paisa"], doc["paid_paisa"]
    return OrderOut(
        id=str(doc["_id"]),
        code=doc["code"],
        listing_id=str(doc["listing_id"]),
        farmer_id=str(doc["farmer_id"]),
        farmer_name=doc["farmer_name"],
        buyer_id=str(doc["buyer_id"]),
        buyer_name=doc["buyer_name"],
        farmer_phone=doc.get("farmer_phone") if show_phones else None,
        buyer_phone=doc.get("buyer_phone") if show_phones else None,
        crop=doc["crop"],
        variety=doc.get("variety"),
        unit=doc["unit"],
        price_per_unit=rupees(doc["price_paisa"]),
        quantity=from_hundredths(doc["quantity_c"]),
        delivered_quantity=from_hundredths(delivery["quantity_c"]) if delivery else None,
        amount_due=rupees(due),
        paid=rupees(paid),
        awaiting_confirmation=rupees(doc["pending_paisa"]),
        balance=rupees(doc["balance_paisa"]),
        payment_status=payment_status(doc["status"], due, paid),
        status=doc["status"],
        needed_by=doc.get("needed_by"),
        note=doc.get("note"),
        reason=doc.get("reason"),
        listed_price_per_unit=rupees(doc["listed_price_paisa"]) if doc.get("listed_price_paisa") is not None else None,
        offer_code=doc.get("offer_code"),
        delivery=delivery_out,
        history=[HistoryOut(**h) for h in doc.get("status_history", [])],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def payment_to_out(doc: dict) -> PaymentOut:
    return PaymentOut(
        id=str(doc["_id"]),
        order_id=str(doc["order_id"]),
        order_code=doc["order_code"],
        recorded_by_role=doc["recorded_by_role"],
        amount=rupees(doc["amount_paisa"]),
        method=doc["method"],
        paid_on=doc["paid_on"],
        reference=doc.get("reference"),
        note=doc.get("note"),
        status=doc["status"],
        reason=doc.get("reason"),
        created_at=doc["created_at"],
        resolved_at=doc.get("resolved_at"),
    )
