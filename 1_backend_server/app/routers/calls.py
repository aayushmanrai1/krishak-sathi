"""Calls inside the app between the farmer and the buyer of an order (WebRTC; the backend only passes on the setup).

GET  /api/calls/config                  farmer/buyer: helper servers for the phones (empty = same Wi-Fi only)
POST /api/orders/{order_id}/calls       farmer/buyer of the order: start a call with my offer {"sdp": ...}
GET  /api/calls/incoming                farmer/buyer: a call ringing for me right now, if any (the app asks every few s)
GET  /api/calls/{call_id}               caller/callee: the call now (also "I am still here" during a call)
POST /api/calls/{call_id}/answer        callee: pick up, with my answer {"sdp": ...}
POST /api/calls/{call_id}/decline       callee: do not pick up
POST /api/calls/{call_id}/end           either: hang up (cancels the call if it is still ringing)

Status: Proposed (3-4 Dec 2026, the student's request; needs supervisor approval). Implemented.
Rules: app/call_rules.py. No voice passes through or is stored on the server; the admin has no access to calls.
"""
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.call_rules import (
    ACTIVE,
    RING_SECONDS,
    CallError,
    can_call,
    check_sdp,
    next_status,
    settle,
)
from app.call_schemas import CallConfigOut, CallOut, CallSdpIn, IceServer, IncomingOut
from app.config import get_settings
from app.database import get_db
from app.deps import require_roles
from app.orders_core import load_order_for, now, oid, role_in_order

router = APIRouter(prefix="/api", tags=["calls"])
CHECK_IN_SECONDS = 3


def _side(call: dict, user: dict) -> str | None:
    if call["caller_id"] == user["_id"]:
        return "caller"
    if call["callee_id"] == user["_id"]:
        return "callee"
    return None


def _out(call: dict, user: dict) -> CallOut:
    caller = _side(call, user) == "caller"
    sdp = None
    if call["status"] == "ringing" and not caller:
        sdp = call.get("offer_sdp")
    elif call["status"] == "answered" and caller:
        sdp = call.get("answer_sdp")
    return CallOut(id=str(call["_id"]), order_id=str(call["order_id"]), order_code=call["order_code"], crop=call["crop"],
                   other_name=call["callee_name"] if caller else call["caller_name"], i_am_caller=caller,
                   status=call["status"], sdp=sdp, created_at=call["created_at"], answered_at=call.get("answered_at"),
                   ended_at=call.get("ended_at"))


def _finish(db: Database, call: dict, status: str, from_status: str) -> bool:
    """Move an active call to a finished status and blank its setup texts (they hold network addresses)."""
    changed = db.calls.update_one({"_id": call["_id"], "status": from_status},
                                  {"$set": {"status": status, "ended_at": now(), "offer_sdp": None, "answer_sdp": None}})
    if changed.modified_count:
        call.update(status=status, offer_sdp=None, answer_sdp=None)
    return bool(changed.modified_count)


def _settled(db: Database, call: dict) -> dict:
    """The call with any timeout applied (missed, lost, ended)."""
    late = settle(call, now())
    if late is not None:
        _finish(db, call, late, call["status"])
        if call["status"] != late:  # someone else changed it at the same moment: read it again
            call = db.calls.find_one({"_id": call["_id"]}) or call
    return call


def _load(db: Database, call_id: str, user: dict) -> tuple[dict, str]:
    call = db.calls.find_one({"_id": oid(call_id, "Call")})
    side = _side(call, user) if call else None
    if call is None or side is None:
        raise HTTPException(status_code=404, detail="Call not found.")
    return _settled(db, call), side


def _busy(db: Database, person_id: ObjectId) -> bool:
    for c in db.calls.find({"status": {"$in": list(ACTIVE)}, "caller_id": person_id}):
        if _settled(db, c)["status"] in ACTIVE:
            return True
    for c in db.calls.find({"status": {"$in": list(ACTIVE)}, "callee_id": person_id}):
        if _settled(db, c)["status"] in ACTIVE:
            return True
    return False


@router.get("/calls/config", response_model=CallConfigOut)
def call_config(user: dict = Depends(require_roles("farmer", "buyer"))):
    s = get_settings()
    servers = []
    stun = [u.strip() for u in s.call_stun_urls.split(",") if u.strip()]
    if stun:
        servers.append(IceServer(urls=stun))
    if s.call_turn_url.strip():
        servers.append(IceServer(urls=[s.call_turn_url.strip()], username=s.call_turn_username or None,
                                 credential=s.call_turn_password or None))
    return CallConfigOut(ice_servers=servers, ring_seconds=RING_SECONDS, check_in_seconds=CHECK_IN_SECONDS)


@router.post("/orders/{order_id}/calls", response_model=CallOut, status_code=201)
def start_call(order_id: str, payload: CallSdpIn, user: dict = Depends(require_roles("farmer", "buyer")),
               db: Database = Depends(get_db)):
    order = load_order_for(db, order_id, user)
    role = role_in_order(order, user)
    if not can_call(order["status"], role):
        raise HTTPException(status_code=409, detail="Calls in the app are possible only after the farmer accepts the "
                                                    "order and until the delivery is confirmed.")
    try:
        sdp = check_sdp(payload.sdp)
    except CallError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    other_id = order["buyer_id"] if role == "farmer" else order["farmer_id"]
    if _busy(db, user["_id"]):
        raise HTTPException(status_code=409, detail="You are already in a call. End it first.")
    if _busy(db, other_id):
        raise HTTPException(status_code=409, detail="The other person is on another call. Please try again later.")
    t = now()
    doc = {"_id": ObjectId(), "order_id": order["_id"], "order_code": order["code"], "crop": order["crop"],
           "caller_id": user["_id"], "caller_role": role, "caller_name": user["full_name"],
           "callee_id": other_id, "callee_name": order["buyer_name"] if role == "farmer" else order["farmer_name"],
           "status": "ringing", "offer_sdp": sdp, "answer_sdp": None, "created_at": t, "seen_caller": t}
    db.calls.insert_one(doc)
    return _out(doc, user)


@router.get("/calls/incoming", response_model=IncomingOut)
def incoming_call(user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    for call in db.calls.find({"callee_id": user["_id"], "status": "ringing"}).sort("created_at", -1).limit(5):
        call = _settled(db, call)
        if call["status"] == "ringing":
            return IncomingOut(call=_out(call, user))
    return IncomingOut(call=None)


@router.get("/calls/{call_id}", response_model=CallOut)
def get_call(call_id: str, user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    call, side = _load(db, call_id, user)
    if call["status"] in ACTIVE:  # "I am still here"
        t = now()
        db.calls.update_one({"_id": call["_id"]}, {"$set": {f"seen_{side}": t}})
        call[f"seen_{side}"] = t
    return _out(call, user)


def _step(db: Database, call_id: str, user: dict, action: str, sdp: str | None = None) -> CallOut:
    call, side = _load(db, call_id, user)
    try:
        new = next_status(call["status"], action, side)
    except CallError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    answer = None
    if action == "answer":
        try:
            answer = check_sdp(sdp)
        except CallError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
    if new == "answered":
        t = now()
        changed = db.calls.update_one({"_id": call["_id"], "status": "ringing"},
                                      {"$set": {"status": "answered", "answer_sdp": answer, "answered_at": t,
                                                "seen_caller": t, "seen_callee": t}})
        if not changed.modified_count:
            raise HTTPException(status_code=409, detail="The call has already ended.")
        call.update(status="answered", answer_sdp=answer, answered_at=t)
    elif not _finish(db, call, new, call["status"]):
        call = db.calls.find_one({"_id": call["_id"]}) or call  # it changed meanwhile; show how it is now
    return _out(call, user)


@router.post("/calls/{call_id}/answer", response_model=CallOut)
def answer_call(call_id: str, payload: CallSdpIn, user: dict = Depends(require_roles("farmer", "buyer")),
                db: Database = Depends(get_db)):
    return _step(db, call_id, user, "answer", payload.sdp)


@router.post("/calls/{call_id}/decline", response_model=CallOut)
def decline_call(call_id: str, user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    return _step(db, call_id, user, "decline")


@router.post("/calls/{call_id}/end", response_model=CallOut)
def end_call(call_id: str, user: dict = Depends(require_roles("farmer", "buyer")), db: Database = Depends(get_db)):
    call, _ = _load(db, call_id, user)
    if call["status"] not in ACTIVE:  # already over (the other side hung up first, or it timed out): nothing to do
        return _out(call, user)
    return _step(db, call_id, user, "end")

