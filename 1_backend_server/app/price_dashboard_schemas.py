"""Shapes for the price dashboard."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas import MARKET_LABEL, PRICE_NOTE, PriceWithChange

# One Kalimati variety (e.g. गोलभेडा ठूलो(नेपाली)) exactly as Kalimati printed it, plus its own change.
VarietyPrice = PriceWithChange


class CropPriceCard(BaseModel):
    """One card of the user's main crops: a whole crop (kind 'crop') or one Kalimati item (kind 'item', 3 Dec 2026)."""

    pick: str = Field(description="'crop:tomato' or 'item:<item_key>' (app/price_pick_rules.py)")
    kind: str = Field(default="crop", description="'crop' or 'item'")
    crop: str | None = Field(default=None, description="The crop, for kind 'crop' (and for an item of the 5 crops)")
    item_key: str | None = Field(default=None, description="The Kalimati item, for kind 'item'")
    item_name_ne: str | None = None
    item_name_en: str | None = None
    status: str = Field(description="'ok' or 'no_data'")
    unit: str | None = None
    price_date_bs: str | None = Field(default=None, description="Date of these prices, Nepali calendar (BS)")
    low: float | None = Field(default=None, description="Lowest Kalimati minimum among the varieties")
    high: float | None = Field(default=None, description="Highest Kalimati maximum among the varieties")
    varieties: int = 0
    note: str | None = None
    items: list[VarietyPrice] = Field(default=[], description="Every variety with its own exact Kalimati price")


DEMO_WARNING = "DEMO DATA: some or all prices shown are invented for demonstration. They are not real market prices."


class DashboardOut(BaseModel):
    market: str = MARKET_LABEL
    note: str = PRICE_NOTE
    includes_demo_data: bool = False
    demo_warning: str | None = None
    last_updated: datetime | None
    is_stale: bool
    picks: list[str] = Field(default=[], description="The main crops asked for, in order (the 5 crops by default)")
    crops: list[CropPriceCard] = Field(description="One card per pick, in the same order")
    price_date_bs: str | None = Field(default=None, description="Newest Kalimati market day saved (BS)")
    all_items: list[PriceWithChange] = Field(
        default=[], description="EVERY Kalimati item of that day with its own change (for the up / down / same counts)"
    )


class HistoryPoint(BaseModel):
    price_date_bs: str
    low: float
    high: float
    avg: float | None = Field(default=None, description="Kalimati average; only when the history is for ONE variety")
    varieties: int


class HistoryOut(BaseModel):
    crop: str | None = None
    item_key: str | None = Field(default=None, description="The variety, when the history is for one variety")
    unit: str | None = None
    note: str = PRICE_NOTE
    includes_demo_data: bool = False
    demo_warning: str | None = None
    points: list[HistoryPoint]
