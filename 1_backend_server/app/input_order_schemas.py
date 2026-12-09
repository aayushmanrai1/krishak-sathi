"""Request/response shapes for farm-input order requests (see app/input_order_rules.py). Status: PROPOSED."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.input_order_rules import INPUT_UNITS, MAX_ITEMS
from app.listing_rules import clean_text

InputUnit = Literal["kg", "g", "packet", "bag", "litre", "piece", "bottle"]
InputOrderStatus = Literal["requested", "forwarded", "ready", "collected", "not_available", "cancelled"]
assert set(InputUnit.__args__) == set(INPUT_UNITS)


class InputItem(BaseModel):
    name: str = Field(min_length=2, max_length=60, description="For example: tomato seed (Srijana), compost, urea")
    quantity: float = Field(gt=0, le=10000)
    unit: InputUnit

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        return clean_text(v)

    @field_validator("quantity")
    @classmethod
    def _q(cls, v):
        return round(v, 2)


class InputOrderIn(BaseModel):
    shop_id: str = Field(min_length=24, max_length=24)
    items: list[InputItem] = Field(min_length=1, max_length=MAX_ITEMS)
    pickup_by: date | None = Field(default=None, description="When the farmer would like to collect it (AD)")
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note")
    @classmethod
    def _note(cls, v):
        v = clean_text(v) if v else None
        return v or None

    @field_validator("pickup_by")
    @classmethod
    def _future(cls, v):
        if v is not None and v < date.today():
            raise ValueError("The pick-up date cannot be in the past.")
        return v


class InputOrderStatusIn(BaseModel):
    status: InputOrderStatus
    note: str | None = Field(default=None, max_length=300)


class InputCancelIn(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class InputOrderOut(BaseModel):
    id: str
    code: str
    farmer_id: str
    farmer_name: str
    farmer_phone: str | None = None  # admin only (to pass the request on)
    shop_id: str
    shop_name: str
    shop_district: str
    shop_phone: str | None = None
    items: list[InputItem]
    pickup_by: date | None = None
    note: str | None = None
    status: InputOrderStatus
    status_note: str | None = None
    history: list[dict] = []
    created_at: datetime
    updated_at: datetime
    price_note: str = "Price and payment are agreed with the shop directly. Krishak Sathi only passes the request on."


class InputOrderPage(BaseModel):
    total: int
    items: list[InputOrderOut]
