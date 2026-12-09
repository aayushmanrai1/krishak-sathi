"""Updates (PROPOSED): what the other side did on my orders and payments; since 3 Dec 2026 also price offers,
warnings from the admin and the result of my complaints.

GET  /api/notifications        farmer or buyer: recent updates + how many are new since last opened
POST /api/notifications/seen   mark everything as seen
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from pymongo.database import Database

from app.database import get_db
from app.deps import require_roles
from app.feed import MAX_AGE_DAYS, build_feed, count_unread

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


class UpdateOut(BaseModel):
    kind: str
    at: datetime
    order_id: str
    order_code: str
    crop: str
    other_name: str
    by_role: str | None = None
    note: str | None = None
    amount: float | None = None
    unit: str | None = None  # price offers only ('kg', ...), so the text can say "per kg" (3 Dec 2026)
    quick: str | None = None  # messages only: key of a ready-made message, shown in the reader's language (3 Dec 2026)


class FeedOut(BaseModel):
    unread: int
    items: list[UpdateOut]


@router.get("", response_model=FeedOut)
def my_updates(user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    role = user["role"]
    key = "farmer_id" if role == "farmer" else "buyer_id"
    orders = list(db.orders.find({key: user["_id"]}).sort("updated_at", -1).limit(100))
    payments = list(db.payments.find({"order_id": {"$in": [o["_id"] for o in orders]}})) if orders else []
    inputs = list(db.input_orders.find({"farmer_id": user["_id"]}).sort("updated_at", -1).limit(50)) if role == "farmer" else []
    # 3 Dec 2026 (Proposed): price offers, my complaints the admin handled, and admin actions about me
    offers = list(db.offers.find({key: user["_id"]}).sort("updated_at", -1).limit(50))
    mine = list(db.complaints.find({"reporter_id": user["_id"], "status": {"$ne": "open"}}).sort("resolved_at", -1).limit(20))
    about_me = list(db.complaints.find({"target_user_id": user["_id"], "status": {"$in": ["warned", "listing_paused"]}})
                    .sort("resolved_at", -1).limit(20))
    # Messages on my orders from the other side (Proposed, 3 Dec 2026); build_feed keeps the newest one per order.
    messages = list(db.order_messages.find({"order_id": {"$in": [o["_id"] for o in orders]}, "by_role": {"$ne": role}})
                    .sort("created_at", -1).limit(200)) if orders else []
    # Calls in the app that rang for me (Proposed, 3-4 Dec 2026); build_feed keeps the ones I did not pick up.
    calls = list(db.calls.find({"callee_id": user["_id"], "status": {"$in": ["ringing", "missed", "cancelled"]}})
                 .sort("created_at", -1).limit(30))
    items = build_feed(user, role, orders, payments, datetime.now(timezone.utc), inputs, offers, mine, about_me, messages,
                       calls)
    return FeedOut(unread=count_unread(items, user.get("notif_seen_at")), items=[UpdateOut(**i) for i in items])


@router.post("/seen")
def mark_seen(user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    db.users.update_one({"_id": user["_id"]}, {"$set": {"notif_seen_at": datetime.now(timezone.utc)}})
    return {"ok": True}
