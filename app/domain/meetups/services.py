from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AlumniProfile, Meetup, MeetupParticipant, User, UserInterest
from app.schemas.meetups import DiscoveryRequest, MeetupCreate, RSVPRequest

ALLOWED_TRANSITIONS = {
    "draft": {"proposed", "cancelled"},
    "proposed": {"confirmed", "cancelled"},
    "confirmed": {"completed", "cancelled"},
}


async def discover_alumni(
    db: AsyncSession,
    requester_id: UUID,
    command: DiscoveryRequest,
) -> list[dict[str, object]]:
    statement = (
        select(User, AlumniProfile)
        .join(AlumniProfile, AlumniProfile.user_id == User.id)
        .where(
            User.id != requester_id,
            User.account_status == "active",
            AlumniProfile.is_discoverable.is_(True),
        )
    )
    if command.interest_ids:
        statement = statement.join(
            UserInterest,
            UserInterest.user_id == User.id,
        ).where(UserInterest.interest_id.in_(command.interest_ids))

    statement = statement.distinct().limit(command.limit)
    result = await db.execute(statement)
    rows = result.all()
    output: list[dict[str, object]] = []
    for user, profile in rows:
        output.append(
            {
                "user_id": str(user.id),
                "display_name": user.display_name,
                "graduation_year": profile.graduation_year,
                "batch_label": profile.batch_label,
                "department": profile.department,
                "current_city": profile.current_city,
            }
        )
    return output


async def create_meetup(
    db: AsyncSession,
    user: User,
    command: MeetupCreate,
) -> Meetup:
    if command.starts_at and command.starts_at.tzinfo is None:
        raise ValueError("starts_at must be timezone-aware")
    if command.ends_at and command.ends_at.tzinfo is None:
        raise ValueError("ends_at must be timezone-aware")
    meetup = Meetup(
        id=uuid4(),
        institute_id=user.institute_id,
        created_by=user.id,
        title=command.title,
        description=command.description,
        status="draft",
        starts_at=command.starts_at,
        ends_at=command.ends_at,
        target_city=command.target_city,
        target_region_id=command.target_region_id,
        travel_mode="drive",
    )
    db.add(meetup)
    await db.flush()
    db.add(
        MeetupParticipant(
            meetup_id=meetup.id,
            user_id=user.id,
            invitation_status="accepted",
            attendance_status="unknown",
            participant_role="host",
            responded_at=datetime.now(UTC),
        )
    )
    await db.flush()
    return meetup


async def invite_participants(
    db: AsyncSession,
    meetup: Meetup,
    requester: User,
    user_ids: list[UUID],
) -> int:
    if meetup.created_by != requester.id:
        raise PermissionError("Only the meetup host can invite participants")
    if meetup.status not in {"draft", "proposed"}:
        raise ValueError("Participants cannot be invited after confirmation")

    existing = await db.execute(
        select(MeetupParticipant).where(MeetupParticipant.meetup_id == meetup.id)
    )
    known = {participant.user_id for participant in existing.scalars().all()}
    count = 0
    for user_id in set(user_ids):
        if user_id == requester.id or user_id in known:
            continue
        db.add(
            MeetupParticipant(
                meetup_id=meetup.id,
                user_id=user_id,
                invitation_status="invited",
                attendance_status="unknown",
                participant_role="attendee",
            )
        )
        count += 1
    await db.flush()
    if meetup.status == "draft":
        meetup.status = "proposed"
    return count


async def respond_to_rsvp(
    db: AsyncSession,
    meetup: Meetup,
    user: User,
    command: RSVPRequest,
) -> MeetupParticipant:
    result = await db.execute(
        select(MeetupParticipant).where(
            MeetupParticipant.meetup_id == meetup.id,
            MeetupParticipant.user_id == user.id,
        )
    )
    participant = result.scalar_one_or_none()
    if participant is None:
        raise LookupError("User is not invited to this meetup")
    if meetup.status not in {"draft", "proposed"}:
        raise ValueError("The meetup is no longer accepting RSVPs")
    participant.invitation_status = command.response
    participant.responded_at = datetime.now(UTC)
    await db.flush()
    return participant


async def transition_meetup(
    db: AsyncSession,
    meetup: Meetup,
    requester: User,
    target_status: str,
) -> Meetup:
    if meetup.created_by != requester.id:
        raise PermissionError("Only the meetup host can change the meetup lifecycle")
    if target_status not in ALLOWED_TRANSITIONS.get(meetup.status, set()):
        raise ValueError(f"Cannot transition meetup from {meetup.status} to {target_status}")
    if target_status == "confirmed":
        result = await db.execute(
            select(MeetupParticipant).where(
                MeetupParticipant.meetup_id == meetup.id,
                MeetupParticipant.invitation_status == "accepted",
            )
        )
        accepted = list(result.scalars().all())
        if len(accepted) < 2:
            raise ValueError("At least two participants must explicitly accept")
    meetup.status = target_status
    await db.flush()
    return meetup
