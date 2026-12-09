"""Passwords, login tokens and a simple login-attempt limiter.

* Passwords are stored only as scrypt hashes (never the password itself).
* Login tokens are signed JWTs (PyJWT). The token proves who you are for a limited time.
"""
import base64
import hashlib
import hmac
import os
import time
from datetime import datetime, timedelta, timezone

import jwt

_N, _R, _P = 2**14, 8, 1  # scrypt cost settings

# Shortest password a farmer or buyer may choose (sign-up and forgot password). Lowered from 8 to 6 on 2 Dec 2026
# at the student's request, so it is easier to remember. Admin accounts made with create_admin still need 8.
PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 128


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(digest_b64)
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=base64.b64decode(salt_b64),
            n=int(n), r=int(r), p=int(p), dklen=len(expected),
        )
        return hmac.compare_digest(digest, expected)
    except Exception:
        return False


_dummy_hash: str | None = None


def check_password(password: str, stored: str | None) -> bool:
    """Like verify_password, but takes the same time when the user does not exist."""
    global _dummy_hash
    if stored is None:
        if _dummy_hash is None:
            _dummy_hash = hash_password("not-a-real-password")
        verify_password(password, _dummy_hash)
        return False
    return verify_password(password, stored)


# ---------- tokens ----------

class TokenError(Exception):
    """The token is missing, wrong, tampered with or expired."""


def create_access_token(user_id: str, role: str, secret: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "role": role, "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str, secret: str) -> dict:
    try:
        return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError as error:
        raise TokenError(str(error)) from error


# ---------- login attempt limiter ----------

class LoginThrottle:
    """Blocks an account for a while after too many wrong passwords.

    Kept in memory, so it resets when the server restarts and is per server process.
    Good enough for the pilot; a shared store (e.g. the database) is needed for scale.
    """

    def __init__(self, max_failures: int = 5, window_seconds: int = 900, clock=time.monotonic):
        self.max_failures = max_failures
        self.window = window_seconds
        self.clock = clock
        self._failures: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = self.clock() - self.window
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def is_blocked(self, key: str) -> bool:
        return len(self._recent(key)) >= self.max_failures

    def record_failure(self, key: str) -> None:
        self._recent(key)
        self._failures.setdefault(key, []).append(self.clock())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
