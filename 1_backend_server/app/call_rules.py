"""Calls inside the app between the farmer and the buyer (shop owner) of an order. Standard library only.

Status: Proposed (3-4 Dec 2026, the student's request; needs supervisor approval). Implemented.

Why: the student wants farmers to stay inside Krishak Sathi. The phone's own Call button stays (it always works and
needs no internet); "Call in the app" is added next to it and uses the internet instead of phone credit.

How it works (WebRTC):
  * The voice goes straight between the two phones (or browsers). The backend only passes on the two short
    "connection descriptions" (SDP) that let the phones find each other, and keeps a small call record (who, when,
    how it ended). No voice is recorded or stored.
  * The SDP texts contain the phones' network addresses, so they are blanked as soon as the call ends.
  * Without a relay (TURN) server the phones can usually reach each other only on the same Wi-Fi or on friendly
    networks; mobile data often blocks it. A relay server can be added later in the settings (CALL_TURN_URL ...).
  * There is no push notification: the other person hears about the call only while the app is open (it checks every
    few seconds). A missed call shows in Updates.

Rules:
  * Calls open at the same time as messages and phone numbers: while the order is accepted or delivered.
  * Only the order's farmer and buyer; never the admin.
  * A call rings for at most RING_SECONDS; then it is a missed call.
  * During a call both apps check in every few seconds. When one side has not checked in for LOST_SECONDS (phone off,
    app closed, no internet) the call ends. A call ends at the latest after MAX_MINUTES.
  * One call at a time per person: calling someone who is on another call is refused ("busy").
  * Call records are deleted KEEP_DAYS after the call (a TTL index), like messages.
"""
from datetime import datetime, timedelta, timezone

OPEN_FOR_CALLS = ("accepted", "delivered")
RING_SECONDS = 40
LOST_SECONDS = 20
MAX_MINUTES = 30
KEEP_DAYS = 180
SDP_MAX = 20000  # a voice-only SDP with its addresses is usually 1,000-5,000 characters

ACTIVE = ("ringing", "answered")
FINISHED = ("ended", "declined", "missed", "cancelled", "lost")

# (status now, action, who acts) -> new status. Every allowed step is listed here; anything else is refused.
STEPS = {
    ("ringing", "answer", "callee"): "answered",
    ("ringing", "decline", "callee"): "declined",
    ("ringing", "end", "callee"): "declined",
    ("ringing", "end", "caller"): "cancelled",
    ("answered", "end", "caller"): "ended",
    ("answered", "end", "callee"): "ended",
}


class CallError(ValueError):
    """A step that is not allowed; the text is shown to the person."""


def can_call(order_status: str, role: str) -> bool:
    """Only the farmer and the buyer, and only while the order is accepted or delivered."""
    return role in ("farmer", "buyer") and order_status in OPEN_FOR_CALLS


def next_status(status: str, action: str, side: str) -> str:
    """The status after [action] by [side] ('caller' or 'callee'), or CallError."""
    new = STEPS.get((status, action, side))
    if new is None:
        if status in FINISHED:
            raise CallError("The call has already ended.")
        raise CallError("This step is not possible now.")
    return new


def check_sdp(sdp: str | None) -> str:
    """The connection description must be present and of a sensible size.

    It is returned ending in exactly one line break (CRLF): browsers refuse a description whose last line has none
    ("Invalid SDP line"), found in a real two-browser test on 4 Dec 2026."""
    sdp = (sdp or "").strip()
    if not sdp.startswith("v=0") or len(sdp) > SDP_MAX:
        raise CallError("The call could not be set up on this phone.")
    return sdp + "\r\n"


def _aware(value: datetime | None) -> datetime | None:
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def settle(call: dict, now: datetime) -> str | None:
    """The status a call should have by now if time has run out, or None if it is still fine.

    ringing for longer than RING_SECONDS -> missed;
    answered and one side silent for LOST_SECONDS -> lost; answered for longer than MAX_MINUTES -> ended."""
    status = call["status"]
    created = _aware(call["created_at"])
    if status == "ringing" and now - created > timedelta(seconds=RING_SECONDS):
        return "missed"
    if status == "answered":
        answered = _aware(call.get("answered_at")) or created
        if now - answered > timedelta(minutes=MAX_MINUTES):
            return "ended"
        for side in ("caller", "callee"):
            last = _aware(call.get(f"seen_{side}")) or answered  # when that side's app last checked in
            if now - last > timedelta(seconds=LOST_SECONDS):
                return "lost"
    return None


def is_missed_for_callee(call: dict, now: datetime) -> bool:
    """For Updates: the callee did not pick up (no answer, or the caller gave up while it rang)."""
    status = settle(call, now) or call["status"]
    return status in ("missed", "cancelled")
