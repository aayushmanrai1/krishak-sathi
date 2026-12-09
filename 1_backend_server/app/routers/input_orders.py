"""Farm-input order REQUESTS: a farmer asks a shop from the input-shop directory for seed, compost, fertilizer ...

STATUS: PROPOSED (added 25 Nov 2026). Rules: app/input_order_rules.py. No prices, no money.
  POST /api/input-orders                        farmer sends a request to an active shop
  GET  /api/input-orders                        farmer: own requests; admin: all (filter by status)
  POST /api/input-orders/{id}/cancel            farmer withdraws (only before the shop has it ready)
  POST /api/admin/input-orders/{id}/status      admin: forwarded / ready / collected / not_available / cancelled (logged)
Shops have no accounts, so the admin passes requests on by phone. Every admin change goes to admin_activity.
"""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument
from pymongo.database import Database

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.input_order_rules import admin_can_set, farmer_can_cancel, needs_reason
from app.input_order_schemas import (
    InputCancelIn, InputOrderIn, InputOrderOut, InputOrderPage, InputOrderStatus, InputOrderStatusIn,
)
from app.orders_core import oid

router = APIRouter(prefix="/api", tags=["input-orders"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def next_input_code(db: Database) -> str:
    doc = db.counters.find_one_and_update(
        {"_id": "input_orders"}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"IN{1000 + doc['seq']}"


def _out(d: dict, for_admin: bool) -> InputOrderOut:
    return InputOrderOut(
        id=str(d["_id"]), code=d["code"], farmer_id=str(d["farmer_id"]), farmer_name=d["farmer_name"],
        farmer_phone=d.get("farmer_phone") if for_admin else None, shop_id=str(d["shop_id"]), shop_name=d["shop_name"],
        shop_district=d["shop_district"], shop_phone=d.get("shop_phone"), items=d["items"],
        pickup_by=date.fromisoformat(d["pickup_by"]) if d.get("pickup_by") else None, note=d.get("note"),
        status=d["status"], status_note=d.get("status_note"), history=d.get("history", []),
        created_at=d["created_at"], updated_at=d["updated_at"],
    )


@router.post("/input-orders", response_model=InputOrderOut, status_code=201)
def create_input_order(payload: InputOrderIn, farmer: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    shop = db.input_shops.find_one({"_id": oid(payload.shop_id, "Shop")})
    if shop is None or not shop.get("active"):
        raise HTTPException(status_code=404, detail="Shop not found.")
    open_count = db.input_orders.count_documents({"farmer_id": farmer["_id"], "status": {"$in": ["requested", "forwarded", "ready"]}})
    if open_count >= 10:
        raise HTTPException(status_code=409, detail="You already have 10 open input requests. Wait for some to finish first.")
    stamp = _now()
    doc = {
        "code": next_input_code(db), "farmer_id": farmer["_id"], "farmer_name": farmer["full_name"],
        "farmer_phone": farmer.get("phone"), "shop_id": shop["_id"], "shop_name": shop["name"],
        "shop_district": shop["district"], "shop_phone": shop.get("phone"),
        "items": [i.model_dump() for i in payload.items],
        "pickup_by": payload.pickup_by.isoformat() if payload.pickup_by else None, "note": payload.note,
        "status": "requested", "status_note": None,
        "history": [{"status": "requested", "at": stamp, "by": "farmer", "note": None}],
        "created_at": stamp, "updated_at": stamp,
    }
    doc["_id"] = db.input_orders.insert_one(doc).inserted_id
    return _out(doc, for_admin=False)


@router.get("/input-orders", response_model=InputOrderPage)
def list_input_orders(
    status: InputOrderStatus | None = None,
    limit: int = Query(default=30, ge=1, le=100),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    if user["role"] not in ("farmer", "admin"):
        raise HTTPException(status_code=403, detail="Only farmers and admins use input requests.")
    query: dict = {} if user["role"] == "admin" else {"farmer_id": user["_id"]}
    if status:
        query["status"] = status
    docs = db.input_orders.find(query).sort("created_at", -1).limit(limit)
    return InputOrderPage(
        total=db.input_orders.count_documents(query), items=[_out(d, user["role"] == "admin") for d in docs]
    )


@router.post("/input-orders/{order_id}/cancel", response_model=InputOrderOut)
def cancel_input_order(order_id: str, payload: InputCancelIn, farmer: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    doc = db.input_orders.find_one({"_id": oid(order_id, "Request"), "farmer_id": farmer["_id"]})
    if doc is None:
        raise HTTPException(status_code=404, detail="Request not found.")
    if not farmer_can_cancel(doc["status"]):
        raise HTTPException(status_code=409, detail="This request can no longer be cancelled here. Please call the shop.")
    stamp = _now()
    updated = db.input_orders.find_one_and_update(
        {"_id": doc["_id"], "status": doc["status"]},  # nobody changed it in the meantime
        {"$set": {"status": "cancelled", "status_note": payload.reason, "updated_at": stamp},
         "$push": {"history": {"status": "cancelled", "at": stamp, "by": "farmer", "note": payload.reason}}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise HTTPException(status_code=409, detail="The request changed in the meantime. Please refresh.")
    return _out(updated, for_admin=False)


@router.post("/admin/input-orders/{order_id}/status", response_model=InputOrderOut)
def set_input_order_status(order_id: str, payload: InputOrderStatusIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = db.input_orders.find_one({"_id": oid(order_id, "Request")})
    if doc is None:
        raise HTTPException(status_code=404, detail="Request not found.")
    if not admin_can_set(doc["status"], payload.status):
        raise HTTPException(status_code=409, detail=f"A request that is '{doc['status']}' cannot become '{payload.status}'.")
    note = (payload.note or "").strip() or None
    if needs_reason(payload.status) and not note:
        raise HTTPException(status_code=422, detail="Please write a short reason the farmer can read.")
    stamp = _now()
    updated = db.input_orders.find_one_and_update(
        {"_id": doc["_id"], "status": doc["status"]},
        {"$set": {"status": payload.status, "status_note": note, "updated_at": stamp},
         "$push": {"history": {"status": payload.status, "at": stamp, "by": "admin", "note": note}}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise HTTPException(status_code=409, detail="The request changed in the meantime. Please refresh.")
    log_admin_action(db, admin, f"input_order_{payload.status}", "input_order", doc["_id"], f"{doc['code']}: {note or ''}".strip(": "))
    return _out(updated, for_admin=True)
