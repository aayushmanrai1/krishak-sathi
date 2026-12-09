"""Complaints: a farmer or buyer reports a person or a listing; an admin reviews them.

POST /api/complaints                         farmer/buyer: report a person (only one you had an order or offer with)
                                             or a listing (not your own); a reason, and a note for "other"
GET  /api/complaints/mine                    my complaints and whether they were reviewed (the admin's reason is not shown)
GET  /api/admin/complaints?state=open|closed admin: the review list, oldest open first
POST /api/admin/complaints/{id}/action       admin: dismiss | warn | suspend | pause_listing, with a reason (logged)

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.
Rules: app/complaint_rules.py. Called "complaints" so they are not mixed up with crop problem reports.
A warned person sees the warning in Updates (bell), never who reported them.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.audit import log_admin_action
from app.complaint_rules import ADMIN_ACTIONS, action_fits, can_report_person, can_transition, reason_fits, target_kind
from app.complaint_schemas import ComplaintActionIn, ComplaintIn, ComplaintOut, ComplaintPage
from app.database import get_db
from app.deps import require_roles
from app.orders_core import next_code, now, oid

router = APIRouter(prefix="/api", tags=["complaints"])


def _listing_name(listing: dict) -> str:
    crop = listing["crop"].replace("_", " ").capitalize()
    variety = f" ({listing['variety']})" if listing.get("variety") else ""
    return f"{crop}{variety} · {listing['farmer_name']}"


def _had_dealings(db: Database, farmer_id, buyer_id) -> bool:
    pair = {"farmer_id": farmer_id, "buyer_id": buyer_id}
    return db.orders.find_one(pair, {"_id": 1}) is not None or db.offers.find_one(pair, {"_id": 1}) is not None


def to_out(doc: dict, admin_view: bool, db: Database | None = None) -> ComplaintOut:
    out = ComplaintOut(
        id=str(doc["_id"]),
        code=doc["code"],
        target_type=doc["target_type"],
        target_id=str(doc["target_id"]),
        target_name=doc["target_name"],
        target_role=doc.get("target_role"),
        reason=doc["reason"],
        note=doc.get("note"),
        order_code=doc.get("order_code"),
        order_id=str(doc["order_id"]) if doc.get("order_id") else None,
        status=doc["status"],
        created_at=doc["created_at"],
        resolved_at=doc.get("resolved_at"),
    )
    if admin_view:
        out.reporter_name = doc["reporter_name"]
        out.reporter_role = doc["reporter_role"]
        out.target_user_id = str(doc["target_user_id"])
        out.admin_name = doc.get("admin_name")
        out.admin_reason = doc.get("admin_reason")
        if db is not None:
            person = db.users.find_one({"_id": doc["target_user_id"]}, {"status": 1}) or {}
            out.target_user_status = person.get("status")
            out.open_about_same = db.complaints.count_documents({"target_user_id": doc["target_user_id"], "status": "open"})
    return out


@router.post("/complaints", response_model=ComplaintOut, status_code=201)
def make_complaint(payload: ComplaintIn, user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    target_id = oid(payload.target_id, "Person or listing")
    doc = {
        "reporter_id": user["_id"],
        "reporter_name": user["full_name"],
        "reporter_role": user["role"],
        "target_type": payload.target_type,
        "target_id": target_id,
        "reason": payload.reason,
        "note": payload.note,
        "status": "open",
        "is_open": True,
        "created_at": now(),
    }
    if payload.target_type == "user":
        person = db.users.find_one({"_id": target_id})
        if person is None or person["_id"] == user["_id"]:
            raise HTTPException(status_code=404, detail="Person not found.")
        kind = target_kind("user", person.get("role"))
        farmer_id, buyer_id = (user["_id"], person["_id"]) if user["role"] == "farmer" else (person["_id"], user["_id"])
        if not can_report_person(user["role"], person.get("role"), _had_dealings(db, farmer_id, buyer_id)):
            raise HTTPException(status_code=403, detail="You can report only a person you had an order or a price offer with.")
        doc.update(target_name=person["full_name"], target_role=person["role"], target_user_id=person["_id"])
    else:
        listing = db.listings.find_one({"_id": target_id})
        if listing is None or "quantity_c" not in listing or listing["farmer_id"] == user["_id"]:
            raise HTTPException(status_code=404, detail="Listing not found.")
        seen = listing["status"] == "active" or _had_dealings(db, listing["farmer_id"], user["_id"])
        if not seen:
            raise HTTPException(status_code=404, detail="Listing not found.")
        kind = "listing"
        doc.update(target_name=_listing_name(listing), target_role="farmer", target_user_id=listing["farmer_id"])
    if not reason_fits(payload.reason, kind):
        raise HTTPException(status_code=422, detail="This reason does not fit what you are reporting. Choose another reason.")
    if payload.order_id:
        order = db.orders.find_one({"_id": oid(payload.order_id), "$or": [{"farmer_id": user["_id"]}, {"buyer_id": user["_id"]}]})
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found.")
        doc.update(order_id=order["_id"], order_code=order["code"])
    try:
        doc["code"] = next_code(db, "complaints", "CP")
        doc["_id"] = db.complaints.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="You already reported this. The admin will look at it.")
    return to_out(doc, admin_view=False)


@router.get("/complaints/mine", response_model=ComplaintPage)
def my_complaints(
    limit: int = Query(default=20, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("farmer", "buyer")),
    db: Database = Depends(get_db),
):
    query = {"reporter_id": user["_id"]}
    total = db.complaints.count_documents(query)
    docs = db.complaints.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return ComplaintPage(total=total, limit=limit, skip=skip, items=[to_out(d, admin_view=False) for d in docs])


@router.get("/admin/complaints", response_model=ComplaintPage)
def review_list(
    state: str = Query(default="open", pattern="^(open|closed)$"),
    limit: int = Query(default=20, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    query = {"status": "open"} if state == "open" else {"status": {"$ne": "open"}}
    total = db.complaints.count_documents(query)
    order = ("created_at", 1) if state == "open" else ("resolved_at", -1)  # oldest open first; newest decisions first
    docs = db.complaints.find(query).sort(*order).skip(skip).limit(limit)
    return ComplaintPage(total=total, limit=limit, skip=skip, items=[to_out(d, admin_view=True, db=db) for d in docs])


@router.post("/admin/complaints/{complaint_id}/action", response_model=ComplaintOut)
def act_on_complaint(
    complaint_id: str, payload: ComplaintActionIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)
):
    complaint = db.complaints.find_one({"_id": oid(complaint_id, "Complaint")})
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    new_status = ADMIN_ACTIONS[payload.action]
    if not can_transition(complaint["status"], new_status):
        raise HTTPException(status_code=409, detail=f"This complaint was already handled ({complaint['status']}).")
    if not action_fits(payload.action, complaint["target_type"]):
        raise HTTPException(status_code=422, detail="Only a listing can be paused. Choose warn, suspend or dismiss.")

    person_id = complaint["target_user_id"]
    person = db.users.find_one({"_id": person_id}) or {}
    if payload.action == "suspend" and person.get("role") == "admin":
        raise HTTPException(status_code=403, detail="Admin accounts cannot be suspended here.")

    stamp = now()
    ok = db.complaints.update_one(
        {"_id": complaint["_id"], "status": "open"},
        {"$set": {"status": new_status, "is_open": False, "admin_id": admin["_id"], "admin_name": admin["full_name"],
                  "admin_reason": payload.reason, "resolved_at": stamp}},
    ).modified_count
    if not ok:
        raise HTTPException(status_code=409, detail="This complaint changed meanwhile. Reload.")

    detail = f"{complaint['code']}: {payload.reason}"
    if payload.action == "warn":
        db.users.update_one({"_id": person_id}, {"$inc": {"warning_count": 1}})
    elif payload.action == "suspend":  # the same as Users > Suspend; Users > Reactivate undoes it
        db.users.update_one({"_id": person_id, "status": "active"}, {"$set": {"status": "suspended"}})
    elif payload.action == "pause_listing":
        db.listings.update_one({"_id": complaint["target_id"], "status": "active"}, {"$set": {"status": "paused", "updated_at": stamp}})
    target_type, target_id = ("listing", complaint["target_id"]) if complaint["target_type"] == "listing" else ("user", person_id)
    log_admin_action(db, admin, f"complaint_{new_status}", target_type, target_id, detail)
    return to_out(db.complaints.find_one({"_id": complaint["_id"]}), admin_view=True, db=db)
