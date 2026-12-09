"""Request and response shapes for harvest listings."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.listing_rules import clean_text, pilot_district, validate_coordinates, validate_ready_date
from app.money import has_max_two_decimals
from app.photo_rules import MAX_B64_CHARS, MAX_PHOTOS

Crop = Literal["tomato", "potato", "cauliflower", "cabbage", "green_beans"]
Unit = Literal["kg", "crate", "quintal"]
ListingStatus = Literal["draft", "active", "paused", "closed"]
ChangeableStatus = Literal["active", "paused", "closed"]


class _Fields(BaseModel):
    """Checks shared by create and update."""

    @field_validator("ready_date", check_fields=False)
    @classmethod
    def _date(cls, v):
        return validate_ready_date(v) if v is not None else v

    @field_validator("quantity", "price_per_unit", check_fields=False)
    @classmethod
    def _two_decimals(cls, v):
        if v is not None and not has_max_two_decimals(v):
            raise ValueError("Use at most 2 decimal places.")
        return v

    @field_validator("district", "municipality", "variety", "notes", check_fields=False)
    @classmethod
    def _text(cls, v):
        return clean_text(v)

    @field_validator("district", check_fields=False)
    @classmethod
    def _pilot(cls, v):
        return pilot_district(v)


class ListingCreate(_Fields):
    crop: Crop
    variety: str | None = Field(default=None, max_length=60)
    quantity: float = Field(ge=0.01, le=100000)
    unit: Unit
    price_per_unit: float = Field(ge=0.01, le=100000, description="NPR per chosen unit")
    ready_date: str = Field(description="YYYY-MM-DD (AD)")
    district: str = Field(min_length=2, max_length=60)
    municipality: str | None = Field(default=None, max_length=80)
    ward: int | None = Field(default=None, ge=1, le=35)
    latitude: float | None = None
    longitude: float | None = None
    share_exact_location: bool = False
    notes: str | None = Field(default=None, max_length=300)
    publish: bool = Field(default=False, description="true = publish now, false = save as draft")
    # Photos sent with the harvest (Proposed, 4 Dec 2026): base64 JPEGs, at least 1 to publish, at most MAX_PHOTOS.
    photos: list[Annotated[str, Field(min_length=100, max_length=MAX_B64_CHARS)]] = Field(
        default_factory=list, max_length=MAX_PHOTOS, description="base64 JPEG photos of the harvest"
    )

    @model_validator(mode="after")
    def _coords(self):
        validate_coordinates(self.latitude, self.longitude)
        return self


class ListingUpdate(_Fields):
    crop: Crop | None = None
    variety: str | None = Field(default=None, max_length=60)
    quantity: float | None = Field(default=None, ge=0.01, le=100000)
    unit: Unit | None = None
    price_per_unit: float | None = Field(default=None, ge=0.01, le=100000)
    ready_date: str | None = None
    district: str | None = Field(default=None, min_length=2, max_length=60)
    municipality: str | None = Field(default=None, max_length=80)
    ward: int | None = Field(default=None, ge=1, le=35)
    latitude: float | None = None
    longitude: float | None = None
    share_exact_location: bool | None = None
    notes: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _at_least_one(self):
        sent = self.model_fields_set
        if not sent:
            raise ValueError("Send at least one field to change.")
        for required in ("crop", "quantity", "unit", "price_per_unit", "ready_date", "district"):
            if required in sent and getattr(self, required) is None:
                raise ValueError(f"{required} cannot be empty.")
        if "latitude" in sent or "longitude" in sent:
            validate_coordinates(self.latitude, self.longitude)
        return self


class StatusChange(BaseModel):
    status: ChangeableStatus


class PhotoInfo(BaseModel):
    id: str
    added_at: datetime | None = None


class ListingOut(BaseModel):
    id: str
    farmer_id: str
    farmer_name: str
    crop: str
    variety: str | None = None
    quantity: float
    quantity_reserved: float
    quantity_sold: float
    quantity_remaining: float
    unit: str
    price_per_unit: float
    ready_date: str
    district: str
    municipality: str | None = None
    ward: int | None = Field(default=None, description="Only the owner and admins see the ward")
    latitude: float | None = None
    longitude: float | None = None
    location_is_approximate: bool = False
    notes: str | None = None
    photo_ids: list[str] = []
    # When each photo was added (Proposed, 3 Dec 2026: "photo added 2 days ago", so buyers know photos are fresh)
    photos: list[PhotoInfo] = []
    # The farmer's rating from buyers (Proposed, 3 Dec 2026); None and 0 when nobody has rated the farmer yet
    farmer_stars: float | None = None
    farmer_ratings: int = 0
    status: str
    created_at: datetime
    updated_at: datetime


class ListingPage(BaseModel):
    total: int
    limit: int
    skip: int
    items: list[ListingOut]
