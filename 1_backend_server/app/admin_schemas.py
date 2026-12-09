"""Request and response shapes for the admin module."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.listing_rules import clean_text


class AdminUserOut(BaseModel):
    id: str
    role: str
    full_name: str
    phone: str
    email: str | None = None
    status: str
    warning_count: int = 0  # warnings from complaints (Proposed, 3 Dec 2026)
    created_at: datetime


class AdminUserPage(BaseModel):
    total: int
    limit: int
    skip: int
    items: list[AdminUserOut]


class UserStatusChange(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=3, max_length=300)

    @field_validator("reason")
    @classmethod
    def _r(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please give a short reason.")
        return v


class StatsOut(BaseModel):
    users_by_role: dict[str, int]
    suspended_users: int
    listings_by_status: dict[str, int]
    orders_by_status: dict[str, int]
    deliveries_disputed: int
    orders_with_unpaid_balance: int
    total_outstanding: float = Field(description="NPR still unpaid on delivered orders")
    complaints_open: int = 0  # complaints waiting for review (Proposed, 3 Dec 2026)


class ActivityOut(BaseModel):
    id: str
    admin_name: str
    action: str
    target_type: str
    target_id: str
    # Who or what the action was about, for people to read: "Sita Rai (+9779800000000)" for a user,
    # the order code for an order or payment. None when it cannot be found (for example a deleted account).
    target_label: str | None = None
    detail: str | None = None
    created_at: datetime


class ActivityPage(BaseModel):
    total: int
    limit: int
    skip: int
    items: list[ActivityOut]
