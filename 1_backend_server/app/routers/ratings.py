"""Ratings after an order.

POST /api/orders/{id}/rating         farmer: rate the buyer after delivery (Baseline)
                                     buyer: rate the farmer after confirming the vegetables arrived (Proposed, 3 Dec 2026)
                                     Once per side per order.
GET  /api/buyers/{id}/reputation     farmer or admin (or the buyer themself): summary + a few anonymous comments
GET  /api/farmers/{id}/reputation    anyone logged in: what buyers said about a farmer (Proposed, 3 Dec 2026)
POST /api/ratings/{id}/hide          admin: hide an unfair or abusive rating (logged)

Who may rate when: app/rating_rules.py. Buyers rating farmers was added at the student's request on 3 Dec 2026 and
needs the supervisor's approval (it was not in the approved scope before).
"""
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.order_schemas import CommentOut, FarmerReputationOut, RatingIn, RatingOut, ReputationOut, RequiredReasonIn
from app.orders_core import load_order_for, now, oid
from app.rating_rules import rating_block_reason, side_in_order

router = APIRouter(prefix="/api", tags=["ratings"])


@router.post("/orders/{order_id}/rating", response_model=RatingOut, status_code=201)
def rate_other_side(order_id: str, payload: RatingIn, user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    side = side_in_order(order, user["_id"])
    if side is None:
        raise HTTPException(status_code=403, detail="Only the farmer or the buyer of this order can rate it.")
    reason = rating_block_reason(order, side)
    if reason:
        raise HTTPException(status_code=409, detail=reason)
    doc = {
        "order_id": order["_id"],
        "rater_id": user["_id"],
        "rater_role": side,
        "ratee_id": order["buyer_id"] if side == "farmer" else order["farmer_id"],
        "ratee_role": "buyer" if side == "farmer" else "farmer",
        "stars": payload.stars,
        "comment": payload.comment,
        "hidden": False,
        "created_at": now(),
    }
    try:
        doc["_id"] = db.ratings.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="You have already rated this order.")
    return RatingOut(id=str(doc["_id"]), order_id=str(order["_id"]), stars=doc["stars"], comment=doc["comment"], created_at=doc["created_at"])


def _summary(db: Database, ratee_id) -> tuple[float | None, int, list[CommentOut]]:
    agg = list(
        db.ratings.aggregate(
            [
                {"$match": {"ratee_id": ratee_id, "hidden": False}},
                {"$group": {"_id": None, "avg": {"$avg": "$stars"}, "count": {"$sum": 1}}},
            ]
        )
    )
    count = agg[0]["count"] if agg else 0
    average = round(agg[0]["avg"], 2) if agg else None
    comments = db.ratings.find({"ratee_id": ratee_id, "hidden": False, "comment": {"$ne": None}}).sort("created_at", -1).limit(5)
    return average, count, [CommentOut(stars=c["stars"], comment=c["comment"], created_at=c["created_at"]) for c in comments]


@router.get("/buyers/{buyer_id}/reputation", response_model=ReputationOut)
def reputation(buyer_id: str, user: dict = Depends(require_roles("farmer", "admin", "buyer")), db: Database = Depends(get_db)):
    bid = oid(buyer_id, "Buyer")
    if user["role"] == "buyer" and user["_id"] != bid:
        raise HTTPException(status_code=403, detail="You can only see your own reputation.")
    buyer = db.users.find_one({"_id": bid, "role": "buyer"})
    if buyer is None:
        raise HTTPException(status_code=404, detail="Buyer not found.")

    average, count, comments = _summary(db, bid)
    return ReputationOut(
        buyer_id=str(bid),
        buyer_name=buyer["full_name"],
        average_stars=average,
        ratings_count=count,
        orders_completed=db.orders.count_documents({"buyer_id": bid, "status": "completed"}),
        orders_with_unpaid_balance=db.orders.count_documents({"buyer_id": bid, "status": "delivered", "balance_paisa": {"$gt": 0}}),
        recent_comments=comments,
    )


@router.get("/farmers/{farmer_id}/reputation", response_model=FarmerReputationOut)
def farmer_reputation(farmer_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    """What buyers said about a farmer, so buyers can choose good farmers (Proposed, 3 Dec 2026). No buyer names."""
    fid = oid(farmer_id, "Farmer")
    farmer = db.users.find_one({"_id": fid, "role": "farmer"})
    if farmer is None:
        raise HTTPException(status_code=404, detail="Farmer not found.")
    average, count, comments = _summary(db, fid)
    return FarmerReputationOut(
        farmer_id=str(fid),
        farmer_name=farmer["full_name"],
        average_stars=average,
        ratings_count=count,
        orders_completed=db.orders.count_documents({"farmer_id": fid, "status": "completed"}),
        recent_comments=comments,
    )


@router.post("/ratings/{rating_id}/hide")
def hide_rating(rating_id: str, payload: RequiredReasonIn, user: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    res = db.ratings.update_one({"_id": oid(rating_id, "Rating"), "hidden": False}, {"$set": {"hidden": True}})
    if res.modified_count != 1:
        raise HTTPException(status_code=404, detail="Rating not found or already hidden.")
    log_admin_action(db, user, "hide_rating", "rating", oid(rating_id), payload.reason)
    return {"hidden": True}
