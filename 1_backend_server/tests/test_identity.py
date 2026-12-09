import pytest
from pydantic import ValidationError

from app.auth_schemas import RegisterIn
from app.validators import normalize_email, normalize_identifier, normalize_phone


@pytest.mark.parametrize(
    "raw",
    ["9812345678", "+9779812345678", "+977 98-12345678", "9779812345678", "009779812345678",
     "९८१२३४५६७८", " 98 1234 5678 "],
)
def test_phone_variants_become_one_format(raw):
    assert normalize_phone(raw) == "+9779812345678"


@pytest.mark.parametrize("raw", ["", "12345", "9112345678", "981234567", "98123456789", "abcdefghij"])
def test_bad_phones_rejected(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)


def test_email():
    assert normalize_email("  Ram@Example.COM ") == "ram@example.com"
    for bad in ["", "ram", "ram@", "@x.com", "ram@x", "a b@x.com"]:
        with pytest.raises(ValueError):
            normalize_email(bad)


def test_identifier_detects_kind():
    assert normalize_identifier("98-12345678") == ("phone", "+9779812345678")
    assert normalize_identifier("Ram@Example.com") == ("email", "ram@example.com")


def good(**over):
    data = dict(role="farmer", full_name="Ram Bahadur Rai", phone="9812345678", password="longenough1", email="ram@mail.com", proof_token="p" * 30)
    data.update(over)
    return data


def test_register_ok_and_cleaned():
    r = RegisterIn(**good(full_name="  Ram   Rai ", email=" Ram@Mail.COM "))
    assert r.full_name == "Ram Rai" and r.phone == "+9779812345678" and r.email == "ram@mail.com"
    assert r.language == "ne"


def test_register_cannot_choose_admin():
    with pytest.raises(ValidationError):
        RegisterIn(**good(role="admin"))


@pytest.mark.parametrize(
    "over",
    [dict(password="short"), dict(phone="12345"), dict(full_name="R"), dict(email="nope"), dict(email=" "),
     dict(language="fr")],
)
def test_register_rejects_bad_input(over):
    with pytest.raises(ValidationError):
        RegisterIn(**good(**over))


def test_password_needs_6_or_more_characters():
    """2 Dec 2026: lowered from 8 to 6 for farmers and buyers (sign-up and forgot password)."""
    from app.otp_schemas import PasswordResetIn

    assert RegisterIn(**good(password="abc123")).password == "abc123"
    assert PasswordResetIn(proof_token="p" * 30, new_password="abc123").new_password == "abc123"
    with pytest.raises(ValidationError):
        RegisterIn(**good(password="abc12"))
    with pytest.raises(ValidationError):
        PasswordResetIn(proof_token="p" * 30, new_password="abc12")
