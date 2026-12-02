from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.db.models.recognition import BadgeDefinition, ContributionEvent, UserBadge


async def award_completed_meetup_badges(
    db: AsyncSession,
    user: User,
) -> list[str]:
    meetup_attended = await db.scalar(
        select(func.count(ContributionEvent.id)).where(
            ContributionEvent.user_id == user.id,
            ContributionEvent.event_type == "meetup_attended",
        )
    )
    result = await db.execute(select(BadgeDefinition).where(BadgeDefinition.active.is_(True)))
    awarded: list[str] = []
    for badge in result.scalars().all():
        rule = badge.rule_json
        qualified = False
        if badge.code == "first_meetup":
            qualified = (meetup_attended or 0) >= 1
        elif badge.code == "regular":
            threshold = rule.get("attended", 3)
            qualified = (
                (meetup_attended or 0) >= int(threshold)
                if isinstance(threshold, (int, str))
                else False
            )
        if qualified:
            existing = await db.get(UserBadge, (user.id, badge.id))
            if existing is None:
                db.add(
                    UserBadge(
                        user_id=user.id,
                        badge_id=badge.id,
                        awarded_at=datetime.now(UTC),
                        visible=False,
                    )
                )
                awarded.append(badge.code)
    await db.flush()
    return awarded


def record_meetup_attendance(
    db: AsyncSession,
    user_id: UUID,
    meetup_id: UUID,
) -> ContributionEvent:
    event = ContributionEvent(
        user_id=user_id,
        meetup_id=meetup_id,
        event_type="meetup_attended",
        points=0,
        evidence={"confirmed": True},
    )
    db.add(event)
    return event
