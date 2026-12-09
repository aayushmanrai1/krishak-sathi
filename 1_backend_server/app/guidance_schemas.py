"""Shapes for the zone-based Guide: my farm (zone), crop practices from a verified book, imports. Status: PROPOSED."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.listing_rules import clean_text, pilot_district, validate_coordinates
from app.listing_schemas import Crop

Zone = Literal["terai", "mid_hills", "high_hills"]
LandUnit = Literal["ropani", "aana", "bigha", "kattha", "dhur", "hectare", "sqm"]


class ZoneInfo(BaseModel):
    terai_max_m: int
    mid_max_m: int
    source: str = "Koshi Province Agriculture Diary 2083, printed page 101 (confirm with your agriculture office)"


class FarmIn(BaseModel):
    name: str | None = Field(default=None, max_length=60, description="For example: Upper field, Kanyam tea plot")
    district: str = Field(min_length=2, max_length=60)
    municipality: str | None = Field(default=None, max_length=80)
    latitude: float | None = None
    longitude: float | None = None
    altitude_m: int | None = Field(default=None, ge=0, le=8848, description="Only if the farmer knows it")
    zone: Zone | None = Field(default=None, description="The farmer's own choice; leave empty to work it out")

    @field_validator("name", "district", "municipality")
    @classmethod
    def _t(cls, v):
        return clean_text(v)

    @field_validator("district")
    @classmethod
    def _pilot(cls, v):
        return pilot_district(v)

    @model_validator(mode="after")
    def _coords(self):
        validate_coordinates(self.latitude, self.longitude)
        return self


class FarmOut(BaseModel):
    id: str | None = None
    name: str | None = None
    is_main: bool = False
    district: str | None = None
    municipality: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    altitude_m: int | None = None
    altitude_source: Literal["lookup", "farmer"] | None = None
    zone: Zone | None = None
    zone_source: Literal["farmer", "altitude", "district"] | None = None
    limits: ZoneInfo
    saved: bool = False


class FarmList(BaseModel):
    items: list[FarmOut]
    main_id: str | None = None
    max_farms: int
    limits: ZoneInfo


class Range(BaseModel):
    text: str | None = None
    min: float | None = None
    max: float | None = None


class SeedInfo(BaseModel):
    text: str | None = None
    min: float | None = None
    max: float | None = None
    unit: str | None = None
    seedlings: int | None = None


class PracticeOut(BaseModel):
    id: str
    crop: str
    group_ne: str | None = None
    varieties: str
    timing: dict[str, str | None]
    months: dict[str, list[int]]
    per_ropani: dict[str, Range]
    row_cm: str | None = None
    plant_cm: str | None = None
    seed: SeedInfo
    days_to_harvest: str | None = None
    notes: str | None = None
    source: str
    page: int
    check_note: str | None = None
    verified: bool
    published: bool


class PracticePage(BaseModel):
    zone: Zone | None = None
    current_month: int = Field(description="Nepali month now, 1 = Baisakh")
    month_is_exact: bool
    items: list[PracticeOut]
    note: str = "From a government agriculture book (see source and page). Check with your local agriculture office."


class AmountsIn(BaseModel):
    area: float = Field(gt=0, le=100000)
    unit: LandUnit = "ropani"


class CsvImportIn(BaseModel):
    csv: str = Field(min_length=10, max_length=500_000)
    publish: bool = False


class ImportOut(BaseModel):
    added: int
    updated: int
    errors: list[dict]


class PublishIn(BaseModel):
    published: bool
    verified: bool | None = None


class PublishAllIn(BaseModel):
    """The admin says they compared every row with its book page. Without that the call is refused."""
    i_checked_against_the_book: bool
    crop: str | None = None


class PublishAllOut(BaseModel):
    published: int


class ReportPhotoIn(BaseModel):
    image_b64: str = Field(min_length=100, max_length=340_000)


class GuideCropOut(BaseModel):
    crop: Crop
    practices: int
