"""Messages on an order between the farmer and the buyer (shop owner).

GET  /api/orders/{order_id}/messages   farmer/buyer of the order: the messages, oldest first, and whether I may write;
                                       admin: only when someone reported a problem about this order (logged)
POST /api/orders/{order_id}/messages   farmer/buyer: a ready-made message {"quick": "call_me"} or a typed one {"text": ...}

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.
Rules: app/message_rules.py. Nothing leaves the app (no WhatsApp/Viber); the Call button stays the main way to talk.
"""
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.audit import log_admin_action
from app.database import get_db
from app.deps import require_roles
from app.message_rules import (
    MAX_PER_ORDER,
    QUICK_REPLIES,
    TEXT_MAX,
    MessageError,
    admin_may_read,
    can_write,
    check_message,
)
from app.message_schemas import MessageIn, MessageOut, MessagePage
from app.orders_core import load_order_for, now, role_in_order

router = APIRouter(prefix="/api", tags=["messages"])


def _out(doc: dict, me: dict) -> MessageOut:
    return MessageOut(id=str(doc["_id"]), by_role=doc["by_role"], by_name=doc["by_name"], quick=doc.get("quick"),
                      text=doc.get("text"), at=doc["created_at"], mine=doc["sender_id"] == me["_id"])


@router.get("/orders/{order_id}/messages", response_model=MessagePage)
def list_messages(order_id: str, user: dict = Depends(require_roles("farmer", "buyer", "admin")),
                  db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    role = role_in_order(order, user)
    if role == "admin":
        reported = db.complaints.find_one({"order_id": order["_id"]}, {"_id": 1}) is not None
        if not admin_may_read(reported):
            raise HTTPException(status_code=403, detail="The admin can read messages only for an order someone reported.")
        log_admin_action(db, user, "order_messages_read", "order", order["_id"], f"Read the messages of order {order['code']}")
    docs = list(db.order_messages.find({"order_id": order["_id"]}).sort("created_at", 1).limit(MAX_PER_ORDER))
    return MessagePage(items=[_out(d, user) for d in docs], can_write=can_write(order["status"], role),
                       quick_replies=list(QUICK_REPLIES.get(role, ())), max_messages=MAX_PER_ORDER, text_max=TEXT_MAX)


@router.post("/orders/{order_id}/messages", response_model=MessageOut, status_code=201)
def send_message(order_id: str, payload: MessageIn, user: dict = Depends(require_roles("farmer", "buyer")),
                 db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    role = role_in_order(order, user)
    if not can_write(order["status"], role):
        raise HTTPException(status_code=409, detail="Messages can be sent only after the farmer accepts the order and "
                                                    "until the delivery is confirmed.")
    try:
        quick, text = check_message(role, payload.quick, payload.text)
    except MessageError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if db.order_messages.count_documents({"order_id": order["_id"]}) >= MAX_PER_ORDER:
        raise HTTPException(status_code=409, detail=f"This order already has {MAX_PER_ORDER} messages. Please call instead.")
    doc = {"order_id": order["_id"], "sender_id": user["_id"], "by_role": role, "by_name": user["full_name"],
           "quick": quick, "text": text, "created_at": now()}
    doc["_id"] = db.order_messages.insert_one(doc).inserted_id
    return _out(doc, user)
