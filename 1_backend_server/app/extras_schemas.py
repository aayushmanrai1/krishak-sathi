"""Shapes for: crop problem reports, crop guidance, input-shop directory, nearby shops.

STATUS: PROPOSED (not in the approved synopsis list; they come from the UI design). No AI is involved anywhere here.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.listing_rules import clean_text, pilot_district, validate_coordinates
from app.listing_schemas import Crop
from app.validators import normalize_phone

Duration = Literal["days_1_2", "days_3_7", "weeks_1_2", "weeks_over_2"]
ReportStatus = Literal["new", "reviewed", "needs_details", "referred"]


# ---------------- crop problem reports ----------------
class CropReportIn(BaseModel):
    crop: Crop
    symptoms: str = Field(min_length=3, max_length=400, description="What is the farmer seeing?")
    duration: Duration
    district: str | None = Field(default=None, max_length=60)

    @field_validator("symptoms", "district")
    @classmethod
    def _t(cls, v):
        v = clean_text(v)
        return v

    @field_validator("district")
    @classmethod
    def _pilot(cls, v):
        return pilot_district(v)

    @field_validator("symptoms")
    @classmethod
    def _need_text(cls, v):
        if not v or len(v) < 3:
            raise ValueError("Please describe what you see.")
        return v


class CropReportStatusIn(BaseModel):
    status: Literal["reviewed", "needs_details", "referred"]
    note: str = Field(min_length=3, max_length=300)

    @field_validator("note")
    @classmethod
    def _n(cls, v):
        v = clean_text(v)
        if not v or len(v) < 3:
            raise ValueError("Please write a short note.")
        return v


class CropReportOut(BaseModel):
    id: str
    farmer_id: str
    farmer_name: str
    crop: str
    symptoms: str
    duration: str
    district: str | None = None
    status: str
    admin_note: str | None = None
    zone: str | None = None
    altitude_m: int | None = None
    photo_id: str | None = None
    created_at: datetime
    updated_at: datetime


class CropReportPage(BaseModel):
    total: int
    items: list[CropReportOut]


# ---------------- crop guidance (written by admin from verified sources) ----------------
class GuideIn(BaseModel):
    seed_rate: str | None = Field(default=None, max_length=200)
    compost: str | None = Field(default=None, max_length=200)
    fertilizer: str | None = Field(default=None, max_length=300)
    timing: str | None = Field(default=None, max_length=300)
    source: str = Field(min_length=3, max_length=200, description="Where the numbers come from, and the date")
    # Optional numbers used by the input calculator (per 1 ropani). Leave empty if there is no verified figure.
    seed_per_ropani: float | None = Field(default=None, gt=0, le=100000)
    seed_unit: str | None = Field(default=None, max_length=20)
    compost_kg_per_ropani: float | None = Field(default=None, gt=0, le=100000)
    published: bool = False

    @field_validator("seed_rate", "compost", "fertilizer", "timing", "source", "seed_unit")
    @classmethod
    def _t(cls, v):
        return clean_text(v)

    @model_validator(mode="after")
    def _need_something(self):
        if not any([self.seed_rate, self.compost, self.fertilizer, self.timing, self.seed_per_ropani, self.compost_kg_per_ropani]):
            raise ValueError("Enter at least one guidance item.")
        if self.seed_per_ropani is not None and not self.seed_unit:
            raise ValueError("Give the unit for the seed amount (for example g or kg).")
        return self


class GuideOut(BaseModel):
    crop: str
    seed_rate: str | None = None
    compost: str | None = None
    fertilizer: str | None = None
    timing: str | None = None
    source: str
    seed_per_ropani: float | None = None
    seed_unit: str | None = None
    compost_kg_per_ropani: float | None = None
    published: bool
    updated_at: datetime


# ---------------- input-shop directory (entered by admin) ----------------
class InputShopIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=60)
    municipality: str | None = Field(default=None, max_length=80)
    products: str = Field(min_length=2, max_length=200, description="For example: seeds, compost, fertilizer")
    phone: str | None = None
    latitude: float | None = None
    longitude: float | None = None

    @field_validator("name", "district", "municipality", "products")
    @classmethod
    def _t(cls, v):
        return clean_text(v)

    @field_validator("district")
    @classmethod
    def _pilot(cls, v):
        return pilot_district(v)

    @field_validator("phone")
    @classmethod
    def _p(cls, v):
        return normalize_phone(v) if v else None

    @model_validator(mode="after")
    def _coords(self):
        validate_coordinates(self.latitude, self.longitude)
        return self


class InputShopOut(BaseModel):
    id: str
    name: str
    district: str
    municipality: str | None = None
    products: str
    phone: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    active: bool
    note: str = "Availability and prices must be confirmed with the shop."


class InputShopPage(BaseModel):
    total: int
    items: list[InputShopOut]


class ActiveIn(BaseModel):
    active: bool


# ---------------- nearby shops (for farmers) ----------------
class NearbyShop(BaseModel):
    shop_name: str
    district: str
    municipality: str | None = None
    latitude: float
    longitude: float
    distance_km: float


class NearbyShopsOut(BaseModel):
    origin_latitude: float
    origin_longitude: float
    radius_km: float
    items: list[NearbyShop]
    note: str = "Shop positions are approximate (about 1 km). Distances are straight-line."
