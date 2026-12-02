from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import AlumniProfile, User
from app.db.models.recognition import BadgeDefinition, ConnectionMission, UserBadge
from app.db.session import get_db_session
from app.schemas.recognition import IntroductionRequest, MissionResponse

router = APIRouter(tags=["connections"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/connections/introduction-requests", response_model=MissionResponse)
async def request_introduction(
    command: IntroductionRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> ConnectionMission:
    requester_profile = await db.get(AlumniProfile, current_user.id)
    recipient_profile = await db.get(AlumniProfile, command.recipient_id)
    if (
        requester_profile is None
        or recipient_profile is None
        or not requester_profile.is_discoverable
        or not recipient_profile.is_discoverable
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Both users must enable discovery"
        )
    mission = ConnectionMission(
        requester_id=current_user.id,
        recipient_id=command.recipient_id,
        status="pending_requester",
        prompt=command.prompt,
    )
    db.add(mission)
    await db.commit()
    return mission


@router.post("/connections/introduction-requests/{mission_id}/respond")
async def respond_introduction(
    mission_id: str,
    accepted: bool,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, str]:
    from uuid import UUID

    mission = await db.get(ConnectionMission, UUID(mission_id))
    if mission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found")
    if current_user.id not in {mission.requester_id, mission.recipient_id}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not a mission participant"
        )
    mission.status = "accepted" if accepted else "declined"
    await db.commit()
    return {"id": str(mission.id), "status": mission.status}


@router.get("/connections/missions", response_model=list[MissionResponse])
async def list_missions(db: DbSession, current_user: CurrentUser) -> list[ConnectionMission]:
    result = await db.execute(
        select(ConnectionMission).where(
            (ConnectionMission.requester_id == current_user.id)
            | (ConnectionMission.recipient_id == current_user.id)
        )
    )
    return list(result.scalars().all())


@router.get("/badges/me")
async def badges(db: DbSession, current_user: CurrentUser) -> list[dict[str, object]]:
    result = await db.execute(
        select(UserBadge, BadgeDefinition)
        .join(BadgeDefinition, BadgeDefinition.id == UserBadge.badge_id)
        .where(UserBadge.user_id == current_user.id)
    )
    return [
        {
            "code": badge.code,
            "name": badge.name,
            "awarded_at": user_badge.awarded_at,
            "visible": user_badge.visible,
        }
        for user_badge, badge in result.all()
    ]
