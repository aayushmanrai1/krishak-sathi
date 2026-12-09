"""Admin tools (admin role only). Every change an admin makes here is written to the activity log.

GET  /api/admin/stats                  platform counts
GET  /api/admin/users                  list users (filter by role, status, name/phone search)
POST /api/admin/users/{id}/status      suspend or reactivate a farmer/buyer (reason required, logged)
GET  /api/admin/orders?issue=          orders needing attention: disputed | unconfirmed | unpaid | accepted
GET  /api/admin/activity               what admins have done

Existing admin actions elsewhere: settle delivery (orders), void payment (payments), hide rating (ratings),
save a market price (prices), act on a complaint (complaints; Proposed, 3 Dec 2026). Not built here: crop problem reports, content moderation, listing removal tools.
Status: PROPOSED (admin role is in the approved scope; these specific tools are my baseline).
"""
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.admin_schemas import (
    ActivityOut,
    ActivityPage,
    AdminUserOut,
    AdminUserPage,
    StatsOut,
    UserStatusChange,
)
from app.audit import log_admin_action
from app.database import get_db
from app.deps import require_roles
from app.order_schemas import OrderPage
from app.orders_core import oid, order_to_out, rupees

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _user_out(d: dict) -> AdminUserOut:
    return AdminUserOut(
        id=str(d["_id"]), role=d["role"], full_name=d["full_name"], phone=d["phone"],
        email=d.get("email"), status=d["status"], warning_count=d.get("warning_count", 0), created_at=d["created_at"],
    )


def _counts(db: Database, collection: str, field: str, match: dict | None = None) -> dict[str, int]:
    rows = db[collection].aggregate([{"$match": match or {}}, {"$group": {"_id": f"${field}", "n": {"$sum": 1}}}])
    return {str(r["_id"]): r["n"] for r in rows}


@router.get("/stats", response_model=StatsOut)
def stats(admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    unpaid = {"status": "delivered", "balance_paisa": {"$gt": 0}}
    outstanding = sum(o["balance_paisa"] for o in db.orders.find(unpaid, {"balance_paisa": 1}))
    return StatsOut(
        users_by_role=_counts(db, "users", "role"),
        suspended_users=db.users.count_documents({"status": "suspended"}),
        listings_by_status=_counts(db, "listings", "status", {"quantity_c": {"$exists": True}}),
        orders_by_status=_counts(db, "orders", "status"),
        deliveries_disputed=db.orders.count_documents({"status": "delivered", "delivery.disputed": True, "delivery.confirmed_at": None}),
        orders_with_unpaid_balance=db.orders.count_documents(unpaid),
        total_outstanding=rupees(outstanding),
        complaints_open=db.complaints.count_documents({"status": "open"}),
    )


@router.get("/users", response_model=AdminUserPage)
def list_users(
    role: str | None = Query(default=None, pattern="^(farmer|buyer|admin)$"),
    status: str | None = Query(default=None, pattern="^(active|suspended)$"),
    q: str | None = Query(default=None, max_length=60, description="Part of a name or phone number"),
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    query: dict = {}
    if role:
        query["role"] = role
    if status:
        query["status"] = status
    if q and q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"full_name": rx}, {"phone": rx}]
    total = db.users.count_documents(query)
    docs = db.users.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return AdminUserPage(total=total, limit=limit, skip=skip, items=[_user_out(d) for d in docs])


@router.post("/users/{user_id}/status", response_model=AdminUserOut)
def change_user_status(
    user_id: str, payload: UserStatusChange, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)
):
    target = db.users.find_one({"_id": oid(user_id, "User")})
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target["role"] == "admin":
        raise HTTPException(status_code=403, detail="Admin accounts cannot be suspended here.")
    if target["status"] == payload.status:
        raise HTTPException(status_code=409, detail=f"This account is already {payload.status}.")
    updated = db.users.find_one_and_update(
        {"_id": target["_id"], "status": target["status"]},
        {"$set": {"status": payload.status}},
        return_document=True,
    )
    if updated is None:
        raise HTTPException(status_code=409, detail="The account changed meanwhile. Reload.")
    log_admin_action(db, admin, f"user_{payload.status}", "user", target["_id"], payload.reason)
    return _user_out(updated)


@router.get("/orders", response_model=OrderPage)
def orders_needing_attention(
    issue: str = Query(pattern="^(disputed|unconfirmed|unpaid|accepted)$", description="disputed | unconfirmed | unpaid | accepted"),
    limit: int = Query(default=20, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    if issue == "disputed":
        query = {"status": "delivered", "delivery.disputed": True, "delivery.confirmed_at": None}
    elif issue == "accepted":  # accepted but not yet delivered (oldest first); the admin can record the delivery
        query = {"status": "accepted"}
    elif issue == "unconfirmed":
        query = {"status": "delivered", "delivery.disputed": {"$ne": True}, "delivery.confirmed_at": None}
    else:  # unpaid
        query = {"status": "delivered", "balance_paisa": {"$gt": 0}}
    total = db.orders.count_documents(query)
    docs = db.orders.find(query).sort("updated_at", 1).skip(skip).limit(limit)  # oldest first
    return OrderPage(total=total, limit=limit, skip=skip, items=[order_to_out(d, admin) for d in docs])


@router.get("/activity", response_model=ActivityPage)
def activity(
    limit: int = Query(default=30, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    total = db.admin_activity.count_documents({})
    docs = list(db.admin_activity.find().sort("created_at", -1).skip(skip).limit(limit))
    labels = _target_labels(db, docs)
    items = [
        ActivityOut(
            id=str(d["_id"]), admin_name=d["admin_name"], action=d["action"], target_type=d["target_type"],
            target_id=str(d["target_id"]), target_label=labels.get((d["target_type"], str(d["target_id"]))),
            detail=d.get("detail"), created_at=d["created_at"],
        )
        for d in docs
    ]
    return ActivityPage(total=total, limit=limit, skip=skip, items=items)


def _target_labels(db: Database, docs: list[dict]) -> dict[tuple[str, str], str]:
    """Readable names for the users, orders and payments in a page of activity (one query per kind).
    Before 24 Nov 2026 the log only showed '(user)', so an admin could not tell who was suspended."""
    ids: dict[str, list] = {"user": [], "order": [], "payment": []}
    for d in docs:
        if d["target_type"] in ids:
            ids[d["target_type"]].append(d["target_id"])
    labels: dict[tuple[str, str], str] = {}
    for u in db.users.find({"_id": {"$in": ids["user"]}}, {"full_name": 1, "phone": 1}):
        labels[("user", str(u["_id"]))] = f"{u['full_name']} ({u['phone']})"
    payments = list(db.payments.find({"_id": {"$in": ids["payment"]}}, {"order_id": 1}))
    order_ids = ids["order"] + [p["order_id"] for p in payments]
    codes = {str(o["_id"]): o.get("code") for o in db.orders.find({"_id": {"$in": order_ids}}, {"code": 1})}
    for order_id in ids["order"]:
        if codes.get(str(order_id)):
            labels[("order", str(order_id))] = codes[str(order_id)]
    for p in payments:
        if codes.get(str(p["order_id"])):
            labels[("payment", str(p["_id"]))] = codes[str(p["order_id"])]
    listing_ids = [d["target_id"] for d in docs if d["target_type"] == "listing"]  # complaints about a listing (3 Dec 2026)
    if listing_ids:
        for li in db.listings.find({"_id": {"$in": listing_ids}}, {"crop": 1, "variety": 1, "farmer_name": 1}):
            crop = li["crop"].replace("_", " ").capitalize() + (f" ({li['variety']})" if li.get("variety") else "")
            labels[("listing", str(li["_id"]))] = f"{crop} · {li['farmer_name']}"
    return labels
