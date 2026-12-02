from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import User
from app.db.models.location import AvailabilityWindow, UserLocation, UserTravelPreference
from app.db.session import get_db_session
from app.domain.locations.services import (
    add_availability,
    delete_current_location,
    save_location,
    update_travel_preference,
)
from app.schemas.location import (
    AvailabilityCreate,
    AvailabilityResponse,
    LocationCreate,
    LocationResponse,
    TravelPreferenceResponse,
    TravelPreferenceUpdate,
)

router = APIRouter(tags=["location"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/locations/me", response_model=LocationResponse)
async def create_location(
    db: DbSession,
    current_user: CurrentUser,
    command: LocationCreate,
) -> UserLocation:
    try:
        location = await save_location(db, current_user.id, command)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    await db.commit()
    return location


@router.delete("/locations/me/current")
async def remove_location(db: DbSession, current_user: CurrentUser) -> dict[str, str]:
    await delete_current_location(db, current_user.id)
    await db.commit()
    return {"status": "removed"}


@router.patch("/locations/me/travel-preferences", response_model=TravelPreferenceResponse)
async def set_travel_preference(
    db: DbSession,
    current_user: CurrentUser,
    command: TravelPreferenceUpdate,
) -> UserTravelPreference:
    preference = await update_travel_preference(db, current_user.id, command)
    await db.commit()
    return preference


@router.post("/availability", response_model=AvailabilityResponse)
async def create_availability(
    db: DbSession,
    current_user: CurrentUser,
    command: AvailabilityCreate,
) -> AvailabilityWindow:
    try:
        window = await add_availability(db, current_user.id, command)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    await db.commit()
    return window


@router.get("/availability/me", response_model=list[AvailabilityResponse])
async def get_availability(
    db: DbSession,
    current_user: CurrentUser,
) -> list[AvailabilityWindow]:
    result = await db.execute(
        select(AvailabilityWindow)
        .where(
            AvailabilityWindow.user_id == current_user.id,
            AvailabilityWindow.ends_at > datetime.now(UTC),
        )
        .order_by(AvailabilityWindow.starts_at)
    )
    return list(result.scalars().all())


@router.delete("/availability/{window_id}")
async def remove_availability(
    window_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, str]:
    window = await db.get(AvailabilityWindow, window_id)
    if window is None or window.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability not found")
    await db.delete(window)
    await db.commit()
    return {"status": "removed"}
