from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AlumniProfile, ConsentRecord, Institute, ProfileFact, User
from app.schemas.identity import ConsentRequest, ProfileFactRequest, ProfileUpdate


async def get_default_institute(db: AsyncSession) -> Institute:
    result = await db.execute(select(Institute).order_by(Institute.created_at).limit(1))
    institute = result.scalar_one_or_none()
    if institute is not None:
        return institute
    institute = Institute(id=uuid4(), name="Alumni Institute", timezone="Asia/Kolkata")
    db.add(institute)
    await db.flush()
    return institute


async def get_or_create_whatsapp_user(
    db: AsyncSession,
    whatsapp_user_id: str,
    phone_e164: str | None = None,
) -> User:
    result = await db.execute(select(User).where(User.whatsapp_user_id == whatsapp_user_id))
    user = result.scalar_one_or_none()
    if user is not None:
        if phone_e164 and not user.phone_e164:
            user.phone_e164 = phone_e164
        return user

    institute = await get_default_institute(db)
    user = User(
        id=uuid4(),
        institute_id=institute.id,
        whatsapp_user_id=whatsapp_user_id,
        phone_e164=phone_e164,
        role="alumni",
        account_status="active",
    )
    db.add(user)
    await db.flush()
    db.add(
        AlumniProfile(
            user_id=user.id,
            verification_status="unverified",
            is_discoverable=False,
            badge_visibility="private",
            volunteer_opt_in=False,
        )
    )
    await db.flush()
    return user


async def save_profile_fact(
    db: AsyncSession,
    user: User,
    command: ProfileFactRequest,
) -> ProfileFact:
    fact = ProfileFact(
        id=uuid4(),
        user_id=user.id,
        field_name=command.field_name,
        value_json=command.value,
        source=command.source,
        confidence=command.confidence,
        confirmation_status="pending",
    )
    db.add(fact)
    await db.flush()
    return fact


async def update_profile(
    db: AsyncSession,
    user: User,
    command: ProfileUpdate,
) -> AlumniProfile:
    profile = await db.get(AlumniProfile, user.id)
    if profile is None:
        profile = AlumniProfile(user_id=user.id)
        db.add(profile)
    for field_name, value in command.model_dump(exclude_unset=True).items():
        setattr(profile, field_name, value)
    await db.flush()
    return profile


async def record_consent(
    db: AsyncSession,
    user: User,
    command: ConsentRequest,
) -> ConsentRecord:
    now = datetime.now(UTC)
    result = await db.execute(
        select(ConsentRecord).where(
            ConsentRecord.user_id == user.id,
            ConsentRecord.purpose == command.purpose,
            ConsentRecord.channel == command.channel,
            ConsentRecord.consent_version == command.consent_version,
        )
    )
    consent = result.scalar_one_or_none()
    if consent is None:
        consent = ConsentRecord(
            id=uuid4(),
            user_id=user.id,
            purpose=command.purpose,
            channel=command.channel,
            consent_version=command.consent_version,
            source=command.source,
            granted=command.granted,
            granted_at=now,
            revoked_at=None if command.granted else now,
        )
        db.add(consent)
    else:
        consent.granted = command.granted
        consent.source = command.source
        consent.revoked_at = None if command.granted else now
        if command.granted:
            consent.granted_at = now
    await db.flush()
    return consent
