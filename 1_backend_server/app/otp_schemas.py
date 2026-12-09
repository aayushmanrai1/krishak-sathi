"""Shapes for one-time codes, password reset, change of phone number and remember-me. STATUS: PROPOSED."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from app.validators import normalize_email, normalize_identifier, normalize_phone


class OtpRequestIn(BaseModel):
    purpose: Literal["register", "reset"]
    identifier: str = Field(min_length=3, max_length=254, description="Email (sign-up) or phone/email (forgot password)")

    @field_validator("identifier")
    @classmethod
    def _clean(cls, v: str) -> str:
        return v.strip()


class OtpVerifyIn(OtpRequestIn):
    code: str = Field(min_length=4, max_length=8, pattern=r"^\d+$")


class OtpSentOut(BaseModel):
    sent: bool = True
    sent_to: str | None = Field(default=None, description="Masked address the code went to, e.g. r***@mail.com")
    message: str
    resend_after_seconds: int
    expires_in_minutes: int


class ProofOut(BaseModel):
    proof_token: str
    expires_in_minutes: int


class PasswordResetIn(BaseModel):
    proof_token: str = Field(min_length=20, max_length=2000)
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)


class PhoneOtpIn(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def _p(cls, v: str) -> str:
        return normalize_phone(v)


class PhoneVerifyIn(PhoneOtpIn):
    code: str = Field(min_length=4, max_length=8, pattern=r"^\d+$")


class PhoneChangeIn(BaseModel):
    proof_token: str = Field(min_length=20, max_length=2000)
    password: str = Field(min_length=1, max_length=128)


class LoginCodeIn(BaseModel):
    challenge_token: str = Field(min_length=20, max_length=2000)
    code: str = Field(min_length=4, max_length=8, pattern=r"^\d+$")
    remember: bool = False


class EmailOtpIn(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def _e(cls, v: str) -> str:
        return normalize_email(v)


class EmailVerifyIn(EmailOtpIn):
    code: str = Field(min_length=4, max_length=8, pattern=r"^\d+$")


class EmailAddIn(BaseModel):
    proof_token: str = Field(min_length=20, max_length=2000)
    password: str = Field(min_length=1, max_length=128)


class RememberIn(BaseModel):
    remember_token: str = Field(min_length=20, max_length=200)


class HandoverOut(BaseModel):
    code: str
    note: str = "Show this code to the farmer only when you receive the produce."


__all__ = ["normalize_identifier"]
