"""Request and response shapes for sign-up, login and 'who am I'."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from app.validators import normalize_email, normalize_phone


class RegisterIn(BaseModel):
    # Admin accounts cannot be created here. They are provisioned by the project owner.
    role: Literal["farmer", "buyer"]
    full_name: str = Field(min_length=2, max_length=100)
    phone: str
    email: str  # verified with a one-time code; used for codes, password reset and 2-step login
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)
    language: Literal["ne", "en"] = "ne"
    # Proof that the email address was checked with a one-time code (from POST /api/auth/otp/verify)
    proof_token: str = Field(min_length=20, max_length=2000)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Enter your full name.")
        return v

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        return normalize_email(v)


class LoginIn(BaseModel):
    identifier: str = Field(min_length=3, max_length=254, description="Phone number or email")
    password: str = Field(min_length=1, max_length=128)
    remember: bool = False  # keep me logged in on this device (30 days, can be revoked)


class UserOut(BaseModel):
    id: str
    role: str
    full_name: str
    phone: str
    email: str | None = None
    language: str
    status: str
    created_at: datetime
    # Profile picture (Proposed, 4 Dec 2026): "preset:1".."preset:4", "photo:V" or None (initials). app/avatar_rules.py
    avatar: str | None = None


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    remember_token: str | None = None


class LoginOut(BaseModel):
    """Either a finished login, or a request for the emailed code (accounts with an email always need it)."""
    access_token: str | None = None
    token_type: str = "bearer"
    user: UserOut | None = None
    remember_token: str | None = None
    two_step_required: bool = False
    challenge_token: str | None = None
    sent_to: str | None = None
