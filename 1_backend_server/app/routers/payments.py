"""Payment RECORDS for orders. Krishak Sathi does NOT move money; it keeps an honest ledger.

Three different ideas (kept separate on purpose):
  RECORD   someone writes down that money was paid (cash, bank transfer, eSewa/Khalti outside this app).
  VERIFY   the person who RECEIVED the money (the farmer) confirms it. Only confirmed payments reduce the balance.
  PROCESS  actually moving money online. NOT built; needs a payment provider and is outside the approved scope.

POST /api/orders/{id}/payments     buyer: record a payment ("recorded", waits for the farmer)
                                   farmer: record money received ("confirmed" at once)
GET  /api/orders/{id}/payments     the order's payment records (farmer, buyer, admin)
POST /api/payments/{id}/confirm    farmer: "yes, I received this"
POST /api/payments/{id}/reject     farmer: "no, I did not receive this" (reason required)
POST /api/payments/{id}/void       buyer: withdraw own unconfirmed record; admin: cancel any record (reason, logged)
"""
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.money import to_hundredths
from app.order_rules import can_payment_transition, can_record_payment
from app.order_schemas import PaymentCreate, PaymentOut, ReasonIn, RequiredReasonIn
from app.orders_core import load_order_for, maybe_complete, now, oid, payment_to_out

router = APIRouter(prefix="/api", tags=["payments"])


def _load_payment(db: Database, payment_id: str) -> dict:
    doc = db.payments.find_one({"_id": oid(payment_id, "Payment")})
    if doc is None:
        raise HTTPException(status_code=404, detail="Payment not found.")
    return doc


def _set_payment(db: Database, payment: dict, expected: str, new: str, user: dict, reason: str | None) -> bool:
    return (
        db.payments.update_one(
            {"_id": payment["_id"], "status": expected},
            {"$set": {"status": new, "reason": reason, "resolved_at": now(), "resolved_by": user["_id"]}},
        ).modified_count
        == 1
    )


@router.post("/orders/{order_id}/payments", response_model=PaymentOut, status_code=201)
def record_payment(
    order_id: str,
    payload: PaymentCreate,
    user: dict = Depends(require_roles("buyer", "farmer")),
    db: Database = Depends(get_db),
):
    order = load_order_for(db, order_id, user)
    role = "buyer" if order["buyer_id"] == user["_id"] else "farmer"
    if not can_record_payment(order["status"]):
        raise HTTPException(status_code=409, detail="Payments can be recorded only on accepted or delivered orders.")

    amount = to_hundredths(payload.amount)  # rupees -> paisa
    confirmed = role == "farmer"  # the receiver writing it down is itself the confirmation
    inc = {"paid_paisa": amount, "balance_paisa": -amount, "open_paisa": -amount} if confirmed else {"pending_paisa": amount, "open_paisa": -amount}

    stamp = now()
    # open_paisa = still unpaid and not yet claimed. This one step makes overpayment impossible.
    ok = db.orders.update_one(
        {"_id": order["_id"], "status": {"$in": ["accepted", "delivered"]}, "open_paisa": {"$gte": amount}},
        {"$inc": inc, "$set": {"updated_at": stamp}},
    ).modified_count
    if ok != 1:
        raise HTTPException(
            status_code=409,
            detail="This is more than what is still unpaid on the order, or the order changed. Reload and check the balance.",
        )

    doc = {
        "order_id": order["_id"],
        "order_code": order["code"],
        "farmer_id": order["farmer_id"],
        "buyer_id": order["buyer_id"],
        "recorded_by": user["_id"],
        "recorded_by_role": role,
        "amount_paisa": amount,
        "method": payload.method,
        "paid_on": payload.paid_on or stamp.date().isoformat(),
        "reference": payload.reference,
        "note": payload.note,
        "status": "confirmed" if confirmed else "recorded",
        "reason": None,
        "created_at": stamp,
        "resolved_at": stamp if confirmed else None,
        "resolved_by": user["_id"] if confirmed else None,
    }
    try:
        doc["_id"] = db.payments.insert_one(doc).inserted_id
    except Exception:
        db.orders.update_one({"_id": order["_id"]}, {"$inc": {k: -v for k, v in inc.items()}})
        raise
    if confirmed:
        maybe_complete(db, order["_id"])
    return payment_to_out(doc)


@router.get("/orders/{order_id}/payments", response_model=list[PaymentOut])
def list_payments(order_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    docs = db.payments.find({"order_id": order["_id"]}).sort("created_at", 1)
    return [payment_to_out(d) for d in docs]


@router.post("/payments/{payment_id}/confirm", response_model=PaymentOut)
def confirm_payment(payment_id: str, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    payment = _load_payment(db, payment_id)
    if payment["farmer_id"] != user["_id"]:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if not can_payment_transition(payment["status"], "confirmed"):
        raise HTTPException(status_code=409, detail=f"A {payment['status']} payment cannot be confirmed.")
    if not _set_payment(db, payment, "recorded", "confirmed", user, None):
        raise HTTPException(status_code=409, detail="This payment changed meanwhile. Reload.")
    a = payment["amount_paisa"]
    db.orders.update_one(
        {"_id": payment["order_id"]},
        {"$inc": {"pending_paisa": -a, "paid_paisa": a, "balance_paisa": -a}, "$set": {"updated_at": now()}},
    )
    maybe_complete(db, payment["order_id"])
    return payment_to_out(db.payments.find_one({"_id": payment["_id"]}))


@router.post("/payments/{payment_id}/reject", response_model=PaymentOut)
def reject_payment(
    payment_id: str, payload: RequiredReasonIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)
):
    payment = _load_payment(db, payment_id)
    if payment["farmer_id"] != user["_id"]:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if not can_payment_transition(payment["status"], "rejected"):
        raise HTTPException(status_code=409, detail=f"A {payment['status']} payment cannot be rejected.")
    if not _set_payment(db, payment, "recorded", "rejected", user, payload.reason):
        raise HTTPException(status_code=409, detail="This payment changed meanwhile. Reload.")
    a = payment["amount_paisa"]
    db.orders.update_one(
        {"_id": payment["order_id"]},
        {"$inc": {"pending_paisa": -a, "open_paisa": a}, "$set": {"updated_at": now()}},
    )
    return payment_to_out(db.payments.find_one({"_id": payment["_id"]}))


@router.post("/payments/{payment_id}/void", response_model=PaymentOut)
def void_payment(
    payment_id: str, payload: ReasonIn, user: dict = Depends(require_roles("buyer", "admin")), db: Database = Depends(get_db)
):
    payment = _load_payment(db, payment_id)
    a = payment["amount_paisa"]
    status = payment["status"]
    if not can_payment_transition(status, "voided"):
        raise HTTPException(status_code=409, detail=f"A {status} payment cannot be voided.")

    if user["role"] == "buyer":
        # A buyer may only withdraw a record they made themselves that the farmer has not answered yet.
        if payment["recorded_by"] != user["_id"] or status != "recorded":
            raise HTTPException(status_code=404, detail="Payment not found.")
    else:
        if not payload.reason or len(payload.reason) < 3:
            raise HTTPException(status_code=422, detail="An admin must give a reason to void a payment.")

    if not _set_payment(db, payment, status, "voided", user, payload.reason):
        raise HTTPException(status_code=409, detail="This payment changed meanwhile. Reload.")

    if status == "recorded":
        order_update = {"$inc": {"pending_paisa": -a, "open_paisa": a}, "$set": {"updated_at": now()}}
        flt = {"_id": payment["order_id"]}
    else:  # a confirmed payment (admin only): money was counted as paid, now it is not
        order_update = {"$inc": {"paid_paisa": -a, "balance_paisa": a, "open_paisa": a}, "$set": {"updated_at": now()}}
        flt = {"_id": payment["order_id"], "status": {"$ne": "completed"}}
    if db.orders.update_one(flt, order_update).modified_count != 1:
        # Put the payment back exactly as it was.
        db.payments.update_one({"_id": payment["_id"]}, {"$set": {"status": status, "reason": None, "resolved_at": None}})
        raise HTTPException(status_code=409, detail="A payment on a completed order cannot be voided.")

    if user["role"] == "admin":
        log_admin_action(db, user, "void_payment", "payment", payment["_id"], payload.reason)
    return payment_to_out(db.payments.find_one({"_id": payment["_id"]}))
