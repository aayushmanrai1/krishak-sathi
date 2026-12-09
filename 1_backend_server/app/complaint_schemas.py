"""Request and response shapes for complaints (reports about a person or a listing). Proposed, 3 Dec 2026."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.complaint_rules import NOTE_MAX, needs_note
from app.listing_rules import clean_text

Reason = Literal["not_as_shown", "did_not_deliver", "did_not_pay", "did_not_come", "fake_listing", "rude_or_abusive", "other"]
AdminAction = Literal["dismiss", "warn", "suspend", "pause_listing"]


class ComplaintIn(BaseModel):
    target_type: Literal["user", "listing"]
    target_id: str = Field(min_length=24, max_length=24)
    reason: Reason
    note: str | None = Field(default=None, max_length=NOTE_MAX, description="What happened (needed for 'other')")
    order_id: str | None = Field(default=None, min_length=24, max_length=24, description="The order it is about, optional")

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        return clean_text(v)

    @model_validator(mode="after")
    def _note_for_other(self):
        if needs_note(self.reason) and (not self.note or len(self.note) < 3):
            raise ValueError("Please write what happened.")
        return self


class ComplaintActionIn(BaseModel):
    action: AdminAction
    reason: str = Field(min_length=3, max_length=300, description="Why (logged; a warning shows this text to the person)")

    @field_validator("reason")
    @classmethod
    def _r(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please give a short reason.")
        return v


class ComplaintOut(BaseModel):
    id: str
    code: str
    target_type: str
    target_id: str
    target_name: str
    target_role: str | None = None
    reason: str
    note: str | None = None
    order_code: str | None = None
    order_id: str | None = None  # so the admin can open that order's messages (3 Dec 2026)
    status: str
    created_at: datetime
    resolved_at: datetime | None = None
    # Admin only:
    reporter_name: str | None = None
    reporter_role: str | None = None
    target_user_id: str | None = None
    target_user_status: str | None = None
    open_about_same: int | None = Field(default=None, description="Open complaints about the same person (admin only)")
    admin_name: str | None = None
    admin_reason: str | None = None


class ComplaintPage(BaseModel):
    total: int
    limit: int
    skip: int
    items: list[ComplaintOut]
