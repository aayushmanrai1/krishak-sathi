"""Business rules for orders, deliveries and payments. Standard library only.

IMPORTANT definitions (they match the project document's three separate ideas):
  * RECORDING a payment : someone writes down that money changed hands.
  * VERIFYING a payment : the person who RECEIVED the money confirms it. Only confirmed
                          payments reduce what the buyer owes.
  * PROCESSING a payment: moving money online. NOT built. Krishak Sathi only keeps records.
"""
import re
from datetime import date, timedelta

PAYMENT_METHODS = ("cash", "bank_transfer", "esewa", "khalti", "other")

ORDER_TRANSITIONS = {
    "requested": {"accepted", "rejected", "cancelled"},
    "accepted": {"delivered", "cancelled"},
    "delivered": {"completed"},
    "rejected": set(),
    "cancelled": set(),
    "completed": set(),
}

PAYMENT_TRANSITIONS = {
    "recorded": {"confirmed", "rejected", "voided"},
    "confirmed": {"voided"},  # admin only
    "rejected": set(),
    "voided": set(),
}


def can_order_transition(current: str, new: str) -> bool:
    return new in ORDER_TRANSITIONS.get(current, set())


def can_payment_transition(current: str, new: str) -> bool:
    return new in PAYMENT_TRANSITIONS.get(current, set())


def can_cancel(order_status: str, actor: str) -> bool:
    """Before the farmer answers only the buyer can withdraw; once accepted either side can cancel."""
    if order_status == "requested":
        return actor == "buyer"
    if order_status == "accepted":
        return actor in ("buyer", "farmer")
    return False


def can_record_payment(order_status: str) -> bool:
    return order_status in ("accepted", "delivered")


def payment_status(order_status: str, due: int, paid: int) -> str:
    """'pending' (nothing confirmed yet), 'partial', 'paid', or 'not_applicable'."""
    if order_status in ("requested", "rejected", "cancelled"):
        return "not_applicable"
    if paid <= 0:
        return "pending"
    if paid >= due:
        return "paid"
    return "partial"


def is_ready_to_complete(order: dict) -> bool:
    """Completed = delivery recorded AND accepted by the buyer (or settled by an admin) AND fully paid."""
    delivery = order.get("delivery") or {}
    return (
        order.get("status") == "delivered"
        and delivery.get("confirmed_at") is not None
        and not delivery.get("disputed")
        and order.get("balance_paisa") == 0
    )


def validate_needed_by(value: str, today: date | None = None) -> str:
    today = today or date.today()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise ValueError("Use the date format YYYY-MM-DD.")
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValueError("That date does not exist.")
    if d < today - timedelta(days=1):
        raise ValueError("The date cannot be in the past.")
    if d > today + timedelta(days=365):
        raise ValueError("The date is too far ahead.")
    return value


def validate_payment_date(value: str, today: date | None = None) -> str:
    """Date the money changed hands: not in the future (1 day grace), not older than a year."""
    today = today or date.today()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise ValueError("Use the date format YYYY-MM-DD.")
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValueError("That date does not exist.")
    if d > today + timedelta(days=1):
        raise ValueError("The payment date cannot be in the future.")
    if d < today - timedelta(days=365):
        raise ValueError("The payment date is more than a year ago.")
    return value
