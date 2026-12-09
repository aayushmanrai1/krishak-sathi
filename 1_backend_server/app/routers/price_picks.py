"""A logged-in user's own main crops on the price dashboard, kept on the account (any role).

GET /api/me/price-picks    {"picks": [...], "is_default": true|false}
PUT /api/me/price-picks    {"picks": ["crop:tomato", "item:<item_key>", ...]}  (order kept, at most 5, may be empty)

Status: Proposed (asked by the student on 3 Dec 2026), Implemented. Only for following prices: what a farmer can sell
stays the 5 approved crops. Rules in app/price_pick_rules.py. People who are not logged in keep their list on the device
(the app does that).
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.database import get_db
from app.deps import get_current_user
from app.price_pick_rules import MAX_PICKS, PickError, clean_picks, parse_pick, picks_for_user

router = APIRouter(prefix="/api/me", tags=["prices"])


class PricePicksIn(BaseModel):
    picks: list[str] = Field(max_length=MAX_PICKS * 4, description="crop:<crop> or item:<item_key>, in order")


class PricePicksOut(BaseModel):
    picks: list[str]
    is_default: bool = Field(description="True when the user never changed the list (the 5 approved crops)")


@router.get("/price-picks", response_model=PricePicksOut)
def get_picks(user: dict = Depends(get_current_user)):
    return PricePicksOut(picks=picks_for_user(user), is_default=user.get("price_picks") is None)


@router.put("/price-picks", response_model=PricePicksOut)
def save_picks(payload: PricePicksIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    try:
        picks = clean_picks(payload.picks)
    except PickError as e:
        raise HTTPException(status_code=422, detail=str(e))
    for p in picks:  # an item must be one Kalimati has listed at least once
        kind, value = parse_pick(p)
        if kind == "item" and db.market_prices.find_one({"item_key": value}, {"_id": 1}) is None:
            raise HTTPException(status_code=422, detail=f"No Kalimati price was ever saved for {value[:60]!r}.")
    db.users.update_one({"_id": user["_id"]}, {"$set": {"price_picks": picks}})
    return PricePicksOut(picks=picks, is_default=False)
