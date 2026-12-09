"""Price endpoints.

GET  /api/prices/latest      public: latest Kalimati prices, with date, unit, source, stale flag, and each item's
                             own change since its previous market day (3 Dec 2026)
POST /api/admin/prices       admin-only manual price entry (needs a login token of an Admin)
GET  /api/admin/prices/agent-status   admin-only: is the Kalimati price agent working? (Proposed, 3 Dec 2026)
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db
from app.deps import require_roles
from app.price_changes import prices_with_changes
from app.prices_store import save_price
from app.schemas import AdminPriceIn, CropGroup, LatestPricesOut, PriceOut

router = APIRouter(prefix="/api", tags=["prices"])


@router.get("/prices/latest", response_model=LatestPricesOut)
def latest_prices(crop: CropGroup | None = None, db: Database = Depends(get_db)):
    newest = db.market_prices.find_one({}, sort=[("price_date_bs", -1)])
    if newest is None:
        return LatestPricesOut(price_date_bs=None, last_updated=None, is_stale=True, items=[])

    # each item with its own change since its own previous market day (3 Dec 2026, app/price_changes.py)
    docs = prices_with_changes(db, newest["price_date_bs"], {"crop_group": crop} if crop else None)

    last_updated = max((d["fetched_at"] for d in docs), default=newest["fetched_at"])
    age = datetime.now(timezone.utc) - last_updated
    is_stale = age > timedelta(hours=get_settings().stale_after_hours)
    return LatestPricesOut(
        price_date_bs=newest["price_date_bs"],
        last_updated=last_updated,
        is_stale=is_stale,
        items=docs,
    )


@router.post("/admin/prices", response_model=PriceOut, dependencies=[Depends(require_roles("admin"))])
def add_price_manually(payload: AdminPriceIn, db: Database = Depends(get_db)):
    """Fallback when the automatic collector cannot read Kalimati. Overwrites the same item/day."""
    doc = save_price(
        db,
        name_ne=payload.item_name_ne,
        name_en=payload.item_name_en,
        unit=payload.unit,
        price_min=payload.price_min,
        price_max=payload.price_max,
        price_avg=payload.price_avg,
        price_date_bs=payload.price_date_bs,
        source="admin_manual",
        source_url=payload.source_note,
    )
    return doc


@router.get("/admin/prices/agent-status", dependencies=[Depends(require_roles("admin"))])
def price_agent_status(db: Database = Depends(get_db)):
    """What the Kalimati price agent did lately (app/kalimati/agent.py). Reads the database only."""
    from app.kalimati import agent
    from app.kalimati.agent_rules import READY_AFTER_DAYS

    h = agent.current_health(db)
    last_runs = [
        {k: r.get(k) for k in ("started_at", "kind", "for_day", "outcome", "price_date_bs", "rows", "error")}
        for r in agent.recent_runs(db, 10)
    ]
    return {
        "state": h.state,
        "message": h.message,
        "last_check_at": h.last_check_at,
        "last_new_list_at": h.last_new_list_at,
        "latest_price_date_bs": h.latest_price_date_bs,
        "days_in_a_row": h.days_in_a_row,
        "days_needed": READY_AFTER_DAYS,
        "ready_to_remove_history": h.ready_to_remove_history,
        "last_runs": last_runs,
        "note": "Kalimati wholesale reference prices (Kathmandu), not farm-gate prices.",
    }
