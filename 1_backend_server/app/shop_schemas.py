"""Shapes for the buyer's shops (several per buyer since 4 Dec 2026) and the nearby-listings search."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.listing_rules import clean_text, pilot_district, validate_coordinates
from app.listing_schemas import ListingOut


class ShopIn(BaseModel):
    shop_name: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=60)
    municipality: str | None = Field(default=None, max_length=80)
    address_note: str | None = Field(default=None, max_length=120, description="Landmark or street, optional")
    latitude: float | None = None
    longitude: float | None = None

    @field_validator("shop_name", "district", "municipality", "address_note")
    @classmethod
    def _clean(cls, v):
        return clean_text(v)

    @field_validator("district")
    @classmethod
    def _pilot(cls, v):
        return pilot_district(v)

    @model_validator(mode="after")
    def _coords(self):
        validate_coordinates(self.latitude, self.longitude)
        return self


class ShopOut(BaseModel):
    id: str
    is_main: bool = Field(description="Near me, Road distance and the map start from the main shop")
    shop_name: str
    district: str
    municipality: str | None = None
    address_note: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    updated_at: datetime


class ShopList(BaseModel):
    """A buyer's shops (several since 4 Dec 2026, Proposed): the main shop first."""
    items: list[ShopOut]
    main_id: str | None = None
    max_shops: int


class NearbyItem(BaseModel):
    distance_km: float = Field(description="Straight-line distance to the listing's (approximate) location")
    listing: ListingOut


class NearbyPage(BaseModel):
    origin_latitude: float
    origin_longitude: float
    radius_km: float
    total: int
    items: list[NearbyItem]
    note: str = "Distances are straight-line, not road distance. Listings without a location are not shown."


class RouteOut(BaseModel):
    straight_km: float
    road_km: float | None = None
    drive_minutes: int | None = None
    source: str = Field(description="'osrm' when a road route was found, otherwise 'straight_line'")
    note: str = "Uses the listing's approximate location. Road figures come from OpenStreetMap routing and are estimates."
