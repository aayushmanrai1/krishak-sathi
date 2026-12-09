"""One-time codes (OTP), proof tokens, remember-me tokens and the delivery handover code. Pure logic, no database.

STATUS: PROPOSED (the master document leaves the OTP provider open). How it works:
  1. The person asks for a code (sign-up, forgot password or change number).
  2. The server stores only a HASH of the code, valid for 10 minutes, at most 5 wrong tries.
  3. A correct code gives a short-lived "proof token" that can be used ONCE for the action it was issued for.
"""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

CODE_LENGTH = 6
CODE_TTL_MINUTES = 10
MAX_WRONG_TRIES = 5
RESEND_SECONDS = 60
MAX_CODES_PER_HOUR = 5
PROOF_MINUTES = 15
REMEMBER_DAYS = 30
MAX_REMEMBER_TOKENS = 10
PURPOSES = ("register", "reset", "change_phone", "login", "add_email")


class ProofError(Exception):
    """The proof token is missing, wrong, expired or for a different action."""


def new_code() -> str:
    return f"{secrets.randbelow(10 ** CODE_LENGTH):0{CODE_LENGTH}d}"


def hash_code(code: str, purpose: str, target: str, secret: str) -> str:
    """The code is tied to its purpose and target, so a code for one thing cannot be used for another."""
    message = f"{purpose}|{target}|{code}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def code_matches(code: str, stored_hash: str, purpose: str, target: str, secret: str) -> bool:
    return hmac.compare_digest(hash_code(code.strip(), purpose, target, secret), stored_hash)


def mask_target(target: str) -> str:
    """'+9779812345678' -> '+977*****5678';  'ram@mail.com' -> 'r***@mail.com'."""
    if "@" in target:
        name, domain = target.split("@", 1)
        return f"{name[:1]}***@{domain}"
    return f"{target[:4]}{'*' * max(len(target) - 8, 1)}{target[-4:]}"


# ---------- proof tokens ----------

def create_proof(purpose: str, target: str, secret: str, user_id: str | None = None, minutes: int = PROOF_MINUTES) -> str:
    now = datetime.now(timezone.utc)
    payload = {"typ": "proof", "purpose": purpose, "target": target, "jti": uuid.uuid4().hex,
               "iat": now, "exp": now + timedelta(minutes=minutes)}
    if user_id:
        payload["uid"] = user_id
    return jwt.encode(payload, secret, algorithm="HS256")


def read_proof(token: str, purpose: str, secret: str) -> dict:
    """Returns the payload, or raises ProofError. A normal login token is never accepted here."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "jti"]})
    except jwt.PyJWTError as error:
        raise ProofError(str(error)) from error
    if payload.get("typ") != "proof" or payload.get("purpose") != purpose:
        raise ProofError("wrong kind of proof")
    return payload


# ---------- remember-me ----------

def new_remember_token() -> str:
    return secrets.token_urlsafe(32)


def hash_remember_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------- handover code (buyer shows it, farmer types it when handing over the produce) ----------

def handover_code(order_id: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), f"handover|{order_id}".encode("utf-8"), hashlib.sha256).digest()
    return f"{int.from_bytes(digest[:4], 'big') % 10 ** CODE_LENGTH:0{CODE_LENGTH}d}"


def handover_matches(entered: str, order_id: str, secret: str) -> bool:
    return hmac.compare_digest((entered or "").strip(), handover_code(order_id, secret))
