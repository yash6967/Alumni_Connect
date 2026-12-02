from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OfferCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sponsor: str = Field(min_length=1, max_length=120)
    discount_type: str = Field(pattern="^(percentage|fixed_amount|per_person)$")
    discount_value: int = Field(ge=0)
    minimum_attendees: int = Field(default=1, ge=1)
    maximum_contribution: int | None = Field(default=None, ge=0)
    campaign_id: UUID | None = None
    starts_at: datetime
    ends_at: datetime
    terms: str | None = None


class OfferResponse(BaseModel):
    id: UUID
    name: str
    sponsor: str
    discount_type: str
    discount_value: int
    minimum_attendees: int
    status: str
