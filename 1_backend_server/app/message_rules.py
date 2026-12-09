"""Messages on an order between the farmer and the buyer (shop owner). Standard library only.

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.

Why: the Call button stays the main way to talk, because many farmers find typing hard. Messages are added next to it:
  * Ready-made messages to tap ("The produce is ready", "Please call me", ...). Only their key is saved, so each person
    reads them in their own language (English or Nepali), and nobody has to type.
  * A short typed message for people who can type.
  * Everything stays inside Krishak Sathi: no buttons to WhatsApp or Viber (the student's decision, 3 Dec 2026: farmers
    should not be sent out of the app). No voice messages yet (they would need the microphone, which phones allow only
    over HTTPS, and they take much more database space).

Rules:
  * Messages open at the same time as the phone numbers: once the farmer accepts the order. Writing is allowed while the
    order is accepted or delivered; after that the messages can still be read.
  * Only the order's farmer and buyer write. The admin can read the messages of an order only when someone reported a
    problem about that order, and each reading is written to the activity log.
  * A typed message is at most 200 characters; at most 100 messages per order.
  * The database deletes each message 180 days after it was sent (a TTL index), so the space used stays small.
"""

OPEN_FOR_MESSAGES = ("accepted", "delivered")
TEXT_MAX = 200
MAX_PER_ORDER = 100
KEEP_DAYS = 180

# Ready-made messages each side may tap. The app shows them as text_msg_q_<key> in the reader's language.
QUICK_REPLIES = {
    "farmer": ("ready", "bringing_now", "late", "where_meet", "call_me", "ok", "thanks"),
    "buyer": ("coming_now", "late", "where_meet", "call_me", "ok", "thanks"),
}
# The same messages in English, for the activity log and anything outside the app.
QUICK_REPLY_EN = {
    "ready": "The produce is ready. You can collect it.",
    "bringing_now": "I am bringing the produce now.",
    "coming_now": "I am coming to collect it now.",
    "late": "I will be a little late.",
    "where_meet": "Where shall we meet?",
    "call_me": "Please call me.",
    "ok": "OK, agreed.",
    "thanks": "Thank you.",
}


class MessageError(ValueError):
    """A message that breaks a rule; the text is shown to the person."""


def can_write(order_status: str, role: str) -> bool:
    """Only the farmer and the buyer, and only while the order is accepted or delivered."""
    return role in QUICK_REPLIES and order_status in OPEN_FOR_MESSAGES


def check_message(role: str, quick: str | None, text: str | None) -> tuple[str | None, str | None]:
    """Exactly one of a ready-made message (its key) or a typed text. Returns (quick, text), the text cleaned."""
    text = (" ".join(text.split()) or None) if text else None  # only spaces counts as no text
    if (quick is None) == (text is None):
        raise MessageError("Send either a ready-made message or a typed one.")
    if quick is not None and quick not in QUICK_REPLIES.get(role, ()):
        raise MessageError("Unknown ready-made message.")
    if text is not None and len(text) > TEXT_MAX:
        raise MessageError(f"A message can be at most {TEXT_MAX} characters.")
    return quick, text


def admin_may_read(reported_order: bool) -> bool:
    """The admin reads an order's messages only when someone reported a problem about that order."""
    return reported_order
