"""Shared checks used by protected endpoints: who is calling, and are they allowed?"""
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db
from app.security import TokenError, decode_access_token

# tokenUrl makes the "Authorize" button on /docs ask for phone/email + password.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def get_jwt_secret() -> str:
    secret = get_settings().jwt_secret
    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Login is not set up on the server (JWT_SECRET missing or too short).",
        )
    return secret


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(status_code=401, detail=message, headers={"WWW-Authenticate": "Bearer"})


SUSPENDED_MESSAGE = "This account has been suspended. Please contact the Krishak Sathi admin."


def account_suspended(status_code: int = 401) -> HTTPException:
    """A suspended account is told so. The X-Account-Status header lets the apps show the reason in Nepali too
    (before 24 Nov 2026 the person was logged out without being told why)."""
    headers = {"X-Account-Status": "suspended"}
    if status_code == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return HTTPException(status_code=status_code, detail=SUSPENDED_MESSAGE, headers=headers)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Database = Depends(get_db),
) -> dict:
    if not token:
        raise _unauthorized("Please log in first.")
    try:
        payload = decode_access_token(token, get_jwt_secret())
        user_id = ObjectId(payload["sub"])
    except (TokenError, InvalidId, KeyError):
        raise _unauthorized("Your login is not valid or has expired. Please log in again.")
    user = db.users.find_one({"_id": user_id})
    if user is not None and user.get("status") == "suspended":
        raise account_suspended()
    if user is None or user.get("status") != "active":
        raise _unauthorized("This account is not available.")
    return user


def require_roles(*roles: str):
    """Use as:  Depends(require_roles("admin"))  — role is read from the database, not the token."""

    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in roles:
            raise HTTPException(status_code=403, detail="You are not allowed to do this.")
        return user

    return checker
