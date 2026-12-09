"""3 Dec 2026: login needs only the right password; the emailed login code is asked only with LOGIN_EMAIL_CODE=true.
Runs against a fake database: no real account, no email."""
from datetime import datetime, timezone

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pymongo")

from fastapi import HTTPException  # noqa: E402

from app.config import Settings  # noqa: E402
from app.routers import auth, otp as otp_routes  # noqa: E402
from app.security import hash_password  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

SECRET = "k" * 40


@pytest.fixture
def setup(monkeypatch):
    db = FakeDb()
    db.users.insert_one({
        "_id": "u1", "role": "farmer", "full_name": "Sita Rai", "phone": "+9779812345678", "email": "sita@mail.com",
        "password_hash": hash_password("abc123"), "status": "active", "language": "en",
        "created_at": datetime(2026, 11, 20, tzinfo=timezone.utc),
    })
    sent = []
    state = {"settings": Settings(_env_file=None, jwt_secret=SECRET)}
    monkeypatch.setattr(auth, "get_settings", lambda: state["settings"])
    monkeypatch.setattr(auth, "get_jwt_secret", lambda: SECRET)
    monkeypatch.setattr(otp_routes, "get_jwt_secret", lambda: SECRET)
    monkeypatch.setattr(otp_routes, "send_code", lambda *a: sent.append(a))
    auth.throttle.reset("phone:+9779812345678")
    return db, sent, state


def test_setting_is_off_by_default():
    assert Settings(_env_file=None).login_email_code is False


def test_right_password_logs_in_without_a_code(setup):
    db, sent, _ = setup
    out = auth._login("9812345678", "abc123", db, remember=True)
    assert out.access_token and not out.two_step_required and out.remember_token
    assert sent == [] and db.otps.docs == []  # no code made or emailed


def test_wrong_password_still_refused(setup):
    db, sent, _ = setup
    with pytest.raises(HTTPException) as e:
        auth._login("9812345678", "wrong1", db)
    assert e.value.status_code == 401 and sent == []


def test_code_step_comes_back_when_switched_on(setup):
    db, sent, state = setup
    state["settings"] = Settings(_env_file=None, jwt_secret=SECRET, login_email_code=True)
    out = auth._login("9812345678", "abc123", db)
    assert out.two_step_required and out.challenge_token and not out.access_token
    assert sent and sent[0][1] == "sita@mail.com"
