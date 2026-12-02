from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class BadgeResponse(BaseModel):
    code: str
    name: str
    awarded_at: datetime
    visible: bool


class IntroductionRequest(BaseModel):
    recipient_id: UUID
    prompt: str | None = None


class MissionResponse(BaseModel):
    id: UUID
    requester_id: UUID
    recipient_id: UUID
    status: str
