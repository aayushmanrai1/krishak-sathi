"""Request and response shapes for orders, payments and ratings.

Money is shown to clients in rupees (float, 2 decimals); inside the database it is whole paisa.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.listing_rules import clean_text
from app.money import has_max_two_decimals
from app.order_rules import validate_needed_by, validate_payment_date

PaymentMethod = Literal["cash", "bank_transfer", "esewa", "khalti", "other"]


def _two_decimals(v):
    if v is not None and not has_max_two_decimals(v):
        raise ValueError("Use at most 2 decimal places.")
    return v


# ---------- requests ----------
class OrderCreate(BaseModel):
    listing_id: str = Field(min_length=24, max_length=24)
    quantity: float = Field(ge=0.01, le=100000, description="In the listing's unit")
    needed_by: str | None = Field(default=None, description="YYYY-MM-DD (AD), optional")
    note: str | None = Field(default=None, max_length=300)

    @field_validator("quantity")
    @classmethod
    def _q(cls, v):
        return _two_decimals(v)

    @field_validator("needed_by")
    @classmethod
    def _d(cls, v):
        return validate_needed_by(v) if v is not None else v

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        return clean_text(v)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=300)

    @field_validator("reason")
    @classmethod
    def _r(cls, v):
        return clean_text(v)


class RequiredReasonIn(BaseModel):
    reason: str = Field(min_length=3, max_length=300)

    @field_validator("reason")
    @classmethod
    def _r(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please give a short reason.")
        return v


class DeliverIn(BaseModel):
    quantity: float = Field(ge=0.01, le=100000, description="Quantity actually delivered")
    handover_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$", description="The 6-digit code the buyer shows at handover")
    note: str | None = Field(default=None, max_length=300)

    @field_validator("quantity")
    @classmethod
    def _q(cls, v):
        return _two_decimals(v)

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        return clean_text(v)


class DisputeIn(BaseModel):
    note: str = Field(min_length=3, max_length=300, description="What was wrong with the delivery")

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please describe the problem.")
        return v


class AdminDeliverIn(BaseModel):
    quantity: float = Field(ge=0.01, le=100000, description="Quantity actually delivered")
    note: str = Field(min_length=3, max_length=300, description="Why the admin records it (logged)")

    @field_validator("quantity")
    @classmethod
    def _q(cls, v):
        return _two_decimals(v)

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        return clean_text(v)


class ResolveIn(BaseModel):
    note: str = Field(min_length=3, max_length=300)
    quantity: float | None = Field(
        default=None, ge=0.01, le=100000, description="Final delivered quantity (can only be lowered)"
    )

    @field_validator("quantity")
    @classmethod
    def _q(cls, v):
        return _two_decimals(v)

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please write a short note.")
        return v


class PaymentCreate(BaseModel):
    amount: float = Field(ge=0.01, le=10000000, description="NPR")
    method: PaymentMethod
    paid_on: str | None = Field(default=None, description="YYYY-MM-DD; today if left empty")
    reference: str | None = Field(default=None, max_length=60, description="Bank/wallet reference, optional")
    note: str | None = Field(default=None, max_length=200)

    @field_validator("amount")
    @classmethod
    def _a(cls, v):
        return _two_decimals(v)

    @field_validator("paid_on")
    @classmethod
    def _d(cls, v):
        return validate_payment_date(v) if v is not None else v

    @field_validator("reference", "note")
    @classmethod
    def _t(cls, v):
        return clean_text(v)


class RatingIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=300)

    @field_validator("comment")
    @classmethod
    def _c(cls, v):
        return clean_text(v)


# ---------- responses ----------
class DeliveryOut(BaseModel):
    quantity: float
    recorded_at: datetime
    confirmed_at: datetime | None = None
    disputed: bool = False
    dispute_note: str | None = None
    resolution_note: str | None = None


class HistoryOut(BaseModel):
    status: str
    at: datetime
    by_role: str
    note: str | None = None


class OrderOut(BaseModel):
    id: str
    # I already rated the other side for this order: the farmer since 26 Nov 2026, the buyer since 3 Dec 2026
    rated_by_me: bool = False
    code: str
    listing_id: str
    farmer_id: str
    farmer_name: str
    buyer_id: str
    buyer_name: str
    farmer_phone: str | None = Field(default=None, description="Shown only after the farmer accepts")
    buyer_phone: str | None = Field(default=None, description="Shown only after the farmer accepts")
    crop: str
    variety: str | None = None
    unit: str
    price_per_unit: float
    quantity: float
    delivered_quantity: float | None = None
    amount_due: float
    paid: float = Field(description="Confirmed payments only")
    awaiting_confirmation: float = Field(description="Buyer-recorded payments the farmer has not confirmed yet")
    balance: float = Field(description="amount_due minus confirmed payments")
    payment_status: str
    status: str
    needed_by: str | None = None
    note: str | None = None
    reason: str | None = None
    # Bargained orders (Proposed, 3 Dec 2026): the listed price before bargaining, and the offer's code
    listed_price_per_unit: float | None = None
    offer_code: str | None = None
    delivery: DeliveryOut | None = None
    history: list[HistoryOut] = []
    created_at: datetime
    updated_at: datetime


class OrderPage(BaseModel):
    total: int
    limit: int
    skip: int
    items: list[OrderOut]


class SummaryOut(BaseModel):
    orders_by_status: dict[str, int]
    total_due: float
    total_paid: float
    total_balance: float
    note: str = "Totals cover accepted, delivered and completed orders."


class PaymentOut(BaseModel):
    id: str
    order_id: str
    order_code: str
    recorded_by_role: str
    amount: float
    method: str
    paid_on: str
    reference: str | None = None
    note: str | None = None
    status: str
    reason: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class RatingOut(BaseModel):
    id: str
    order_id: str
    stars: int
    comment: str | None = None
    created_at: datetime


class CommentOut(BaseModel):
    stars: int
    comment: str
    created_at: datetime


class ReputationOut(BaseModel):
    buyer_id: str
    buyer_name: str
    average_stars: float | None = None
    ratings_count: int
    orders_completed: int
    orders_with_unpaid_balance: int
    recent_comments: list[CommentOut] = []


class FarmerReputationOut(BaseModel):
    """What buyers said about a farmer (Proposed, 3 Dec 2026). Comments are shown without the buyer's name."""
    farmer_id: str
    farmer_name: str
    average_stars: float | None = None
    ratings_count: int
    orders_completed: int
    recent_comments: list[CommentOut] = []
