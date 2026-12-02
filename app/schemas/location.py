from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class LocationCreate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    city: str = Field(min_length=1, max_length=120)
    region_id: UUID | None = None
    source: str = Field(pattern="^(gps|selected_area|city)$")
    accuracy_meters: int | None = Field(default=None, ge=0)
    visibility: str = Field(
        default="matching_only", pattern="^(matching_only|approximate_area|hidden)$"
    )
    expires_at: datetime

    @model_validator(mode="after")
    def validate_timezone(self) -> "LocationCreate":
        if self.expires_at.tzinfo is None:
            raise ValueError("expires_at must include a timezone")
        return self


class LocationResponse(BaseModel):
    id: UUID
    city: str
    region_id: UUID | None
    source: str
    visibility: str
    shared_at: datetime
    expires_at: datetime
    # Deliberately excludes raw/approximate coordinates.


class TravelPreferenceUpdate(BaseModel):
    travel_mode: str = Field(pattern="^(drive|walk|cycle|transit)$")
    max_travel_minutes: int = Field(ge=1, le=180)


class TravelPreferenceResponse(BaseModel):
    travel_mode: str
    max_travel_minutes: int
    updated_at: datetime


class AvailabilityCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime
    timezone: str = "Asia/Kolkata"

    @model_validator(mode="after")
    def validate_range(self) -> "AvailabilityCreate":
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("availability timestamps must include timezone offsets")
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be later than starts_at")
        return self


class AvailabilityResponse(BaseModel):
    id: UUID
    starts_at: datetime
    ends_at: datetime
    source: str
    visibility: str
