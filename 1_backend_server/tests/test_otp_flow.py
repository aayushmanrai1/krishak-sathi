"""Runs the one-time-code rules (limits, wrong tries, one-time proofs, remember tokens) against a fake database."""
from datetime import timedelta

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pymongo")

from fastapi import HTTPException  # noqa: E402

from app import otp  # noqa: E402
from app.routers import otp as routes  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

SECRET = "k" * 40
PHONE = "+9779812345678"


@pytest.fixture
def env(monkeypatch):
    sent = []
    monkeypatch.setattr(routes, "get_jwt_secret", lambda: SECRET)
    monkeypatch.setattr(routes, "send_code", lambda kind, target, code, purpose: sent.append((target, code, purpose)))
    return FakeDb(), sent


def status_of(fn, *a, **k):
    with pytest.raises(HTTPException) as e:
        fn(*a, **k)
    return e.value.status_code


def test_correct_code_gives_proof(env):
    db, sent = env
    routes.issue_code(db, "register", "phone", PHONE)
    assert sent[0][0] == PHONE and len(sent[0][1]) == 6
    routes.check_code(db, "register", PHONE, sent[0][1])  # no error
    assert "code_hash" in db.otps.docs[0] and sent[0][1] not in str(db.otps.docs[0].values())


def test_resend_cooldown(env):
    db, _ = env
    routes.issue_code(db, "register", "phone", PHONE)
    assert status_of(routes.issue_code, db, "register", "phone", PHONE) == 429


def test_hourly_limit(env):
    db, _ = env
    for _ in range(otp.MAX_CODES_PER_HOUR):
        routes.issue_code(db, "register", "phone", PHONE)
        for d in db.otps.docs:
            d["created_at"] -= timedelta(seconds=120)
    assert status_of(routes.issue_code, db, "register", "phone", PHONE) == 429


def test_wrong_code_five_times_cancels_it(env):
    db, sent = env
    routes.issue_code(db, "reset", "phone", PHONE)
    real = sent[0][1]
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(otp.MAX_WRONG_TRIES):
        assert status_of(routes.check_code, db, "reset", PHONE, wrong) == 400
    assert status_of(routes.check_code, db, "reset", PHONE, real) == 400  # even the right one is dead now


def test_code_works_once(env):
    db, sent = env
    routes.issue_code(db, "reset", "phone", PHONE)
    routes.check_code(db, "reset", PHONE, sent[0][1])
    assert status_of(routes.check_code, db, "reset", PHONE, sent[0][1]) == 400


def test_expired_code(env):
    db, sent = env
    routes.issue_code(db, "reset", "phone", PHONE)
    db.otps.docs[0]["expires_at"] -= timedelta(minutes=30)
    assert status_of(routes.check_code, db, "reset", PHONE, sent[0][1]) == 400


def test_code_for_other_purpose_or_number_fails(env):
    db, sent = env
    routes.issue_code(db, "register", "phone", PHONE)
    assert status_of(routes.check_code, db, "reset", PHONE, sent[0][1]) == 400
    assert status_of(routes.check_code, db, "register", "+9779800000000", sent[0][1]) == 400


def test_unknown_number_gets_no_code_and_cannot_verify(env):
    db, sent = env
    out = routes.issue_code(db, "reset", "phone", PHONE, deliver=False)
    assert sent == [] and out.message == routes.GENERIC_SENT
    assert status_of(routes.check_code, db, "reset", PHONE, "123456") == 400


def test_new_code_replaces_old_one(env):
    db, sent = env
    routes.issue_code(db, "reset", "phone", PHONE)
    for d in db.otps.docs:
        d["created_at"] -= timedelta(seconds=120)
    routes.issue_code(db, "reset", "phone", PHONE)
    assert status_of(routes.check_code, db, "reset", PHONE, sent[0][1]) == 400 or sent[0][1] == sent[1][1]
    routes.check_code(db, "reset", PHONE, sent[1][1])


def test_change_phone_code_bound_to_user(env):
    db, sent = env
    routes.issue_code(db, "change_phone", "phone", PHONE, user_id="u1")
    assert status_of(routes.check_code, db, "change_phone", PHONE, sent[0][1], "u2") == 400
    routes.check_code(db, "change_phone", PHONE, sent[0][1], "u1")


def test_proof_works_once(env):
    db, _ = env
    token = otp.create_proof("reset", PHONE, SECRET)
    assert routes.use_proof(db, token, "reset")["target"] == PHONE
    assert status_of(routes.use_proof, db, token, "reset") == 400
    assert status_of(routes.use_proof, db, otp.create_proof("register", PHONE, SECRET), "reset") == 400


def test_remember_tokens_are_limited_and_hashed(env):
    db, _ = env
    tokens = [routes.issue_remember_token(db, "u1") for _ in range(otp.MAX_REMEMBER_TOKENS + 3)]
    assert len(db.remember_tokens.docs) == otp.MAX_REMEMBER_TOKENS
    assert all(t not in str(d) for t in tokens for d in db.remember_tokens.docs)


def test_reset_code_goes_to_the_email_on_file(env):
    db, sent = env
    db.users.insert_one({"phone": PHONE, "email": "ram@mail.com", "status": "active"})
    user, kind, target = routes._reset_delivery(db, "phone", PHONE)
    assert (kind, target) == ("email", "ram@mail.com") and user is not None
    out = routes.issue_code(db, "reset", kind, target, user_id="u1", show_to=False)
    assert out.sent_to is None  # does not tell a stranger where the code went
    routes.check_code(db, "reset", target, sent[0][1])


def test_reset_without_email_uses_the_phone_and_unknown_gets_nothing(env):
    db, _ = env
    db.users.insert_one({"phone": PHONE, "status": "active"})
    assert routes._reset_delivery(db, "phone", PHONE)[1:] == ("phone", PHONE)
    user, kind, target = routes._reset_delivery(db, "phone", "+9779800000000")
    assert user is None and (kind, target) == ("phone", "+9779800000000")


def test_sent_to_is_masked(env):
    db, _ = env
    out = routes.issue_code(db, "register", "email", "ram@mail.com")
    assert out.sent_to == "r***@mail.com"


def test_peek_does_not_use_up_the_proof(env):
    db, _ = env
    token = otp.create_proof("register", "ram@mail.com", SECRET)
    assert routes.peek_proof(token, "register")["target"] == "ram@mail.com"
    assert routes.peek_proof(token, "register")  # still fine
    assert routes.use_proof(db, token, "register")  # and can still be used once
    assert status_of(routes.use_proof, db, token, "register") == 400


def test_hourly_limit_is_per_purpose(env):
    db, _ = env
    for _ in range(otp.MAX_CODES_PER_HOUR):
        routes.issue_code(db, "login", "email", "ram@mail.com")
        for d in db.otps.docs:
            d["created_at"] -= timedelta(seconds=120)
    assert status_of(routes.issue_code, db, "login", "email", "ram@mail.com") == 429
    routes.issue_code(db, "change_phone", "email", "ram@mail.com")  # another purpose is still allowed


def test_failed_send_does_not_count_and_the_earlier_code_keeps_working(env, monkeypatch):
    """2 Dec 2026: if the email could not be sent, the person can ask again at once (no 60-second wait)
    and a code that did arrive earlier still works."""
    db, sent = env
    routes.issue_code(db, "login", "email", "ram@mail.com", user_id="u1")
    first_code = sent[0][1]
    db.otps.docs[0]["created_at"] -= timedelta(seconds=otp.RESEND_SECONDS + 1)

    def broken(*a):
        raise HTTPException(status_code=503, detail="The code could not be sent.")

    monkeypatch.setattr(routes, "send_code", broken)
    assert status_of(routes.issue_code, db, "login", "email", "ram@mail.com", user_id="u1") == 503
    assert len(db.otps.docs) == 1  # the failed code was removed
    routes.check_code(db, "login", "ram@mail.com", first_code, user_id="u1")  # the earlier code still works


def test_newest_code_replaces_the_older_one(env):
    db, sent = env
    routes.issue_code(db, "login", "email", "ram@mail.com", user_id="u1")
    db.otps.docs[0]["created_at"] -= timedelta(seconds=otp.RESEND_SECONDS + 1)
    routes.issue_code(db, "login", "email", "ram@mail.com", user_id="u1")
    assert status_of(routes.check_code, db, "login", "ram@mail.com", sent[0][1], user_id="u1") == 400
    routes.check_code(db, "login", "ram@mail.com", sent[1][1], user_id="u1")
