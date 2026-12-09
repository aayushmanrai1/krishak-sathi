import time

import jwt
import pytest
from pydantic import ValidationError

from app import otp
from app.auth_schemas import LoginIn, RegisterIn
from app.order_schemas import DeliverIn
from app.otp_schemas import OtpVerifyIn, PasswordResetIn

SECRET = "s" * 40


def test_code_is_six_digits():
    for _ in range(200):
        c = otp.new_code()
        assert len(c) == 6 and c.isdigit()


def test_codes_are_not_all_the_same():
    assert len({otp.new_code() for _ in range(50)}) > 20


def test_hash_matches_only_the_same_purpose_target_and_code():
    h = otp.hash_code("123456", "register", "+9779812345678", SECRET)
    assert otp.code_matches("123456", h, "register", "+9779812345678", SECRET)
    assert otp.code_matches(" 123456 ", h, "register", "+9779812345678", SECRET)
    assert not otp.code_matches("123457", h, "register", "+9779812345678", SECRET)
    assert not otp.code_matches("123456", h, "reset", "+9779812345678", SECRET)  # other purpose
    assert not otp.code_matches("123456", h, "register", "+9779800000000", SECRET)  # other number
    assert not otp.code_matches("123456", h, "register", "+9779812345678", "t" * 40)  # other secret
    assert "123456" not in h


def test_mask():
    assert otp.mask_target("+9779812345678") == "+977******5678"
    assert otp.mask_target("ram@mail.com") == "r***@mail.com"


def test_proof_round_trip_and_checks():
    t = otp.create_proof("reset", "+9779812345678", SECRET)
    p = otp.read_proof(t, "reset", SECRET)
    assert p["target"] == "+9779812345678" and p["jti"]
    with pytest.raises(otp.ProofError):
        otp.read_proof(t, "register", SECRET)  # wrong purpose
    with pytest.raises(otp.ProofError):
        otp.read_proof(t, "reset", "x" * 40)  # wrong secret
    with pytest.raises(otp.ProofError):
        otp.read_proof("garbage", "reset", SECRET)


def test_proofs_have_different_ids():
    a = otp.read_proof(otp.create_proof("reset", "x", SECRET), "reset", SECRET)
    b = otp.read_proof(otp.create_proof("reset", "x", SECRET), "reset", SECRET)
    assert a["jti"] != b["jti"]


def test_expired_proof_refused():
    t = otp.create_proof("reset", "x", SECRET, minutes=-1)
    with pytest.raises(otp.ProofError):
        otp.read_proof(t, "reset", SECRET)


def test_login_token_is_not_a_proof():
    from app.security import create_access_token

    with pytest.raises(otp.ProofError):
        otp.read_proof(create_access_token("u1", "farmer", SECRET, 5), "reset", SECRET)


def test_proof_cannot_be_used_as_login_token():
    from app.security import TokenError, decode_access_token

    t = otp.create_proof("reset", "x", SECRET)
    # it has no 'sub', so login rejects it
    with pytest.raises(TokenError):
        decode_access_token(t, SECRET)


def test_remember_token_hash():
    t = otp.new_remember_token()
    assert len(t) >= 40 and t != otp.new_remember_token()
    assert otp.hash_remember_token(t) == otp.hash_remember_token(t) != t


def test_handover_code_is_stable_per_order_and_secret():
    a = otp.handover_code("order1", SECRET)
    assert a == otp.handover_code("order1", SECRET) and len(a) == 6 and a.isdigit()
    assert otp.handover_matches(a, "order1", SECRET)
    assert not otp.handover_matches(a, "order2", SECRET) or otp.handover_code("order2", SECRET) == a
    assert not otp.handover_matches("", "order1", SECRET)
    codes = {otp.handover_code(f"o{i}", SECRET) for i in range(100)}
    assert len(codes) > 90


def test_schemas():
    ok = dict(role="farmer", full_name="Ram Rai", phone="9812345678", email="ram@mail.com", password="longenough1", proof_token="p" * 30)
    assert RegisterIn(**ok).phone == "+9779812345678"
    with pytest.raises(ValidationError):
        RegisterIn(**{k: v for k, v in ok.items() if k != "proof_token"})
    assert LoginIn(identifier="9812345678", password="x").remember is False
    assert OtpVerifyIn(purpose="reset", identifier="a@b.co", code="123456")
    for bad in ("12ab56", "123", "1234567890"):
        with pytest.raises(ValidationError):
            OtpVerifyIn(purpose="reset", identifier="a@b.co", code=bad)
    with pytest.raises(ValidationError):
        OtpVerifyIn(purpose="change_phone", identifier="9812345678", code="123456")  # has its own endpoints
    with pytest.raises(ValidationError):
        PasswordResetIn(proof_token="p" * 30, new_password="short")
    with pytest.raises(ValidationError):
        DeliverIn(quantity=5)  # handover code is required
    assert DeliverIn(quantity=5, handover_code="123456").handover_code == "123456"
    with pytest.raises(ValidationError):
        DeliverIn(quantity=5, handover_code="12345")


def test_two_step_schemas():
    from app.otp_schemas import LoginCodeIn

    assert LoginCodeIn(challenge_token="c" * 30, code="123456").remember is False
    with pytest.raises(ValidationError):
        LoginCodeIn(challenge_token="c" * 30, code="abcdef")
