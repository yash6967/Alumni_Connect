from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    batch_label: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=120)
    current_city: str | None = Field(default=None, max_length=120)
    is_discoverable: bool | None = None
    badge_visibility: str | None = Field(default=None, pattern="^(private|alumni|institute)$")
    volunteer_opt_in: bool | None = None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    graduation_year: int | None
    batch_label: str | None
    department: str | None
    current_city: str | None
    verification_status: str
    is_discoverable: bool
    badge_visibility: str
    volunteer_opt_in: bool


class ConsentRequest(BaseModel):
    purpose: str = Field(min_length=1, max_length=60)
    channel: str = Field(min_length=1, max_length=40)
    consent_version: str = Field(min_length=1, max_length=30)
    granted: bool
    source: str = Field(min_length=1, max_length=40)


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purpose: str
    channel: str
    consent_version: str
    granted: bool
    source: str
    granted_at: datetime
    revoked_at: datetime | None


class ProfileFactRequest(BaseModel):
    field_name: str = Field(min_length=1, max_length=80)
    value: Any
    source: str = Field(min_length=1, max_length=40)
    confidence: int = Field(ge=0, le=100)


class VerificationUpdate(BaseModel):
    verification_status: str = Field(pattern="^(unverified|pending_review|verified|rejected)$")
