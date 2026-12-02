from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.models import Meetup, MeetupParticipant, User
from app.db.models.location import UserLocation, UserTravelPreference
from app.db.models.venues import Venue
from app.db.session import get_db_session
from app.domain.locations.venue_ranking import (
    AttendeeCandidate,
    VenueCandidate,
    rank_venues,
)
from app.integrations.routing.base import Coordinate
from app.integrations.routing.fake import FakeRoutingProvider
from app.schemas.venues import (
    VenueOptionResponse,
    VenueRecommendationRequest,
    VenueRecommendationResponse,
)

router = APIRouter(tags=["venues"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/discovery/meetup-venues", response_model=VenueRecommendationResponse)
async def recommend_venues(
    command: VenueRecommendationRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> VenueRecommendationResponse:
    meetup = await db.get(Meetup, command.meetup_id)
    if meetup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meetup not found")
    if meetup.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Meetup host required")

    participant_result = await db.execute(
        select(
            MeetupParticipant.user_id,
            UserLocation.point.ST_X().label("longitude"),
            UserLocation.point.ST_Y().label("latitude"),
            UserTravelPreference.max_travel_minutes,
        )
        .join(UserLocation, UserLocation.user_id == MeetupParticipant.user_id)
        .outerjoin(
            UserTravelPreference,
            UserTravelPreference.user_id == MeetupParticipant.user_id,
        )
        .where(
            MeetupParticipant.meetup_id == meetup.id,
            MeetupParticipant.invitation_status == "accepted",
            UserLocation.expires_at > datetime.now(UTC),
        )
    )
    participant_rows = participant_result.all()

    venue_result = await db.execute(
        select(
            Venue.id,
            Venue.name,
            Venue.area_label,
            Venue.capacity,
            Venue.point.ST_X().label("longitude"),
            Venue.point.ST_Y().label("latitude"),
        ).where(
            Venue.institute_id == meetup.institute_id,
            Venue.active.is_(True),
        )
    )
    venue_rows = venue_result.all()

    origins = [
        Coordinate(latitude=float(row.latitude), longitude=float(row.longitude))
        for row in participant_rows
    ]
    destinations = [
        Coordinate(latitude=float(row.latitude), longitude=float(row.longitude))
        for row in venue_rows
    ]

    settings = get_settings()
    if settings.routing_provider == "fake":
        routing_result = await FakeRoutingProvider().matrix(
            origins,
            destinations,
            command.travel_mode,
            command.departure_time,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="A real routing provider is not configured",
        )

    attendees = [
        AttendeeCandidate(
            user_id=str(row.user_id),
            max_travel_minutes=int(row.max_travel_minutes or 15),
            location_index=index,
        )
        for index, row in enumerate(participant_rows)
    ]
    venues = [
        VenueCandidate(
            venue_id=str(row.id),
            name=row.name,
            area_label=row.area_label,
            capacity=row.capacity,
            destination_index=index,
        )
        for index, row in enumerate(venue_rows)
    ]
    ranked = rank_venues(attendees, venues, routing_result.duration_minutes)
    options = [
        VenueOptionResponse(
            venue_id=UUID(option.venue_id),
            name=option.name,
            area_label=option.area_label,
            reachable_attendee_count=option.reachable_attendee_count,
            eligible_attendee_count=option.eligible_attendee_count,
            median_duration_minutes=option.median_duration_minutes,
            capacity_fit=option.capacity_fit,
            score=option.score,
        )
        for option in ranked[:3]
    ]
    return VenueRecommendationResponse(
        meetup_id=meetup.id,
        travel_mode=command.travel_mode,
        estimates_are_live_traffic=routing_result.is_live_traffic,
        provider=routing_result.provider,
        options=options,
    )
