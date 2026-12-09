"""Price dashboard for the app's price screen and homes (public, no login needed).

GET /api/prices/dashboard                         the 5 crops: Kalimati's lowest / highest, and EVERY variety with its own
                                                  exact Kalimati price and its own change since its previous day
GET /api/prices/dashboard?pick=crop:tomato&pick=item:<item_key>
                                                  the user's own main crops, in that order (3 Dec 2026). '?pick=' alone
                                                  means an empty list. Logged-in users keep their list on the account:
                                                  GET/PUT /api/me/price-picks (app/routers/price_picks.py)
GET /api/prices/history?crop=&days=14             lowest / highest per date for the crop (for a band)
GET /api/prices/history?item=&days=14             one Kalimati item: its min / max / average per date (crop not needed)

Every answer also lists ALL Kalimati items of the newest day with their own change (all_items), for the up / down /
same counts of the whole market.
Prices are Kalimati WHOLESALE reference prices, not Ilam/Jhapa farm-gate prices. Every response says so.
'green_beans' = Kalimati's घिउ सिमी (लोकल / हाइब्रीड), decided 25 Nov 2026 (app/kalimati/parsing.py).
Changed 3 Dec 2026: no combined "typical" price (an average of varieties, a number Kalimati never shows). See
app/price_summary.py.
Status: dashboard Baseline; own main crops and all-item changes Proposed (3 Dec 2026), Implemented.
"""
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db
from app.listing_schemas import Crop
from app.demo_prices import DEMO_SOURCE
from app.price_changes import newest_date, prices_with_changes
from app.price_dashboard_schemas import DEMO_WARNING, CropPriceCard, DashboardOut, HistoryOut, HistoryPoint
from app.price_pick_rules import DEFAULT_PICKS, MAX_PICKS, parse_pick
from app.price_summary import is_stale, summarize

router = APIRouter(prefix="/api/prices", tags=["prices"])

NO_DATA_NOTE = "No prices saved yet."


def _card(pick: str, kind: str, items: list[dict], date_bs: str, **names) -> CropPriceCard:
    today = summarize(items)
    return CropPriceCard(
        pick=pick, kind=kind, status="ok", unit=today["unit"], price_date_bs=date_bs, low=today["low"],
        high=today["high"], varieties=len(items), items=items, **names,
    )


def _crop_card(db: Database, crop: str, newest: str | None, all_items: list[dict]) -> CropPriceCard:
    pick = f"crop:{crop}"
    date_bs = newest_date(db, {"crop_group": crop})
    if date_bs is None:
        return CropPriceCard(pick=pick, crop=crop, status="no_data", note=NO_DATA_NOTE)
    items = (
        [i for i in all_items if i.get("crop_group") == crop]
        if date_bs == newest
        else prices_with_changes(db, date_bs, {"crop_group": crop})  # not sold on the newest day: its own last day
    )
    return _card(pick, "crop", items, date_bs, crop=crop)


def _item_card(db: Database, key: str, newest: str | None, all_items: list[dict]) -> CropPriceCard:
    pick = f"item:{key}"
    date_bs = newest_date(db, {"item_key": key})
    if date_bs is None:
        return CropPriceCard(pick=pick, kind="item", item_key=key, status="no_data", note=NO_DATA_NOTE)
    items = (
        [i for i in all_items if i["item_key"] == key]
        if date_bs == newest
        else prices_with_changes(db, date_bs, {"item_key": key})
    )
    one = items[0]
    return _card(
        pick, "item", items, date_bs, item_key=key, crop=one.get("crop_group"),
        item_name_ne=one["item_name_ne"], item_name_en=one.get("item_name_en"),
    )


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    db: Database = Depends(get_db),
    pick: Annotated[list[str] | None, Query(max_length=MAX_PICKS * 4, description="crop:<crop> or item:<item_key>")] = None,
):
    picks: list[str] = []
    for p in DEFAULT_PICKS if pick is None else [p for p in pick if p.strip()]:
        parsed = parse_pick(p)
        if parsed is None:
            raise HTTPException(status_code=422, detail=f"Not a crop or Kalimati item: {p[:60]!r}")
        text = f"{parsed[0]}:{parsed[1]}"
        if text not in picks:
            picks.append(text)
    if len(picks) > MAX_PICKS:
        raise HTTPException(status_code=422, detail=f"At most {MAX_PICKS} main crops.")

    newest = newest_date(db)
    all_items = prices_with_changes(db, newest) if newest else []
    cards = []
    for p in picks:
        kind, value = parse_pick(p)
        cards.append(_crop_card(db, value, newest, all_items) if kind == "crop" else _item_card(db, value, newest, all_items))

    shown = all_items + [i for c in cards for i in c.items]
    demo_seen = any((i["source"] if isinstance(i, dict) else i.source) == DEMO_SOURCE for i in shown)
    fetched = [i["fetched_at"] if isinstance(i, dict) else i.fetched_at for i in shown]
    latest_fetch = max((f for f in fetched if f), default=None)
    stale = is_stale(latest_fetch, datetime.now(timezone.utc), get_settings().stale_after_hours)
    return DashboardOut(
        last_updated=latest_fetch, is_stale=stale, picks=picks, crops=cards, price_date_bs=newest, all_items=all_items,
        includes_demo_data=demo_seen, demo_warning=DEMO_WARNING if demo_seen else None,
    )


@router.get("/history", response_model=HistoryOut)
def history(
    crop: Crop | None = None,
    days: int = Query(default=14, ge=2, le=60),
    item: str | None = Query(default=None, max_length=120, description="item_key of one Kalimati item"),
    db: Database = Depends(get_db),
):
    if item:
        # any Kalimati item (3 Dec 2026: also items outside the 5 crops, for the user's own main crops)
        query = {"item_key": item, **({"crop_group": crop} if crop else {})}
        docs = list(db.market_prices.find(query, {"_id": 0}).sort("price_date_bs", -1).limit(days))
        unit = docs[0]["unit"] if docs else None
        docs = [d for d in docs if d["unit"] == unit]  # never mix units in one chart
        return HistoryOut(
            crop=crop, item_key=item, unit=unit,
            points=[
                HistoryPoint(price_date_bs=d["price_date_bs"], low=d["price_min"], high=d["price_max"], avg=d.get("price_avg"), varieties=1)
                for d in reversed(docs)  # oldest first, ready for a chart
            ],
            includes_demo_data=any(d.get("source") == DEMO_SOURCE for d in docs),
            demo_warning=DEMO_WARNING if any(d.get("source") == DEMO_SOURCE for d in docs) else None,
        )
    if crop is None:
        raise HTTPException(status_code=422, detail="Give a crop or an item.")
    by_date: dict[str, list[dict]] = {}
    demo_seen = False
    for doc in db.market_prices.find({"crop_group": crop}, {"_id": 0}).sort("price_date_bs", -1).limit(60 * 15):
        by_date.setdefault(doc["price_date_bs"], []).append(doc)
    newest_dates = sorted(by_date, reverse=True)[:days]
    points, unit = [], None
    for date_bs in sorted(newest_dates):  # oldest first, ready for a chart
        demo_seen = demo_seen or any(d.get("source") == DEMO_SOURCE for d in by_date[date_bs])
        s = summarize(by_date[date_bs])
        unit = unit or s["unit"]
        points.append(HistoryPoint(price_date_bs=date_bs, low=s["low"], high=s["high"], varieties=s["varieties"]))
    return HistoryOut(
        crop=crop, unit=unit, points=points,
        includes_demo_data=demo_seen, demo_warning=DEMO_WARNING if demo_seen else None,
    )
