"""Reports ("complaints") about a person or a listing, and what an admin may do with them. Standard library only.

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.

Called "complaints" in the code so they are not mixed up with crop problem reports (routers/extras.py).
  * A farmer or buyer reports a person they have dealt with (an order or a price offer between them), or a listing.
  * One open complaint per reporter per person or listing.
  * The admin reviews the list and dismisses, warns, suspends the person, or pauses the listing. A reason is always
    needed, and every action is written to admin_activity.
  * The warned person sees the warning in their Updates (bell), never who reported them.
"""

TARGET_TYPES = ("user", "listing")
REASONS = (
    "not_as_shown",      # the vegetables were not like the photos or the description
    "did_not_deliver",   # the farmer did not deliver or did not come to the handover
    "did_not_pay",       # the buyer did not pay
    "did_not_come",      # the buyer did not come to collect
    "fake_listing",      # the listing is not real
    "rude_or_abusive",
    "other",
)
# Which reasons fit which target: a person by their role, or a listing.
REASONS_BY_TARGET = {
    "farmer": ("not_as_shown", "did_not_deliver", "rude_or_abusive", "other"),
    "buyer": ("did_not_pay", "did_not_come", "rude_or_abusive", "other"),
    "listing": ("not_as_shown", "fake_listing", "other"),
}

COMPLAINT_STATUSES = ("open", "dismissed", "warned", "suspended", "listing_paused")
# Admin action -> the complaint's new status.
ADMIN_ACTIONS = {"dismiss": "dismissed", "warn": "warned", "suspend": "suspended", "pause_listing": "listing_paused"}
COMPLAINT_TRANSITIONS = {"open": set(ADMIN_ACTIONS.values()), **{s: set() for s in COMPLAINT_STATUSES if s != "open"}}
NOTE_MAX = 300


def target_kind(target_type: str, target_role: str | None) -> str | None:
    """'listing', or the reported person's role ('farmer' / 'buyer'). None for anyone else (admins cannot be reported)."""
    if target_type == "listing":
        return "listing"
    if target_type == "user" and target_role in ("farmer", "buyer"):
        return target_role
    return None


def reason_fits(reason: str, kind: str | None) -> bool:
    return kind is not None and reason in REASONS_BY_TARGET.get(kind, ())


def needs_note(reason: str) -> bool:
    """'Other' must say what happened."""
    return reason == "other"


def action_fits(action: str, target_type: str) -> bool:
    """Pausing works only on a listing. Warn and suspend work on a person, and on a listing (they reach its farmer)."""
    if action not in ADMIN_ACTIONS:
        return False
    return action != "pause_listing" or target_type == "listing"


def can_transition(current: str, new: str) -> bool:
    return new in COMPLAINT_TRANSITIONS.get(current, set())


def can_report_person(reporter_role: str, target_role: str | None, had_dealings: bool) -> bool:
    """A farmer reports a buyer and a buyer reports a farmer, and only someone they had an order or offer with."""
    return (
        reporter_role in ("farmer", "buyer")
        and target_role in ("farmer", "buyer")
        and target_role != reporter_role
        and had_dealings
    )
