from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    objective: str | None = Field(default=None, max_length=200)
    starts_at: datetime
    ends_at: datetime
    target_city: str = Field(min_length=1, max_length=120)
    region_ids: list[UUID] = Field(default_factory=list)
    target_participant_count: int | None = Field(default=None, ge=1)


class CampaignResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    status: str
    target_city: str
    starts_at: datetime
    ends_at: datetime
