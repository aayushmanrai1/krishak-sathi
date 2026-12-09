"""Request and response shapes for calls inside the app (Proposed, 3-4 Dec 2026). Rules: app/call_rules.py."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.call_rules import SDP_MAX


class CallSdpIn(BaseModel):
    sdp: str = Field(min_length=10, max_length=SDP_MAX + 100, description="WebRTC connection description (offer or answer)")


class CallOut(BaseModel):
    id: str
    order_id: str
    order_code: str
    crop: str
    other_name: str
    i_am_caller: bool
    status: str = Field(description="ringing, answered, ended, declined, missed, cancelled or lost")
    sdp: str | None = Field(default=None, description="The other side's description: the offer for the person called "
                                                      "while it rings, the answer for the caller once answered")
    created_at: datetime
    answered_at: datetime | None = None
    ended_at: datetime | None = None


class IncomingOut(BaseModel):
    call: CallOut | None = None


class IceServer(BaseModel):
    urls: list[str]
    username: str | None = None
    credential: str | None = None


class CallConfigOut(BaseModel):
    ice_servers: list[IceServer]
    ring_seconds: int
    check_in_seconds: int = Field(description="How often the apps check in during a call")
