"""Request and response shapes for messages on an order (Proposed, 3 Dec 2026). Rules: app/message_rules.py."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.message_rules import TEXT_MAX


class MessageIn(BaseModel):
    quick: str | None = Field(default=None, max_length=30, description="Key of a ready-made message, e.g. 'call_me'")
    # A little longer than TEXT_MAX so extra spaces can be cleaned away before the length is checked.
    text: str | None = Field(default=None, max_length=TEXT_MAX + 50, description=f"Typed message, at most {TEXT_MAX} characters")


class MessageOut(BaseModel):
    id: str
    by_role: str
    by_name: str
    quick: str | None = None
    text: str | None = None
    at: datetime
    mine: bool


class MessagePage(BaseModel):
    items: list[MessageOut]
    can_write: bool
    quick_replies: list[str] = Field(description="Ready-made messages I may tap (empty for the admin)")
    max_messages: int
    text_max: int
