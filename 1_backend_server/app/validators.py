"""Phone / email cleaning for sign-up and login. Standard library only."""
import re

from app.kalimati.parsing import to_ascii_digits

PHONE_HELP = "Enter a valid Nepal mobile number (10 digits starting with 96, 97 or 98)."


def normalize_phone(raw: str) -> str:
    """'98-12345678', '+977 9812345678', '९८१२३४५६७८' -> '+9779812345678'. Raises ValueError."""
    s = to_ascii_digits(raw or "")
    s = re.sub(r"[\s\-().]", "", s)
    if s.startswith("+977"):
        s = s[4:]
    elif s.startswith("00977"):
        s = s[5:]
    elif s.startswith("977") and len(s) == 13:
        s = s[3:]
    if not re.fullmatch(r"9[678]\d{8}", s):
        raise ValueError(PHONE_HELP)
    return "+977" + s


def normalize_email(raw: str) -> str:
    """Lower-case and check the basic shape. Raises ValueError."""
    s = (raw or "").strip().lower()
    if len(s) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s):
        raise ValueError("Enter a valid email address.")
    return s


def normalize_identifier(raw: str) -> tuple[str, str]:
    """Login box accepts a phone or an email. Returns ('phone'|'email', cleaned value)."""
    text = (raw or "").strip()
    if "@" in text:
        return "email", normalize_email(text)
    return "phone", normalize_phone(text)
