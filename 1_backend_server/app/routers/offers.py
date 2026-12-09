"""Price offers (bargaining) between a buyer and a farmer on a listing.

POST /api/offers                  buyer: first offer on a listing (quantity + price per unit + short note)
GET  /api/offers?state=open|closed  my offers (farmer: on my listings; buyer: mine; admin: all)
GET  /api/offers/{id}             one offer (only its farmer, its buyer, or an admin)
POST /api/offers/{id}/counter     the side whose turn it is: a new price between the two last prices
POST /api/offers/{id}/accept      the side whose turn it is: agree the newest price -> an accepted order at that price
POST /api/offers/{id}/decline     farmer: end the bargain
POST /api/offers/{id}/withdraw    buyer: end the bargain

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.
The rules (limits, turns, prices) are in app/offer_rules.py. No money moves: it only agrees a price.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.database import get_db
from app.deps import get_current_user, require_roles
from app.money import amount_paisa, from_hundredths, to_hundredths
from app.offer_rules import (
    END_STATUS,
    OfferError,
    can_answer,
    can_end,
    check_counter,
    check_first_offer,
    expires_at,
    moves_left,
    price_on_table,
    rs,
    whose_turn,
)
from app.offer_schemas import CounterIn, EndIn, MoveOut, OfferCreate, OfferOut, OfferPage
from app.orders_core import (
    history_entry,
    new_order_doc,
    next_code,
    next_order_code,
    now,
    oid,
    release_listing_reservation,
    reserve_listing_stock,
    rupees,
)

router = APIRouter(prefix="/api/offers", tags=["offers"])

MIN_ORDER_PAISA = 100  # same as an order: at least Rs 1 in all


def _scope(user: dict) -> dict:
    if user["role"] == "farmer":
        return {"farmer_id": user["_id"]}
    if user["role"] == "buyer":
        return {"buyer_id": user["_id"]}
    return {}


def _side(offer: dict, user: dict) -> str | None:
    if offer["buyer_id"] == user["_id"]:
        return "buyer"
    if offer["farmer_id"] == user["_id"]:
        return "farmer"
    return None


def expire_old(db: Database, query: dict) -> None:
    """Open offers nobody answered in time end now (checked whenever offers are read or changed, so no timer is needed)."""
    stamp = now()
    db.offers.update_many(
        {**query, "status": "open", "expires_at": {"$lte": stamp}},
        {"$set": {"status": "expired", "is_open": False, "ended_by": "system", "ended_at": stamp, "updated_at": stamp}},
    )


def _load(db: Database, offer_id: str, user: dict) -> dict:
    """The offer, or 404 (not 403, so strangers cannot learn that an offer exists)."""
    _id = oid(offer_id, "Offer")
    expire_old(db, {"_id": _id})
    offer = db.offers.find_one({"_id": _id})
    if offer is None or (user["role"] != "admin" and _side(offer, user) is None):
        raise HTTPException(status_code=404, detail="Offer not found.")
    return offer


def to_out(doc: dict, viewer: dict) -> OfferOut:
    side = _side(doc, viewer)
    moves = doc["moves"]
    is_open = doc["status"] == "open"
    return OfferOut(
        id=str(doc["_id"]),
        code=doc["code"],
        listing_id=str(doc["listing_id"]),
        farmer_id=str(doc["farmer_id"]),
        farmer_name=doc["farmer_name"],
        buyer_id=str(doc["buyer_id"]),
        buyer_name=doc["buyer_name"],
        crop=doc["crop"],
        variety=doc.get("variety"),
        unit=doc["unit"],
        quantity=from_hundredths(doc["quantity_c"]),
        listed_price=rupees(doc["listed_price_paisa"]),
        moves=[MoveOut(by=m["by"], price=rupees(m["price_paisa"]), note=m.get("note"), at=m["at"]) for m in moves],
        price_on_table=rupees(price_on_table(moves)),
        status=doc["status"],
        turn=whose_turn(moves) if is_open else None,
        my_side=side,
        my_offers_left=moves_left(moves, side) if side and is_open else 0,
        can_answer=bool(side) and can_answer(doc["status"], moves, side),
        expires_at=doc.get("expires_at") if is_open else None,
        order_id=str(doc["order_id"]) if doc.get("order_id") else None,
        order_code=doc.get("order_code"),
        ended_by=doc.get("ended_by"),
        end_note=doc.get("end_note"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def _move(side: str, price_paisa: int, note: str | None) -> dict:
    return {"by": side, "price_paisa": price_paisa, "note": note, "at": now()}


# ---------------------------------------------------------------- make an offer
@router.post("", response_model=OfferOut, status_code=201)
def make_offer(payload: OfferCreate, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    listing_id = oid(payload.listing_id, "Listing")
    listing = db.listings.find_one({"_id": listing_id})
    if listing is None or listing.get("status") != "active" or "quantity_c" not in listing:
        raise HTTPException(status_code=404, detail="This listing is not open for offers.")
    quantity_c = to_hundredths(payload.quantity)
    if quantity_c > listing["remaining_c"]:
        raise HTTPException(status_code=409, detail="Not enough quantity left on this listing.")
    price_paisa = to_hundredths(payload.price)
    try:
        check_first_offer(price_paisa, listing["price_paisa"])
    except OfferError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if amount_paisa(quantity_c, price_paisa) < MIN_ORDER_PAISA:
        raise HTTPException(status_code=422, detail="The offer total must be at least Rs 1.")
    if db.orders.find_one({"listing_id": listing_id, "buyer_id": user["_id"], "is_open": True}):
        raise HTTPException(status_code=409, detail="You already have an open order on this listing.")

    move = _move("buyer", price_paisa, payload.note)
    doc = {
        "listing_id": listing_id,
        "farmer_id": listing["farmer_id"],
        "farmer_name": listing["farmer_name"],
        "buyer_id": user["_id"],
        "buyer_name": user["full_name"],
        "crop": listing["crop"],
        "variety": listing.get("variety"),
        "unit": listing["unit"],
        "listed_price_paisa": listing["price_paisa"],
        "quantity_c": quantity_c,
        "moves": [move],
        "n_moves": 1,  # pinned in every change, so two answers at the same moment cannot both win
        "turn": "farmer",
        "status": "open",
        "is_open": True,
        "expires_at": expires_at(move["at"]),
        "created_at": move["at"],
        "updated_at": move["at"],
    }
    try:
        doc["code"] = next_code(db, "offers", "OF")
        doc["_id"] = db.offers.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="You already have an open offer on this listing. Answer or withdraw it first.")
    return to_out(doc, user)


# ---------------------------------------------------------------- read
@router.get("", response_model=OfferPage)
def my_offers(
    state: str | None = Query(default=None, pattern="^(open|closed)$"),
    limit: int = Query(default=30, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    scope = _scope(user)
    expire_old(db, scope)
    query = dict(scope)
    if state == "open":
        query["status"] = "open"
    elif state == "closed":
        query["status"] = {"$ne": "open"}
    total = db.offers.count_documents(query)
    docs = db.offers.find(query).sort("updated_at", -1).skip(skip).limit(limit)
    waiting = 0
    if user["role"] in ("farmer", "buyer"):
        waiting = db.offers.count_documents({**scope, "status": "open", "turn": user["role"]})
    return OfferPage(total=total, limit=limit, skip=skip, waiting_for_me=waiting, items=[to_out(d, user) for d in docs])


@router.get("/{offer_id}", response_model=OfferOut)
def get_offer(offer_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    return to_out(_load(db, offer_id, user), user)


# ---------------------------------------------------------------- answer
def _my_side_or_403(offer: dict, user: dict) -> str:
    side = _side(offer, user)
    if side is None:
        raise HTTPException(status_code=403, detail="Only the buyer and the farmer of this offer can answer it.")
    return side


def _gone(offer: dict) -> HTTPException:
    if offer["status"] == "expired":
        return HTTPException(status_code=409, detail="This offer has ended because nobody answered within 48 hours.")
    return HTTPException(status_code=409, detail=f"This offer is already {offer['status']}.")


@router.post("/{offer_id}/counter", response_model=OfferOut)
def counter(offer_id: str, payload: CounterIn, user: dict = Depends(require_roles("buyer", "farmer")), db: Database = Depends(get_db)):
    offer = _load(db, offer_id, user)
    side = _my_side_or_403(offer, user)
    if offer["status"] != "open":
        raise _gone(offer)
    price_paisa = to_hundredths(payload.price)
    try:
        check_counter(offer["moves"], side, price_paisa, offer["listed_price_paisa"])
    except OfferError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    move = _move(side, price_paisa, payload.note)
    stamp = move["at"]
    ok = db.offers.update_one(
        {"_id": offer["_id"], "status": "open", "n_moves": offer["n_moves"], "expires_at": {"$gt": stamp}},
        {
            "$push": {"moves": move},
            "$inc": {"n_moves": 1},
            "$set": {"turn": "farmer" if side == "buyer" else "buyer", "expires_at": expires_at(stamp), "updated_at": stamp},
        },
    ).modified_count
    if not ok:
        raise HTTPException(status_code=409, detail="The offer changed meanwhile. Reload and try again.")
    return to_out(db.offers.find_one({"_id": offer["_id"]}), user)


@router.post("/{offer_id}/accept", response_model=OfferOut)
def accept(offer_id: str, user: dict = Depends(require_roles("buyer", "farmer")), db: Database = Depends(get_db)):
    """Agree the newest price. Makes an order at that price, already 'accepted' (both sides agreed price and quantity)."""
    offer = _load(db, offer_id, user)
    side = _my_side_or_403(offer, user)
    if offer["status"] != "open":
        raise _gone(offer)
    if not can_answer(offer["status"], offer["moves"], side):
        raise HTTPException(status_code=409, detail="Wait for the other side to answer your offer.")
    listing = db.listings.find_one({"_id": offer["listing_id"]})
    if listing is None or listing.get("status") != "active":
        raise HTTPException(status_code=409, detail="This listing is not open for orders now (paused or closed).")
    if db.orders.find_one({"listing_id": offer["listing_id"], "buyer_id": offer["buyer_id"], "is_open": True}):
        raise HTTPException(status_code=409, detail="The buyer already has an open order on this listing.")

    agreed = price_on_table(offer["moves"])
    stamp = now()
    pinned = {"_id": offer["_id"], "status": "open", "n_moves": offer["n_moves"], "expires_at": {"$gt": stamp}}
    if db.offers.update_one(pinned, {"$set": {"status": "agreed", "is_open": False, "ended_by": side, "ended_at": stamp, "updated_at": stamp}}).modified_count != 1:
        raise HTTPException(status_code=409, detail="The offer changed meanwhile. Reload and try again.")

    def undo(message: str) -> HTTPException:
        db.offers.update_one(
            {"_id": offer["_id"], "status": "agreed", "order_id": {"$exists": False}},
            {"$set": {"status": "open", "is_open": True, "updated_at": now()}, "$unset": {"ended_by": "", "ended_at": ""}},
        )
        return HTTPException(status_code=409, detail=message)

    quantity_c = offer["quantity_c"]
    if not reserve_listing_stock(db, offer["listing_id"], quantity_c):
        raise undo("Not enough quantity is left on this listing now. Ask the farmer, or make a smaller offer.")

    buyer = db.users.find_one({"_id": offer["buyer_id"]}) or {"_id": offer["buyer_id"], "full_name": offer["buyer_name"]}
    farmer = db.users.find_one({"_id": offer["farmer_id"]}) or {}
    unit = offer["unit"]
    note = f"Price agreed by bargaining ({offer['code']}): {rs(agreed)} per {unit} (listed {rs(offer['listed_price_paisa'])})."
    doc = new_order_doc(
        listing, farmer, buyer, quantity_c, agreed, status="accepted",
        history=[history_entry("price agreed", side, note)], note=offer["moves"][0].get("note"), offer=offer,
    )
    try:
        doc["code"] = next_order_code(db)
        doc["_id"] = db.orders.insert_one(doc).inserted_id
    except DuplicateKeyError:
        release_listing_reservation(db, offer["listing_id"], quantity_c)
        raise undo("The buyer already has an open order on this listing.")
    except Exception:
        release_listing_reservation(db, offer["listing_id"], quantity_c)
        undo("")
        raise
    db.offers.update_one({"_id": offer["_id"]}, {"$set": {"order_id": doc["_id"], "order_code": doc["code"]}})
    return to_out(db.offers.find_one({"_id": offer["_id"]}), user)


def _end(offer_id: str, payload: EndIn, user: dict, db: Database, side_needed: str) -> OfferOut:
    offer = _load(db, offer_id, user)
    side = _my_side_or_403(offer, user)
    if side != side_needed:
        raise HTTPException(status_code=403, detail="Only the farmer declines; the buyer withdraws.")
    if not can_end(offer["status"], side):
        raise _gone(offer)
    stamp = now()
    ok = db.offers.update_one(
        {"_id": offer["_id"], "status": "open"},
        {"$set": {"status": END_STATUS[side], "is_open": False, "ended_by": side, "ended_at": stamp,
                  "end_note": payload.note, "updated_at": stamp}},
    ).modified_count
    if not ok:
        raise HTTPException(status_code=409, detail="The offer changed meanwhile. Reload and try again.")
    return to_out(db.offers.find_one({"_id": offer["_id"]}), user)


@router.post("/{offer_id}/decline", response_model=OfferOut)
def decline(offer_id: str, payload: EndIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    return _end(offer_id, payload, user, db, "farmer")


@router.post("/{offer_id}/withdraw", response_model=OfferOut)
def withdraw(offer_id: str, payload: EndIn, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    return _end(offer_id, payload, user, db, "buyer")


def end_offers_of_listing(db: Database, listing_id, note: str = "The farmer closed this listing.") -> None:
    """When a listing closes, its open offers end too (called from routers/listings.py)."""
    stamp = now()
    db.offers.update_many(
        {"listing_id": listing_id, "status": "open"},
        {"$set": {"status": "ended", "is_open": False, "ended_by": "farmer", "ended_at": stamp, "end_note": note, "updated_at": stamp}},
    )

