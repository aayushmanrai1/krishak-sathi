import pytest

from app.security import (
    LoginThrottle,
    TokenError,
    check_password,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "x" * 40


def test_hash_and_verify():
    h = hash_password("correct horse")
    assert h.startswith("scrypt$") and "correct horse" not in h
    assert verify_password("correct horse", h)
    assert not verify_password("wrong", h)


def test_same_password_gives_different_hashes():
    assert hash_password("same-password") != hash_password("same-password")


@pytest.mark.parametrize("bad", ["", "nonsense", "scrypt$1$2$3", "bcrypt$a$b$c$d$e"])
def test_bad_stored_hash_never_verifies(bad):
    assert verify_password("anything", bad) is False


def test_check_password_unknown_user_is_false():
    assert check_password("whatever", None) is False


def test_token_round_trip():
    token = create_access_token("abc123", "farmer", SECRET, minutes=5)
    payload = decode_access_token(token, SECRET)
    assert payload["sub"] == "abc123" and payload["role"] == "farmer"


def test_expired_token_rejected():
    token = create_access_token("abc123", "farmer", SECRET, minutes=-1)
    with pytest.raises(TokenError):
        decode_access_token(token, SECRET)


def test_wrong_secret_rejected():
    token = create_access_token("abc123", "farmer", SECRET, minutes=5)
    with pytest.raises(TokenError):
        decode_access_token(token, "y" * 40)


def test_tampered_token_rejected():
    token = create_access_token("abc123", "farmer", SECRET, minutes=5)
    head, body, sig = token.split(".")
    with pytest.raises(TokenError):
        decode_access_token(f"{head}.{body}x.{sig}", SECRET)


def test_garbage_token_rejected():
    with pytest.raises(TokenError):
        decode_access_token("not-a-token", SECRET)


def test_throttle_blocks_after_five_failures_then_recovers():
    now = [1000.0]
    t = LoginThrottle(max_failures=5, window_seconds=900, clock=lambda: now[0])
    for _ in range(4):
        t.record_failure("phone:+9779812345678")
    assert not t.is_blocked("phone:+9779812345678")
    t.record_failure("phone:+9779812345678")
    assert t.is_blocked("phone:+9779812345678")
    assert not t.is_blocked("phone:+9779800000000")  # other users unaffected
    now[0] += 901
    assert not t.is_blocked("phone:+9779812345678")


def test_throttle_reset_after_success():
    t = LoginThrottle(max_failures=2)
    t.record_failure("k")
    t.record_failure("k")
    assert t.is_blocked("k")
    t.reset("k")
    assert not t.is_blocked("k")
