from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class DiscoveryRequest(BaseModel):
    city: str | None = Field(default=None, max_length=120)
    region_ids: list[UUID] = Field(default_factory=list)
    interest_ids: list[UUID] = Field(default_factory=list)
    availability_start: datetime | None = None
    availability_end: datetime | None = None
    limit: int = Field(default=20, ge=1, le=100)

    @model_validator(mode="after")
    def validate_availability(self) -> "DiscoveryRequest":
        if (self.availability_start is None) != (self.availability_end is None):
            raise ValueError("availability_start and availability_end must be provided together")
        if (
            self.availability_start
            and self.availability_end
            and self.availability_end <= self.availability_start
        ):
            raise ValueError("availability_end must be later than availability_start")
        return self


class MeetupCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=5000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    target_city: str | None = Field(default=None, max_length=120)
    target_region_id: UUID | None = None


class MeetupResponse(BaseModel):
    id: UUID
    title: str
    description: str | None
    status: str
    starts_at: datetime | None
    ends_at: datetime | None
    target_city: str | None


class RSVPRequest(BaseModel):
    response: str = Field(pattern="^(accepted|declined|withdrawn)$")


class AttendanceRequest(BaseModel):
    attended: bool


class InviteParticipantsRequest(BaseModel):
    user_ids: list[UUID] = Field(default_factory=list)
