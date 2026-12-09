"""Request and response shapes for the price API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

PriceUnit = Literal["kg", "dozen", "piece"]
CropGroup = Literal["tomato", "potato", "cauliflower", "cabbage", "green_beans"]  # green beans added 3 Dec 2026

MARKET_LABEL = "Kalimati wholesale market, Kathmandu"
PRICE_NOTE = (
    "Reference wholesale prices from Kalimati. These are NOT guaranteed farm-gate "
    "prices in Ilam or Jhapa."
)


class PriceOut(BaseModel):
    item_key: str
    item_name_ne: str
    item_name_en: str | None = None
    crop_group: str | None = None
    unit: str
    price_min: float
    price_max: float
    price_avg: float | None = None
    price_date_bs: str = Field(description="Date in the Nepali calendar, YYYY-MM-DD (BS)")
    source: str = Field(description="kalimati_auto or admin_manual")
    source_url: str | None = None
    fetched_at: datetime


class PriceWithChange(PriceOut):
    """One Kalimati item exactly as Kalimati printed it, plus its own change since its own previous market day."""

    previous_date_bs: str | None = Field(default=None, description="This item's previous market day (BS)")
    previous_avg: float | None = Field(default=None, description="This item's Kalimati average on that day")
    change_vs_previous_pct: float | None = Field(default=None, description="Change of this item's average, in %")


class LatestPricesOut(BaseModel):
    market: str = MARKET_LABEL
    note: str = PRICE_NOTE
    price_date_bs: str | None
    last_updated: datetime | None
    is_stale: bool
    items: list[PriceWithChange]  # each with its own change since 3 Dec 2026


class AdminPriceIn(BaseModel):
    item_name_ne: str = Field(min_length=1, max_length=100)
    item_name_en: str | None = Field(default=None, max_length=100)
    unit: PriceUnit
    price_min: float = Field(gt=0, le=100000)
    price_max: float = Field(gt=0, le=100000)
    price_avg: float | None = Field(default=None, gt=0, le=100000)
    price_date_bs: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="BS date, e.g. 2083-08-03")
    source_note: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def check_range(self):
        if self.price_min > self.price_max:
            raise ValueError("price_min cannot be greater than price_max")
        if self.price_avg is not None and not (self.price_min <= self.price_avg <= self.price_max):
            raise ValueError("price_avg must be between price_min and price_max")
        return self
