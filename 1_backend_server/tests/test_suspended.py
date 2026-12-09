"""A suspended account is told why (found in the 24 Nov 2026 browser test: the person was logged out silently)."""
import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app import deps  # noqa: E402
from app.routers import auth  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402

SECRET = "s" * 40


class Users:
    def __init__(self, user):
        self.user = user

    def find_one(self, query, *a, **k):
        return self.user


class Db:
    def __init__(self, user):
        self.users = Users(user)


def _user(status):
    return {"_id": ObjectId(), "role": "buyer", "full_name": "Test Buyer", "phone": "+9779800000001",
            "password_hash": hash_password("right-password"), "status": status}


def test_logged_in_call_by_a_suspended_user_says_so(monkeypatch):
    monkeypatch.setattr(deps, "get_jwt_secret", lambda: SECRET)
    user = _user("suspended")
    token = create_access_token(str(user["_id"]), "buyer", SECRET, 10)
    with pytest.raises(HTTPException) as e:
        deps.get_current_user(token, Db(user))
    assert e.value.status_code == 401
    assert "suspended" in e.value.detail
    assert e.value.headers["X-Account-Status"] == "suspended"


def test_active_user_still_gets_in(monkeypatch):
    monkeypatch.setattr(deps, "get_jwt_secret", lambda: SECRET)
    user = _user("active")
    token = create_access_token(str(user["_id"]), "buyer", SECRET, 10)
    assert deps.get_current_user(token, Db(user)) is user


def test_login_by_a_suspended_user_says_so(monkeypatch):
    monkeypatch.setattr(auth, "get_jwt_secret", lambda: SECRET)
    with pytest.raises(HTTPException) as e:
        auth._login("9800000001", "right-password", Db(_user("suspended")))
    assert e.value.status_code == 403
    assert e.value.headers["X-Account-Status"] == "suspended"
