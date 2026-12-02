from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.location import (
    AvailabilityWindow,
    UserLocation,
    UserTravelPreference,
)
from app.schemas.location import (
    AvailabilityCreate,
    LocationCreate,
    TravelPreferenceUpdate,
)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value.astimezone(UTC)


async def save_location(
    db: AsyncSession,
    user_id: UUID,
    command: LocationCreate,
) -> UserLocation:
    now = datetime.now(UTC)
    expires_at = as_utc(command.expires_at)
    if expires_at <= now:
        raise ValueError("expires_at must be in the future")

    existing = await db.execute(select(UserLocation).where(UserLocation.user_id == user_id))
    for location in existing.scalars().all():
        location.visibility = "hidden"
        location.expires_at = now

    location = UserLocation(
        id=uuid4(),
        user_id=user_id,
        point=f"SRID=4326;POINT({command.longitude} {command.latitude})",
        city=command.city,
        region_id=command.region_id,
        source=command.source,
        accuracy_meters=command.accuracy_meters,
        visibility=command.visibility,
        shared_at=now,
        expires_at=expires_at,
    )
    db.add(location)
    await db.flush()
    return location


async def delete_current_location(db: AsyncSession, user_id: UUID) -> None:
    result = await db.execute(
        select(UserLocation).where(
            UserLocation.user_id == user_id,
            UserLocation.expires_at > datetime.now(UTC),
        )
    )
    for location in result.scalars().all():
        await db.delete(location)


async def update_travel_preference(
    db: AsyncSession,
    user_id: UUID,
    command: TravelPreferenceUpdate,
) -> UserTravelPreference:
    preference = await db.get(UserTravelPreference, user_id)
    now = datetime.now(UTC)
    if preference is None:
        preference = UserTravelPreference(
            user_id=user_id,
            travel_mode=command.travel_mode,
            max_travel_minutes=command.max_travel_minutes,
            updated_at=now,
        )
        db.add(preference)
    else:
        preference.travel_mode = command.travel_mode
        preference.max_travel_minutes = command.max_travel_minutes
        preference.updated_at = now
    await db.flush()
    return preference


async def add_availability(
    db: AsyncSession,
    user_id: UUID,
    command: AvailabilityCreate,
) -> AvailabilityWindow:
    starts_at = as_utc(command.starts_at)
    ends_at = as_utc(command.ends_at)
    if ends_at <= starts_at:
        raise ValueError("ends_at must be later than starts_at")
    window = AvailabilityWindow(
        id=uuid4(),
        user_id=user_id,
        starts_at=starts_at,
        ends_at=ends_at,
        source="manual",
        visibility="matching_only",
    )
    db.add(window)
    await db.flush()
    return window
