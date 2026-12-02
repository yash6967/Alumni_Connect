from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class VenueRecommendationRequest(BaseModel):
    meetup_id: UUID
    travel_mode: str = Field(default="drive", pattern="^(drive|walk|cycle|transit)$")
    departure_time: datetime | None = None


class VenueOptionResponse(BaseModel):
    venue_id: UUID
    name: str
    area_label: str
    reachable_attendee_count: int
    eligible_attendee_count: int
    median_duration_minutes: float
    capacity_fit: str
    score: float


class VenueRecommendationResponse(BaseModel):
    meetup_id: UUID
    travel_mode: str
    estimates_are_live_traffic: bool
    provider: str
    options: list[VenueOptionResponse]
