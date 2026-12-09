"""Request and response shapes for price offers (bargaining). Proposed, 3 Dec 2026.

Prices are rupees with at most 2 decimals in the API; inside the database they are whole paisa (app/money.py).
"""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.listing_rules import clean_text
from app.money import has_max_two_decimals
from app.offer_rules import NOTE_MAX


def _two_decimals(v):
    if v is not None and not has_max_two_decimals(v):
        raise ValueError("Use at most 2 decimal places.")
    return v


class _Note(BaseModel):
    note: str | None = Field(default=None, max_length=NOTE_MAX, description="Short note, optional (e.g. 'I can collect today')")

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        return clean_text(v)


class OfferCreate(_Note):
    listing_id: str = Field(min_length=24, max_length=24)
    quantity: float = Field(ge=0.01, le=100000, description="In the listing's unit")
    price: float = Field(ge=0.01, le=100000, description="Offered price per unit (Rs)")

    @field_validator("quantity", "price")
    @classmethod
    def _q(cls, v):
        return _two_decimals(v)


class CounterIn(_Note):
    price: float = Field(ge=0.01, le=100000, description="New price per unit (Rs)")

    @field_validator("price")
    @classmethod
    def _p(cls, v):
        return _two_decimals(v)


class EndIn(_Note):
    """Decline (farmer) or withdraw (buyer); the note is optional."""


class MoveOut(BaseModel):
    by: str
    price: float
    note: str | None = None
    at: datetime


class OfferOut(BaseModel):
    id: str
    code: str
    listing_id: str
    farmer_id: str
    farmer_name: str
    buyer_id: str
    buyer_name: str
    crop: str
    variety: str | None = None
    unit: str
    quantity: float
    listed_price: float
    moves: list[MoveOut]
    price_on_table: float = Field(description="The newest price; accepting agrees this price")
    status: str
    turn: str | None = Field(default=None, description="Whose answer is awaited (open offers only)")
    my_side: str | None = Field(default=None, description="'buyer' or 'farmer' for the person asking; None for an admin")
    my_offers_left: int = 0
    can_answer: bool = False
    expires_at: datetime | None = None
    order_id: str | None = None
    order_code: str | None = None
    ended_by: str | None = None
    end_note: str | None = None
    created_at: datetime
    updated_at: datetime


class OfferPage(BaseModel):
    total: int
    limit: int
    skip: int
    waiting_for_me: int = Field(description="Open offers where it is my turn to answer")
    items: list[OfferOut]
