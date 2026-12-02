from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Meetup, User
from app.db.session import get_db_session
from app.domain.meetups.services import (
    create_meetup,
    discover_alumni,
    invite_participants,
    respond_to_rsvp,
    transition_meetup,
)
from app.schemas.meetups import (
    DiscoveryRequest,
    InviteParticipantsRequest,
    MeetupCreate,
    MeetupResponse,
    RSVPRequest,
)

router = APIRouter(tags=["meetups"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/discovery/alumni")
async def discovery(
    db: DbSession,
    current_user: CurrentUser,
    command: DiscoveryRequest,
) -> list[dict[str, object]]:
    return await discover_alumni(db, current_user.id, command)


@router.post("/meetups", response_model=MeetupResponse)
async def create(
    db: DbSession,
    current_user: CurrentUser,
    command: MeetupCreate,
) -> Meetup:
    try:
        meetup = await create_meetup(db, current_user, command)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    await db.commit()
    return meetup


@router.get("/meetups")
async def list_meetups(
    db: DbSession,
    current_user: CurrentUser,
) -> list[MeetupResponse]:
    result = await db.execute(
        select(Meetup)
        .where(Meetup.created_by == current_user.id)
        .order_by(Meetup.created_at.desc())
    )
    return [MeetupResponse.model_validate(meetup) for meetup in result.scalars().all()]


@router.post("/meetups/{meetup_id}/invitees")
async def add_invitees(
    meetup_id: UUID,
    command: InviteParticipantsRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, int]:
    meetup = await db.get(Meetup, meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    try:
        invited = await invite_participants(db, meetup, current_user, command.user_ids)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await db.commit()
    return {"invited": invited}


@router.post("/meetups/{meetup_id}/rsvp")
async def rsvp(
    meetup_id: UUID,
    command: RSVPRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, str]:
    meetup = await db.get(Meetup, meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    try:
        participant = await respond_to_rsvp(db, meetup, current_user, command)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await db.commit()
    return {
        "meetup_id": str(meetup.id),
        "invitation_status": participant.invitation_status,
    }


@router.post("/meetups/{meetup_id}/confirm")
async def confirm(
    meetup_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> MeetupResponse:
    meetup = await db.get(Meetup, meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    try:
        meetup = await transition_meetup(db, meetup, current_user, "confirmed")
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await db.commit()
    return MeetupResponse.model_validate(meetup)


@router.post("/meetups/{meetup_id}/complete")
async def complete(
    meetup_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> MeetupResponse:
    meetup = await db.get(Meetup, meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    try:
        meetup = await transition_meetup(db, meetup, current_user, "completed")
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await db.commit()
    return MeetupResponse.model_validate(meetup)


@router.post("/meetups/{meetup_id}/cancel")
async def cancel(
    meetup_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> MeetupResponse:
    meetup = await db.get(Meetup, meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    try:
        meetup = await transition_meetup(db, meetup, current_user, "cancelled")
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await db.commit()
    return MeetupResponse.model_validate(meetup)
